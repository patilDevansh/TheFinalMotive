"""Task tests for S3-03f: product names instead of item numbers.

Criterion 1 tests the backend. The label logic (criteria 2, 4-6) is tested
with Node's test runner in dashboard/tests/catalog.test.js, run from here,
and criteria 3-6 also check how the names are wired into the dashboard.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.ratings import router
from src.store_data import load_store
from src.stores import KEY_HEADER

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "dashboard"


def read(relative):
    return (DASHBOARD / relative).read_text()


# Criterion 1 ----------------------------------------------------------------

@pytest.fixture(scope="module")
def client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_S3_03f_catalog_lists_every_product_by_name(client):
    response = client.get("/analytics/products/catalog", headers={KEY_HEADER: "mock"})
    assert response.status_code == 200
    products = response.json()["products"]
    catalog = load_store("mock").products
    assert len(products) == len(catalog)
    assert [p["itemid"] for p in products] == sorted(int(i) for i in catalog["itemid"])
    names = dict(zip(catalog["itemid"].astype(int), catalog["name"]))
    assert all(p["name"] == names[p["itemid"]] for p in products)


def test_S3_03f_catalog_has_no_price_or_stock(client):
    products = client.get("/analytics/products/catalog", headers={KEY_HEADER: "mock"}).json()["products"]
    assert all(set(p) == {"itemid", "name", "category"} for p in products)


def test_S3_03f_catalog_needs_a_key(client):
    assert client.get("/analytics/products/catalog").status_code == 401
    assert client.get("/analytics/products/catalog", headers={KEY_HEADER: "nope"}).status_code == 401


def test_S3_03f_catalog_route_is_not_taken_for_an_item_id(client):
    # /products/catalog must not be read as /products/{itemid}/...
    response = client.get("/analytics/products/catalog/ratings", headers={KEY_HEADER: "mock"})
    assert response.status_code == 422


# Criteria 2, 4-6 (logic, run with Node's test runner) ------------------------

def test_S3_03f_label_logic_tests_pass():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    result = subprocess.run(
        [node, "--test", "tests/catalog.test.js"], cwd=DASHBOARD, capture_output=True, text=True, timeout=120
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    for criterion in ("AC2", "AC4", "AC5", "AC6"):
        assert criterion in output, f"no {criterion} tests ran"
    assert re.search(r"fail 0", output), output


# Criterion 3 ----------------------------------------------------------------

def test_S3_03f_tables_show_the_name_with_the_item_number_beneath():
    for table in ("ProductTable.jsx", "TrendsPanel.jsx"):
        text = read(f"src/components/{table}")
        assert "<a href={productHref(p.itemid)}><ProductName itemid={p.itemid} /></a>" in text, table
        assert "Item {p.itemid}" not in text, table
    recs = read("src/components/RecsPerformancePanel.jsx")
    assert '<th scope="row"><ProductName itemid={p.itemid} /></th>' in recs
    context = read("src/components/CatalogContext.jsx")
    assert '<span className="product-name">{productLabel(index, itemid)}</span>' in context
    assert '<span className="product-id">Item {itemid}</span>' in context
    css = read("src/styles.css")
    assert ".product-id { display: block; color: var(--muted);" in css


def test_S3_03f_charts_show_names_cut_with_an_ellipsis():
    for chart in ("ProductBars.jsx", "MoversDumbbell.jsx"):
        text = read(f"src/components/{chart}")
        assert re.search(r'<span className="bar-label">\{productLabel\(catalog, \w+\.itemid\)\}</span>', text), chart
        assert "const catalog = useCatalog();" in text, chart
    css = read("src/styles.css")
    assert "text-overflow: ellipsis; white-space: nowrap;" in css.split(".bar-label {", 1)[1].split("}", 1)[0]


# Criterion 4 ----------------------------------------------------------------

def test_S3_03f_chart_tooltips_and_names_use_the_full_label():
    bars = read("src/components/ProductBars.jsx")
    assert "aria-label={rowSummary(p, productFullLabel(catalog, p.itemid))}" in bars
    assert "title={productFullLabel(catalog, products[hover.index].itemid)}" in bars
    movers = read("src/components/MoversDumbbell.jsx")
    assert "aria-label={`${productFullLabel(catalog, r.itemid)}: ${metricLabel}" in movers
    assert "title={`${metricLabel} for ${productFullLabel(catalog, rows[hover.index].itemid)}`}" in movers


# Criterion 5 ----------------------------------------------------------------

def test_S3_03f_product_page_title_is_the_name():
    page = read("src/components/ProductPage.jsx")
    assert "<h1>{productLabel(catalog, itemid)}</h1>" in page
    assert '{subtitle && <p className="page-sub">{subtitle}</p>}' in page
    # The Sprint 4 sections are all still there.
    for section in ("<FunnelSection", "<RatingsSection", "<TrendSection", "<SuggestionsSection",
                    "<ComplaintsSection", "<ReviewsSection"):
        assert section in page, section


# Criterion 6 ----------------------------------------------------------------

def test_S3_03f_catalog_is_loaded_once_and_optional():
    app = read("src/App.jsx")
    assert "<CatalogProvider storeKey={!checking && session ? session.key : null}>" in app
    assert app.index("<CatalogProvider") < app.index("<main") < app.index("</CatalogProvider>")
    context = read("src/components/CatalogContext.jsx")
    assert "useAnalytics(storeKey ? CATALOG_PATH : null, storeKey, isCatalog)" in context
    assert 'status === "ready" ? catalogIndex(data) : null' in context
    # Nothing else waits on the catalog: no loading or error state of its own.
    assert "Loading" not in context and "LoadError" not in context

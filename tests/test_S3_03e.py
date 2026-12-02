"""Task tests for S3-03e: the store's headline numbers.

Criteria 1-2 test the backend. The stat tile logic (criteria 3-4) is tested
with Node's test runner in dashboard/tests/summary.test.js, run from here,
and criteria 5-6 check how the tiles and comparisons are wired in.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.store_summary import router
from src.funnel import DAY_MS
from src.store_data import load_store
from src.store_summary import store_summary
from src.stores import KEY_HEADER
from src.suggestions import store_suggestions

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "dashboard"
T0 = 1_788_739_200_000  # 2026-09-07 00:00 UTC

EVENTS = pd.DataFrame(
    [
        (T0 + 1, 1, "view", 10, None),
        (T0 + 2, 1, "addtocart", 10, None),
        (T0 + 8 * DAY_MS, 2, "view", 10, None),
        (T0 + 8 * DAY_MS + 5, 2, "view", 20, None),
        (T0 + 9 * DAY_MS, 2, "transaction", 10, 7),
        (T0 + 13 * DAY_MS + 1, 3, "view", 20, None),  # last day
    ],
    columns=["timestamp", "visitorid", "event", "itemid", "transactionid"],
)
RATINGS = pd.DataFrame([(T0, 1, 10, 5), (T0, 2, 20, 2)], columns=["timestamp", "visitorid", "itemid", "stars"])
REVIEWS = pd.DataFrame([(1, T0, 1, 10, 5, "Great.")], columns=["review_id", "timestamp", "visitorid", "itemid", "stars", "text"])


# Criterion 1 ----------------------------------------------------------------

def test_S3_03e_weeks_are_zero_filled_and_end_at_as_of():
    summary = store_summary(EVENTS, RATINGS, REVIEWS, weeks=3)
    assert summary["as_of"] == "2026-09-21T00:00:00Z"  # end of the latest event's day
    assert summary["weeks"] == [
        {"start": "2026-08-31", "views": 0, "addtocarts": 0, "purchases": 0},
        {"start": "2026-09-07", "views": 1, "addtocarts": 1, "purchases": 0},
        {"start": "2026-09-14", "views": 3, "addtocarts": 0, "purchases": 1},
    ]


def test_S3_03e_totals_and_rates():
    totals = store_summary(EVENTS, RATINGS, REVIEWS)["totals"]
    assert totals == {
        "views": 4,
        "addtocarts": 1,
        "purchases": 1,
        "view_to_cart_rate": 0.25,
        "cart_to_purchase_rate": 1.0,
    }


def test_S3_03e_ratings_and_empty_inputs():
    summary = store_summary(EVENTS, RATINGS, REVIEWS)
    assert summary["ratings"] == {"average": 3.5, "count": 2, "review_count": 1}
    empty = store_summary(EVENTS.iloc[0:0], RATINGS.iloc[0:0], REVIEWS.iloc[0:0])
    assert empty["as_of"] is None and empty["weeks"] == []
    assert empty["totals"]["view_to_cart_rate"] is None
    assert empty["ratings"] == {"average": None, "count": 0, "review_count": 0}


def test_S3_03e_inputs_unchanged_and_missing_columns_raise():
    before = EVENTS.copy()
    store_summary(EVENTS, RATINGS, REVIEWS)
    pd.testing.assert_frame_equal(EVENTS, before)
    with pytest.raises(ValueError):
        store_summary(EVENTS.drop(columns="event"), RATINGS, REVIEWS)
    with pytest.raises(ValueError):
        store_summary(EVENTS, RATINGS.drop(columns="stars"), REVIEWS)


def test_S3_03e_mock_store_matches_direct_counts_and_s3_02_store_averages():
    data = load_store("mock")
    summary = store_summary(data.events, data.ratings, data.reviews)
    assert len(summary["weeks"]) == 12
    last = summary["weeks"][-1]
    end = int(data.events["timestamp"].max()) // DAY_MS * DAY_MS + DAY_MS
    week = data.events[(data.events["timestamp"] >= end - 7 * DAY_MS) & (data.events["timestamp"] < end)]
    assert last["views"] == (week["event"] == "view").sum()
    assert last["purchases"] == (week["event"] == "transaction").sum()
    # The store rates are the S3-02 store averages.
    flagged = [s for s in store_suggestions(data.events, data.ratings) if s["rule"] == "low_view_to_cart"]
    assert summary["totals"]["view_to_cart_rate"] == pytest.approx(flagged[0]["evidence"]["store_view_to_cart_rate"])
    assert summary["ratings"]["count"] == len(data.ratings)


# Criterion 2 ----------------------------------------------------------------

@pytest.fixture(scope="module")
def client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_S3_03e_endpoint_returns_the_summary_for_the_key_store(client):
    response = client.get("/analytics/store/summary", headers={KEY_HEADER: "mock"})
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"as_of", "weeks", "totals", "ratings"}
    assert len(body["weeks"]) == 12


def test_S3_03e_endpoint_needs_a_key(client):
    assert client.get("/analytics/store/summary").status_code == 401
    assert client.get("/analytics/store/summary", headers={KEY_HEADER: "nope"}).status_code == 401


def test_S3_03e_endpoint_503_without_event_data(client, monkeypatch, tmp_path):
    monkeypatch.setenv("MOTIVE_EVENTS_PATH", str(tmp_path / "missing.csv"))
    assert client.get("/analytics/store/summary", headers={KEY_HEADER: "mock"}).status_code == 503


def test_S3_03e_main_app_mounts_the_router():
    main = (ROOT / "api" / "main.py").read_text()
    assert "from api.store_summary import router as store_summary_router" in main
    assert "app.include_router(store_summary_router)" in main


# Criteria 3-4 (logic, run with Node's test runner) ---------------------------

def read(relative):
    return (DASHBOARD / relative).read_text()


def test_S3_03e_tile_logic_tests_pass():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    result = subprocess.run(
        [node, "--test", "tests/summary.test.js"], cwd=DASHBOARD, capture_output=True, text=True, timeout=120
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    for criterion in ("AC3", "AC4"):
        assert criterion in output, f"no {criterion} tests ran"
    assert re.search(r"fail 0", output), output


# Criterion 5 ----------------------------------------------------------------

def test_S3_03e_tiles_lead_the_overview_full_width():
    app = read("src/App.jsx")
    header = app.index("<PageHeader asOf={asOf} />")
    kpis = app.index("<StoreKpis storeKey={session.key} />")
    panels = app.index("<ProductTable storeKey={session.key} />")
    assert header < kpis < panels
    css = read("src/styles.css")
    assert ".main-overview > .kpis { grid-column: 1 / -1; }" in css or ".main-overview > .kpis" in css


def test_S3_03e_tiles_have_states_and_accessible_names():
    kpis = read("src/components/StoreKpis.jsx")
    assert "useAnalytics(SUMMARY_PATH, storeKey, isSummary)" in kpis
    assert "<Loading />" in kpis and "<LoadError error={error} onRetry={retry} />" in kpis
    assert "<Empty>{EMPTY_SUMMARY}</Empty>" in kpis
    assert "aria-label={tileSummary(tile)}" in kpis
    assert 'aria-hidden="true"' in kpis  # the sparkline; its values are in the name


def test_S3_03e_changes_carry_arrow_words_and_colour():
    kpis = read("src/components/StoreKpis.jsx")
    assert "className={`kpi-delta kpi-${tile.delta.direction}`}" in kpis
    css = read("src/styles.css")
    assert ".kpi-up { color: var(--up); }" in css and ".kpi-down { color: var(--down); }" in css


# Criterion 6 ----------------------------------------------------------------

def test_S3_03e_product_page_compares_with_the_store():
    page = read("src/components/ProductPage.jsx")
    assert "const summary = useAnalytics(SUMMARY_PATH, storeKey, isSummary);" in page
    assert 'const store = summary.status === "ready" ? summary.data : null;' in page
    assert "store {formatRate(store.totals.view_to_cart_rate)}" in page
    assert "store {formatRate(store.totals.cart_to_purchase_rate)}" in page
    assert "Store average {formatAverage(store.ratings.average)}" in page
    # Without the summary the product's own numbers still render.
    assert page.count("{store && ") == 3

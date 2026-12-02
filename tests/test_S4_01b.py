"""Task tests for S4-01b: a product's recent reviews and what to change.

Criteria 1-2 test the backend. The product page sections (criteria 3-6) are
tested with Node's test runner (dashboard/tests/product-reviews.test.js), run
from here, plus checks of how the sections are wired into the page.
"""

import re
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.ratings import router
from src.store_data import REVIEW_COLUMNS, store_dir
from src.stores import KEY_HEADER
from src.reviews import product_review_count, recent_reviews

DAY = 86_400_000
T0 = 1_788_739_200_000  # 2026-09-07 00:00 UTC

REVIEWS = pd.DataFrame(
    [
        (1, T0, 11, 10, 5, "Great."),
        (2, T0 + 3 * DAY, 12, 10, 2, "Broke quickly."),
        (3, T0 + 3 * DAY, 13, 10, 4, "Good value."),   # same time as 2, higher id
        (4, T0 + DAY - 1, 14, 10, 3, "Okay."),        # 23:59:59.999 on 09-07
        (5, T0 + 5 * DAY, 15, 20, 1, "Not as described."),
    ],
    columns=REVIEW_COLUMNS,
)


# Criterion 1 ----------------------------------------------------------------

def test_S4_01b_recent_reviews_newest_first_with_ties_by_id():
    reviews = recent_reviews(REVIEWS, 10, limit=5)
    assert [r["review_id"] for r in reviews] == [3, 2, 4, 1]
    assert reviews[0] == {"review_id": 3, "date": "2026-09-10", "stars": 4, "text": "Good value."}


def test_S4_01b_dates_are_utc_days():
    by_id = {r["review_id"]: r["date"] for r in recent_reviews(REVIEWS, 10, limit=5)}
    assert by_id[4] == "2026-09-07" and by_id[1] == "2026-09-07"


def test_S4_01b_limit_and_empty():
    assert [r["review_id"] for r in recent_reviews(REVIEWS, 10, limit=2)] == [3, 2]
    assert recent_reviews(REVIEWS, 99) == []
    assert product_review_count(REVIEWS, 10) == 4
    assert product_review_count(REVIEWS, 99) == 0


def test_S4_01b_text_is_returned_as_stored_and_input_unchanged():
    before = REVIEWS.copy()
    texts = [r["text"] for r in recent_reviews(REVIEWS, 10, limit=5)]
    assert set(texts) == {"Great.", "Broke quickly.", "Good value.", "Okay."}
    pd.testing.assert_frame_equal(REVIEWS, before)


def test_S4_01b_missing_column_raises():
    with pytest.raises(ValueError):
        recent_reviews(REVIEWS.drop(columns="text"), 10)


# Criterion 2 ----------------------------------------------------------------

@pytest.fixture(scope="module")
def client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


MOCK = {KEY_HEADER: "mock"}  # development key mode (tests/conftest.py)


def test_S4_01b_endpoint_returns_count_and_recent_reviews(client):
    raw = pd.read_csv(store_dir("mock") / "reviews.csv")
    itemid = int(raw["itemid"].value_counts().idxmax())
    body = client.get(f"/analytics/products/{itemid}/reviews", headers=MOCK).json()
    assert body["itemid"] == itemid
    assert body["review_count"] == int((raw["itemid"] == itemid).sum())
    assert len(body["reviews"]) == min(5, body["review_count"])
    mine = raw[raw["itemid"] == itemid].sort_values(["timestamp", "review_id"], ascending=False)
    assert [r["review_id"] for r in body["reviews"]] == mine["review_id"].head(5).tolist()


def test_S4_01b_endpoint_limit(client):
    raw = pd.read_csv(store_dir("mock") / "reviews.csv")
    itemid = int(raw["itemid"].value_counts().idxmax())
    assert len(client.get(f"/analytics/products/{itemid}/reviews?limit=1", headers=MOCK).json()["reviews"]) == 1
    for bad in (0, 21, -1):
        assert client.get(f"/analytics/products/{itemid}/reviews?limit={bad}", headers=MOCK).status_code == 422


def test_S4_01b_product_without_reviews_and_unknown_product(client):
    raw = pd.read_csv(store_dir("mock") / "reviews.csv")
    products = pd.read_csv(store_dir("mock") / "products.csv")
    unreviewed = int(sorted(set(products["itemid"]) - set(raw["itemid"]))[0])
    body = client.get(f"/analytics/products/{unreviewed}/reviews", headers=MOCK).json()
    assert body == {"itemid": unreviewed, "review_count": 0, "reviews": []}
    assert client.get("/analytics/products/999999/reviews", headers=MOCK).status_code == 404


def test_S4_01b_endpoint_needs_a_store_key(client):
    assert client.get("/analytics/products/37032/reviews").status_code == 401
    assert client.get("/analytics/products/37032/reviews", headers={KEY_HEADER: "nope"}).status_code == 401


# Criteria 3-6: the product page sections ------------------------------------

DASHBOARD = Path(__file__).resolve().parents[1] / "dashboard"


def read(relative):
    return (DASHBOARD / relative).read_text()


def test_S4_01b_page_logic_tests_pass():
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    result = subprocess.run(
        [node, "--test", "tests/product-reviews.test.js"], cwd=DASHBOARD, capture_output=True, text=True, timeout=120
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    for criterion in ("AC3", "AC4", "AC5", "AC6"):
        assert criterion in output, f"no {criterion} tests ran"
    assert re.search(r"fail 0", output), output


SECTIONS = {
    "SuggestionsSection": ("suggestionsUrl(itemid)", "isSuggestions", "EMPTY_MORE.suggestions"),
    "ComplaintsSection": ("complaintsUrl(itemid)", "isComplaints", "EMPTY_MORE.complaints"),
    "ReviewsSection": ("reviewsUrl(itemid)", "isReviews", "EMPTY_MORE.reviews"),
}


def section(name):
    text = read("src/components/ProductInsights.jsx")
    start = text.index(f"export function {name}(")
    nxt = text.find("\nexport function ", start + 1)
    return text[start: nxt if nxt != -1 else len(text)]


@pytest.mark.parametrize("name", list(SECTIONS))
def test_S4_01b_each_section_has_its_own_states(name):
    url, check, empty = SECTIONS[name]
    source = section(name)
    assert f"useAnalytics({url}, storeKey, {check})" in source
    assert "<Loading />" in source
    assert "<InsightError error={error} onRetry={retry} onNotFound={onNotFound} />" in source
    assert f"<Empty>{{{empty}}}</Empty>" in source


def test_S4_01b_text_is_shown_as_returned():
    assert "<li key={`${s.rule}-${index}`}>{s.message}</li>" in section("SuggestionsSection")
    reviews = section("ReviewsSection")
    assert '<p className="review-text">{r.text}</p>' in reviews
    assert "dangerouslySetInnerHTML" not in read("src/components/ProductInsights.jsx")
    complaints = section("ComplaintsSection")
    assert "<blockquote key={example}>{example}</blockquote>" in complaints
    assert "formatShare(c.share)" in complaints and "formatCount(c.count)" in complaints


def test_S4_01b_reviews_show_stars_for_screen_readers_and_the_caption():
    reviews = section("ReviewsSection")
    assert 'aria-hidden="true"' in reviews and '<span className="visually-hidden">{stars.label}</span>' in reviews
    assert "<time dateTime={r.date}>{reviewDate(r.date)}</time>" in reviews
    assert "reviewsCaption(data.reviews.length, data.review_count)" in reviews


def test_S4_01b_sections_are_on_the_product_page():
    page = read("src/components/ProductPage.jsx")
    for name in SECTIONS:
        assert f"<{name} itemid={{itemid}} storeKey={{storeKey}} onNotFound={{markNotFound}} />" in page


def test_S4_01b_a_404_goes_to_the_page_not_found_message():
    error = read("src/components/ProductInsights.jsx")
    error = error[error.index("function InsightError("):error.index("export function SuggestionsSection(")]
    assert "error?.status === 404" in error and "onNotFound()" in error
    assert "<LoadError error={error} onRetry={onRetry} />" in error

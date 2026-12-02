"""Task tests for S4-01b: a product's recent reviews and what to change.

Criteria 1-2 test the backend here. The product page sections (criteria 3-6)
are added once the product page (S4-01) is on main.
"""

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

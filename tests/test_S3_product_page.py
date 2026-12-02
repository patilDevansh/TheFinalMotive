"""Product pages recommend items related to that product.

Before: the page's product ID only removed that product from the list, so a
shopper saw the same recommendations on every product page.
"""

import pytest

from src.snippet_service import related_to_product, snippet_recommendations, store_catalog, store_recommender

SHOPPER_D = 255505        # Demo shopper D (data/mock/shoppers.csv)
BAG = 369447              # Classic Crossbody Bag
PRUNER = 59834            # Deluxe Pruner


@pytest.fixture(scope="module")
def catalog():
    return store_catalog("mock")


def items(body):
    return [r["itemid"] for r in body["recommendations"]]


def test_different_product_pages_get_different_recommendations():
    bag = snippet_recommendations("mock", SHOPPER_D, itemid=BAG, k=4)
    pruner = snippet_recommendations("mock", SHOPPER_D, itemid=PRUNER, k=4)
    assert items(bag) != items(pruner)
    assert bag["context"] == pruner["context"] == "product"


def test_related_items_come_first_and_name_the_page_product(catalog):
    body = snippet_recommendations("mock", SHOPPER_D, itemid=PRUNER, k=4)
    related = {item for item, _, _ in related_to_product(store_recommender("mock"), PRUNER, catalog)}
    first = body["recommendations"][0]
    assert first["itemid"] in related
    assert first["explanation"] in (
        f"Often viewed with {catalog[PRUNER]['name']}",
        f"Similar to {catalog[PRUNER]['name']}",
    )


def test_related_items_are_backed_by_a_recorded_score(catalog):
    recommender = store_recommender("mock")
    covis = recommender.covisitation_model.get_related_items(PRUNER, k=50)
    content = recommender.content_model.get_similar_items(PRUNER, k=50)
    scores = {
        "covisitation": dict(zip(covis["itemid"].astype(int), covis["covisitation_score"])),
        "content": dict(zip(content["itemid"].astype(int), content["similarity"])),
    }
    related = related_to_product(recommender, PRUNER, catalog)
    assert related
    for item, kind, score in related:
        assert score > 0 and scores[kind][item] == pytest.approx(score)
        assert item != PRUNER and catalog[item]["stock"] > 0


def test_co_viewed_items_rank_before_similar_items(catalog):
    kinds = [kind for _, kind, _ in related_to_product(store_recommender("mock"), PRUNER, catalog)]
    if "covisitation" in kinds and "content" in kinds:
        assert kinds.index("content") > max(i for i, k in enumerate(kinds) if k == "covisitation")


def test_page_product_is_never_recommended_and_list_is_full():
    for product in (BAG, PRUNER):
        body = snippet_recommendations("mock", SHOPPER_D, itemid=product, k=6)
        assert product not in items(body)
        assert len(items(body)) == 6
        assert len(set(items(body))) == 6


def test_pages_without_a_product_keep_the_shoppers_own_recommendations():
    body = snippet_recommendations("mock", SHOPPER_D, k=4)
    assert body["context"] == "shopper"
    assert len(items(body)) == 4


def test_unknown_product_falls_back_to_the_shoppers_recommendations():
    body = snippet_recommendations("mock", SHOPPER_D, itemid=999_999_999, k=4)
    assert body["context"] == "shopper"
    assert items(body) == items(snippet_recommendations("mock", SHOPPER_D, k=4))

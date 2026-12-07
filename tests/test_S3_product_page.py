"""Product pages recommend items related to that product.

Before: the page's product ID only removed that product from the list, so a
shopper saw the same recommendations on every product page.
"""

import pytest

from src.snippet_service import snippet_recommendations, store_catalog, store_recommender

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


def test_product_results_use_page_context_and_explain_each_card(catalog):
    body = snippet_recommendations("mock", SHOPPER_D, itemid=PRUNER, k=4)
    assert all(catalog[item]["category"] == catalog[PRUNER]["category"] for item in items(body))
    assert all(body["products"][str(item)]["details"] for item in items(body))
    assert len({row["explanation"] for row in body["recommendations"]}) > 1


def test_product_results_are_backed_by_model_evidence(catalog):
    recommender = store_recommender("mock")
    result = recommender.recommend_with_evidence(user_id=SHOPPER_D, k=200, context_itemid=PRUNER)
    evidence = {int(row["itemid"]): row for row in result["evidence"]}
    body = snippet_recommendations("mock", SHOPPER_D, itemid=PRUNER, k=4)
    for item in items(body):
        assert item in evidence
        assert evidence[item]["context_similarity"] > 0
        assert item != PRUNER and catalog[item]["stock"] > 0


def test_product_context_changes_the_ranked_candidates(catalog):
    recommender = store_recommender("mock")
    bag = recommender.recommend_with_evidence(user_id=SHOPPER_D, k=100, context_itemid=BAG)
    pruner = recommender.recommend_with_evidence(user_id=SHOPPER_D, k=100, context_itemid=PRUNER)
    assert list(bag["recommendations"]["itemid"][:4]) != list(pruner["recommendations"]["itemid"][:4])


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

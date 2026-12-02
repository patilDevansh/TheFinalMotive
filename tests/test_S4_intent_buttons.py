"""S4: shopper intent buttons (Surprise me, Go niche, Keep it familiar, Most popular).

A store opts in with data-motive-intents on the placeholder. The snippet shows
the buttons on a shopper's own recommendations, and a press asks
GET /snippet/recommendations for the same list with ?intent=<preset>. The
preset maps straight to a supported UserIntent field; no language model is
called, and the learned ranking keeps 85% of the score.
"""

import pytest
from fastapi.testclient import TestClient

import api.main as api_main
from src.intent import UserIntent
from src.snippet_contract import INTENT_PRESETS, INTENTS_ATTRIBUTE
from src.snippet_service import preset_intent, snippet_recommendations
from tests.test_S3_01 import GUEST, PRODUCT, SAMPLE_RESPONSE, SHOPPER, SNIPPET, run_snippet

PRESETS = ("surprise", "niche", "familiar", "popular")


@pytest.fixture(scope="module")
def client():
    return TestClient(api_main.app, headers={"X-Motive-Key": "mock"})


def find(node, class_name):
    """Every rendered element with this class, depth first."""
    if not node:
        return []
    found = [node] if node.get("className") == class_name else []
    for child in node.get("children") or []:
        found += find(child, class_name)
    return found


def buttons(placeholder):
    return [(b["text"], b["attrs"]["data-motive-intent"], b["attrs"]["aria-pressed"])
            for b in find(placeholder, "motive-intent")]


def rec_urls(result):
    return [f["url"] for f in result["fetches"] if "/snippet/recommendations" in f["url"]]


def response(intent=None, segment="established", context="shopper", first_item=1):
    body = dict(SAMPLE_RESPONSE, segment=segment, context=context, intent=intent)
    if first_item != 1:
        body = dict(body, recommendations=[dict(body["recommendations"][1])],
                    products={"2": SAMPLE_RESPONSE["products"]["2"]})
    return body


# 1. The contract ----------------------------------------------------------

def test_presets_map_to_supported_intent_fields_only():
    assert set(INTENT_PRESETS) == set(PRESETS)
    supported = {"exploration_preference", "popularity_preference"}
    for name in PRESETS:
        intent = preset_intent(name)
        assert isinstance(intent, UserIntent)
        assert set(INTENT_PRESETS[name]) <= supported
    assert preset_intent(None) is None
    with pytest.raises(ValueError):
        preset_intent("cheapest")


def test_snippet_uses_the_contract_names():
    source = SNIPPET.read_text()
    assert f'"{INTENTS_ATTRIBUTE}"' in source
    for name in PRESETS:
        assert f'id: "{name}"' in source


# 2. The API -----------------------------------------------------------------

@pytest.mark.parametrize("name", PRESETS)
def test_each_preset_is_applied_for_a_shopper_with_history(client, name):
    body = client.get(f"/snippet/recommendations?visitorid={SHOPPER}&k=12&intent={name}").json()
    assert body["intent"] == name
    assert body["context"] == "shopper"
    assert 0 < len(body["recommendations"]) <= 12
    assert all(r["explanation"] for r in body["recommendations"])


def test_presets_change_the_list_but_history_still_leads(client):
    def items(query=""):
        url = f"/snippet/recommendations?visitorid={SHOPPER}&k=12{query}"
        return [r["itemid"] for r in client.get(url).json()["recommendations"]]

    usual = items()
    for name in PRESETS:
        steered = items(f"&intent={name}")
        assert steered != usual, name                       # the press does something
        assert len(set(steered) & set(usual)) >= 6, name    # 85% learned ranking: still their picks


def test_no_intent_is_reported_without_a_preset(client):
    body = client.get(f"/snippet/recommendations?visitorid={SHOPPER}&k=4").json()
    assert body["intent"] is None


def test_new_shoppers_get_popular_items_and_no_intent(client):
    plain = client.get(f"/snippet/recommendations?visitorid={GUEST}&k=4").json()
    steered = client.get(f"/snippet/recommendations?visitorid={GUEST}&k=4&intent=niche").json()
    assert steered["segment"] == "new_user"
    assert steered["intent"] is None
    assert steered["recommendations"] == plain["recommendations"]


def test_unknown_preset_is_refused(client):
    response = client.get(f"/snippet/recommendations?visitorid={SHOPPER}&intent=cheapest")
    assert response.status_code == 422


def test_product_related_items_are_not_steered():
    plain = snippet_recommendations("mock", SHOPPER, itemid=PRODUCT, k=4)
    steered = snippet_recommendations("mock", SHOPPER, itemid=PRODUCT, k=4, intent="surprise")
    assert plain["context"] == steered["context"] == "product"
    assert plain["recommendations"] == steered["recommendations"]


# 3. The snippet ---------------------------------------------------------------

def test_buttons_only_when_the_store_asks_for_them():
    without = run_snippet(bodyVisitorId=str(SHOPPER), placeholderItemId="", response=response())
    assert buttons(without["placeholder"]) == []
    with_buttons = run_snippet(bodyVisitorId=str(SHOPPER), placeholderItemId="", placeholderIntents="",
                               response=response())
    assert buttons(with_buttons["placeholder"]) == [
        ("Surprise me", "surprise", "false"),
        ("Go niche", "niche", "false"),
        ("Keep it familiar", "familiar", "false"),
        ("Most popular", "popular", "false"),
    ]
    assert find(with_buttons["placeholder"], "motive-intent-note") == []


def test_no_buttons_for_new_shoppers_or_product_pages():
    new = run_snippet(bodyVisitorId=str(SHOPPER), placeholderItemId="", placeholderIntents="",
                      response=response(segment="new_user"))
    assert buttons(new["placeholder"]) == []
    product = run_snippet(bodyVisitorId=str(SHOPPER), placeholderItemId=str(PRODUCT), placeholderIntents="",
                          response=response(context="product"))
    assert buttons(product["placeholder"]) == []


def test_pressing_a_button_refills_with_that_preset():
    result = run_snippet(
        bodyVisitorId=str(SHOPPER), placeholderItemId="", placeholderIntents="", placeholderCount="12",
        responses={"": response(), "niche": response(intent="niche", first_item=2)},
        press=["niche"],
    )
    assert rec_urls(result) == [
        f"http://motive.test/snippet/recommendations?visitorid={SHOPPER}&k=12",
        f"http://motive.test/snippet/recommendations?visitorid={SHOPPER}&k=12&intent=niche",
    ]
    placeholder = result["placeholder"]
    assert len(placeholder["children"]) == 1                       # replaced, not added
    assert [b[2] for b in buttons(placeholder)] == ["false", "true", "false", "false"]
    assert [n["text"] for n in find(placeholder, "motive-name")] == ["<b>Mug</b>"]
    note = find(placeholder, "motive-intent-note")[0]["text"]
    assert note.startswith("Leaning toward less-known products.")
    assert "history still does most of the ranking" in note


def test_pressing_the_active_button_goes_back_to_the_usual_picks():
    result = run_snippet(
        bodyVisitorId=str(SHOPPER), placeholderItemId="", placeholderIntents="",
        responses={"": response(), "surprise": response(intent="surprise", first_item=2)},
        press=["surprise", "surprise"],
    )
    assert [u.endswith("intent=surprise") for u in rec_urls(result)] == [False, True, False]
    assert [b[2] for b in buttons(result["placeholder"])] == ["false"] * 4
    assert [n["text"] for n in find(result["placeholder"], "motive-name")] == ["Lid", "<b>Mug</b>"]


def test_a_press_sends_no_extra_page_view():
    result = run_snippet(
        bodyVisitorId=str(SHOPPER), placeholderItemId="", placeholderIntents="",
        responses={"": response(), "popular": response(intent="popular")},
        press=["popular"],
    )
    assert [f for f in result["fetches"] if f["url"].endswith("/events")] == []

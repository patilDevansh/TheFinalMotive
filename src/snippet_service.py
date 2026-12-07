"""Recommendations for the snippet on a store's own pages (S3-01).

Each store gets its own recommender, loaded from that store's artifacts
(src/config.py), so a store's shoppers are only ever shown that store's
products. The response follows the snippet contract
(src/snippet_contract.build_snippet_response): visitor ID, segment, and ranked
items with a one-line reason built from recorded evidence
(src/shopper_reasons.py). Items with no recorded reason are left out.

Alongside it, `products` carries what the snippet needs to draw a card for
each recommended item: name, category, price, image and link. These come only
from the store's own catalog (S1-06); nothing is taken from Retailrocket or
invented.

Each product card also gets grounded "Why this?" details. Accepted recent
store events supplement the prebuilt shopper history for the next request.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from src.config import CONFIGS, get_config
from src.ratings import ratings_summary
from src.intent import UserIntent
from src.recommender import Recommender
from src.shopper_reasons import (
    catalog_fallback_reason, product_feedback_details, product_reason_details,
    product_reason_options, shopper_reason,
)
from src.snippet_contract import INTENT_PRESETS, build_snippet_response
from src.store_data import STORE_DIRS, load_store

DEFAULT_K = 4
MAX_K = 12

# How each store links to a product page. Set when a store is set up; the
# mock store uses hash routes.
PRODUCT_URLS = {
    "mock": "#/p/{itemid}",
}

# The sites each store's pages are served from. The snippet runs there and
# calls Motive from the browser, so these origins are allowed by CORS
# (api/main.py). More can be added when hosting with MOTIVE_ALLOWED_ORIGINS.
STORE_ORIGINS = {
    "mock": ("http://localhost:5174", "http://127.0.0.1:5174"),
}


def known_store(store: str) -> bool:
    return store in STORE_DIRS and store in CONFIGS


@lru_cache(maxsize=None)
def store_recommender(store: str) -> Recommender:
    return Recommender(get_config(store))


@lru_cache(maxsize=None)
def store_catalog(store: str) -> dict:
    """{itemid: product row} from the store's validated catalog."""
    products = load_store(store).products
    return {int(row["itemid"]): row for row in products.to_dict(orient="records")}


@lru_cache(maxsize=None)
def store_feedback(store: str) -> dict[int, dict]:
    """Accepted product ratings and latest written review, by store item ID."""
    data = load_store(store)
    summaries = ratings_summary(data.ratings, data.reviews)
    feedback = {
        int(row["itemid"]): row
        for row in summaries.to_dict(orient="records")
    }
    if not data.reviews.empty:
        latest = data.reviews.sort_values(
            ["timestamp", "review_id"], ascending=[False, False]
        ).drop_duplicates("itemid")
        for row in latest.to_dict(orient="records"):
            feedback.setdefault(int(row["itemid"]), {})["latest_review"] = {
                "stars": int(row["stars"]), "text": row["text"],
            }
    return feedback


def _card(store: str, product: dict) -> dict:
    template = PRODUCT_URLS.get(store)
    return {
        "name": product["name"],
        "category": product["category"],
        "price": float(product["price"]),
        "image": product["image"],
        "url": template.format(itemid=product["itemid"]) if template else None,
    }


def preset_intent(intent: Optional[str]) -> Optional[UserIntent]:
    """The UserIntent for a snippet intent preset, or None without one."""
    if intent is None:
        return None
    if intent not in INTENT_PRESETS:
        raise ValueError(f"unknown intent: {intent}")
    return UserIntent(**INTENT_PRESETS[intent])


def snippet_recommendations(store: str, visitorid: int, itemid: Optional[int] = None,
                            k: int = DEFAULT_K, recommender=None, catalog=None,
                            recent_events=None, intent: Optional[str] = None) -> dict:
    """What the snippet receives for one shopper, optionally on one product page.

    Known shoppers get one product-context ranking through the ML pipeline.
    Guests have no learned ranking, so they see catalog-similar items.
    The viewed item and out-of-stock products are omitted from the cards.

    intent is one of INTENT_PRESETS. It nudges the shopper's own
    recommendations (shopper context only); it has no effect for a new
    shopper or on a product page. The response's "intent" says whether it
    was applied.
    """
    user_intent = preset_intent(intent)
    if not known_store(store):
        raise KeyError(f"unknown store: {store}")
    k = max(1, min(int(k), MAX_K))
    recommender = recommender or store_recommender(store)
    catalog = catalog if catalog is not None else store_catalog(store)
    feedback = store_feedback(store)
    names = {i: p["name"] for i, p in catalog.items()}

    context_product = catalog.get(int(itemid)) if itemid is not None else None
    context_itemid = int(itemid) if context_product is not None else None
    result = recommender.recommend_with_evidence(
        user_id=int(visitorid), k=200 if context_itemid is not None else k + 6,
        intent=user_intent if context_itemid is None else None,
        context_itemid=context_itemid,
        recent_events=recent_events,
    )
    evidence = {int(e["itemid"]): e for e in result["evidence"]}
    similar_items = []
    if context_product is not None:
        similar_items = recommender.content_model.get_similar_items(
            int(itemid), k=max(k + 6, 20)
        ).to_dict(orient="records")

    records, reasons = [], []
    seen = set()
    used_reasons = set()

    def add_recommendation(item, reason, details=None):
        product = catalog.get(item)
        if item == itemid or product is None or product["stock"] <= 0 or item in seen:
            return
        if not reason:
            return
        seen.add(item)
        used_reasons.add(reason)
        records.append({"itemid": item})
        reasons.append({
            "itemid": item,
            "explanation": reason,
            "details": (details or []) + product_feedback_details(feedback.get(item)),
        })

    if result["segment"] == "new_user" and context_product is not None:
        for neighbor in similar_items:
            if len(records) == k:
                break
            if float(neighbor["similarity"]) > 0:
                add_recommendation(
                    int(neighbor["itemid"]),
                    catalog_fallback_reason(
                        catalog[int(neighbor["itemid"])], context_product,
                        mock_attributes=(store == "mock"),
                    ),
                )

    for item in result["recommendations"]["itemid"].astype(int):
        if len(records) == k:
            break
        item_evidence = evidence.get(item, {})
        if (context_product is not None and result["segment"] != "new_user"
                and (catalog.get(item, {}).get("category") != context_product["category"]
                     or item_evidence.get("context_similarity", 0) <= 0)):
            continue
        if context_product is not None and result["segment"] != "new_user":
            options = product_reason_options(
                item_evidence, names, context_itemid, recent_events=recent_events,
                catalog=catalog, candidate_itemid=item,
                mock_attributes=(store == "mock"),
            )
            reason = next((option for option in options if option not in used_reasons),
                          options[0] if options else "")
        else:
            reason = shopper_reason(item_evidence, names)
        details = product_reason_details(
            item_evidence, catalog[item], context_product, catalog,
            recent_events=recent_events, mock_attributes=(store == "mock"),
        ) if item in catalog else []
        add_recommendation(item, reason, details)

    # If the shopper's ranking has too few usable products, fill from the
    # remaining catalog neighbors instead of showing fewer cards.
    if len(records) < k and context_product is not None:
        for neighbor in similar_items:
            if len(records) == k:
                break
            if float(neighbor["similarity"]) <= 0:
                continue
            add_recommendation(
                int(neighbor["itemid"]),
                catalog_fallback_reason(
                    catalog[int(neighbor["itemid"])], context_product,
                    mock_attributes=(store == "mock"),
                ),
            )

    response = build_snippet_response({
        "user_id": int(visitorid),
        "segment": result["segment"],
        "recommendations": records,
        "explanations": reasons,
    })
    body = response.model_dump()
    body["context"] = "product" if context_product is not None else "shopper"
    details_by_item = {reason["itemid"]: reason["details"] for reason in reasons}
    body["intent"] = (intent if user_intent is not None and context_product is None
                      and result["segment"] != "new_user" else None)
    body["products"] = {
        str(r["itemid"]): {
            **_card(store, catalog[r["itemid"]]),
            "details": details_by_item.get(r["itemid"], []),
        }
        for r in body["recommendations"]
    }
    return body

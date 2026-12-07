"""One-line, shopper-facing reasons from recorded evidence (S3-01).

The explanation generator (src/explanations.py) writes several sentences with
scores for analysts. Shoppers on a store page get one short line instead,
built from the same evidence, never from a generic template:

- co-visitation evidence: "Often viewed with {item}, which you looked at"
- content evidence:       "Similar to {item}, which you looked at"
- popularity only:        "Popular with shoppers at this store"

{item} is the history item that contributed most, named from the store's own
catalog. When several history items support the pick, the line says how many.
No reason mentions a brand, price or use case: the evidence holds none.
Product pages also expose short, verifiable details about catalog type,
recent shopper actions, co-visitation, and measured product-context lift.
"""

from __future__ import annotations

from typing import Mapping, Optional

from src.product_attributes import mock_product_type

MAX_NAME_LENGTH = 40

POPULAR = "Popular with shoppers at this store"
COVISITED = "Often viewed with"
SIMILAR = "Similar to"
UNNAMED = "an item you looked at"


def _name(itemid: int, names: Mapping[int, str]) -> Optional[str]:
    name = names.get(int(itemid))
    if not name:
        return None
    if len(name) > MAX_NAME_LENGTH:
        name = name[: MAX_NAME_LENGTH - 1].rstrip() + "…"
    return name


def _strongest(sources: list) -> Optional[dict]:
    if not sources:
        return None
    return max(sources, key=lambda s: (float(s.get("weighted_contribution", 0)),
                                       -int(s["history_itemid"])))


def _line(lead: str, name: str, sources: list) -> str:
    others = len({int(s["history_itemid"]) for s in sources}) - 1
    if others <= 0:
        return f"{lead} {name}, which you looked at"
    return f"{lead} {name} and {others} more item{'s' if others > 1 else ''} you looked at"


def shopper_reason(evidence: dict, names: Mapping[int, str]) -> str:
    """The one-line reason for one recommendation's evidence record."""
    covisitation = evidence.get("covisitation_sources") or []
    content = evidence.get("content_sources") or []

    for lead, sources in ((COVISITED, covisitation), (SIMILAR, content)):
        source = _strongest(sources)
        if source is None:
            continue
        name = _name(source["history_itemid"], names)
        if name is None:
            return f"{lead} {UNNAMED}"
        return _line(lead, name, sources)

    reason_types = {r.get("type") for r in evidence.get("reasons") or []}
    if reason_types & {"cold_start_popularity", "popularity"}:
        return POPULAR

    # Nothing recorded to explain it: the caller leaves the item out rather
    # than inventing a reason.
    return ""


def product_reason_options(
    evidence: dict, names: Mapping[int, str], context_itemid: int,
    recent_events: list[dict] | None = None,
    catalog: Mapping[int, dict] | None = None,
    candidate_itemid: int | None = None,
    mock_attributes: bool = False,
) -> list[str]:
    """Short, truthful reasons supported by this candidate's own evidence.

    Recent accepted actions lead, followed by recorded shopper history and
    catalog-supported product context. The same wording is never reused for
    two products when a candidate-specific fallback is available.
    """
    options = []
    context_name = _name(context_itemid, names)
    similarity = float(evidence.get("context_similarity") or 0)
    context_reason = None
    candidate_type = (
        mock_product_type(names[candidate_itemid])
        if mock_attributes and candidate_itemid in names else None
    )
    context_type = (
        mock_product_type(names[context_itemid])
        if mock_attributes and context_itemid in names else None
    )
    candidate_category = (
        catalog[candidate_itemid]["category"]
        if catalog and candidate_itemid in catalog else None
    )

    def relevant_source(source_id: int) -> bool:
        return (candidate_category is None or source_id == context_itemid
                or (source_id in catalog
                    and catalog[source_id]["category"] == candidate_category))

    reason_evidence = dict(evidence)
    for key in ("covisitation_sources", "content_sources"):
        reason_evidence[key] = [
            source for source in evidence.get(key) or []
            if relevant_source(int(source["history_itemid"]))
        ]
    history_evidence = dict(reason_evidence)
    for key in ("covisitation_sources", "content_sources"):
        history_evidence[key] = [
            source for source in reason_evidence[key]
            if int(source["history_itemid"]) != context_itemid
        ]
    recent_actions = sorted(
        recent_events or [],
        key=lambda event: (
            {"view": 1, "addtocart": 2, "transaction": 3}.get(event.get("event"), 0),
            int(event.get("timestamp", 0)),
        ),
        reverse=True,
    )
    for event in recent_actions:
        source_id = int(event["itemid"])
        if source_id == context_itemid or source_id not in names or not relevant_source(source_id):
            continue
        action = event.get("event")
        if action not in {"view", "addtocart", "transaction"}:
            continue
        relation = next((lead for key, lead in (
            ("covisitation_sources", "Often viewed with"),
            ("content_sources", "Similar to"),
        ) if any(int(source["history_itemid"]) == source_id
                 for source in reason_evidence.get(key) or [])), None)
        if relation:
            action_text = {
                "view": "viewed",
                "addtocart": "added to your cart",
                "transaction": "bought",
            }[action]
            name = _name(source_id, names)
            if action == "addtocart":
                options.append(f"{relation} {name}, which you added to your cart")
            else:
                options.append(f"{relation} {name}, which you recently {action_text}")
            break
    if context_name and similarity > 0:
        context_covisited = any(
            int(source["history_itemid"]) == context_itemid
            for source in reason_evidence.get("covisitation_sources") or []
        )
        if candidate_type and candidate_type == context_type:
            context_reason = f"Another {candidate_type.lower()} like {context_name}"
        elif candidate_type and context_covisited:
            context_reason = f"{candidate_type} often viewed with {context_name}"
        elif candidate_type:
            context_reason = f"{candidate_type} with a catalog match to {context_name}"
        elif similarity >= 0.95:
            context_reason = f"Very similar to {context_name}"
        elif similarity >= 0.80:
            context_reason = f"Closely related to {context_name}"
        else:
            context_reason = f"Related to {context_name}"
    history_reason = (
        shopper_reason(history_evidence, names)
        if history_evidence["covisitation_sources"] or history_evidence["content_sources"]
        else ""
    )
    options.extend(reason for reason in (history_reason, context_reason) if reason)

    for source in sorted(
        reason_evidence.get("content_sources") or [],
        key=lambda value: float(value.get("similarity", 0)),
        reverse=True,
    ):
        source_id = int(source["history_itemid"])
        if source_id == context_itemid or float(source.get("similarity", 0)) < 0.4:
            continue
        source_name = _name(source_id, names)
        if source_name:
            options.append(f"Similar to {source_name}, which you looked at")

    if context_name and any(
        int(source["history_itemid"]) == context_itemid
        for source in reason_evidence.get("covisitation_sources") or []
    ):
        if context_reason:
            options.append(f"{context_reason}; often viewed together")
        options.append(f"Often viewed with {context_name}")

    # Two candidates can share a type and the same context signals. Their
    # verified catalog names keep the final fallback specific to each item.
    candidate_name = _name(candidate_itemid, names) if candidate_itemid is not None else None
    if candidate_name and context_name and similarity > 0:
        options.append(f"{candidate_name} has catalog overlap with {context_name}")

    # Keep the strongest occurrence when evidence supports the same wording
    # through several paths.
    return list(dict.fromkeys(options))


def product_reason_details(
    evidence: dict,
    candidate: dict,
    context: dict | None,
    catalog: Mapping[int, dict],
    recent_events: list[dict] | None = None,
    mock_attributes: bool = False,
) -> list[str]:
    """Explain real signals for this item, with no invented product claims."""
    details = []
    context_id = int(context["itemid"]) if context else None
    if context and evidence.get("context_similarity", 0) > 0:
        candidate_type = mock_product_type(candidate["name"]) if mock_attributes else None
        context_type = mock_product_type(context["name"]) if mock_attributes else None
        if candidate_type and candidate_type == context_type:
            details.append(f"Both are {candidate_type.lower()} products in {context['category']}.")

    sources = [
        source for key in ("covisitation_sources", "content_sources")
        for source in evidence.get(key) or []
        if int(source["history_itemid"]) != context_id
        and int(source["history_itemid"]) in catalog
        and catalog[int(source["history_itemid"])]["category"] == candidate["category"]
    ]
    source_ids = {int(source["history_itemid"]) for source in sources}
    action_labels = {"view", "addtocart", "transaction"}
    recent = max(
        (event for event in recent_events or [] if int(event["itemid"]) in source_ids
         and event.get("event") in action_labels),
        key=lambda event: (
            {"view": 1, "addtocart": 2, "transaction": 3}[event["event"]],
            int(event.get("timestamp", 0)),
        ),
        default=None,
    )
    if recent:
        name = catalog[int(recent["itemid"])]["name"]
        if recent["event"] == "addtocart":
            details.append(f"You recently added {name} to your cart.")
        else:
            verb = "bought" if recent["event"] == "transaction" else "viewed"
            details.append(f"You recently {verb} {name}.")
    elif sources:
        strongest = max(sources, key=lambda source: float(source.get("weighted_contribution", 0)))
        name = catalog[int(strongest["history_itemid"])]["name"]
        details.append(f"Your earlier shopping activity includes {name}.")

    if context_id is not None and any(
        int(source["history_itemid"]) == context_id
        for source in evidence.get("covisitation_sources") or []
    ):
        details.append(f"Shoppers viewed this and {context['name']} in the same sessions.")

    if context and float(evidence.get("context_lift", 0)) > 0.01:
        details.append(
            f"Viewing {context['name']} raised this item's recommendation score."
        )

    return details


def catalog_fallback_reason(candidate: dict, context: dict, mock_attributes: bool = False) -> str:
    """Name the exact catalog item when no shopper model result is available."""
    candidate_type = mock_product_type(candidate["name"]) if mock_attributes else None
    context_type = mock_product_type(context["name"]) if mock_attributes else None
    if candidate_type and candidate_type == context_type:
        return f"{candidate['name']} is another {candidate_type.lower()} like {context['name']}"
    return f"{candidate['name']} shares catalog signals with {context['name']}"


def product_feedback_details(feedback: dict | None) -> list[str]:
    """Give product-specific customer feedback without calling it a model signal."""
    if not feedback:
        return []
    details = []
    count = int(feedback.get("rating_count", 0))
    review_count = int(feedback.get("review_count", 0))
    if count:
        average = float(feedback["average_rating"])
        details.append(
            f"Customer feedback: {average:.1f}/5 from {count} "
            f"rating{'s' if count != 1 else ''}"
            + (f", including {review_count} written review{'s' if review_count != 1 else ''}"
               if review_count else "")
            + "."
        )
    latest = feedback.get("latest_review")
    if latest:
        details.append(
            f"Latest written review ({int(latest['stars'])}/5): “{latest['text']}”"
        )
    return details

"""The store's headline numbers for the owner dashboard (S3-03e).

Weekly views, add-to-carts and purchases for the last few weeks, all-time
totals with the store's conversion rates, and the store's rating average.
Every number is counted from the store's own tables; nothing is estimated.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import pandas as pd

from src.funnel import DAY_MS, default_as_of, product_funnel, to_epoch_ms

WEEK_MS = 7 * DAY_MS
EVENT_FIELDS = {"view": "views", "addtocart": "addtocarts", "transaction": "purchases"}


def _require(frame: pd.DataFrame, table: str, columns) -> None:
    missing = [c for c in columns if c not in frame.columns]
    if missing:
        raise ValueError(f"{table} is missing column(s): {', '.join(missing)}")


def _iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _day(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def _ratio(numerator, denominator) -> Optional[float]:
    return float(numerator) / float(denominator) if denominator else None


def store_summary(
    events: pd.DataFrame,
    ratings: pd.DataFrame,
    reviews: pd.DataFrame,
    as_of=None,
    weeks: int = 12,
) -> dict:
    _require(events, "events", ("timestamp", "event", "itemid"))
    _require(ratings, "ratings", ("itemid", "stars"))
    _require(reviews, "reviews", ("itemid",))
    if weeks < 1:
        raise ValueError("weeks must be at least 1")

    end_ms = to_epoch_ms(as_of) if as_of is not None else default_as_of(events)

    periods = []
    if end_ms is not None:
        timestamps = events["timestamp"].astype("int64")
        kinds = events["event"].astype(str)
        for i in range(weeks - 1, -1, -1):
            stop = end_ms - i * WEEK_MS
            start = stop - WEEK_MS
            in_week = (timestamps >= start) & (timestamps < stop)
            counts = kinds[in_week].value_counts()
            period = {"start": _day(start)}
            for event, field in EVENT_FIELDS.items():
                period[field] = int(counts.get(event, 0))
            periods.append(period)

    funnel = product_funnel(events)
    views = int(funnel["views"].sum()) if len(funnel) else 0
    carts = int(funnel["addtocarts"].sum()) if len(funnel) else 0
    purchases = int(funnel["purchases"].sum()) if len(funnel) else 0

    stars = ratings["stars"].astype("float64")
    return {
        "as_of": _iso(end_ms) if end_ms is not None else None,
        "weeks": periods,
        "totals": {
            "views": views,
            "addtocarts": carts,
            "purchases": purchases,
            "view_to_cart_rate": _ratio(carts, views),
            "cart_to_purchase_rate": _ratio(purchases, carts),
        },
        "ratings": {
            "average": float(stars.mean()) if len(stars) else None,
            "count": int(len(ratings)),
            "review_count": int(len(reviews)),
        },
    }

"""A product's most recent reviews (S4-01b), from the S1-06 reviews table.

Review text is returned exactly as stored; nothing is summarized or rewritten.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from src.store_data import REVIEW_COLUMNS


def _utc_day(timestamp_ms: int) -> str:
    return datetime.fromtimestamp(int(timestamp_ms) / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def product_review_count(reviews: pd.DataFrame, itemid: int) -> int:
    return int((reviews["itemid"].astype("int64") == int(itemid)).sum())


def recent_reviews(reviews: pd.DataFrame, itemid: int, limit: int = 5) -> list[dict]:
    """The product's reviews, newest first (ties: higher review_id), at most limit."""
    missing = [c for c in REVIEW_COLUMNS if c not in reviews.columns]
    if missing:
        raise ValueError(f"reviews is missing column(s): {', '.join(missing)}")

    mine = reviews[reviews["itemid"].astype("int64") == int(itemid)]
    mine = mine.sort_values(["timestamp", "review_id"], ascending=[False, False], kind="mergesort")
    return [
        {
            "review_id": int(row.review_id),
            "date": _utc_day(row.timestamp),
            "stars": int(row.stars),
            "text": str(row.text),
        }
        for row in mine.head(int(limit)).itertuples(index=False)
    ]

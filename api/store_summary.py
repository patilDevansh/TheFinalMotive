"""Store-wide headline numbers for the owner dashboard (S3-03e).

    GET /analytics/store/summary   header X-Motive-Key
"""

from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, Depends

from api.funnel import get_events
from api.suggestions import get_ratings, get_reviews
from src.store_summary import store_summary

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/store/summary")
def summary(
    events: pd.DataFrame = Depends(get_events),
    ratings: pd.DataFrame = Depends(get_ratings),
    reviews: pd.DataFrame = Depends(get_reviews),
):
    return store_summary(events, ratings, reviews)

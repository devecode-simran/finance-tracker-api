"""Analytics endpoints."""

from datetime import date, timedelta
from typing import Annotated

from app.db.session import get_db
from app.features.analytics.schemas import AnalyticsResponse
from app.features.analytics.service import AnalyticsService
from app.features.auth.dependencies import CurrentUser
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _default_date_range() -> tuple[date, date]:
    today = date.today()
    six_months_ago = today.replace(day=1)
    for _ in range(5):
        six_months_ago = (six_months_ago - timedelta(days=1)).replace(day=1)
    return six_months_ago, today


@router.get("", response_model=AnalyticsResponse)
def get_analytics(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
) -> AnalyticsResponse:
    default_from, default_to = _default_date_range()
    resolved_from = date_from or default_from
    resolved_to = date_to or default_to
    return AnalyticsService(db).get_analytics(current_user.id, resolved_from, resolved_to)

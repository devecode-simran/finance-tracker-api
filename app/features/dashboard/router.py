"""Dashboard summary endpoint."""

from typing import Annotated

from app.db.session import get_db
from app.features.auth.dependencies import CurrentUser
from app.features.dashboard.schemas import DashboardSummaryResponse
from app.features.dashboard.service import DashboardService
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> DashboardSummaryResponse:
    return DashboardService(db).get_summary(current_user.id)

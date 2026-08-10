"""Global search endpoint."""

from typing import Annotated

from app.db.session import get_db
from app.features.auth.dependencies import CurrentUser
from app.features.search.schemas import GlobalSearchResponse
from app.features.search.service import SearchService
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=GlobalSearchResponse)
def global_search(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str, Query(min_length=1, max_length=255)],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
) -> GlobalSearchResponse:
    return SearchService(db).search(current_user.id, q, limit=limit)

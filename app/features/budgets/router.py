"""Budget CRUD endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.features.auth.dependencies import CurrentUser
from app.features.budgets.schemas import BudgetCreate, BudgetResponse, BudgetUpdate
from app.features.budgets.service import BudgetService

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.get("", response_model=list[BudgetResponse])
def list_budgets(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    active_only: Annotated[bool, Query()] = False,
) -> list[BudgetResponse]:
    return BudgetService(db).list_budgets(current_user.id, active_only=active_only)


@router.post("", response_model=BudgetResponse, status_code=status.HTTP_201_CREATED)
def create_budget(
    data: BudgetCreate, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> BudgetResponse:
    return BudgetService(db).create_budget(data, current_user.id)


@router.get("/{budget_id}", response_model=BudgetResponse)
def get_budget(
    budget_id: uuid.UUID, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> BudgetResponse:
    return BudgetService(db).get_budget(budget_id, current_user.id)


@router.patch("/{budget_id}", response_model=BudgetResponse)
def update_budget(
    budget_id: uuid.UUID,
    data: BudgetUpdate,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> BudgetResponse:
    return BudgetService(db).update_budget(budget_id, data, current_user.id)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: uuid.UUID, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> None:
    BudgetService(db).delete_budget(budget_id, current_user.id)

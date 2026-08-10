"""Goal CRUD endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.features.auth.dependencies import CurrentUser
from app.features.goals.schemas import GoalCreate, GoalResponse, GoalUpdate
from app.features.goals.service import GoalService

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("", response_model=list[GoalResponse])
def list_goals(
    current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> list[GoalResponse]:
    return GoalService(db).list_goals(current_user.id)


@router.post("", response_model=GoalResponse, status_code=status.HTTP_201_CREATED)
def create_goal(
    data: GoalCreate, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> GoalResponse:
    return GoalService(db).create_goal(data, current_user.id)


@router.get("/{goal_id}", response_model=GoalResponse)
def get_goal(
    goal_id: uuid.UUID, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> GoalResponse:
    return GoalService(db).get_goal(goal_id, current_user.id)


@router.patch("/{goal_id}", response_model=GoalResponse)
def update_goal(
    goal_id: uuid.UUID,
    data: GoalUpdate,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> GoalResponse:
    return GoalService(db).update_goal(goal_id, data, current_user.id)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(
    goal_id: uuid.UUID, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> None:
    GoalService(db).delete_goal(goal_id, current_user.id)

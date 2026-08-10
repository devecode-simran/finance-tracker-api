"""Goal business logic."""

import uuid

from sqlalchemy.orm import Session

from app.features.goals.enums import GoalStatus
from app.features.goals.models import Goal
from app.features.goals.repository import GoalRepository
from app.features.goals.schemas import GoalCreate, GoalResponse, GoalUpdate
from app.features.goals.utils import compute_goal_metrics
from app.features.notifications.service import NotificationService
from app.shared.exceptions import GoalNotFoundError


def _to_response(goal: Goal) -> GoalResponse:
    remaining, percent_complete = compute_goal_metrics(goal.target_amount, goal.current_amount)
    return GoalResponse(
        id=goal.id,
        name=goal.name,
        target_amount=goal.target_amount,
        current_amount=goal.current_amount,
        remaining_amount=remaining,
        percent_complete=percent_complete,
        target_date=goal.target_date,
        status=goal.status,
        created_at=goal.created_at,
        updated_at=goal.updated_at,
    )


def _sync_status(goal: Goal) -> None:
    if goal.current_amount >= goal.target_amount and goal.status == GoalStatus.IN_PROGRESS:
        goal.status = GoalStatus.COMPLETED


class GoalService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._goals = GoalRepository(db)

    def list_goals(self, user_id: uuid.UUID) -> list[GoalResponse]:
        goals = self._goals.list_for_user(user_id)
        return [_to_response(goal) for goal in goals]

    def get_goal(self, goal_id: uuid.UUID, user_id: uuid.UUID) -> GoalResponse:
        goal = self._goals.get_by_id_for_user(goal_id, user_id)
        if goal is None:
            raise GoalNotFoundError()
        return _to_response(goal)

    def create_goal(self, data: GoalCreate, user_id: uuid.UUID) -> GoalResponse:
        status = GoalStatus.IN_PROGRESS
        if data.current_amount >= data.target_amount:
            status = GoalStatus.COMPLETED

        goal = self._goals.create(
            user_id=user_id,
            name=data.name,
            target_amount=data.target_amount,
            current_amount=data.current_amount,
            target_date=data.target_date,
            status=status,
        )
        if status == GoalStatus.COMPLETED:
            NotificationService(self._db).notify_goal_completed(user_id, goal_name=goal.name)
        return _to_response(goal)

    def update_goal(
        self, goal_id: uuid.UUID, data: GoalUpdate, user_id: uuid.UUID
    ) -> GoalResponse:
        goal = self._goals.get_by_id_for_user(goal_id, user_id)
        if goal is None:
            raise GoalNotFoundError()

        was_completed = goal.status == GoalStatus.COMPLETED
        updates = data.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(goal, field, value)

        _sync_status(goal)
        if not was_completed and goal.status == GoalStatus.COMPLETED:
            NotificationService(self._db).notify_goal_completed(user_id, goal_name=goal.name)
        return _to_response(goal)

    def delete_goal(self, goal_id: uuid.UUID, user_id: uuid.UUID) -> None:
        goal = self._goals.get_by_id_for_user(goal_id, user_id)
        if goal is None:
            raise GoalNotFoundError()
        self._goals.delete(goal)

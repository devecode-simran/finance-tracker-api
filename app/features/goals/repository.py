"""Data access for `Goal`."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.goals.enums import GoalStatus
from app.features.goals.models import Goal


class GoalRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_for_user(self, user_id: uuid.UUID) -> list[Goal]:
        return list(
            self._db.execute(
                select(Goal)
                .where(Goal.user_id == user_id)
                .order_by(Goal.created_at.desc())
            )
            .scalars()
            .all()
        )

    def list_in_progress(self, user_id: uuid.UUID, limit: int | None = None) -> list[Goal]:
        query = (
            select(Goal)
            .where(Goal.user_id == user_id, Goal.status == GoalStatus.IN_PROGRESS)
            .order_by(Goal.target_date.asc().nulls_last(), Goal.created_at.desc())
        )
        if limit is not None:
            query = query.limit(limit)
        return list(self._db.execute(query).scalars().all())

    def get_by_id_for_user(self, goal_id: uuid.UUID, user_id: uuid.UUID) -> Goal | None:
        return self._db.execute(
            select(Goal).where(Goal.id == goal_id, Goal.user_id == user_id)
        ).scalar_one_or_none()

    def create(
        self,
        *,
        user_id: uuid.UUID,
        name: str,
        target_amount: Decimal,
        current_amount: Decimal,
        target_date: date | None,
        status: GoalStatus = GoalStatus.IN_PROGRESS,
    ) -> Goal:
        goal = Goal(
            user_id=user_id,
            name=name,
            target_amount=target_amount,
            current_amount=current_amount,
            target_date=target_date,
            status=status,
        )
        self._db.add(goal)
        self._db.flush()
        return goal

    def delete(self, goal: Goal) -> None:
        self._db.delete(goal)

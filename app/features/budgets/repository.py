"""Data access for `Budget`."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.features.budgets.enums import BudgetPeriod
from app.features.budgets.models import Budget


class BudgetRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_for_user(
        self, user_id: uuid.UUID, *, active_only: bool = False, today: date | None = None
    ) -> list[Budget]:
        query = (
            select(Budget)
            .options(joinedload(Budget.category))
            .where(Budget.user_id == user_id)
            .order_by(Budget.start_date.desc())
        )
        if active_only and today is not None:
            query = query.where(Budget.start_date <= today, Budget.end_date >= today)

        return list(self._db.execute(query).scalars().unique().all())

    def get_by_id_for_user(self, budget_id: uuid.UUID, user_id: uuid.UUID) -> Budget | None:
        return self._db.execute(
            select(Budget)
            .options(joinedload(Budget.category))
            .where(Budget.id == budget_id, Budget.user_id == user_id)
        ).scalar_one_or_none()

    def get_by_category_and_start(
        self, user_id: uuid.UUID, category_id: uuid.UUID, start_date: date
    ) -> Budget | None:
        return self._db.execute(
            select(Budget).where(
                Budget.user_id == user_id,
                Budget.category_id == category_id,
                Budget.start_date == start_date,
            )
        ).scalar_one_or_none()

    def create(
        self,
        *,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        amount: Decimal,
        period: BudgetPeriod,
        start_date: date,
        end_date: date,
    ) -> Budget:
        budget = Budget(
            user_id=user_id,
            category_id=category_id,
            amount=amount,
            period=period,
            start_date=start_date,
            end_date=end_date,
        )
        self._db.add(budget)
        self._db.flush()
        refreshed = self.get_by_id_for_user(budget.id, user_id)
        assert refreshed is not None
        return refreshed

    def delete(self, budget: Budget) -> None:
        self._db.delete(budget)

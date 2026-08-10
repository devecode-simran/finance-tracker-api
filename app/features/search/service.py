"""Unified search across transactions, categories, goals, and budgets."""

import uuid

from app.features.budgets.models import Budget
from app.features.categories.models import Category
from app.features.goals.models import Goal
from app.features.search.schemas import (
    GlobalSearchResponse,
    SearchBudgetItem,
    SearchCategoryItem,
    SearchGoalItem,
    SearchTransactionItem,
)
from app.features.transactions.models import Transaction
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload


class SearchService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def search(self, user_id: uuid.UUID, query: str, *, limit: int = 5) -> GlobalSearchResponse:
        term = query.strip()
        if not term:
            return GlobalSearchResponse(
                query=term,
                transactions=[],
                categories=[],
                goals=[],
                budgets=[],
            )

        pattern = f"%{term}%"
        return GlobalSearchResponse(
            query=term,
            transactions=self._search_transactions(user_id, pattern, limit),
            categories=self._search_categories(user_id, pattern, limit),
            goals=self._search_goals(user_id, pattern, limit),
            budgets=self._search_budgets(user_id, pattern, limit),
        )

    def _search_transactions(
        self, user_id: uuid.UUID, pattern: str, limit: int
    ) -> list[SearchTransactionItem]:
        rows = list(
            self._db.execute(
                select(Transaction)
                .options(joinedload(Transaction.category))
                .where(
                    Transaction.user_id == user_id,
                    or_(
                        Transaction.description.ilike(pattern),
                        Transaction.notes.ilike(pattern),
                    ),
                )
                .order_by(Transaction.transaction_date.desc())
                .limit(limit)
            )
            .scalars()
            .unique()
            .all()
        )
        return [
            SearchTransactionItem(
                id=row.id,
                description=row.description,
                amount=row.amount,
                type=row.type.value,
                transaction_date=row.transaction_date,
                category_name=row.category.name if row.category else None,
            )
            for row in rows
        ]

    def _search_categories(
        self, user_id: uuid.UUID, pattern: str, limit: int
    ) -> list[SearchCategoryItem]:
        rows = list(
            self._db.execute(
                select(Category)
                .where(Category.user_id == user_id, Category.name.ilike(pattern))
                .order_by(Category.name)
                .limit(limit)
            )
            .scalars()
            .all()
        )
        return [
            SearchCategoryItem(
                id=row.id,
                name=row.name,
                type=row.type.value,
                color=row.color,
            )
            for row in rows
        ]

    def _search_goals(self, user_id: uuid.UUID, pattern: str, limit: int) -> list[SearchGoalItem]:
        rows = list(
            self._db.execute(
                select(Goal)
                .where(Goal.user_id == user_id, Goal.name.ilike(pattern))
                .order_by(Goal.created_at.desc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
        return [
            SearchGoalItem(
                id=row.id,
                name=row.name,
                status=row.status.value,
                target_amount=row.target_amount,
                current_amount=row.current_amount,
            )
            for row in rows
        ]

    def _search_budgets(
        self, user_id: uuid.UUID, pattern: str, limit: int
    ) -> list[SearchBudgetItem]:
        rows = list(
            self._db.execute(
                select(Budget)
                .options(joinedload(Budget.category))
                .join(Category, Budget.category_id == Category.id)
                .where(Budget.user_id == user_id, Category.name.ilike(pattern))
                .order_by(Budget.start_date.desc())
                .limit(limit)
            )
            .scalars()
            .unique()
            .all()
        )
        return [
            SearchBudgetItem(
                id=row.id,
                category_name=row.category.name,
                amount=row.amount,
                period=row.period.value,
                start_date=row.start_date,
                end_date=row.end_date,
            )
            for row in rows
        ]

"""Budget business logic."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.features.budgets.models import Budget
from app.features.budgets.repository import BudgetRepository
from app.features.budgets.schemas import (
    BudgetCategorySummary,
    BudgetCreate,
    BudgetResponse,
    BudgetUpdate,
)
from app.features.budgets.utils import compute_budget_window
from app.features.categories.repository import CategoryRepository
from app.features.transactions.models import Transaction
from app.shared.enums import TransactionType
from app.shared.exceptions import (
    BudgetCategoryMustBeExpenseError,
    BudgetNotFoundError,
    CategoryNotFoundError,
    DuplicateBudgetError,
)


def _compute_budget_metrics(amount: Decimal, spent: Decimal) -> tuple[Decimal, float, bool]:
    remaining = amount - spent
    if amount == 0:
        percent_used = 100.0 if spent > 0 else 0.0
    else:
        percent_used = float(min(float(spent / amount * 100), 100.0))
    is_over_budget = spent > amount
    return remaining, percent_used, is_over_budget


def _to_response(budget: Budget, spent: Decimal) -> BudgetResponse:
    remaining, percent_used, is_over_budget = _compute_budget_metrics(budget.amount, spent)
    return BudgetResponse(
        id=budget.id,
        category_id=budget.category_id,
        category=BudgetCategorySummary.model_validate(budget.category),
        amount=budget.amount,
        period=budget.period,
        start_date=budget.start_date,
        end_date=budget.end_date,
        spent=spent,
        remaining=remaining,
        percent_used=percent_used,
        is_over_budget=is_over_budget,
        created_at=budget.created_at,
        updated_at=budget.updated_at,
    )


class BudgetService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._budgets = BudgetRepository(db)
        self._categories = CategoryRepository(db)

    def list_budgets(
        self, user_id: uuid.UUID, *, active_only: bool = False
    ) -> list[BudgetResponse]:
        today = date.today()
        budgets = self._budgets.list_for_user(user_id, active_only=active_only, today=today)
        spent_by_budget = self._spent_for_budgets(user_id, budgets)
        return [
            _to_response(budget, spent_by_budget.get(budget.id, Decimal(0)))
            for budget in budgets
        ]

    def get_budget(self, budget_id: uuid.UUID, user_id: uuid.UUID) -> BudgetResponse:
        budget = self._budgets.get_by_id_for_user(budget_id, user_id)
        if budget is None:
            raise BudgetNotFoundError()
        spent = self._spent_for_budget(user_id, budget)
        return _to_response(budget, spent)

    def create_budget(self, data: BudgetCreate, user_id: uuid.UUID) -> BudgetResponse:
        category = self._categories.get_by_id_for_user(data.category_id, user_id)
        if category is None:
            raise CategoryNotFoundError()
        if category.type != TransactionType.EXPENSE:
            raise BudgetCategoryMustBeExpenseError()

        reference = data.reference_date or date.today()
        start_date, end_date = compute_budget_window(data.period, reference)

        existing = self._budgets.get_by_category_and_start(
            user_id, data.category_id, start_date
        )
        if existing is not None:
            raise DuplicateBudgetError()

        budget = self._budgets.create(
            user_id=user_id,
            category_id=data.category_id,
            amount=data.amount,
            period=data.period,
            start_date=start_date,
            end_date=end_date,
        )
        return _to_response(budget, Decimal(0))

    def update_budget(
        self, budget_id: uuid.UUID, data: BudgetUpdate, user_id: uuid.UUID
    ) -> BudgetResponse:
        budget = self._budgets.get_by_id_for_user(budget_id, user_id)
        if budget is None:
            raise BudgetNotFoundError()

        updates = data.model_dump(exclude_unset=True)
        reference = updates.pop("reference_date", None)
        new_period = updates.get("period", budget.period)

        if "period" in updates or reference is not None:
            ref = reference or budget.start_date
            start_date, end_date = compute_budget_window(new_period, ref)
            existing = self._budgets.get_by_category_and_start(
                user_id, budget.category_id, start_date
            )
            if existing is not None and existing.id != budget.id:
                raise DuplicateBudgetError()
            budget.period = new_period
            budget.start_date = start_date
            budget.end_date = end_date

        if "amount" in updates:
            budget.amount = updates["amount"]

        spent = self._spent_for_budget(user_id, budget)
        return _to_response(budget, spent)

    def delete_budget(self, budget_id: uuid.UUID, user_id: uuid.UUID) -> None:
        budget = self._budgets.get_by_id_for_user(budget_id, user_id)
        if budget is None:
            raise BudgetNotFoundError()
        self._budgets.delete(budget)

    def _spent_for_budget(self, user_id: uuid.UUID, budget: Budget) -> Decimal:
        result = self._db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.category_id == budget.category_id,
                Transaction.type == TransactionType.EXPENSE,
                Transaction.transaction_date >= budget.start_date,
                Transaction.transaction_date <= budget.end_date,
            )
        )
        return Decimal(result or 0)

    def _spent_for_budgets(
        self, user_id: uuid.UUID, budgets: list[Budget]
    ) -> dict[uuid.UUID, Decimal]:
        if not budgets:
            return {}

        spent_by_budget: dict[uuid.UUID, Decimal] = {budget.id: Decimal(0) for budget in budgets}
        for budget in budgets:
            spent_by_budget[budget.id] = self._spent_for_budget(user_id, budget)
        return spent_by_budget

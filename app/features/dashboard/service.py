"""Dashboard aggregations derived from transactions and budgets."""

import uuid
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from app.features.budgets.models import Budget
from app.features.categories.models import Category
from app.features.dashboard.schemas import (
    BalanceTrendItem,
    BudgetProgressItem,
    CategoryBreakdownItem,
    DashboardSummaryResponse,
    GoalSummaryItem,
    MonthlyFlowItem,
)
from app.features.goals.repository import GoalRepository
from app.features.goals.utils import compute_goal_metrics
from app.features.transactions.models import Transaction
from app.features.transactions.schemas import TransactionResponse
from app.features.transactions.service import _to_response
from app.shared.enums import TransactionType
from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session, joinedload


def _month_bounds(reference: date) -> tuple[date, date]:
    start = reference.replace(day=1)
    end = reference.replace(day=monthrange(reference.year, reference.month)[1])
    return start, end


def _previous_month(reference: date) -> date:
    first_of_month = reference.replace(day=1)
    return first_of_month - timedelta(days=1)


def _pct_change(current: Decimal, previous: Decimal) -> float:
    if previous == 0:
        return 0.0 if current == 0 else 1.0
    return float((current - previous) / previous)


def _month_label(year: int, month: int) -> str:
    return date(year, month, 1).strftime("%b")


class DashboardService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_summary(self, user_id: uuid.UUID) -> DashboardSummaryResponse:
        today = date.today()
        month_start, month_end = _month_bounds(today)
        prev_ref = _previous_month(today)
        prev_start, prev_end = _month_bounds(prev_ref)

        total_income_all = self._sum_by_type(user_id, TransactionType.INCOME)
        total_expense_all = self._sum_by_type(user_id, TransactionType.EXPENSE)
        total_balance = total_income_all - total_expense_all

        current_income = self._sum_by_type(
            user_id, TransactionType.INCOME, month_start, month_end
        )
        current_expense = self._sum_by_type(
            user_id, TransactionType.EXPENSE, month_start, month_end
        )
        savings = current_income - current_expense

        prev_income = self._sum_by_type(user_id, TransactionType.INCOME, prev_start, prev_end)
        prev_expense = self._sum_by_type(user_id, TransactionType.EXPENSE, prev_start, prev_end)
        prev_savings = prev_income - prev_expense

        return DashboardSummaryResponse(
            total_balance=total_balance,
            total_income=current_income,
            total_expense=current_expense,
            savings=savings,
            income_change=_pct_change(current_income, prev_income),
            expense_change=_pct_change(current_expense, prev_expense),
            balance_change=_pct_change(savings, prev_savings),
            savings_change=_pct_change(savings, prev_savings),
            recent_transactions=self._recent_transactions(user_id),
            category_breakdown=self._category_breakdown(user_id, month_start, month_end),
            monthly_flow=self._monthly_flow(user_id, months=6),
            balance_trend=self._balance_trend(user_id, months=6),
            budget_progress=self._budget_progress(user_id, today),
            savings_goals=self._savings_goals(user_id),
        )

    def _sum_by_type(
        self,
        user_id: uuid.UUID,
        type: TransactionType,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> Decimal:
        query = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == type,
        )
        if date_from is not None:
            query = query.where(Transaction.transaction_date >= date_from)
        if date_to is not None:
            query = query.where(Transaction.transaction_date <= date_to)
        result = self._db.scalar(query)
        return Decimal(result or 0)

    def _recent_transactions(self, user_id: uuid.UUID, limit: int = 6) -> list[TransactionResponse]:
        rows = list(
            self._db.execute(
                select(Transaction)
                .options(joinedload(Transaction.category))
                .where(Transaction.user_id == user_id)
                .order_by(Transaction.transaction_date.desc(), Transaction.created_at.desc())
                .limit(limit)
            )
            .scalars()
            .unique()
            .all()
        )
        return [_to_response(row) for row in rows]

    def _category_breakdown(
        self, user_id: uuid.UUID, date_from: date, date_to: date
    ) -> list[CategoryBreakdownItem]:
        rows = self._db.execute(
            select(
                func.coalesce(Category.name, "Uncategorized").label("category"),
                func.coalesce(Category.color, "#71717a").label("color"),
                func.sum(Transaction.amount).label("amount"),
            )
            .select_from(Transaction)
            .outerjoin(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.type == TransactionType.EXPENSE,
                Transaction.transaction_date >= date_from,
                Transaction.transaction_date <= date_to,
            )
            .group_by(Category.name, Category.color)
            .order_by(func.sum(Transaction.amount).desc())
        ).all()

        return [
            CategoryBreakdownItem(
                category=row.category,
                amount=Decimal(row.amount),
                color=row.color,
            )
            for row in rows
        ]

    def _monthly_flow(self, user_id: uuid.UUID, months: int) -> list[MonthlyFlowItem]:
        today = date.today()
        month_keys: list[tuple[int, int]] = []
        cursor = today.replace(day=1)
        for _ in range(months):
            month_keys.append((cursor.year, cursor.month))
            cursor = (cursor - timedelta(days=1)).replace(day=1)
        month_keys.reverse()

        rows = self._db.execute(
            select(
                extract("year", Transaction.transaction_date).label("year"),
                extract("month", Transaction.transaction_date).label("month"),
                Transaction.type,
                func.sum(Transaction.amount).label("total"),
            )
            .where(Transaction.user_id == user_id)
            .group_by("year", "month", Transaction.type)
        ).all()

        totals: dict[tuple[int, int], dict[str, Decimal]] = {}
        for row in rows:
            key = (int(row.year), int(row.month))
            bucket = totals.setdefault(key, {"income": Decimal(0), "expense": Decimal(0)})
            if row.type == TransactionType.INCOME:
                bucket["income"] = Decimal(row.total)
            else:
                bucket["expense"] = Decimal(row.total)

        return [
            MonthlyFlowItem(
                month=_month_label(year, month),
                income=totals.get((year, month), {"income": Decimal(0)})["income"],
                expense=totals.get((year, month), {"expense": Decimal(0)})["expense"],
            )
            for year, month in month_keys
        ]

    def _balance_trend(self, user_id: uuid.UUID, months: int) -> list[BalanceTrendItem]:
        flow = self._monthly_flow(user_id, months)
        running = Decimal(0)
        trend: list[BalanceTrendItem] = []
        for point in flow:
            running += point.income - point.expense
            trend.append(BalanceTrendItem(month=point.month, balance=running))
        return trend

    def _budget_progress(self, user_id: uuid.UUID, today: date) -> list[BudgetProgressItem]:
        budgets = list(
            self._db.execute(
                select(Budget)
                .options(joinedload(Budget.category))
                .where(
                    Budget.user_id == user_id,
                    Budget.start_date <= today,
                    Budget.end_date >= today,
                )
                .order_by(Budget.start_date)
            )
            .scalars()
            .unique()
            .all()
        )

        progress: list[BudgetProgressItem] = []
        for budget in budgets:
            spent = self._db.scalar(
                select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                    Transaction.user_id == user_id,
                    Transaction.category_id == budget.category_id,
                    Transaction.type == TransactionType.EXPENSE,
                    Transaction.transaction_date >= budget.start_date,
                    Transaction.transaction_date <= budget.end_date,
                )
            )
            spent = Decimal(spent or 0)
            remaining = budget.amount - spent
            percent_used = float(min(float(spent / budget.amount * 100), 100.0))
            progress.append(
                BudgetProgressItem(
                    id=budget.id,
                    category=budget.category.name,
                    spent=spent,
                    limit=budget.amount,
                    remaining=remaining,
                    percent_used=percent_used,
                    is_over_budget=spent > budget.amount,
                    color=budget.category.color,
                )
            )
        return progress

    def _savings_goals(self, user_id: uuid.UUID, limit: int = 3) -> list[GoalSummaryItem]:
        goals = GoalRepository(self._db).list_in_progress(user_id, limit=limit)
        items: list[GoalSummaryItem] = []
        for goal in goals:
            remaining, percent_complete = compute_goal_metrics(
                goal.target_amount, goal.current_amount
            )
            items.append(
                GoalSummaryItem(
                    id=goal.id,
                    name=goal.name,
                    target_amount=goal.target_amount,
                    current_amount=goal.current_amount,
                    remaining_amount=remaining,
                    percent_complete=percent_complete,
                    target_date=goal.target_date,
                    status=goal.status.value,
                )
            )
        return items

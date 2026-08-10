"""Analytics aggregations over a configurable date range."""

import uuid
from datetime import date
from decimal import Decimal

from app.features.analytics.schemas import (
    AnalyticsPeriod,
    AnalyticsResponse,
    AnalyticsSummary,
    CashFlowPoint,
    CategoryAnalyticsItem,
    TrendPoint,
)
from app.features.categories.models import Category
from app.features.transactions.models import Transaction
from app.shared.enums import TransactionType
from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session


def _month_keys(date_from: date, date_to: date) -> list[tuple[int, int]]:
    keys: list[tuple[int, int]] = []
    cursor = date_from.replace(day=1)
    end_marker = date_to.replace(day=1)
    while cursor <= end_marker:
        keys.append((cursor.year, cursor.month))
        if cursor.month == 12:
            cursor = cursor.replace(year=cursor.year + 1, month=1)
        else:
            cursor = cursor.replace(month=cursor.month + 1)
    return keys


def _month_label(year: int, month: int) -> str:
    return date(year, month, 1).strftime("%b %Y")


def _year_label(year: int) -> str:
    return str(year)


class AnalyticsService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_analytics(
        self, user_id: uuid.UUID, date_from: date, date_to: date
    ) -> AnalyticsResponse:
        if date_from > date_to:
            date_from, date_to = date_to, date_from

        totals = self._totals_by_type(user_id, date_from, date_to)
        total_income = totals["income"]
        total_expense = totals["expense"]
        net = total_income - total_expense
        savings_rate = float(net / total_income) if total_income > 0 else 0.0

        monthly_totals = self._monthly_totals(user_id, date_from, date_to)
        month_keys = _month_keys(date_from, date_to)

        monthly_spending = [
            TrendPoint(
                label=_month_label(year, month),
                amount=monthly_totals.get((year, month), {"expense": Decimal(0)})["expense"],
            )
            for year, month in month_keys
        ]
        income_trend = [
            TrendPoint(
                label=_month_label(year, month),
                amount=monthly_totals.get((year, month), {"income": Decimal(0)})["income"],
            )
            for year, month in month_keys
        ]
        expense_trend = monthly_spending

        yearly_totals = self._yearly_expense_totals(user_id, date_from, date_to)
        yearly_spending = [
            TrendPoint(label=_year_label(year), amount=amount)
            for year, amount in sorted(yearly_totals.items())
        ]

        cash_flow = [
            CashFlowPoint(
                label=_month_label(year, month),
                income=monthly_totals.get((year, month), {"income": Decimal(0)})["income"],
                expense=monthly_totals.get((year, month), {"expense": Decimal(0)})["expense"],
                net=(
                    monthly_totals.get((year, month), {"income": Decimal(0)})["income"]
                    - monthly_totals.get((year, month), {"expense": Decimal(0)})["expense"]
                ),
            )
            for year, month in month_keys
        ]

        category_breakdown = self._category_breakdown(user_id, date_from, date_to)
        top_categories = category_breakdown[:5]

        return AnalyticsResponse(
            period=AnalyticsPeriod(date_from=date_from, date_to=date_to),
            summary=AnalyticsSummary(
                total_income=total_income,
                total_expense=total_expense,
                net_cash_flow=net,
                savings_rate=savings_rate,
            ),
            monthly_spending=monthly_spending,
            yearly_spending=yearly_spending,
            income_trend=income_trend,
            expense_trend=expense_trend,
            cash_flow=cash_flow,
            category_breakdown=category_breakdown,
            top_categories=top_categories,
        )

    def _totals_by_type(
        self, user_id: uuid.UUID, date_from: date, date_to: date
    ) -> dict[str, Decimal]:
        rows = self._db.execute(
            select(Transaction.type, func.coalesce(func.sum(Transaction.amount), 0).label("total"))
            .where(
                Transaction.user_id == user_id,
                Transaction.transaction_date >= date_from,
                Transaction.transaction_date <= date_to,
            )
            .group_by(Transaction.type)
        ).all()

        totals = {"income": Decimal(0), "expense": Decimal(0)}
        for row in rows:
            if row.type == TransactionType.INCOME:
                totals["income"] = Decimal(row.total)
            else:
                totals["expense"] = Decimal(row.total)
        return totals

    def _monthly_totals(
        self, user_id: uuid.UUID, date_from: date, date_to: date
    ) -> dict[tuple[int, int], dict[str, Decimal]]:
        rows = self._db.execute(
            select(
                extract("year", Transaction.transaction_date).label("year"),
                extract("month", Transaction.transaction_date).label("month"),
                Transaction.type,
                func.sum(Transaction.amount).label("total"),
            )
            .where(
                Transaction.user_id == user_id,
                Transaction.transaction_date >= date_from,
                Transaction.transaction_date <= date_to,
            )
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
        return totals

    def _yearly_expense_totals(
        self, user_id: uuid.UUID, date_from: date, date_to: date
    ) -> dict[int, Decimal]:
        rows = self._db.execute(
            select(
                extract("year", Transaction.transaction_date).label("year"),
                func.coalesce(func.sum(Transaction.amount), 0).label("total"),
            )
            .where(
                Transaction.user_id == user_id,
                Transaction.type == TransactionType.EXPENSE,
                Transaction.transaction_date >= date_from,
                Transaction.transaction_date <= date_to,
            )
            .group_by("year")
        ).all()

        return {int(row.year): Decimal(row.total) for row in rows}

    def _category_breakdown(
        self, user_id: uuid.UUID, date_from: date, date_to: date
    ) -> list[CategoryAnalyticsItem]:
        rows = self._db.execute(
            select(
                func.coalesce(Category.name, "Uncategorized").label("category"),
                func.coalesce(Category.color, "#71717a").label("color"),
                func.sum(Transaction.amount).label("amount"),
                func.count(Transaction.id).label("transaction_count"),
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

        total_expense = sum(Decimal(row.amount) for row in rows)
        items: list[CategoryAnalyticsItem] = []
        for row in rows:
            amount = Decimal(row.amount)
            percent = float(amount / total_expense) if total_expense > 0 else 0.0
            items.append(
                CategoryAnalyticsItem(
                    category=row.category,
                    amount=amount,
                    color=row.color,
                    percent=percent,
                    transaction_count=int(row.transaction_count),
                )
            )
        return items

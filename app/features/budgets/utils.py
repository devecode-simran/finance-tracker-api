"""Helpers for deriving budget date windows from a period + reference date."""

from calendar import monthrange
from datetime import date, timedelta

from app.features.budgets.enums import BudgetPeriod


def compute_budget_window(period: BudgetPeriod, reference: date) -> tuple[date, date]:
    if period == BudgetPeriod.MONTHLY:
        start = reference.replace(day=1)
        end = reference.replace(day=monthrange(reference.year, reference.month)[1])
        return start, end

    if period == BudgetPeriod.WEEKLY:
        start = reference - timedelta(days=reference.weekday())
        end = start + timedelta(days=6)
        return start, end

    start = reference.replace(month=1, day=1)
    end = reference.replace(month=12, day=31)
    return start, end

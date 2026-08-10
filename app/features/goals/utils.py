"""Helpers for computing goal progress metrics."""

from decimal import Decimal


def compute_goal_metrics(
    target_amount: Decimal, current_amount: Decimal
) -> tuple[Decimal, float]:
    remaining = max(target_amount - current_amount, Decimal(0))
    if target_amount == 0:
        percent_complete = 100.0 if current_amount > 0 else 0.0
    else:
        percent_complete = float(min(float(current_amount / target_amount * 100), 100.0))
    return remaining, percent_complete

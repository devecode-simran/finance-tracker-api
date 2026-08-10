import enum


class BudgetPeriod(str, enum.Enum):
    """The recurrence cadence a budget's limit applies over."""

    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"

import enum


class NotificationType(str, enum.Enum):
    """What triggered a notification, used by the frontend to pick an icon
    and by future digest/preference logic to filter by category.
    """

    BUDGET_ALERT = "budget_alert"
    GOAL_MILESTONE = "goal_milestone"
    SYSTEM = "system"
    INFO = "info"

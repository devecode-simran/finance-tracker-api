import enum


class GoalStatus(str, enum.Enum):
    """Lifecycle state of a savings goal."""

    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"

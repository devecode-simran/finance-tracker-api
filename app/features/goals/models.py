"""Goal model.

A savings goal (e.g. "Emergency Fund: $5,000 by Dec 2026"). `current_amount`
is a user-editable running total in this step rather than something
auto-derived from tagged transactions -- auto-linking goals to specific
transactions is a reasonable future enhancement, but would require a
transaction-to-goal association the product scope doesn't call for yet.
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import pg_enum
from app.features.goals.enums import GoalStatus

if TYPE_CHECKING:
    from app.features.users.models import User


class Goal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A savings target the user is tracking progress toward.

    `target_date` is nullable -- not every goal has a deadline ("just
    saving as much as I can" is valid). `status` defaults to `IN_PROGRESS`
    and is expected to transition to `COMPLETED` (via application logic
    when `current_amount >= target_amount`) or `ABANDONED` (user choice),
    rather than being derived on every read, so a completed goal's state
    is preserved even if `current_amount` is later edited.
    """

    __tablename__ = "goals"
    __table_args__ = (
        CheckConstraint("target_amount > 0", name="ck_goals_target_amount_positive"),
        CheckConstraint("current_amount >= 0", name="ck_goals_current_amount_non_negative"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    target_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    current_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0")
    )
    target_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[GoalStatus] = mapped_column(
        pg_enum(GoalStatus, name="goal_status"), nullable=False, default=GoalStatus.IN_PROGRESS
    )

    user: Mapped["User"] = relationship(back_populates="goals")

    def __repr__(self) -> str:
        return f"<Goal id={self.id} name={self.name!r} status={self.status.value}>"

"""Notification model.

In-app notifications only (e.g. "You've exceeded your Groceries budget",
"Goal 'Emergency Fund' reached"). No email/push delivery table is modeled
here -- if that's added later it belongs in its own delivery-log table
rather than overloading this one, since "was this shown in the bell icon"
and "was this emailed" are different concerns with different lifecycles.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import pg_enum
from app.features.notifications.enums import NotificationType

if TYPE_CHECKING:
    from app.features.users.models import User


class Notification(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A single in-app notification for a user.

    `is_read` + `read_at` are kept as two columns rather than just a
    nullable `read_at` timestamp doubling as the read flag, so the common
    "count unread" query (`WHERE is_read = false`) is a plain boolean
    index scan instead of an `IS NULL` check, and the exact read time is
    still preserved for history/analytics.
    """

    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_id_is_read", "user_id", "is_read"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[NotificationType] = mapped_column(
        pg_enum(NotificationType, name="notification_type"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="notifications")

    def __repr__(self) -> str:
        return f"<Notification id={self.id} type={self.type.value} is_read={self.is_read}>"

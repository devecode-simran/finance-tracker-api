"""Data access for `Notification`."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.features.notifications.enums import NotificationType
from app.features.notifications.models import Notification


class NotificationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_for_user(
        self, user_id: uuid.UUID, *, limit: int = 20, unread_only: bool = False
    ) -> list[Notification]:
        query = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
        )
        if unread_only:
            query = query.where(Notification.is_read.is_(False))
        return list(self._db.execute(query).scalars().all())

    def count_unread(self, user_id: uuid.UUID) -> int:
        result = self._db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
        )
        return int(result or 0)

    def get_by_id_for_user(
        self, notification_id: uuid.UUID, user_id: uuid.UUID
    ) -> Notification | None:
        return self._db.execute(
            select(Notification).where(
                Notification.id == notification_id, Notification.user_id == user_id
            )
        ).scalar_one_or_none()

    def has_recent(
        self,
        user_id: uuid.UUID,
        *,
        notification_type: NotificationType,
        title: str,
        within_hours: int = 24,
    ) -> bool:
        cutoff = datetime.now(UTC) - timedelta(hours=within_hours)
        existing = self._db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.type == notification_type,
                Notification.title == title,
                Notification.created_at >= cutoff,
            )
        )
        return int(existing or 0) > 0

    def has_monthly_summary(self, user_id: uuid.UUID, year: int, month: int) -> bool:
        title = f"Monthly Summary — {month:02d}/{year}"
        existing = self._db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.type == NotificationType.SYSTEM,
                Notification.title == title,
            )
        )
        return int(existing or 0) > 0

    def create(
        self,
        *,
        user_id: uuid.UUID,
        notification_type: NotificationType,
        title: str,
        message: str,
    ) -> Notification:
        notification = Notification(
            user_id=user_id,
            type=notification_type,
            title=title,
            message=message,
        )
        self._db.add(notification)
        self._db.flush()
        return notification

    def mark_read(self, notification: Notification) -> None:
        notification.is_read = True
        notification.read_at = datetime.now(UTC)

    def mark_all_read(self, user_id: uuid.UUID) -> int:
        rows = list(
            self._db.execute(
                select(Notification).where(
                    Notification.user_id == user_id, Notification.is_read.is_(False)
                )
            )
            .scalars()
            .all()
        )
        now = datetime.now(UTC)
        for row in rows:
            row.is_read = True
            row.read_at = now
        return len(rows)

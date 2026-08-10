"""Notification endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.features.auth.dependencies import CurrentUser
from app.features.notifications.schemas import NotificationResponse, UnreadCountResponse
from app.features.notifications.service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationResponse])
def list_notifications(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> list[NotificationResponse]:
    return NotificationService(db).list_notifications(current_user.id, limit=limit)


@router.get("/unread-count", response_model=UnreadCountResponse)
def unread_count(
    current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> UnreadCountResponse:
    return NotificationService(db).unread_count(current_user.id)


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> NotificationResponse:
    return NotificationService(db).mark_read(notification_id, current_user.id)


@router.patch("/read-all", response_model=UnreadCountResponse)
def mark_all_notifications_read(
    current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> UnreadCountResponse:
    return NotificationService(db).mark_all_read(current_user.id)

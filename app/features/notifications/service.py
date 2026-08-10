"""Notification business logic and event triggers."""

import uuid
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.features.budgets.models import Budget
from app.features.notifications.constants import LARGE_EXPENSE_THRESHOLD
from app.features.notifications.enums import NotificationType
from app.features.notifications.models import Notification
from app.features.notifications.repository import NotificationRepository
from app.features.notifications.schemas import NotificationResponse, UnreadCountResponse
from app.features.transactions.models import Transaction
from app.shared.enums import TransactionType
from app.shared.exceptions import NotificationNotFoundError


def _to_response(notification: Notification) -> NotificationResponse:
    return NotificationResponse.model_validate(notification)


class NotificationService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._notifications = NotificationRepository(db)

    def list_notifications(
        self, user_id: uuid.UUID, *, limit: int = 20
    ) -> list[NotificationResponse]:
        self.ensure_monthly_summary(user_id)
        rows = self._notifications.list_for_user(user_id, limit=limit)
        return [_to_response(row) for row in rows]

    def unread_count(self, user_id: uuid.UUID) -> UnreadCountResponse:
        return UnreadCountResponse(count=self._notifications.count_unread(user_id))

    def mark_read(self, notification_id: uuid.UUID, user_id: uuid.UUID) -> NotificationResponse:
        notification = self._notifications.get_by_id_for_user(notification_id, user_id)
        if notification is None:
            raise NotificationNotFoundError()
        self._notifications.mark_read(notification)
        return _to_response(notification)

    def mark_all_read(self, user_id: uuid.UUID) -> UnreadCountResponse:
        self._notifications.mark_all_read(user_id)
        return UnreadCountResponse(count=0)

    def notify_large_expense(
        self, user_id: uuid.UUID, *, amount: Decimal, description: str | None
    ) -> None:
        if amount < LARGE_EXPENSE_THRESHOLD:
            return
        label = description or "Expense"
        title = f"Large expense: {label}"
        if self._notifications.has_recent(
            user_id, notification_type=NotificationType.INFO, title=title
        ):
            return
        self._notifications.create(
            user_id=user_id,
            notification_type=NotificationType.INFO,
            title=title,
            message=(
                f"You logged ${amount:,.2f}. Expenses above "
                f"${LARGE_EXPENSE_THRESHOLD:,.0f} trigger this alert."
            ),
        )

    def notify_goal_completed(self, user_id: uuid.UUID, *, goal_name: str) -> None:
        title = f"Goal completed: {goal_name}"
        if self._notifications.has_recent(
            user_id, notification_type=NotificationType.GOAL_MILESTONE, title=title
        ):
            return
        self._notifications.create(
            user_id=user_id,
            notification_type=NotificationType.GOAL_MILESTONE,
            title=title,
            message=f"Congratulations! You've reached your savings goal \"{goal_name}\".",
        )

    def check_budget_alerts_for_transaction(
        self,
        user_id: uuid.UUID,
        *,
        category_id: uuid.UUID | None,
        transaction_date: date,
    ) -> None:
        if category_id is None:
            return

        budgets = list(
            self._db.execute(
                select(Budget)
                .options(joinedload(Budget.category))
                .where(
                    Budget.user_id == user_id,
                    Budget.category_id == category_id,
                    Budget.start_date <= transaction_date,
                    Budget.end_date >= transaction_date,
                )
            )
            .scalars()
            .unique()
            .all()
        )

        for budget in budgets:
            spent = self._db.scalar(
                select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                    Transaction.user_id == user_id,
                    Transaction.category_id == budget.category_id,
                    Transaction.type == TransactionType.EXPENSE,
                    Transaction.transaction_date >= budget.start_date,
                    Transaction.transaction_date <= budget.end_date,
                )
            )
            spent = Decimal(spent or 0)
            if spent <= budget.amount:
                continue

            title = f"Over budget: {budget.category.name}"
            if self._notifications.has_recent(
                user_id, notification_type=NotificationType.BUDGET_ALERT, title=title
            ):
                continue
            over_by = spent - budget.amount
            self._notifications.create(
                user_id=user_id,
                notification_type=NotificationType.BUDGET_ALERT,
                title=title,
                message=(
                    f"You've spent ${spent:,.2f} against a ${budget.amount:,.2f} "
                    f"{budget.period.value} budget — over by ${over_by:,.2f}."
                ),
            )

    def ensure_monthly_summary(self, user_id: uuid.UUID) -> None:
        today = date.today()
        if today.day > 3:
            return

        if self._notifications.has_monthly_summary(user_id, today.year, today.month):
            return

        prev_month_end = today.replace(day=1) - timedelta(days=1)
        month_start = prev_month_end.replace(day=1)
        month_end = prev_month_end.replace(
            day=monthrange(prev_month_end.year, prev_month_end.month)[1]
        )

        income = self._sum_by_type(user_id, TransactionType.INCOME, month_start, month_end)
        expense = self._sum_by_type(user_id, TransactionType.EXPENSE, month_start, month_end)
        savings = income - expense

        if income == 0 and expense == 0:
            return

        title = f"Monthly Summary — {prev_month_end.month:02d}/{prev_month_end.year}"
        self._notifications.create(
            user_id=user_id,
            notification_type=NotificationType.SYSTEM,
            title=title,
            message=(
                f"Last month: ${income:,.2f} income, ${expense:,.2f} expenses, "
                f"${savings:,.2f} net savings."
            ),
        )

    def _sum_by_type(
        self,
        user_id: uuid.UUID,
        type: TransactionType,
        date_from: date,
        date_to: date,
    ) -> Decimal:
        result = self._db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == type,
                Transaction.transaction_date >= date_from,
                Transaction.transaction_date <= date_to,
            )
        )
        return Decimal(result or 0)

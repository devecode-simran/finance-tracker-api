"""Transaction business logic."""

import math
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.features.categories.repository import CategoryRepository
from app.features.notifications.service import NotificationService
from app.features.transactions.models import Transaction
from app.features.transactions.repository import TransactionRepository
from app.features.transactions.schemas import (
    PaginatedTransactionsResponse,
    TransactionCategorySummary,
    TransactionCreate,
    TransactionResponse,
    TransactionUpdate,
)
from app.shared.enums import TransactionType
from app.shared.exceptions import (
    CategoryNotFoundError,
    CategoryTypeMismatchError,
    TransactionNotFoundError,
)


def _to_response(transaction: Transaction) -> TransactionResponse:
    category = None
    if transaction.category is not None:
        category = TransactionCategorySummary.model_validate(transaction.category)

    return TransactionResponse(
        id=transaction.id,
        type=transaction.type,
        amount=transaction.amount,
        description=transaction.description,
        notes=transaction.notes,
        transaction_date=transaction.transaction_date,
        category_id=transaction.category_id,
        category=category,
        created_at=transaction.created_at,
        updated_at=transaction.updated_at,
    )


class TransactionService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._transactions = TransactionRepository(db)
        self._categories = CategoryRepository(db)

    def list_transactions(
        self,
        user_id: uuid.UUID,
        *,
        search: str | None = None,
        type: TransactionType | None = None,
        category_id: uuid.UUID | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        sort_by: str = "transaction_date",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedTransactionsResponse:
        if date_from is not None and date_to is not None and date_from > date_to:
            date_from, date_to = date_to, date_from

        items, total = self._transactions.list_for_user(
            user_id,
            search=search,
            type=type,
            category_id=category_id,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        return PaginatedTransactionsResponse(
            items=[_to_response(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_transaction(self, transaction_id: uuid.UUID, user_id: uuid.UUID) -> TransactionResponse:
        transaction = self._transactions.get_by_id_for_user(transaction_id, user_id)
        if transaction is None:
            raise TransactionNotFoundError()
        return _to_response(transaction)

    def create_transaction(
        self, data: TransactionCreate, user_id: uuid.UUID
    ) -> TransactionResponse:
        category_id = self._validate_category(data.category_id, user_id, data.type)
        transaction = self._transactions.create(
            user_id=user_id,
            type=data.type,
            amount=data.amount,
            description=data.description,
            notes=data.notes,
            transaction_date=data.transaction_date,
            category_id=category_id,
        )
        notifier = NotificationService(self._db)
        if data.type == TransactionType.EXPENSE:
            notifier.notify_large_expense(
                user_id, amount=data.amount, description=data.description
            )
            notifier.check_budget_alerts_for_transaction(
                user_id,
                category_id=category_id,
                transaction_date=data.transaction_date,
            )
        return _to_response(transaction)

    def update_transaction(
        self, transaction_id: uuid.UUID, data: TransactionUpdate, user_id: uuid.UUID
    ) -> TransactionResponse:
        transaction = self._transactions.get_by_id_for_user(transaction_id, user_id)
        if transaction is None:
            raise TransactionNotFoundError()

        updates = data.model_dump(exclude_unset=True)

        resolved_type = updates.get("type", transaction.type)
        if "category_id" in updates:
            updates["category_id"] = self._validate_category(
                updates["category_id"], user_id, resolved_type
            )
        elif "type" in updates and transaction.category_id is not None:
            self._validate_category(transaction.category_id, user_id, resolved_type)

        for field, value in updates.items():
            setattr(transaction, field, value)

        refreshed = self._transactions.get_by_id_for_user(transaction.id, user_id)
        assert refreshed is not None
        notifier = NotificationService(self._db)
        if refreshed.type == TransactionType.EXPENSE:
            notifier.notify_large_expense(
                user_id, amount=refreshed.amount, description=refreshed.description
            )
            notifier.check_budget_alerts_for_transaction(
                user_id,
                category_id=refreshed.category_id,
                transaction_date=refreshed.transaction_date,
            )
        return _to_response(refreshed)

    def delete_transaction(self, transaction_id: uuid.UUID, user_id: uuid.UUID) -> None:
        transaction = self._transactions.get_by_id_for_user(transaction_id, user_id)
        if transaction is None:
            raise TransactionNotFoundError()
        self._transactions.delete(transaction)

    def _validate_category(
        self,
        category_id: uuid.UUID | None,
        user_id: uuid.UUID,
        transaction_type: TransactionType,
    ) -> uuid.UUID | None:
        if category_id is None:
            return None

        category = self._categories.get_by_id_for_user(category_id, user_id)
        if category is None:
            raise CategoryNotFoundError()
        if category.type != transaction_type:
            raise CategoryTypeMismatchError()
        return category_id

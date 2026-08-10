"""Data access for `Transaction`."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.sql.selectable import Select

from app.features.transactions.models import Transaction
from app.shared.enums import TransactionType


class TransactionRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def _base_query(self, user_id: uuid.UUID) -> Select[tuple[Transaction]]:
        return select(Transaction).where(Transaction.user_id == user_id)

    def list_for_user(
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
    ) -> tuple[list[Transaction], int]:
        query = self._base_query(user_id)

        if search:
            pattern = f"%{search}%"
            query = query.where(
                or_(Transaction.description.ilike(pattern), Transaction.notes.ilike(pattern))
            )
        if type is not None:
            query = query.where(Transaction.type == type)
        if category_id is not None:
            query = query.where(Transaction.category_id == category_id)
        if date_from is not None:
            query = query.where(Transaction.transaction_date >= date_from)
        if date_to is not None:
            query = query.where(Transaction.transaction_date <= date_to)

        count_query = select(func.count()).select_from(query.subquery())
        total = self._db.scalar(count_query) or 0

        sort_column = {
            "transaction_date": Transaction.transaction_date,
            "amount": Transaction.amount,
            "created_at": Transaction.created_at,
        }.get(sort_by, Transaction.transaction_date)

        ordered = sort_column.asc() if sort_order == "asc" else sort_column.desc()
        offset = (page - 1) * page_size

        items = list(
            self._db.execute(
                query.options(joinedload(Transaction.category))
                .order_by(ordered, Transaction.created_at.desc())
                .offset(offset)
                .limit(page_size)
            )
            .scalars()
            .unique()
            .all()
        )
        return items, total

    def get_by_id_for_user(
        self, transaction_id: uuid.UUID, user_id: uuid.UUID
    ) -> Transaction | None:
        return self._db.execute(
            select(Transaction)
            .options(joinedload(Transaction.category))
            .where(Transaction.id == transaction_id, Transaction.user_id == user_id)
        ).scalar_one_or_none()

    def create(
        self,
        *,
        user_id: uuid.UUID,
        type: TransactionType,
        amount: Decimal,
        description: str | None,
        notes: str | None,
        transaction_date: date,
        category_id: uuid.UUID | None,
    ) -> Transaction:
        transaction = Transaction(
            user_id=user_id,
            type=type,
            amount=amount,
            description=description,
            notes=notes,
            transaction_date=transaction_date,
            category_id=category_id,
        )
        self._db.add(transaction)
        self._db.flush()
        return self.get_by_id_for_user(transaction.id, user_id) or transaction

    def delete(self, transaction: Transaction) -> None:
        self._db.delete(transaction)

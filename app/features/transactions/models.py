"""Transaction model.

The core record of the app: every deposit or expense a user logs.
`amount` is always stored positive; `type` (income/expense) carries the
sign's meaning. Storing a signed amount (`-50.00` for an expense) is a
common source of bugs when a report forgets to flip the sign for a sum --
keeping amount unsigned and deriving direction from `type` makes every
aggregate query explicit about what it's summing.
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import pg_enum
from app.shared.enums import TransactionType

if TYPE_CHECKING:
    from app.features.categories.models import Category
    from app.features.users.models import User


class Transaction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A single income or expense record.

    `category_id` is nullable with `ondelete="SET NULL"`: deleting a
    category should not destroy transaction history, it should just leave
    those transactions "Uncategorized" -- financial history is the one
    thing in this app that should never be silently deleted as a side
    effect of an unrelated action.

    `transaction_date` (when the money actually moved) is stored
    separately from `created_at` (when the row was inserted) because users
    routinely log a purchase a few days after it happened; reports must
    group by the former, not the latter.
    """

    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_transactions_amount_positive"),
        Index("ix_transactions_user_id_transaction_date", "user_id", "transaction_date"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    type: Mapped[TransactionType] = mapped_column(
        pg_enum(TransactionType, name="transaction_type"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)

    user: Mapped["User"] = relationship(back_populates="transactions")
    category: Mapped["Category | None"] = relationship(back_populates="transactions")

    def __repr__(self) -> str:
        return f"<Transaction id={self.id} type={self.type.value} amount={self.amount}>"

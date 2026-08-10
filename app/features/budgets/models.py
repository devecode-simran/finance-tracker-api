"""Budget model.

A budget is a spending limit a user sets for one category over one
period (e.g. "$400/month on Groceries"). Actual spend against a budget is
computed at query time by summing matching transactions in the reports
service (Step 4) rather than maintained as a running counter column here
-- a derived value would drift the moment a transaction is edited or
deleted after the fact, whereas summing on read is always correct.
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import pg_enum
from app.features.budgets.enums import BudgetPeriod

if TYPE_CHECKING:
    from app.features.categories.models import Category
    from app.features.users.models import User


class Budget(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A spending limit for one category over one explicit date range.

    `category_id` cascades on delete (unlike `Transaction.category_id`):
    a budget without its category is meaningless, whereas a transaction
    without its category is still valid financial history.

    `start_date`/`end_date` are stored explicitly rather than derived from
    `period` + "current month" at query time, so a budget's window is
    unambiguous even after the calendar month it was created in has
    passed, and so custom/back-dated budgets are possible without special
    casing.
    """

    __tablename__ = "budgets"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_budgets_amount_positive"),
        CheckConstraint("end_date > start_date", name="ck_budgets_end_after_start"),
        UniqueConstraint(
            "user_id", "category_id", "start_date", name="uq_budgets_user_category_start"
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    period: Mapped[BudgetPeriod] = mapped_column(
        pg_enum(BudgetPeriod, name="budget_period"), nullable=False
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)

    user: Mapped["User"] = relationship(back_populates="budgets")
    category: Mapped["Category"] = relationship(back_populates="budgets")

    def __repr__(self) -> str:
        return f"<Budget id={self.id} category_id={self.category_id} amount={self.amount}>"

"""Category model.

Categories are user-defined (not a fixed global list) so each user can
tailor their own taxonomy ("Groceries", "Side Hustle", ...) rather than
being locked into a preset set -- closer to how Notion/Linear let users
define their own labels than a rigid enum of categories.
"""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import pg_enum
from app.shared.enums import TransactionType

if TYPE_CHECKING:
    from app.features.budgets.models import Budget
    from app.features.transactions.models import Transaction
    from app.features.users.models import User


class Category(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A user-defined label used to group transactions and to scope budgets.

    `type` marks whether the category is meant for income or expense
    transactions (e.g. "Salary" -> income, "Groceries" -> expense). This is
    advisory for the UI (grouping category pickers, defaulting new
    transactions) rather than a hard DB constraint tying it to
    `Transaction.type`, since a rigid constraint would make edge cases like
    refunds-under-an-expense-category awkward to model.

    `UniqueConstraint(user_id, name)` prevents a user from accidentally
    creating two categories with the same name, while still letting
    different users each have their own "Groceries" category.
    """

    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_categories_user_id_name"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[TransactionType] = mapped_column(
        pg_enum(TransactionType, name="category_type"), nullable=False
    )
    color: Mapped[str] = mapped_column(
        String(7), nullable=False, default="#6366f1"
    )  # hex color, e.g. "#6366f1", for consistent UI chips/badges per category
    icon: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )  # lucide-react icon name chosen by the user, rendered as-is by the frontend

    user: Mapped["User"] = relationship(back_populates="categories")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="category")
    budgets: Mapped[list["Budget"]] = relationship(
        back_populates="category", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Category id={self.id} name={self.name!r} type={self.type.value}>"

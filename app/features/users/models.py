"""User model.

The User is the root of every ownership relationship in the app: every
other table (transactions, categories, budgets, goals, notifications)
belongs to exactly one user and is deleted when that user is deleted
(`cascade="all, delete-orphan"`). There is no multi-tenant sharing of data
between users in this app, so a straightforward one-to-many fan-out from
`User` is sufficient -- no join/membership table is needed.
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.features.budgets.models import Budget
    from app.features.categories.models import Category
    from app.features.goals.models import Goal
    from app.features.notifications.models import Notification
    from app.features.transactions.models import Transaction


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A registered account holder.

    `email` is the login identifier (unique, indexed for fast lookup on
    every login/auth request). `hashed_password` never stores plaintext --
    hashing happens in the auth service (Passlib/bcrypt), not here; the
    model only knows about the already-hashed value.
    """

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    avatar_color: Mapped[str | None] = mapped_column(String(7), nullable=True)

    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    categories: Mapped[list["Category"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    budgets: Mapped[list["Budget"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    goals: Mapped[list["Goal"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    notifications: Mapped[list["Notification"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"

"""Data access for `Category`."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.categories.models import Category
from app.shared.enums import TransactionType


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_for_user(self, user_id: uuid.UUID) -> list[Category]:
        return list(
            self._db.execute(
                select(Category).where(Category.user_id == user_id).order_by(Category.name)
            )
            .scalars()
            .all()
        )

    def get_by_id_for_user(self, category_id: uuid.UUID, user_id: uuid.UUID) -> Category | None:
        return self._db.execute(
            select(Category).where(Category.id == category_id, Category.user_id == user_id)
        ).scalar_one_or_none()

    def get_by_name_for_user(self, name: str, user_id: uuid.UUID) -> Category | None:
        return self._db.execute(
            select(Category).where(Category.user_id == user_id, Category.name == name)
        ).scalar_one_or_none()

    def create(
        self, *, user_id: uuid.UUID, name: str, type: TransactionType, color: str, icon: str | None
    ) -> Category:
        category = Category(user_id=user_id, name=name, type=type, color=color, icon=icon)
        self._db.add(category)
        self._db.flush()
        return category

    def delete(self, category: Category) -> None:
        self._db.delete(category)

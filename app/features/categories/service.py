"""Category business logic: list, create, update, delete.

Every operation is scoped to the requesting user -- there is no
cross-user visibility into categories, so "not found" and "not yours"
are deliberately indistinguishable to the caller (both surface as
`CategoryNotFoundError` / 404) rather than leaking existence via a 403.
"""

import uuid

from sqlalchemy.orm import Session

from app.features.categories.models import Category
from app.features.categories.repository import CategoryRepository
from app.features.categories.schemas import CategoryCreate, CategoryUpdate
from app.shared.exceptions import CategoryNotFoundError, DuplicateCategoryNameError


class CategoryService:
    def __init__(self, db: Session) -> None:
        self._categories = CategoryRepository(db)

    def list_categories(self, user_id: uuid.UUID) -> list[Category]:
        return self._categories.list_for_user(user_id)

    def get_category(self, category_id: uuid.UUID, user_id: uuid.UUID) -> Category:
        category = self._categories.get_by_id_for_user(category_id, user_id)
        if category is None:
            raise CategoryNotFoundError()
        return category

    def create_category(self, data: CategoryCreate, user_id: uuid.UUID) -> Category:
        if self._categories.get_by_name_for_user(data.name, user_id) is not None:
            raise DuplicateCategoryNameError(data.name)

        return self._categories.create(
            user_id=user_id,
            name=data.name,
            type=data.type,
            color=data.color,
            icon=data.icon,
        )

    def update_category(
        self, category_id: uuid.UUID, data: CategoryUpdate, user_id: uuid.UUID
    ) -> Category:
        category = self.get_category(category_id, user_id)

        updates = data.model_dump(exclude_unset=True)

        new_name = updates.get("name")
        if new_name is not None and new_name != category.name:
            existing = self._categories.get_by_name_for_user(new_name, user_id)
            if existing is not None and existing.id != category.id:
                raise DuplicateCategoryNameError(new_name)

        for field, value in updates.items():
            setattr(category, field, value)

        return category

    def delete_category(self, category_id: uuid.UUID, user_id: uuid.UUID) -> None:
        category = self.get_category(category_id, user_id)
        self._categories.delete(category)

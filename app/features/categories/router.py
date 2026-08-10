"""Category CRUD endpoints. All routes are scoped to the authenticated
user via `CurrentUser` -- there is no admin/shared category listing.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.features.auth.dependencies import CurrentUser
from app.features.categories.schemas import CategoryCreate, CategoryResponse, CategoryUpdate
from app.features.categories.service import CategoryService

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryResponse])
def list_categories(
    current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> list[CategoryResponse]:
    categories = CategoryService(db).list_categories(current_user.id)
    return [CategoryResponse.model_validate(category) for category in categories]


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    data: CategoryCreate, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> CategoryResponse:
    category = CategoryService(db).create_category(data, current_user.id)
    return CategoryResponse.model_validate(category)


@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(
    category_id: uuid.UUID, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> CategoryResponse:
    category = CategoryService(db).get_category(category_id, current_user.id)
    return CategoryResponse.model_validate(category)


@router.patch("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: uuid.UUID,
    data: CategoryUpdate,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> CategoryResponse:
    category = CategoryService(db).update_category(category_id, data, current_user.id)
    return CategoryResponse.model_validate(category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: uuid.UUID, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> None:
    CategoryService(db).delete_category(category_id, current_user.id)

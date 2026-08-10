"""User profile endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.features.auth.dependencies import CurrentUser
from app.features.auth.schemas import MessageResponse
from app.features.users.schemas import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    ProfileUpdate,
    ResetDataRequest,
    UserProfileResponse,
)
from app.features.users.service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserProfileResponse)
def get_profile(
    current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> UserProfileResponse:
    return UserService(db).get_profile(current_user.id)


@router.patch("/me", response_model=UserProfileResponse)
def update_profile(
    data: ProfileUpdate,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> UserProfileResponse:
    return UserService(db).update_profile(current_user.id, data)


@router.post("/me/change-password", response_model=UserProfileResponse)
def change_password(
    data: ChangePasswordRequest,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> UserProfileResponse:
    return UserService(db).change_password(current_user.id, data)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    data: DeleteAccountRequest,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> None:
    UserService(db).delete_account(current_user.id, data)


@router.post("/me/reset-data", response_model=MessageResponse)
def reset_data(
    data: ResetDataRequest,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    UserService(db).reset_data(current_user.id, data)
    return MessageResponse(message="All financial data has been reset.")

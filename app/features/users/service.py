"""User profile and account management."""

import uuid

from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.features.users.repository import UserRepository
from app.features.users.schemas import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    ProfileUpdate,
    ResetDataRequest,
    UserProfileResponse,
)
from app.shared.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError


def _to_profile(user) -> UserProfileResponse:
    return UserProfileResponse.model_validate(user)


class UserService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._users = UserRepository(db)

    def get_profile(self, user_id: uuid.UUID) -> UserProfileResponse:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise InvalidCredentialsError()
        return _to_profile(user)

    def update_profile(self, user_id: uuid.UUID, data: ProfileUpdate) -> UserProfileResponse:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise InvalidCredentialsError()

        updates = data.model_dump(exclude_unset=True)
        new_email = updates.get("email")
        if new_email is not None and new_email != user.email:
            existing = self._users.get_by_email(new_email)
            if existing is not None and existing.id != user.id:
                raise EmailAlreadyRegisteredError(new_email)

        for field, value in updates.items():
            setattr(user, field, value)

        return _to_profile(user)

    def change_password(
        self, user_id: uuid.UUID, data: ChangePasswordRequest
    ) -> UserProfileResponse:
        user = self._users.get_by_id(user_id)
        if user is None or not verify_password(data.current_password, user.hashed_password):
            raise InvalidCredentialsError()
        user.hashed_password = hash_password(data.new_password)
        return _to_profile(user)

    def delete_account(self, user_id: uuid.UUID, data: DeleteAccountRequest) -> None:
        user = self._users.get_by_id(user_id)
        if user is None or not verify_password(data.password, user.hashed_password):
            raise InvalidCredentialsError()
        self._users.delete(user)

    def reset_data(self, user_id: uuid.UUID, data: ResetDataRequest) -> None:
        user = self._users.get_by_id(user_id)
        if user is None or not verify_password(data.password, user.hashed_password):
            raise InvalidCredentialsError()
        self._users.delete_all_user_data(user_id)

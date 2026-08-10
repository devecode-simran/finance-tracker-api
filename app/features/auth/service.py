"""Auth business logic: register, login, refresh (with rotation +
reuse detection), and logout.

This layer knows nothing about HTTP -- it raises domain exceptions
(`app/shared/exceptions.py`) and returns ORM models / Pydantic schemas.
Routers are the only place that translates inputs from/to HTTP.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.features.auth.repository import RefreshTokenRepository
from app.features.auth.schemas import LoginRequest, RegisterRequest, TokenResponse
from app.features.users.models import User
from app.features.users.repository import UserRepository
from app.shared.exceptions import (
    EmailAlreadyRegisteredError,
    InactiveUserError,
    InvalidCredentialsError,
    InvalidTokenError,
)


class AuthService:
    def __init__(self, db: Session) -> None:
        self._users = UserRepository(db)
        self._refresh_tokens = RefreshTokenRepository(db)

    def register(self, data: RegisterRequest) -> tuple[User, TokenResponse]:
        if self._users.get_by_email(data.email) is not None:
            raise EmailAlreadyRegisteredError(data.email)

        user = self._users.create(
            email=data.email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
        )
        return user, self._issue_tokens(user.id)

    def login(self, data: LoginRequest) -> tuple[User, TokenResponse]:
        user = self._users.get_by_email(data.email)
        if user is None or not verify_password(data.password, user.hashed_password):
            # Same error for "no such user" and "wrong password" -- never
            # let an attacker use this endpoint to enumerate registered
            # emails.
            raise InvalidCredentialsError()
        if not user.is_active:
            raise InactiveUserError()

        return user, self._issue_tokens(user.id)

    def refresh(self, refresh_token: str) -> TokenResponse:
        decoded = decode_token(refresh_token)
        if decoded.token_type != "refresh" or decoded.jti is None:
            raise InvalidTokenError()

        stored = self._refresh_tokens.get_by_id(decoded.jti)
        if stored is None:
            raise InvalidTokenError()

        if stored.revoked_at is not None:
            # This exact token was already rotated away (or logged out)
            # once before. Presenting it again means it was copied/stolen
            # -- shut down every session for this user as containment.
            self._refresh_tokens.revoke_all_for_user(stored.user_id)
            raise InvalidTokenError("This session has been revoked. Please log in again.")

        if stored.expires_at < datetime.now(UTC):
            raise InvalidTokenError("Session expired. Please log in again.")

        user = self._users.get_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise InvalidTokenError()

        self._refresh_tokens.revoke(stored)  # rotation: this token is now single-use
        return self._issue_tokens(user.id)

    def logout(self, refresh_token: str) -> None:
        """Best-effort and idempotent: an already-expired or malformed
        token still results in a successful logout from the client's
        perspective, since the end goal (no valid session left) is already
        true.
        """
        try:
            decoded = decode_token(refresh_token)
        except InvalidTokenError:
            return

        if decoded.jti is None:
            return

        stored = self._refresh_tokens.get_by_id(decoded.jti)
        if stored is not None and stored.revoked_at is None:
            self._refresh_tokens.revoke(stored)

    def _issue_tokens(self, user_id: uuid.UUID) -> TokenResponse:
        jti = uuid.uuid4()
        refresh_token, expires_at = create_refresh_token(user_id, jti)
        self._refresh_tokens.create(token_id=jti, user_id=user_id, expires_at=expires_at)
        access_token = create_access_token(user_id)

        settings = get_settings()
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.access_token_expire_minutes * 60,
        )

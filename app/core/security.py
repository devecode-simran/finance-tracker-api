"""Password hashing and JWT encode/decode primitives.

These are low-level, stateless building blocks with no knowledge of the
database or HTTP layer -- `app/features/auth/service.py` composes them
into the actual register/login/refresh/logout flows.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal, cast

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings
from app.shared.exceptions import InvalidTokenError

settings = get_settings()

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

TokenType = Literal["access", "refresh"]


def hash_password(password: str) -> str:
    return _pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return _pwd_context.verify(plain_password, hashed_password)


@dataclass(frozen=True, slots=True)
class DecodedToken:
    subject: uuid.UUID
    token_type: TokenType
    jti: uuid.UUID | None


def create_access_token(user_id: uuid.UUID) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: uuid.UUID, jti: uuid.UUID) -> tuple[str, datetime]:
    """Creates a refresh token JWT whose `jti` claim matches the id of the
    `RefreshToken` row the caller has persisted (or is about to persist),
    binding the stateless JWT to a server-side, revocable record. Returns
    the encoded token and its expiry so the caller can persist it.
    """
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "jti": str(jti),
        "iat": now,
        "exp": expires_at,
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_at


def decode_token(token: str) -> DecodedToken:
    """Verifies signature and expiry, then parses required claims.

    Raises `InvalidTokenError` for every failure mode (bad signature,
    expired, malformed, missing claims) -- callers don't need to
    distinguish between them, since the client-facing response is
    identical (401) either way.
    """
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise InvalidTokenError() from exc

    subject = payload.get("sub")
    token_type = payload.get("type")
    if subject is None or token_type not in ("access", "refresh"):
        raise InvalidTokenError()

    try:
        subject_id = uuid.UUID(cast(str, subject))
    except (ValueError, TypeError) as exc:
        raise InvalidTokenError() from exc

    jti_claim = payload.get("jti")
    jti: uuid.UUID | None = None
    if jti_claim is not None:
        try:
            jti = uuid.UUID(cast(str, jti_claim))
        except (ValueError, TypeError) as exc:
            raise InvalidTokenError() from exc

    if token_type == "refresh" and jti is None:
        raise InvalidTokenError()

    return DecodedToken(subject=subject_id, token_type=cast(TokenType, token_type), jti=jti)

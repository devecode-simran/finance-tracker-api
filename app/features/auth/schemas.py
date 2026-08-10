"""Request/response schemas for the auth feature.

Validation here is the first line of defense (FastAPI rejects malformed
requests with a 422 before a handler ever runs), and is intentionally kept
in lockstep with the frontend's Zod schemas (`frontend/src/features/auth/schemas.ts`)
so the client can pre-validate with the exact same rules and never surprise
the user with a server-only rejection.
"""

import re
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128

_UPPERCASE_RE = re.compile(r"[A-Z]")
_LOWERCASE_RE = re.compile(r"[a-z]")
_DIGIT_RE = re.compile(r"\d")
_SPECIAL_CHAR_RE = re.compile(r"[^\w\s]")


def _validate_password_strength(value: str) -> str:
    if not _UPPERCASE_RE.search(value):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not _LOWERCASE_RE.search(value):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not _DIGIT_RE.search(value):
        raise ValueError("Password must contain at least one digit.")
    if not _SPECIAL_CHAR_RE.search(value):
        raise ValueError("Password must contain at least one special character.")
    return value


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)
    full_name: str = Field(min_length=1, max_length=255)

    @field_validator("full_name")
    @classmethod
    def strip_full_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Full name cannot be blank.")
        return stripped

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_password_strength(value)


class LoginRequest(BaseModel):
    email: EmailStr
    # Intentionally not re-validating strength on login: a user's existing
    # password may predate a rule change, and leaking strength requirements
    # on the login endpoint gives an attacker free information for nothing.
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    is_active: bool
    avatar_url: str | None = None
    avatar_color: str | None = None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class AuthResponse(BaseModel):
    """Combines the user's public profile with fresh tokens so the client
    can populate both auth state and user state from a single call to
    `/auth/register` or `/auth/login`.
    """

    user: UserPublic
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class MessageResponse(BaseModel):
    message: str

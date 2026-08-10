"""Request/response schemas for the categories feature.

Kept in lockstep with the frontend's Zod schemas
(`frontend/src/features/categories/schemas.ts`) for the same reason as
auth: the client should never be surprised by a server-only rejection.
"""

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.shared.enums import TransactionType

NAME_MAX_LENGTH = 100
_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

# Curated, finite set of lucide-react icon names offered by the frontend's
# icon picker. Validating against this list (rather than accepting any
# string) keeps `icon` guaranteed renderable -- an arbitrary/misspelled
# name would silently render nothing in the UI.
ALLOWED_CATEGORY_ICONS: frozenset[str] = frozenset(
    {
        "wallet",
        "banknote",
        "piggy-bank",
        "shopping-bag",
        "shopping-cart",
        "utensils",
        "coffee",
        "car",
        "bus",
        "plane",
        "home",
        "receipt",
        "credit-card",
        "briefcase",
        "graduation-cap",
        "heart-pulse",
        "gamepad-2",
        "film",
        "music",
        "gift",
        "shirt",
        "dumbbell",
        "plug-zap",
        "phone",
        "wifi",
        "dog",
        "baby",
        "book-open",
        "wrench",
        "landmark",
        "trending-up",
        "sparkles",
        "tag",
    }
)


def _validate_hex_color(value: str) -> str:
    if not _HEX_COLOR_RE.match(value):
        raise ValueError("Color must be a 6-digit hex code, e.g. '#6366f1'.")
    return value.lower()


def _validate_icon(value: str | None) -> str | None:
    if value is not None and value not in ALLOWED_CATEGORY_ICONS:
        raise ValueError(f"'{value}' is not a supported icon.")
    return value


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=NAME_MAX_LENGTH)
    type: TransactionType
    color: str = Field(default="#6366f1")
    icon: str | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Category name cannot be blank.")
        return stripped

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str) -> str:
        return _validate_hex_color(value)

    @field_validator("icon")
    @classmethod
    def validate_icon(cls, value: str | None) -> str | None:
        return _validate_icon(value)


class CategoryUpdate(BaseModel):
    """All fields optional so the frontend's edit form can send a partial
    payload; `CategoryService.update` only applies fields explicitly set.
    """

    name: str | None = Field(default=None, min_length=1, max_length=NAME_MAX_LENGTH)
    type: TransactionType | None = None
    color: str | None = None
    icon: str | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        stripped = value.strip()
        if not stripped:
            raise ValueError("Category name cannot be blank.")
        return stripped

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return _validate_hex_color(value)

    @field_validator("icon")
    @classmethod
    def validate_icon(cls, value: str | None) -> str | None:
        return _validate_icon(value)


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    type: TransactionType
    color: str
    icon: str | None
    created_at: datetime
    updated_at: datetime

"""Shared column-type helpers.

Centralizes how Python `enum.Enum` classes map to Postgres native enum
types so every model configures it identically.
"""

from enum import Enum
from typing import TypeVar

from sqlalchemy import Enum as SAEnum

EnumT = TypeVar("EnumT", bound=Enum)


def pg_enum(enum_cls: type[EnumT], name: str) -> SAEnum:
    """Builds a Postgres native enum column type.

    By default SQLAlchemy stores a Python enum's *member name* (e.g.
    `"INCOME"`); `values_callable` makes it store `.value` instead (e.g.
    `"income"`), so the DB, the Pydantic schemas, and the frontend all
    agree on the same lowercase string without extra translation.
    """
    return SAEnum(
        enum_cls,
        name=name,
        values_callable=lambda members: [member.value for member in members],
    )

"""Declarative base for all ORM models.

Kept in its own module (separate from session.py) so Alembic can import the
metadata without pulling in engine/session construction, and so model
modules can import `Base` without risking circular imports.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""

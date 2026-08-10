"""Add avatar fields to users.

Revision ID: a1b2c3d4e5f6
Revises: c8c468066b61
Create Date: 2026-08-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: str | None = "c8c468066b61"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_url", sa.String(length=500), nullable=True))
    op.add_column("users", sa.Column("avatar_color", sa.String(length=7), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "avatar_color")
    op.drop_column("users", "avatar_url")

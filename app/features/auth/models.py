"""RefreshToken model -- a server-side allowlist for issued refresh tokens.

Access tokens are short-lived and purely stateless (never touch the
database). Refresh tokens are longer-lived, so they need a server-side
record to make logout and theft-detection possible:

- The row's primary key IS the JWT's `jti` claim, binding a stateless,
  signed token to a row we can revoke.
- `revoked_at` is set on logout, and on rotation (each refresh both
  revokes the presented token and issues a new one -- "rotation").
- If a *revoked* token is ever presented again, that's a signal of theft
  (someone replayed a token that was already exchanged), and the auth
  service responds by revoking every active token for that user.
"""

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime

from app.db.base import Base
from app.db.mixins import UUIDPrimaryKeyMixin


class RefreshToken(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "refresh_tokens"
    __table_args__ = (Index("ix_refresh_tokens_user_id", "user_id"),)

    # No ORM-level relationship/back_populates to `User` is defined here on
    # purpose: the app never needs to navigate User -> refresh_tokens in
    # code, so a plain FK with `ondelete="CASCADE"` is enough to keep
    # cleanup correct at the database level without extra ORM coupling.
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        revoked = self.revoked_at is not None
        return f"<RefreshToken id={self.id} user_id={self.user_id} revoked={revoked}>"

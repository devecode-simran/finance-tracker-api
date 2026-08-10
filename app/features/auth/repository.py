"""Data access for `RefreshToken`."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.features.auth.models import RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def create(
        self, *, token_id: uuid.UUID, user_id: uuid.UUID, expires_at: datetime
    ) -> RefreshToken:
        token = RefreshToken(id=token_id, user_id=user_id, expires_at=expires_at)
        self._db.add(token)
        self._db.flush()
        return token

    def get_by_id(self, token_id: uuid.UUID) -> RefreshToken | None:
        return self._db.get(RefreshToken, token_id)

    def revoke(self, token: RefreshToken) -> None:
        token.revoked_at = datetime.now(UTC)
        self._db.add(token)

    def revoke_all_for_user(self, user_id: uuid.UUID) -> None:
        """Used when refresh-token reuse is detected: revokes every
        still-active session for the user, forcing re-authentication
        everywhere as a containment measure.
        """
        self._db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )

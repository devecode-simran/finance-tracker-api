"""Data access for `User`.

Kept as a thin repository (not a generic base class) since the query set
is small and each feature's data-access needs differ enough that a shared
generic repository would need constant escape hatches anyway.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.users.models import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_email(self, email: str) -> User | None:
        return self._db.execute(select(User).where(User.email == email)).scalar_one_or_none()

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self._db.get(User, user_id)

    def create(self, *, email: str, hashed_password: str, full_name: str) -> User:
        user = User(email=email, hashed_password=hashed_password, full_name=full_name)
        self._db.add(user)
        self._db.flush()  # assigns defaults (id, created_at) without committing the transaction
        return user

    def delete(self, user: User) -> None:
        self._db.delete(user)

    def delete_all_user_data(self, user_id: uuid.UUID) -> None:
        user = self.get_by_id(user_id)
        if user is None:
            return
        for relationship in (
            user.transactions,
            user.categories,
            user.budgets,
            user.goals,
            user.notifications,
        ):
            for item in list(relationship):
                self._db.delete(item)

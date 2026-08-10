"""Imports every ORM model module so each one is registered on
`Base.registry` before the app serves its first request.

Why this exists: `User` declares relationships via forward-referenced
strings (e.g. `Mapped[list["Transaction"]]`). SQLAlchemy only resolves
those strings the first time it configures mappers (lazily, on first
query) -- by looking the name up in the module's globals and in
`Base.registry`'s class registry. If a feature module (e.g.
`transactions/models.py`) was never imported by anything the app's entry
point touches, its `Transaction` class is nowhere in that registry, and
the lookup falls through to unrelated same-named symbols (concretely,
`sqlalchemy`'s own top-level `Transaction` class) with a
confusing `UnmappedClassError` at query time.

Importing this module once, early, in `app/main.py` guarantees every
model is registered no matter which feature routers are wired in yet.
Alembic's `env.py` imports the same modules for the same reason
(autogenerate needs every table on `Base.metadata`), so this is also the
single place both entry points share instead of duplicating the list.
"""

from app.features.auth.models import RefreshToken  # noqa: F401
from app.features.budgets.models import Budget  # noqa: F401
from app.features.categories.models import Category  # noqa: F401
from app.features.goals.models import Goal  # noqa: F401
from app.features.notifications.models import Notification  # noqa: F401
from app.features.transactions.models import Transaction  # noqa: F401
from app.features.users.models import User  # noqa: F401

__all__ = [
    "Budget",
    "Category",
    "Goal",
    "Notification",
    "RefreshToken",
    "Transaction",
    "User",
]

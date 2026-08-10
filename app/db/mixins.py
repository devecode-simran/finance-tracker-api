"""Reusable column mixins shared by every model.

Every table needs a primary key and audit timestamps; defining them once
here (rather than repeating `id`/`created_at`/`updated_at` in each model)
keeps the convention enforced by the type system instead of by convention
alone -- a model that forgets to inherit `TimestampMixin` simply won't have
the columns.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column


class UUIDPrimaryKeyMixin:
    """UUID primary key generated in Python (`uuid.uuid4`) rather than a
    DB-side default. This avoids depending on the `pgcrypto`/`uuid-ossp`
    Postgres extension being enabled, at the (accepted) cost of the ID only
    existing once the ORM assigns it, not before an INSERT is flushed.
    """

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


class TimestampMixin:
    """`created_at`/`updated_at`, both set by the database (not the ORM) so
    the timestamp is correct even for rows inserted outside the app (data
    migrations, manual fixes) and consistent across app server instances
    with clock drift.
    """

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

"""Database engine and session management.

Uses SQLAlchemy 2.0 style with a single shared engine and a per-request
session created via a FastAPI dependency, ensuring sessions are always
closed after the request lifecycle completes.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.shared.exceptions import AppError

settings = get_settings()

engine = create_engine(settings.database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session per request.

    Implements a "unit of work per request" pattern: the transaction is
    committed once, automatically, if the request handler completes
    without raising, and rolled back if it raises. This means services and
    repositories never call `db.commit()` themselves -- they only
    `add`/`flush`.

    `AppError` (see `app/shared/exceptions.py`) is deliberately *not*
    rolled back: it represents an expected business-rule outcome (bad
    credentials, a conflict, ...), not a crash, and some of those outcomes
    have intentional side effects that must survive the error response --
    e.g. detecting refresh-token reuse revokes every session for that user
    *and then* reports the reuse as a 401. Rolling that back on our way
    out would silently undo the exact security action the error path
    exists to perform. Any other exception is treated as unexpected and
    rolled back so a bug can never leave a half-written row committed.
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except AppError:
        db.commit()
        raise
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

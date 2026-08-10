"""Shared pytest fixtures for API integration tests."""

from __future__ import annotations

import os
from collections.abc import Generator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

# Configure test environment before importing app modules that read settings.
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-pytest-only-not-production")

DEFAULT_TEST_DATABASE_URL = (
    "postgresql+psycopg://finance_user:finance_password@localhost:5432/finance_tracker"
)
FALLBACK_TEST_DATABASE_URL = (
    "postgresql+psycopg://finance_user:finance_password@localhost:5432/finance_tracker_test"
)
os.environ.setdefault("DATABASE_URL", DEFAULT_TEST_DATABASE_URL)

from app.core.config import get_settings  # noqa: E402
from app.db import registry as _model_registry  # noqa: E402, F401
from app.db.session import get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.shared.exceptions import AppError  # noqa: E402

get_settings.cache_clear()

API_PREFIX = "/api/v1"

VALID_PASSWORD = "SecurePass1!"


def _resolve_database_url() -> str:
    """Pick the first reachable PostgreSQL URL for integration tests."""
    candidates = [
        os.environ.get("TEST_DATABASE_URL"),
        os.environ.get("DATABASE_URL"),
        DEFAULT_TEST_DATABASE_URL,
        FALLBACK_TEST_DATABASE_URL,
    ]
    seen: set[str] = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        try:
            eng = create_engine(candidate, pool_pre_ping=True)
            with eng.connect() as conn:
                conn.execute(text("SELECT 1"))
            eng.dispose()
            return candidate
        except Exception:
            continue
    pytest.skip("PostgreSQL is not available for integration tests.")


@pytest.fixture(scope="session")
def engine() -> Generator[Engine, None, None]:
    """Connect to PostgreSQL using an existing migrated schema."""
    database_url = _resolve_database_url()
    os.environ["DATABASE_URL"] = database_url
    get_settings.cache_clear()

    eng = create_engine(database_url, pool_pre_ping=True)
    yield eng
    eng.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Generator[Session, None, None]:
    """Provide an isolated database session rolled back after each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection, autocommit=False, autoflush=False)()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """FastAPI test client with the database session overridden per test."""

    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
            db_session.commit()
        except AppError:
            db_session.commit()
            raise
        except Exception:
            db_session.rollback()
            raise

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    """Register a user and return Authorization headers for protected routes."""
    return register_user(client)["headers"]


def register_user(
    client: TestClient,
    *,
    email: str = "test@example.com",
    password: str = VALID_PASSWORD,
    full_name: str = "Test User",
) -> dict[str, Any]:
    response = client.post(
        f"{API_PREFIX}/auth/register",
        json={"email": email, "password": password, "full_name": full_name},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return {
        "user": body["user"],
        "access_token": body["access_token"],
        "refresh_token": body["refresh_token"],
        "headers": {"Authorization": f"Bearer {body['access_token']}"},
    }


def create_category(
    client: TestClient,
    headers: dict[str, str],
    *,
    name: str = "Groceries",
    category_type: str = "expense",
) -> dict[str, Any]:
    response = client.post(
        f"{API_PREFIX}/categories",
        headers=headers,
        json={"name": name, "type": category_type, "color": "#6366f1", "icon": "tag"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_transaction(
    client: TestClient,
    headers: dict[str, str],
    *,
    amount: str = "50.00",
    transaction_type: str = "expense",
    category_id: str | None = None,
    description: str = "Test purchase",
    transaction_date: str = "2026-08-01",
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "type": transaction_type,
        "amount": amount,
        "description": description,
        "transaction_date": transaction_date,
    }
    if category_id is not None:
        payload["category_id"] = category_id

    response = client.post(f"{API_PREFIX}/transactions", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()

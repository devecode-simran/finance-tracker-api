"""Authentication API integration tests."""

from fastapi.testclient import TestClient

from tests.conftest import API_PREFIX, VALID_PASSWORD, register_user


def test_register_returns_tokens_and_user(client: TestClient) -> None:
    response = client.post(
        f"{API_PREFIX}/auth/register",
        json={
            "email": "alice@example.com",
            "password": VALID_PASSWORD,
            "full_name": "Alice Smith",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == "alice@example.com"
    assert body["user"]["full_name"] == "Alice Smith"


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    payload = {
        "email": "dup@example.com",
        "password": VALID_PASSWORD,
        "full_name": "Dup User",
    }
    client.post(f"{API_PREFIX}/auth/register", json=payload)
    response = client.post(f"{API_PREFIX}/auth/register", json=payload)

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_login_with_valid_credentials(client: TestClient) -> None:
    email = "login@example.com"
    client.post(
        f"{API_PREFIX}/auth/register",
        json={"email": email, "password": VALID_PASSWORD, "full_name": "Login User"},
    )

    response = client.post(
        f"{API_PREFIX}/auth/login",
        json={"email": email, "password": VALID_PASSWORD},
    )

    assert response.status_code == 200
    assert response.json()["user"]["email"] == email


def test_login_with_invalid_password_returns_401(client: TestClient) -> None:
    email = "badlogin@example.com"
    client.post(
        f"{API_PREFIX}/auth/register",
        json={"email": email, "password": VALID_PASSWORD, "full_name": "Bad Login"},
    )

    response = client.post(
        f"{API_PREFIX}/auth/login",
        json={"email": email, "password": "WrongPass1!"},
    )

    assert response.status_code == 401


def test_me_requires_authentication(client: TestClient) -> None:
    response = client.get(f"{API_PREFIX}/auth/me")
    assert response.status_code in (401, 403)


def test_me_returns_current_user(client: TestClient) -> None:
    auth = register_user(client, email="me@example.com")

    response = client.get(f"{API_PREFIX}/auth/me", headers=auth["headers"])

    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


def test_refresh_issues_new_tokens(client: TestClient) -> None:
    auth = register_user(client, email="refresh@example.com")

    response = client.post(
        f"{API_PREFIX}/auth/refresh",
        json={"refresh_token": auth["refresh_token"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]


def test_logout_revokes_refresh_token(client: TestClient) -> None:
    auth = register_user(client, email="logout@example.com")

    logout = client.post(
        f"{API_PREFIX}/auth/logout",
        json={"refresh_token": auth["refresh_token"]},
    )
    assert logout.status_code == 200

    refresh = client.post(
        f"{API_PREFIX}/auth/refresh",
        json={"refresh_token": auth["refresh_token"]},
    )
    assert refresh.status_code == 401

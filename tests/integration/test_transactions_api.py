"""Transactions API integration tests."""

from fastapi.testclient import TestClient

from tests.conftest import API_PREFIX, create_category, create_transaction, register_user


def test_create_and_list_transactions(client: TestClient, auth_headers: dict[str, str]) -> None:
    category = create_category(client, auth_headers, name="Food")
    create_transaction(
        client,
        auth_headers,
        amount="25.50",
        category_id=category["id"],
        description="Lunch",
    )

    response = client.get(f"{API_PREFIX}/transactions", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["description"] == "Lunch"
    assert body["items"][0]["amount"] == "25.50"


def test_get_transaction_by_id(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = create_transaction(client, auth_headers, description="Coffee")

    response = client.get(
        f"{API_PREFIX}/transactions/{created['id']}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_update_transaction(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = create_transaction(client, auth_headers, amount="10.00", description="Old name")

    response = client.patch(
        f"{API_PREFIX}/transactions/{created['id']}",
        headers=auth_headers,
        json={"description": "Updated name", "amount": "15.00"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["description"] == "Updated name"
    assert body["amount"] == "15.00"


def test_delete_transaction(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = create_transaction(client, auth_headers)

    delete = client.delete(
        f"{API_PREFIX}/transactions/{created['id']}",
        headers=auth_headers,
    )
    assert delete.status_code == 204

    get_response = client.get(
        f"{API_PREFIX}/transactions/{created['id']}",
        headers=auth_headers,
    )
    assert get_response.status_code == 404


def test_transactions_require_authentication(client: TestClient) -> None:
    response = client.get(f"{API_PREFIX}/transactions")
    assert response.status_code in (401, 403)


def test_filter_transactions_by_type(client: TestClient, auth_headers: dict[str, str]) -> None:
    create_transaction(
        client,
        auth_headers,
        amount="100.00",
        transaction_type="income",
        description="Salary",
    )
    create_transaction(
        client,
        auth_headers,
        amount="20.00",
        transaction_type="expense",
        description="Snack",
    )

    response = client.get(
        f"{API_PREFIX}/transactions",
        headers=auth_headers,
        params={"type": "income"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["type"] == "income"


def test_user_cannot_access_other_users_transaction(client: TestClient) -> None:
    user_a = register_user(client, email="tx-a@example.com")
    user_b = register_user(client, email="tx-b@example.com")
    created = create_transaction(client, user_a["headers"])

    response = client.get(
        f"{API_PREFIX}/transactions/{created['id']}",
        headers=user_b["headers"],
    )
    assert response.status_code == 404

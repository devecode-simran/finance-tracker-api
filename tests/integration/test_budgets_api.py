"""Budgets API integration tests."""

from fastapi.testclient import TestClient

from tests.conftest import API_PREFIX, create_category, create_transaction, register_user


def test_create_and_list_budgets(client: TestClient, auth_headers: dict[str, str]) -> None:
    category = create_category(client, auth_headers, name="Dining")

    response = client.post(
        f"{API_PREFIX}/budgets",
        headers=auth_headers,
        json={"category_id": category["id"], "amount": "500.00", "period": "monthly"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["amount"] == "500.00"
    assert body["category"]["name"] == "Dining"

    listed = client.get(f"{API_PREFIX}/budgets", headers=auth_headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_budget_tracks_spending(client: TestClient, auth_headers: dict[str, str]) -> None:
    category = create_category(client, auth_headers, name="Transport")
    client.post(
        f"{API_PREFIX}/budgets",
        headers=auth_headers,
        json={"category_id": category["id"], "amount": "200.00", "period": "monthly"},
    )
    create_transaction(
        client,
        auth_headers,
        amount="75.00",
        category_id=category["id"],
        description="Bus pass",
    )

    response = client.get(f"{API_PREFIX}/budgets", headers=auth_headers)

    assert response.status_code == 200
    budget = response.json()[0]
    assert budget["spent"] == "75.00"
    assert budget["remaining"] == "125.00"


def test_update_budget(client: TestClient, auth_headers: dict[str, str]) -> None:
    category = create_category(client, auth_headers, name="Shopping")
    created = client.post(
        f"{API_PREFIX}/budgets",
        headers=auth_headers,
        json={"category_id": category["id"], "amount": "300.00", "period": "monthly"},
    ).json()

    response = client.patch(
        f"{API_PREFIX}/budgets/{created['id']}",
        headers=auth_headers,
        json={"amount": "400.00"},
    )

    assert response.status_code == 200
    assert response.json()["amount"] == "400.00"


def test_delete_budget(client: TestClient, auth_headers: dict[str, str]) -> None:
    category = create_category(client, auth_headers, name="Utilities")
    created = client.post(
        f"{API_PREFIX}/budgets",
        headers=auth_headers,
        json={"category_id": category["id"], "amount": "150.00", "period": "monthly"},
    ).json()

    delete = client.delete(
        f"{API_PREFIX}/budgets/{created['id']}",
        headers=auth_headers,
    )
    assert delete.status_code == 204

    listed = client.get(f"{API_PREFIX}/budgets", headers=auth_headers)
    assert listed.json() == []


def test_budget_requires_expense_category(client: TestClient, auth_headers: dict[str, str]) -> None:
    income_category = create_category(
        client,
        auth_headers,
        name="Salary",
        category_type="income",
    )

    response = client.post(
        f"{API_PREFIX}/budgets",
        headers=auth_headers,
        json={"category_id": income_category["id"], "amount": "1000.00", "period": "monthly"},
    )

    assert response.status_code == 400


def test_duplicate_budget_returns_409(client: TestClient, auth_headers: dict[str, str]) -> None:
    category = create_category(client, auth_headers, name="Duplicate Budget Cat")
    payload = {"category_id": category["id"], "amount": "100.00", "period": "monthly"}
    client.post(f"{API_PREFIX}/budgets", headers=auth_headers, json=payload)

    response = client.post(f"{API_PREFIX}/budgets", headers=auth_headers, json=payload)
    assert response.status_code == 409

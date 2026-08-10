"""Dashboard summary API integration tests."""

from fastapi.testclient import TestClient

from tests.conftest import API_PREFIX, create_category, create_transaction


def test_dashboard_returns_summary(client: TestClient, auth_headers: dict[str, str]) -> None:
    category = create_category(client, auth_headers, name="Dashboard Food")
    create_transaction(
        client,
        auth_headers,
        amount="100.00",
        transaction_type="income",
        description="Paycheck",
        transaction_date="2026-08-01",
    )
    create_transaction(
        client,
        auth_headers,
        amount="40.00",
        category_id=category["id"],
        description="Groceries",
        transaction_date="2026-08-02",
    )

    response = client.get(f"{API_PREFIX}/dashboard", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["total_income"] == "100.00"
    assert body["total_expense"] == "40.00"
    assert body["savings"] == "60.00"
    assert len(body["recent_transactions"]) >= 1
    assert isinstance(body["monthly_flow"], list)
    assert isinstance(body["budget_progress"], list)
    assert isinstance(body["savings_goals"], list)


def test_dashboard_requires_authentication(client: TestClient) -> None:
    response = client.get(f"{API_PREFIX}/dashboard")
    assert response.status_code in (401, 403)


def test_dashboard_empty_state(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get(f"{API_PREFIX}/dashboard", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["total_income"] in ("0", "0.00")
    assert body["total_expense"] in ("0", "0.00")
    assert body["recent_transactions"] == []

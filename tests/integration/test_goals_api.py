"""Savings goals API integration tests."""

from fastapi.testclient import TestClient

from tests.conftest import API_PREFIX


def test_create_and_list_goals(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.post(
        f"{API_PREFIX}/goals",
        headers=auth_headers,
        json={"name": "Emergency Fund", "target_amount": "5000.00", "current_amount": "1000.00"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Emergency Fund"
    assert body["target_amount"] == "5000.00"
    assert body["current_amount"] == "1000.00"
    assert body["percent_complete"] == 20.0

    listed = client.get(f"{API_PREFIX}/goals", headers=auth_headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_get_goal_by_id(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = client.post(
        f"{API_PREFIX}/goals",
        headers=auth_headers,
        json={"name": "Vacation", "target_amount": "2000.00"},
    ).json()

    response = client.get(f"{API_PREFIX}/goals/{created['id']}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "Vacation"


def test_update_goal(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = client.post(
        f"{API_PREFIX}/goals",
        headers=auth_headers,
        json={"name": "Laptop", "target_amount": "1500.00", "current_amount": "500.00"},
    ).json()

    response = client.patch(
        f"{API_PREFIX}/goals/{created['id']}",
        headers=auth_headers,
        json={"current_amount": "750.00", "name": "New Laptop"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "New Laptop"
    assert body["current_amount"] == "750.00"


def test_delete_goal(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = client.post(
        f"{API_PREFIX}/goals",
        headers=auth_headers,
        json={"name": "Old Goal", "target_amount": "100.00"},
    ).json()

    delete = client.delete(f"{API_PREFIX}/goals/{created['id']}", headers=auth_headers)
    assert delete.status_code == 204

    listed = client.get(f"{API_PREFIX}/goals", headers=auth_headers)
    assert listed.json() == []


def test_goals_require_authentication(client: TestClient) -> None:
    response = client.get(f"{API_PREFIX}/goals")
    assert response.status_code in (401, 403)

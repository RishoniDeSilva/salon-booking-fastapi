from datetime import date, timedelta

from fastapi.testclient import TestClient

HAIRCUT = {"name": "Haircut", "duration_minutes": 60, "price": "2500.00"}


def test_create_and_read_a_service(client: TestClient):
    created = client.post("/services", json=HAIRCUT)

    assert created.status_code == 201
    service = created.json()
    assert service == {"id": 1, "name": "Haircut", "duration_minutes": 60, "price": "2500.00"}
    assert client.get(f"/services/{service['id']}").json() == service


def test_list_services_is_sorted_by_name(client: TestClient):
    client.post("/services", json={**HAIRCUT, "name": "Manicure"})
    client.post("/services", json=HAIRCUT)

    names = [s["name"] for s in client.get("/services").json()]

    assert names == ["Haircut", "Manicure"]


def test_service_names_are_unique(client: TestClient):
    client.post("/services", json=HAIRCUT)

    response = client.post("/services", json=HAIRCUT)

    assert response.status_code == 409


def test_invalid_service_is_rejected(client: TestClient):
    response = client.post("/services", json={**HAIRCUT, "duration_minutes": 0})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "duration_minutes"]


def test_unknown_service_is_404(client: TestClient):
    assert client.get("/services/999").status_code == 404
    assert client.get("/services/999/free-times", params={"day": "2030-01-07"}).status_code == 404


def test_closed_day_has_no_free_times(client: TestClient, open_day: date):
    service = client.post("/services", json=HAIRCUT).json()
    sunday = open_day + timedelta(days=(6 - open_day.weekday()))

    response = client.get(f"/services/{service['id']}/free-times", params={"day": sunday.isoformat()})

    assert response.status_code == 200
    assert response.json()["free_times"] == []

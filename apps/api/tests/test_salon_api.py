from fastapi.testclient import TestClient


def test_salon_returns_opening_hours_and_time_zone(client: TestClient):
    response = client.get("/salon")

    assert response.status_code == 200
    assert response.json() == {
        "timezone": "Asia/Colombo",
        "opening_time": "09:00:00",
        "closing_time": "18:00:00",
        "closed_weekdays": [6],
        "slot_minutes": 15,
    }

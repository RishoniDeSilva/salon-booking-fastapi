from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from psycopg.errors import ExclusionViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Booking, Service

COLOMBO = ZoneInfo("Asia/Colombo")


def at(day: date, hour: int, minute: int = 0) -> str:
    """The same text the API sends back, e.g. 2027-01-04T10:00:00+05:30."""
    return datetime.combine(day, time(hour, minute), tzinfo=COLOMBO).isoformat()


@pytest.fixture
def haircut(client: TestClient) -> dict:
    return client.post(
        "/services", json={"name": "Haircut", "duration_minutes": 60, "price": "2500.00"}
    ).json()


def book(client: TestClient, service: dict, starts_at: str):
    return client.post(
        "/bookings",
        json={
            "service_id": service["id"],
            "customer_name": "Nadee",
            "customer_phone": "0771234567",
            "starts_at": starts_at,
        },
    )


def free_times(client: TestClient, service: dict, day: date) -> list[str]:
    response = client.get(f"/services/{service['id']}/free-times", params={"day": day.isoformat()})
    return response.json()["free_times"]


def test_free_times_cover_the_open_day(client, haircut, open_day):
    times = free_times(client, haircut, open_day)

    assert times[0] == at(open_day, 9)
    assert times[-1] == at(open_day, 17)
    assert len(times) == 33


def test_booking_a_free_time(client, haircut, open_day):
    response = book(client, haircut, at(open_day, 10))

    assert response.status_code == 201
    booking = response.json()
    assert booking["starts_at"] == at(open_day, 10)
    assert booking["ends_at"] == at(open_day, 11)  # the server adds the service duration
    assert booking["status"] == "booked"

    times = free_times(client, haircut, open_day)
    assert at(open_day, 10) not in times
    assert at(open_day, 9, 15) not in times  # 09:15-10:15 would overlap
    assert at(open_day, 9) in times
    assert at(open_day, 11) in times


def test_the_same_time_cannot_be_booked_twice(client, haircut, open_day):
    book(client, haircut, at(open_day, 10))

    response = book(client, haircut, at(open_day, 10))

    assert response.status_code == 409


def test_overlapping_time_is_rejected(client, haircut, open_day):
    book(client, haircut, at(open_day, 10))

    assert book(client, haircut, at(open_day, 10, 30)).status_code == 409


def test_back_to_back_bookings_are_allowed(client, haircut, open_day):
    assert book(client, haircut, at(open_day, 10)).status_code == 201
    assert book(client, haircut, at(open_day, 11)).status_code == 201


def test_times_that_are_not_free_times_are_rejected(client, haircut, open_day):
    off_grid = at(open_day, 10, 7)
    too_late = at(open_day, 17, 30)  # would end 18:30, after closing
    in_the_past = (datetime.now(COLOMBO) - timedelta(hours=1)).replace(second=0, microsecond=0).isoformat()

    for starts_at in [off_grid, too_late, in_the_past]:
        assert book(client, haircut, starts_at).status_code == 409, starts_at


def test_a_time_in_another_offset_is_the_same_moment(client, haircut, open_day):
    utc_text = datetime.combine(open_day, time(4, 30), tzinfo=UTC).isoformat()  # 10:00 in Colombo

    response = book(client, haircut, utc_text)

    assert response.status_code == 201
    assert response.json()["starts_at"] == at(open_day, 10)


def test_a_time_without_an_offset_is_rejected(client, haircut, open_day):
    response = book(client, haircut, f"{open_day.isoformat()}T10:00:00")

    assert response.status_code == 422


def test_booking_an_unknown_service_is_404(client, open_day):
    assert book(client, {"id": 999}, at(open_day, 10)).status_code == 404


def test_cancelling_frees_the_time_again(client, haircut, open_day):
    booking = book(client, haircut, at(open_day, 10)).json()

    cancelled = client.post(f"/bookings/{booking['id']}/cancel")

    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert at(open_day, 10) in free_times(client, haircut, open_day)
    assert book(client, haircut, at(open_day, 10)).status_code == 201


def test_cancelling_twice_is_fine(client, haircut, open_day):
    booking = book(client, haircut, at(open_day, 10)).json()
    client.post(f"/bookings/{booking['id']}/cancel")

    assert client.post(f"/bookings/{booking['id']}/cancel").status_code == 200


def test_list_bookings_for_a_day(client, haircut, open_day):
    book(client, haircut, at(open_day, 14))
    book(client, haircut, at(open_day, 9))
    book(client, haircut, at(open_day + timedelta(days=7), 9))

    bookings = client.get("/bookings", params={"day": open_day.isoformat()}).json()

    assert [b["starts_at"] for b in bookings] == [at(open_day, 9), at(open_day, 14)]
    assert client.get("/bookings/999").status_code == 404


def test_race_between_check_and_insert_returns_409(client, haircut, open_day, monkeypatch):
    # Pretend a second request passed the free-time check before the first one saved.
    book(client, haircut, at(open_day, 10))
    monkeypatch.setattr(
        "app.routers.bookings.find_free_times",
        lambda *args: [datetime.fromisoformat(at(open_day, 10, 30))],
    )

    response = book(client, haircut, at(open_day, 10, 30))

    assert response.status_code == 409
    assert response.json()["detail"] == "This time was just booked by someone else."


def test_database_refuses_overlapping_bookings(db: Session, open_day):
    service = Service(name="Haircut", duration_minutes=60, price=Decimal("2500.00"))
    db.add(service)
    db.commit()
    ten = datetime.combine(open_day, time(10), tzinfo=COLOMBO)

    def row(start: datetime, status: str = "booked") -> Booking:
        return Booking(
            service_id=service.id,
            customer_name="Test",
            customer_phone="0771234567",
            starts_at=start,
            ends_at=start + timedelta(hours=1),
            status=status,
        )

    db.add(row(ten - timedelta(minutes=30), status="cancelled"))  # cancelled rows don't count
    db.add(row(ten))
    db.commit()

    db.add(row(ten + timedelta(minutes=30)))
    with pytest.raises(IntegrityError) as error:
        db.commit()
    assert isinstance(error.value.orig, ExclusionViolation)
    db.rollback()

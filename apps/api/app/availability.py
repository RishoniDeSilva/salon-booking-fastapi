from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Booking, Service
from app.scheduling import free_start_times, salon_day


def find_free_times(db: Session, service: Service, day: date, settings: Settings) -> list[datetime]:
    """Loads the day's bookings and returns the free start times for `service`.

    Both GET /free-times and POST /bookings use this, so they always agree.
    """
    day_start, day_end = salon_day(day, settings)
    rows = db.execute(
        select(Booking.starts_at, Booking.ends_at).where(
            Booking.status == "booked",
            Booking.starts_at < day_end,
            Booking.ends_at > day_start,
        )
    ).all()
    busy = [(row.starts_at, row.ends_at) for row in rows]

    return free_start_times(
        day=day,
        duration=timedelta(minutes=service.duration_minutes),
        busy=busy,
        settings=settings,
        now=datetime.now(UTC),
    )

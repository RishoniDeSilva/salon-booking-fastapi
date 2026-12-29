from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.config import Settings

type Period = tuple[datetime, datetime]


def salon_day(day: date, settings: Settings) -> Period:
    """Midnight to midnight of `day` in the salon's time zone."""
    start = datetime.combine(day, time.min, tzinfo=ZoneInfo(settings.salon_timezone))
    return start, start + timedelta(days=1)


def free_start_times(
    day: date,
    duration: timedelta,
    busy: list[Period],
    settings: Settings,
    now: datetime,
) -> list[datetime]:
    """Start times on `day` where a service of `duration` fits.

    A start time is free when the whole service fits inside opening hours, it is after
    `now`, and it does not overlap any busy period. No database here, so tests can call
    it with plain values.
    """
    if day.weekday() in settings.closed_weekdays:
        return []

    tz = ZoneInfo(settings.salon_timezone)
    opens_at = datetime.combine(day, settings.opening_time, tzinfo=tz)
    closes_at = datetime.combine(day, settings.closing_time, tzinfo=tz)
    step = timedelta(minutes=settings.slot_minutes)

    free: list[datetime] = []
    start = opens_at
    while start + duration <= closes_at:
        end = start + duration
        overlaps = any(start < busy_end and busy_start < end for busy_start, busy_end in busy)
        if start > now and not overlaps:
            free.append(start)
        start += step
    return free

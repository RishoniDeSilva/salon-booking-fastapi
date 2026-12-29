from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.config import Settings
from app.scheduling import free_start_times

COLOMBO = ZoneInfo("Asia/Colombo")
MONDAY = date(2027, 1, 4)
SUNDAY = date(2027, 1, 3)
LONG_AGO = datetime(2020, 1, 1, tzinfo=UTC)
ONE_HOUR = timedelta(hours=1)

SETTINGS = Settings(
    salon_timezone="Asia/Colombo",
    opening_time=time(9, 0),
    closing_time=time(18, 0),
    closed_weekdays=[6],
    slot_minutes=15,
)


def local(hour: int, minute: int = 0) -> datetime:
    return datetime.combine(MONDAY, time(hour, minute), tzinfo=COLOMBO)


def test_empty_day_offers_every_slot_where_the_service_fits():
    times = free_start_times(MONDAY, ONE_HOUR, busy=[], settings=SETTINGS, now=LONG_AGO)

    assert times[0] == local(9, 0)
    assert times[-1] == local(17, 0)  # 17:00 + 1 hour = closing time
    assert len(times) == 33  # 09:00 to 17:00, every 15 minutes


def test_long_service_must_finish_before_closing():
    times = free_start_times(MONDAY, timedelta(hours=3), busy=[], settings=SETTINGS, now=LONG_AGO)

    assert times[-1] == local(15, 0)


def test_closed_day_has_no_free_times():
    assert free_start_times(SUNDAY, ONE_HOUR, busy=[], settings=SETTINGS, now=LONG_AGO) == []


def test_busy_period_blocks_overlaps_but_allows_back_to_back():
    busy = [(local(10), local(11))]

    times = free_start_times(MONDAY, ONE_HOUR, busy=busy, settings=SETTINGS, now=LONG_AGO)

    assert local(9, 0) in times  # ends exactly when the booking starts
    assert local(11, 0) in times  # starts exactly when the booking ends
    for blocked in [local(9, 15), local(10, 0), local(10, 45)]:
        assert blocked not in times
    assert len(times) == 33 - 7


def test_busy_period_given_in_utc_blocks_the_same_local_time():
    # 04:30-05:30 UTC is 10:00-11:00 in Colombo (UTC+05:30).
    busy = [(datetime(2027, 1, 4, 4, 30, tzinfo=UTC), datetime(2027, 1, 4, 5, 30, tzinfo=UTC))]

    times = free_start_times(MONDAY, ONE_HOUR, busy=busy, settings=SETTINGS, now=LONG_AGO)

    assert local(10, 0) not in times
    assert local(11, 0) in times


def test_times_that_already_passed_are_not_offered():
    times = free_start_times(MONDAY, ONE_HOUR, busy=[], settings=SETTINGS, now=local(12, 5))

    assert times[0] == local(12, 15)

from datetime import UTC, date, datetime

from trackerbot.utils.periods import local_today, period_bounds


def test_local_today_respects_timezone() -> None:
    now = datetime(2026, 3, 26, 22, 30, tzinfo=UTC)
    assert local_today(now, "Europe/Kiev").isoformat() == "2026-03-27"


def test_period_bounds_week_and_month() -> None:
    target = date(2026, 3, 26)
    assert period_bounds("week", target) == (date(2026, 3, 23), date(2026, 3, 29))
    assert period_bounds("month", target) == (date(2026, 3, 1), date(2026, 3, 31))

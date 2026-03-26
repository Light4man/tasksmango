from datetime import UTC, datetime

import pytest

from trackerbot.utils.periods import local_today
from trackerbot.utils.timezones import resolve_timezone, validate_timezone


def test_validate_timezone_accepts_utc_offsets() -> None:
    assert validate_timezone("UTC+2") == "UTC+2"
    assert validate_timezone("UTC -8") == "UTC-8"
    assert validate_timezone("UTC+03:30") == "UTC+03:30"


def test_resolve_timezone_for_utc_offset_changes_local_day() -> None:
    now = datetime(2026, 3, 26, 23, 30, tzinfo=UTC)
    assert local_today(now, "UTC+2").isoformat() == "2026-03-27"
    assert local_today(now, "UTC-8").isoformat() == "2026-03-26"
    assert resolve_timezone("UTC+2").tzname(None) == "UTC+2"


def test_validate_timezone_rejects_invalid_offsets() -> None:
    with pytest.raises(ValueError):
        validate_timezone("UTC+25")

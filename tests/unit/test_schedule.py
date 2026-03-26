from datetime import date

from trackerbot.utils.schedule import is_scheduled_for_date, mask_to_weekdays, weekdays_to_mask


def test_weekday_mask_roundtrip() -> None:
    mask = weekdays_to_mask({0, 2, 4})
    assert mask_to_weekdays(mask) == [0, 2, 4]


def test_is_scheduled_for_date() -> None:
    mask = weekdays_to_mask({0, 2, 4})
    assert is_scheduled_for_date(mask, date(2026, 3, 23)) is True
    assert is_scheduled_for_date(mask, date(2026, 3, 24)) is False

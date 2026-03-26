from __future__ import annotations

from datetime import date


def weekdays_to_mask(days: set[int] | list[int]) -> int:
    mask = 0
    for day in days:
        if not 0 <= day <= 6:
            raise ValueError("weekday must be between 0 and 6")
        mask |= 1 << day
    return mask


def mask_to_weekdays(mask: int) -> list[int]:
    return [day for day in range(7) if mask & (1 << day)]


def is_scheduled_for_date(weekdays_mask: int, target_date: date) -> bool:
    return bool(weekdays_mask & (1 << target_date.weekday()))


def schedule_matches(weekdays_mask: int, target_date: date, active_from: date | None = None, active_to: date | None = None) -> bool:
    if active_from and target_date < active_from:
        return False
    if active_to and target_date > active_to:
        return False
    return is_scheduled_for_date(weekdays_mask, target_date)

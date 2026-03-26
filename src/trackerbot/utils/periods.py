from __future__ import annotations

from datetime import date, datetime, timedelta

from trackerbot.utils.timezones import resolve_timezone


def local_today(now_utc: datetime, timezone: str) -> date:
    return now_utc.astimezone(resolve_timezone(timezone)).date()


def period_bounds(period: str, today: date) -> tuple[date, date]:
    if period == "day":
        return today, today
    if period == "week":
        start = today - timedelta(days=today.weekday())
        return start, start + timedelta(days=6)
    if period == "month":
        start = today.replace(day=1)
        if start.month == 12:
            next_month = start.replace(year=start.year + 1, month=1)
        else:
            next_month = start.replace(month=start.month + 1)
        return start, next_month - timedelta(days=1)
    if period == "year":
        start = today.replace(month=1, day=1)
        return start, today.replace(month=12, day=31)
    raise ValueError(f"unsupported period: {period}")


def daterange(start_date: date, end_date: date) -> list[date]:
    if end_date < start_date:
        return []
    days = (end_date - start_date).days
    return [start_date + timedelta(days=offset) for offset in range(days + 1)]

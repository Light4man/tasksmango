from __future__ import annotations

import re
from datetime import UTC, timedelta, timezone, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UTC_OFFSET_PATTERN = re.compile(r"^UTC\s*([+-])\s*(\d{1,2})(?::?(\d{2}))?$", re.IGNORECASE)


def validate_timezone(value: str) -> str:
    normalized = normalize_timezone(value)
    try:
        resolve_timezone(normalized)
    except ZoneInfoNotFoundError as error:
        raise ValueError("invalid timezone") from error
    return normalized


def normalize_timezone(value: str) -> str:
    candidate = value.strip()
    if not candidate:
        raise ValueError("invalid timezone")
    if candidate.upper() == "UTC":
        return "UTC"

    match = UTC_OFFSET_PATTERN.fullmatch(candidate)
    if match is None:
        return candidate

    sign, hour_str, minute_str = match.groups()
    hours = int(hour_str)
    minutes = int(minute_str or "0")
    if hours > 14 or minutes >= 60:
        raise ValueError("invalid timezone")
    return f"UTC{sign}{hours}" if minutes == 0 else f"UTC{sign}{hours:02d}:{minutes:02d}"


def resolve_timezone(value: str) -> tzinfo:
    if value.upper() == "UTC":
        return UTC

    match = UTC_OFFSET_PATTERN.fullmatch(value)
    if match is not None:
        sign, hour_str, minute_str = match.groups()
        hours = int(hour_str)
        minutes = int(minute_str or "0")
        delta = timedelta(hours=hours, minutes=minutes)
        if sign == "-":
            delta = -delta
        return timezone(delta, name=normalize_timezone(value))

    return ZoneInfo(value)

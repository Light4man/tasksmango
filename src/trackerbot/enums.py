from __future__ import annotations

from enum import StrEnum


class ActivityKind(StrEnum):
    HABIT = "habit"
    TASK = "task"


class CompletionStatus(StrEnum):
    DONE = "done"
    MISSED = "missed"


class Locale(StrEnum):
    RU = "ru"
    EN = "en"


class TrackMode(StrEnum):
    BINARY = "binary"
    COUNT = "count"


PERIODS = ("day", "week", "month", "year")

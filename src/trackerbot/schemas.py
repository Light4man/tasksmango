from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time

from trackerbot.enums import ActivityKind, CompletionStatus, Locale, TrackMode


@dataclass(slots=True)
class ActivityCreate:
    user_id: int
    kind: ActivityKind
    track_mode: TrackMode
    title: str
    description: str | None
    target_value: int | None
    weekdays_mask: int
    reminder_times: list[time]


@dataclass(slots=True)
class TodayItem:
    activity_id: int
    title: str
    kind: ActivityKind
    track_mode: TrackMode
    target_value: int | None
    current_value: int
    completion_status: CompletionStatus | None
    done: bool


@dataclass(slots=True)
class ReminderEvent:
    user_id: int
    telegram_id: int
    locale: Locale
    timezone: str
    activity_id: int
    title: str
    reminder_time: time
    target_date: date


@dataclass(slots=True)
class AchievementInfo:
    code: str
    title: str
    description: str
    unlocked_at: datetime | None


@dataclass(slots=True)
class StatsSummary:
    period: str
    start_date: date
    end_date: date
    activity_id: int | None
    activity_title: str | None
    track_mode: TrackMode | None
    planned: int
    completed: int
    missed: int
    completion_rate: float
    current_streak: int
    best_streak: int
    value_total: int
    value_target: int
    top_activities: list[tuple[str, int]]

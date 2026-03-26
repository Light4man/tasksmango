from __future__ import annotations

from collections import Counter
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from trackerbot.db.models import Activity
from trackerbot.enums import CompletionStatus, TrackMode
from trackerbot.schemas import StatsSummary
from trackerbot.utils.periods import daterange, local_today, period_bounds
from trackerbot.utils.schedule import schedule_matches


class StatsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def summary_for_period(
        self,
        user_id: int,
        timezone: str,
        period: str,
        now_utc: datetime | None = None,
    ) -> StatsSummary:
        now = now_utc or datetime.now(UTC)
        today = local_today(now, timezone)
        start_date, end_date = period_bounds(period, today)
        result = await self.session.execute(
            select(Activity)
            .where(and_(Activity.user_id == user_id, Activity.is_active.is_(True)))
            .options(joinedload(Activity.schedules), joinedload(Activity.completions))
        )
        activities = result.unique().scalars().all()
        planned = 0
        completed = 0
        value_total = 0
        value_target = 0
        top_counter: Counter[str] = Counter()
        completion_dates: set[date] = set()
        for activity in activities:
            relevant_dates = [
                target
                for target in daterange(start_date, end_date)
                if any(
                    schedule_matches(schedule.weekdays_mask, target, schedule.active_from, schedule.active_to)
                    for schedule in activity.schedules
                )
            ]
            planned += len(relevant_dates)
            if activity.track_mode == TrackMode.COUNT and activity.target_value:
                value_target += len(relevant_dates) * activity.target_value
            completions_by_date = {
                item.completion_date: item
                for item in activity.completions
                if start_date <= item.completion_date <= end_date
            }
            for target in relevant_dates:
                completion = completions_by_date.get(target)
                if activity.track_mode == TrackMode.COUNT and completion and completion.value_count:
                    value_total += completion.value_count
                if completion and completion.status == CompletionStatus.DONE:
                    completed += 1
                    top_counter[activity.title] += 1
                    completion_dates.add(target)
        missed = max(planned - completed, 0)
        current_streak, best_streak = calculate_streaks(completion_dates, today)
        rate = round((completed / planned) * 100, 2) if planned else 0.0
        return StatsSummary(
            period=period,
            start_date=start_date,
            end_date=end_date,
            activity_id=None,
            activity_title=None,
            track_mode=None,
            planned=planned,
            completed=completed,
            missed=missed,
            completion_rate=rate,
            current_streak=current_streak,
            best_streak=best_streak,
            value_total=value_total,
            value_target=value_target,
            top_activities=top_counter.most_common(3),
        )

    async def activity_summary_for_period(
        self,
        user_id: int,
        activity_id: int,
        timezone: str,
        period: str,
        now_utc: datetime | None = None,
    ) -> StatsSummary:
        now = now_utc or datetime.now(UTC)
        today = local_today(now, timezone)
        start_date, end_date = period_bounds(period, today)
        result = await self.session.execute(
            select(Activity)
            .where(
                and_(
                    Activity.user_id == user_id,
                    Activity.id == activity_id,
                )
            )
            .options(joinedload(Activity.schedules), joinedload(Activity.completions))
        )
        activity = result.unique().scalar_one_or_none()
        if activity is None:
            raise LookupError("activity not found")

        relevant_dates = [
            target
            for target in daterange(start_date, end_date)
            if any(
                schedule_matches(schedule.weekdays_mask, target, schedule.active_from, schedule.active_to)
                for schedule in activity.schedules
            )
        ]
        completions_by_date = {
            item.completion_date: item
            for item in activity.completions
            if start_date <= item.completion_date <= end_date
        }
        completed_dates = {
            target
            for target in relevant_dates
            if target in completions_by_date and completions_by_date[target].status == CompletionStatus.DONE
        }
        value_total = sum(
            completion.value_count or 0
            for target, completion in completions_by_date.items()
            if target in relevant_dates
        )
        value_target = len(relevant_dates) * activity.target_value if activity.track_mode == TrackMode.COUNT and activity.target_value else 0
        planned = len(relevant_dates)
        completed = len(completed_dates)
        missed = max(planned - completed, 0)
        current_streak, best_streak = calculate_streaks(completed_dates, today)
        rate = round((completed / planned) * 100, 2) if planned else 0.0
        return StatsSummary(
            period=period,
            start_date=start_date,
            end_date=end_date,
            activity_id=activity.id,
            activity_title=activity.title,
            track_mode=activity.track_mode,
            planned=planned,
            completed=completed,
            missed=missed,
            completion_rate=rate,
            current_streak=current_streak,
            best_streak=best_streak,
            value_total=value_total,
            value_target=value_target,
            top_activities=[(activity.title, completed)] if completed else [],
        )

    async def list_user_activities(self, user_id: int) -> list[tuple[int, str]]:
        result = await self.session.execute(
            select(Activity.id, Activity.title)
            .where(and_(Activity.user_id == user_id, Activity.is_active.is_(True)))
            .order_by(Activity.created_at, Activity.id)
        )
        return list(result.all())


def calculate_streaks(completion_dates: set[date], today: date) -> tuple[int, int]:
    if not completion_dates:
        return 0, 0
    ordered = sorted(completion_dates)
    best = 1
    current_run = 1
    for previous, current in zip(ordered, ordered[1:]):
        if (current - previous).days == 1:
            current_run += 1
        else:
            best = max(best, current_run)
            current_run = 1
    best = max(best, current_run)

    current = 0
    cursor = today
    while cursor in completion_dates:
        current += 1
        cursor -= timedelta(days=1)
    return current, best

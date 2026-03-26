from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from trackerbot.db.models import Activity, ActivityCompletion, User
from trackerbot.enums import CompletionStatus
from trackerbot.schemas import ReminderEvent
from trackerbot.utils.periods import daterange, local_today
from trackerbot.utils.schedule import schedule_matches
from trackerbot.utils.timezones import resolve_timezone


class ReminderService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def collect_due_reminders(self, now_utc: datetime | None = None) -> list[ReminderEvent]:
        now = now_utc or datetime.now(UTC)
        result = await self.session.execute(
            select(Activity)
            .join(User, User.id == Activity.user_id)
            .where(Activity.is_active.is_(True))
            .execution_options(populate_existing=True)
            .options(
                joinedload(Activity.user),
                joinedload(Activity.schedules),
                joinedload(Activity.reminders),
                joinedload(Activity.completions),
            )
        )
        due: list[ReminderEvent] = []
        for activity in result.unique().scalars().all():
            user = activity.user
            target_date = local_today(now, user.timezone)
            user_local_now = now.astimezone(resolve_timezone(user.timezone))
            if not any(
                schedule_matches(schedule.weekdays_mask, target_date, schedule.active_from, schedule.active_to)
                for schedule in activity.schedules
            ):
                continue
            if any(
                completion.completion_date == target_date and completion.status == CompletionStatus.DONE
                for completion in activity.completions
            ):
                continue
            for reminder in activity.reminders:
                if not reminder.is_enabled:
                    continue
                if reminder.reminder_time.hour == user_local_now.hour and reminder.reminder_time.minute == user_local_now.minute:
                    due.append(
                        ReminderEvent(
                            user_id=user.id,
                            telegram_id=user.telegram_id,
                            locale=user.locale,
                            timezone=user.timezone,
                            activity_id=activity.id,
                            title=activity.title,
                            reminder_time=reminder.reminder_time,
                            target_date=target_date,
                        )
                    )
        return due

    async def backfill_missed(self, now_utc: datetime | None = None, lookback_days: int = 30) -> int:
        now = now_utc or datetime.now(UTC)
        result = await self.session.execute(
            select(Activity)
            .join(User, User.id == Activity.user_id)
            .where(Activity.is_active.is_(True))
            .execution_options(populate_existing=True)
            .options(joinedload(Activity.user), joinedload(Activity.schedules), joinedload(Activity.completions))
        )
        created = 0
        for activity in result.unique().scalars().all():
            user_today = local_today(now, activity.user.timezone)
            created_at = activity.created_at
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=UTC)
            created_date = created_at.astimezone(resolve_timezone(activity.user.timezone)).date()
            window_start = max(user_today - timedelta(days=lookback_days), created_date)
            existing = {item.completion_date for item in activity.completions}
            for target_date in daterange(window_start, user_today - timedelta(days=1)):
                if not any(
                    schedule_matches(schedule.weekdays_mask, target_date, schedule.active_from, schedule.active_to)
                    for schedule in activity.schedules
                ):
                    continue
                if target_date in existing:
                    continue
                self.session.add(
                    ActivityCompletion(
                        activity_id=activity.id,
                        completion_date=target_date,
                        status=CompletionStatus.MISSED,
                    )
                )
                created += 1
        await self.session.flush()
        return created

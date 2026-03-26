from __future__ import annotations

from datetime import datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from trackerbot.db.models import Activity, ActivityCompletion, ActivityReminder, ActivitySchedule
from trackerbot.enums import CompletionStatus, TrackMode
from trackerbot.schemas import ActivityCreate, TodayItem
from trackerbot.utils.periods import local_today
from trackerbot.utils.schedule import schedule_matches


class ActivityService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_activity(self, payload: ActivityCreate) -> Activity:
        activity = Activity(
            user_id=payload.user_id,
            kind=payload.kind,
            track_mode=payload.track_mode,
            title=payload.title.strip(),
            description=payload.description,
            target_value=payload.target_value,
            value_count_enabled=payload.track_mode == TrackMode.COUNT,
        )
        activity.schedules.append(ActivitySchedule(weekdays_mask=payload.weekdays_mask))
        for reminder_time in payload.reminder_times:
            activity.reminders.append(ActivityReminder(reminder_time=reminder_time))
        self.session.add(activity)
        await self.session.flush()
        return activity

    async def get_user_activity(self, user_id: int, activity_id: int) -> Activity | None:
        result = await self.session.execute(
            select(Activity)
            .where(and_(Activity.id == activity_id, Activity.user_id == user_id))
            .options(joinedload(Activity.schedules), joinedload(Activity.reminders))
        )
        return result.unique().scalar_one_or_none()

    async def list_user_activities(self, user_id: int) -> list[Activity]:
        result = await self.session.execute(
            select(Activity)
            .where(Activity.user_id == user_id)
            .options(joinedload(Activity.reminders), joinedload(Activity.schedules))
            .order_by(Activity.created_at, Activity.id)
        )
        return result.unique().scalars().all()

    async def update_title(self, activity: Activity, title: str) -> Activity:
        cleaned = title.strip()
        if not cleaned:
            raise ValueError("title must not be empty")
        activity.title = cleaned
        await self.session.flush()
        return activity

    async def update_target_value(self, activity: Activity, target_value: int) -> Activity:
        if activity.track_mode != TrackMode.COUNT:
            raise ValueError("activity is not count-tracked")
        activity.target_value = target_value
        activity.value_count_enabled = True
        await self.session.flush()
        return activity

    async def delete_activity(self, activity: Activity) -> None:
        await self.session.delete(activity)
        await self.session.flush()

    async def add_reminder(self, activity: Activity, reminder_time) -> ActivityReminder:
        if any(reminder.reminder_time == reminder_time for reminder in activity.reminders):
            raise ValueError("duplicate reminder")
        reminder = ActivityReminder(activity_id=activity.id, reminder_time=reminder_time)
        self.session.add(reminder)
        await self.session.flush()
        return reminder

    async def get_user_reminder(self, user_id: int, activity_id: int, reminder_id: int) -> ActivityReminder | None:
        result = await self.session.execute(
            select(ActivityReminder)
            .join(Activity, Activity.id == ActivityReminder.activity_id)
            .where(
                and_(
                    Activity.user_id == user_id,
                    Activity.id == activity_id,
                    ActivityReminder.id == reminder_id,
                )
            )
        )
        return result.scalar_one_or_none()

    async def update_reminder_time(self, reminder: ActivityReminder, reminder_time) -> ActivityReminder:
        exists = await self.session.scalar(
            select(ActivityReminder.id).where(
                and_(
                    ActivityReminder.activity_id == reminder.activity_id,
                    ActivityReminder.reminder_time == reminder_time,
                    ActivityReminder.id != reminder.id,
                )
            )
        )
        if exists is not None:
            raise ValueError("duplicate reminder")
        reminder.reminder_time = reminder_time
        await self.session.flush()
        return reminder

    async def delete_reminder(self, reminder: ActivityReminder) -> None:
        await self.session.delete(reminder)
        await self.session.flush()

    async def list_today(self, user_id: int, timezone: str, now_utc: datetime) -> list[TodayItem]:
        today = local_today(now_utc, timezone)
        result = await self.session.execute(
            select(Activity)
            .where(and_(Activity.user_id == user_id, Activity.is_active.is_(True)))
            .options(
                joinedload(Activity.schedules),
                joinedload(Activity.completions),
            )
            .order_by(Activity.created_at, Activity.id)
        )
        items: list[TodayItem] = []
        for activity in result.unique().scalars().all():
            if not any(
                schedule_matches(schedule.weekdays_mask, today, schedule.active_from, schedule.active_to)
                for schedule in activity.schedules
            ):
                continue
            completion = next((item for item in activity.completions if item.completion_date == today), None)
            items.append(
                TodayItem(
                    activity_id=activity.id,
                    title=activity.title,
                    kind=activity.kind,
                    track_mode=activity.track_mode,
                    target_value=activity.target_value,
                    current_value=(completion.value_count or 0) if completion else 0,
                    completion_status=completion.status if completion else None,
                    done=completion is not None and completion.status == CompletionStatus.DONE,
                )
            )
        return items

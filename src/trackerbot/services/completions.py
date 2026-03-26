from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from trackerbot.db.models import Activity, ActivityCompletion
from trackerbot.enums import CompletionStatus, TrackMode
from trackerbot.utils.periods import local_today


class CompletionService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def toggle_today(
        self,
        user_id: int,
        activity_id: int,
        timezone: str,
        now_utc: datetime | None = None,
    ) -> CompletionStatus:
        now = now_utc or datetime.now(UTC)
        today = local_today(now, timezone)
        activity = await self.session.scalar(
            select(Activity).where(and_(Activity.id == activity_id, Activity.user_id == user_id))
        )
        if activity is None:
            raise LookupError("activity not found")
        if activity.track_mode == TrackMode.COUNT:
            raise ValueError("count-tracked activities do not support toggle")

        completion = await self.session.scalar(
            select(ActivityCompletion).where(
                and_(
                    ActivityCompletion.activity_id == activity_id,
                    ActivityCompletion.completion_date == today,
                )
            )
        )
        if completion is None or completion.status == CompletionStatus.MISSED:
            if completion is None:
                completion = ActivityCompletion(activity_id=activity_id, completion_date=today)
                self.session.add(completion)
            completion.status = CompletionStatus.DONE
            completion.completed_at = now
            await self.session.flush()
            return CompletionStatus.DONE

        await self.session.delete(completion)
        await self.session.flush()
        return CompletionStatus.MISSED

    async def add_value_today(
        self,
        user_id: int,
        activity_id: int,
        timezone: str,
        amount: int,
        now_utc: datetime | None = None,
    ) -> ActivityCompletion:
        if amount <= 0:
            raise ValueError("amount must be positive")

        now = now_utc or datetime.now(UTC)
        today = local_today(now, timezone)
        activity = await self.session.scalar(
            select(Activity).where(and_(Activity.id == activity_id, Activity.user_id == user_id))
        )
        if activity is None:
            raise LookupError("activity not found")
        if activity.track_mode != TrackMode.COUNT or activity.target_value is None:
            raise ValueError("activity is not count-tracked")

        completion = await self.session.scalar(
            select(ActivityCompletion).where(
                and_(
                    ActivityCompletion.activity_id == activity_id,
                    ActivityCompletion.completion_date == today,
                )
            )
        )
        if completion is None:
            completion = ActivityCompletion(
                activity_id=activity_id,
                completion_date=today,
                status=CompletionStatus.MISSED,
                value_count=0,
            )
            self.session.add(completion)

        completion.value_count = (completion.value_count or 0) + amount
        if completion.value_count >= activity.target_value:
            completion.status = CompletionStatus.DONE
            completion.completed_at = now
        else:
            completion.status = CompletionStatus.MISSED
            completion.completed_at = None
        await self.session.flush()
        return completion

    async def reset_value_today(
        self,
        user_id: int,
        activity_id: int,
        timezone: str,
        now_utc: datetime | None = None,
    ) -> None:
        now = now_utc or datetime.now(UTC)
        today = local_today(now, timezone)
        activity = await self.session.scalar(
            select(Activity).where(and_(Activity.id == activity_id, Activity.user_id == user_id))
        )
        if activity is None:
            raise LookupError("activity not found")
        if activity.track_mode != TrackMode.COUNT:
            raise ValueError("activity is not count-tracked")

        completion = await self.session.scalar(
            select(ActivityCompletion).where(
                and_(
                    ActivityCompletion.activity_id == activity_id,
                    ActivityCompletion.completion_date == today,
                )
            )
        )
        if completion is None:
            return
        await self.session.delete(completion)
        await self.session.flush()

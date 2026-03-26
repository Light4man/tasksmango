from __future__ import annotations

from datetime import UTC, date, datetime, time

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from trackerbot.db.base import Base
from trackerbot.db.models import ActivityCompletion
from trackerbot.enums import ActivityKind, CompletionStatus, Locale, TrackMode
from trackerbot.schemas import ActivityCreate
from trackerbot.services.activities import ActivityService
from trackerbot.services.achievements import AchievementService
from trackerbot.services.completions import CompletionService
from trackerbot.services.reminders import ReminderService
from trackerbot.services.stats import StatsService
from trackerbot.services.users import UserService
from trackerbot.utils.schedule import weekdays_to_mask


@pytest_asyncio.fixture
async def session() -> AsyncSession:
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_create_activity_toggle_completion_and_stats(session: AsyncSession) -> None:
    user_service = UserService(session)
    user = await user_service.ensure_user(telegram_id=1001, default_locale=Locale.RU, default_timezone="Europe/Kiev")
    activity = await ActivityService(session).create_activity(
        ActivityCreate(
            user_id=user.id,
            kind=ActivityKind.HABIT,
            track_mode=TrackMode.BINARY,
            title="Drink water",
            description=None,
            target_value=None,
            weekdays_mask=weekdays_to_mask({0, 1, 2, 3, 4, 5, 6}),
            reminder_times=[time(8, 0)],
        )
    )
    await session.commit()

    status = await CompletionService(session).toggle_today(
        user_id=user.id,
        activity_id=activity.id,
        timezone=user.timezone,
        now_utc=datetime(2026, 3, 26, 7, 0, tzinfo=UTC),
    )
    assert status == CompletionStatus.DONE

    await AchievementService(session).evaluate_for_user(user.id)
    await session.commit()

    summary = await StatsService(session).summary_for_period(
        user_id=user.id,
        timezone=user.timezone,
        period="day",
        now_utc=datetime(2026, 3, 26, 7, 0, tzinfo=UTC),
    )
    assert summary.completed == 1
    assert summary.planned == 1
    assert summary.missed == 0
    assert summary.activity_id is None
    assert summary.value_total == 0
    assert summary.value_target == 0


@pytest.mark.asyncio
async def test_reminder_service_returns_due_items_and_skips_done(session: AsyncSession) -> None:
    user = await UserService(session).ensure_user(
        telegram_id=1002,
        default_locale=Locale.EN,
        default_timezone="Europe/Kiev",
    )
    activity = await ActivityService(session).create_activity(
        ActivityCreate(
            user_id=user.id,
            kind=ActivityKind.TASK,
            track_mode=TrackMode.BINARY,
            title="Stretch",
            description=None,
            target_value=None,
            weekdays_mask=weekdays_to_mask({3}),
            reminder_times=[time(9, 0)],
        )
    )
    await session.commit()

    due = await ReminderService(session).collect_due_reminders(datetime(2026, 3, 26, 7, 0, tzinfo=UTC))
    assert [item.title for item in due] == ["Stretch"]

    session.add(
        ActivityCompletion(
            activity_id=activity.id,
            completion_date=date(2026, 3, 26),
            status=CompletionStatus.DONE,
            completed_at=datetime(2026, 3, 26, 7, 0, tzinfo=UTC),
        )
    )
    await session.commit()

    due_after_done = await ReminderService(session).collect_due_reminders(datetime(2026, 3, 26, 7, 0, tzinfo=UTC))
    assert due_after_done == []


@pytest.mark.asyncio
async def test_activity_stats_for_specific_activity(session: AsyncSession) -> None:
    user = await UserService(session).ensure_user(
        telegram_id=1010,
        default_locale=Locale.RU,
        default_timezone="Europe/Kiev",
    )
    first = await ActivityService(session).create_activity(
        ActivityCreate(
            user_id=user.id,
            kind=ActivityKind.HABIT,
            track_mode=TrackMode.BINARY,
            title="Workout",
            description=None,
            target_value=None,
            weekdays_mask=weekdays_to_mask({0, 1, 2, 3, 4, 5, 6}),
            reminder_times=[],
        )
    )
    await ActivityService(session).create_activity(
        ActivityCreate(
            user_id=user.id,
            kind=ActivityKind.TASK,
            track_mode=TrackMode.BINARY,
            title="Read",
            description=None,
            target_value=None,
            weekdays_mask=weekdays_to_mask({0, 1, 2, 3, 4, 5, 6}),
            reminder_times=[],
        )
    )
    session.add(
        ActivityCompletion(
            activity_id=first.id,
            completion_date=date(2026, 3, 26),
            status=CompletionStatus.DONE,
            completed_at=datetime(2026, 3, 26, 7, 0, tzinfo=UTC),
        )
    )
    await session.commit()

    summary = await StatsService(session).activity_summary_for_period(
        user_id=user.id,
        activity_id=first.id,
        timezone=user.timezone,
        period="day",
        now_utc=datetime(2026, 3, 26, 7, 0, tzinfo=UTC),
    )

    assert summary.activity_id == first.id
    assert summary.activity_title == "Workout"
    assert summary.completed == 1
    assert summary.planned == 1
    assert summary.value_total == 0
    assert summary.value_target == 0


@pytest.mark.asyncio
async def test_backfill_missed_creates_rows(session: AsyncSession) -> None:
    user = await UserService(session).ensure_user(
        telegram_id=1003,
        default_locale=Locale.RU,
        default_timezone="Europe/Kiev",
    )
    await ActivityService(session).create_activity(
        ActivityCreate(
            user_id=user.id,
            kind=ActivityKind.HABIT,
            track_mode=TrackMode.BINARY,
            title="Read",
            description=None,
            target_value=None,
            weekdays_mask=weekdays_to_mask({0, 1, 2, 3, 4}),
            reminder_times=[],
        )
    )
    await session.commit()

    created = await ReminderService(session).backfill_missed(datetime(2026, 3, 27, 8, 0, tzinfo=UTC), lookback_days=2)
    await session.commit()

    assert created >= 1
    rows = (await session.execute(select(ActivityCompletion).where(ActivityCompletion.status == CompletionStatus.MISSED))).scalars().all()
    assert rows


@pytest.mark.asyncio
async def test_count_habit_accumulates_and_completes(session: AsyncSession) -> None:
    user = await UserService(session).ensure_user(
        telegram_id=1011,
        default_locale=Locale.RU,
        default_timezone="Europe/Kiev",
    )
    activity = await ActivityService(session).create_activity(
        ActivityCreate(
            user_id=user.id,
            kind=ActivityKind.HABIT,
            track_mode=TrackMode.COUNT,
            title="Push-ups",
            description=None,
            target_value=10,
            weekdays_mask=weekdays_to_mask({0, 1, 2, 3, 4, 5, 6}),
            reminder_times=[],
        )
    )
    await session.commit()

    completion_service = CompletionService(session)
    for amount in (2, 3, 2, 4):
        completion = await completion_service.add_value_today(
            user_id=user.id,
            activity_id=activity.id,
            timezone=user.timezone,
            amount=amount,
            now_utc=datetime(2026, 3, 26, 7, 0, tzinfo=UTC),
        )

    await AchievementService(session).evaluate_for_user(user.id)
    await session.commit()

    assert completion.value_count == 11
    assert completion.status == CompletionStatus.DONE

    today_items = await ActivityService(session).list_today(
        user_id=user.id,
        timezone=user.timezone,
        now_utc=datetime(2026, 3, 26, 7, 0, tzinfo=UTC),
    )
    assert today_items[0].current_value == 11
    assert today_items[0].target_value == 10
    assert today_items[0].done is True

    summary = await StatsService(session).activity_summary_for_period(
        user_id=user.id,
        activity_id=activity.id,
        timezone=user.timezone,
        period="day",
        now_utc=datetime(2026, 3, 26, 7, 0, tzinfo=UTC),
    )
    assert summary.completed == 1
    assert summary.planned == 1
    assert summary.value_total == 11
    assert summary.value_target == 10


@pytest.mark.asyncio
async def test_update_activity_and_manage_reminders(session: AsyncSession) -> None:
    user = await UserService(session).ensure_user(
        telegram_id=1012,
        default_locale=Locale.RU,
        default_timezone="Europe/Kiev",
    )
    activity_service = ActivityService(session)
    activity = await activity_service.create_activity(
        ActivityCreate(
            user_id=user.id,
            kind=ActivityKind.HABIT,
            track_mode=TrackMode.COUNT,
            title="Push-ups",
            description=None,
            target_value=10,
            weekdays_mask=weekdays_to_mask({0, 1, 2, 3, 4, 5, 6}),
            reminder_times=[time(8, 0)],
        )
    )
    await session.commit()

    activity = await activity_service.get_user_activity(user.id, activity.id)
    assert activity is not None

    await activity_service.update_title(activity, "Push-ups max")
    await activity_service.update_target_value(activity, 20)
    reminder = activity.reminders[0]
    await activity_service.update_reminder_time(reminder, time(8, 30))
    second_reminder = await activity_service.add_reminder(activity, time(9, 0))
    await activity_service.delete_reminder(second_reminder)
    await session.commit()

    updated = await activity_service.get_user_activity(user.id, activity.id)
    assert updated is not None
    assert updated.title == "Push-ups max"
    assert updated.target_value == 20
    assert [item.reminder_time for item in updated.reminders] == [time(8, 30)]

    await activity_service.delete_activity(updated)
    await session.commit()
    assert await activity_service.get_user_activity(user.id, activity.id) is None

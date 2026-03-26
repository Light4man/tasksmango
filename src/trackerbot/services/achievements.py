from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from trackerbot.db.models import AchievementDefinition, Activity, ActivityCompletion, UserAchievement
from trackerbot.enums import CompletionStatus, Locale
from trackerbot.i18n import translate
from trackerbot.schemas import AchievementInfo

ACHIEVEMENT_DEFINITIONS: tuple[tuple[str, str, str], ...] = (
    ("first_done", "First step", "Complete your first activity."),
    ("streak_3", "3-day streak", "Complete activities 3 days in a row."),
    ("streak_7", "7-day streak", "Complete activities 7 days in a row."),
    ("streak_30", "30-day streak", "Complete activities 30 days in a row."),
    ("done_10", "10 completions", "Complete activities 10 times."),
    ("done_50", "50 completions", "Complete activities 50 times."),
    ("done_100", "100 completions", "Complete activities 100 times."),
)


class AchievementService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def sync_definitions(self) -> None:
        existing = set((await self.session.execute(select(AchievementDefinition.code))).scalars().all())
        for code, title, description in ACHIEVEMENT_DEFINITIONS:
            if code not in existing:
                self.session.add(AchievementDefinition(code=code, title=title, description=description))
        await self.session.flush()

    async def list_user_achievements(self, user_id: int, locale: Locale) -> list[AchievementInfo]:
        definitions = {
            row.code: row
            for row in (await self.session.execute(select(AchievementDefinition).order_by(AchievementDefinition.id))).scalars().all()
        }
        unlocked = {
            row.achievement_code: row
            for row in (await self.session.execute(select(UserAchievement).where(UserAchievement.user_id == user_id))).scalars().all()
        }
        return [
            AchievementInfo(
                code=code,
                title=translate(f"achievement_{code}_title", locale),
                description=translate(f"achievement_{code}_description", locale),
                unlocked_at=unlocked.get(code).unlocked_at if code in unlocked else None,
            )
            for code, definition in definitions.items()
        ]

    async def evaluate_for_user(self, user_id: int) -> None:
        await self.sync_definitions()
        completions = (
            await self.session.execute(
                select(ActivityCompletion.completion_date)
                .join(Activity, Activity.id == ActivityCompletion.activity_id)
                .where(
                    and_(
                        Activity.user_id == user_id,
                        ActivityCompletion.status == CompletionStatus.DONE,
                    )
                )
                .order_by(ActivityCompletion.completion_date)
            )
        ).scalars().all()
        total = len(completions)
        streak = best_streak(completions)
        to_unlock: set[str] = set()
        if total >= 1:
            to_unlock.add("first_done")
        if total >= 10:
            to_unlock.add("done_10")
        if total >= 50:
            to_unlock.add("done_50")
        if total >= 100:
            to_unlock.add("done_100")
        if streak >= 3:
            to_unlock.add("streak_3")
        if streak >= 7:
            to_unlock.add("streak_7")
        if streak >= 30:
            to_unlock.add("streak_30")

        existing = {
            row.achievement_code
            for row in (await self.session.execute(select(UserAchievement).where(UserAchievement.user_id == user_id))).scalars().all()
        }
        now = datetime.now(UTC)
        for code in sorted(to_unlock - existing):
            self.session.add(UserAchievement(user_id=user_id, achievement_code=code, unlocked_at=now))
        await self.session.flush()


def best_streak(completions: list) -> int:
    if not completions:
        return 0
    ordered = sorted(set(completions))
    best = 1
    current = 1
    for previous, current_date in zip(ordered, ordered[1:]):
        if (current_date - previous).days == 1:
            current += 1
        else:
            best = max(best, current)
            current = 1
    return max(best, current)

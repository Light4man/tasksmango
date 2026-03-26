from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from trackerbot.db.models import User
from trackerbot.enums import Locale


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        result = await self.session.execute(select(User).where(User.telegram_id == telegram_id))
        return result.scalar_one_or_none()

    async def ensure_user(
        self,
        telegram_id: int,
        default_locale: Locale,
        default_timezone: str,
    ) -> User:
        user = await self.get_by_telegram_id(telegram_id)
        if user is None:
            user = User(telegram_id=telegram_id, locale=default_locale, timezone=default_timezone)
            self.session.add(user)
            await self.session.flush()
        return user

    async def update_locale(self, user: User, locale: Locale) -> User:
        user.locale = locale
        await self.session.flush()
        return user

    async def update_timezone(self, user: User, timezone: str) -> User:
        user.timezone = timezone
        await self.session.flush()
        return user

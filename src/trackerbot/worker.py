from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from redis.asyncio import from_url as redis_from_url

from trackerbot.config import get_settings
from trackerbot.db.session import create_session_factory
from trackerbot.i18n import translate
from trackerbot.services.reminders import ReminderService


async def run_worker() -> None:
    settings = get_settings()
    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
    redis = redis_from_url(settings.redis_url, decode_responses=True)
    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    session_factory = create_session_factory(settings.database_url)
    while True:
        now = datetime.now(UTC).replace(second=0, microsecond=0)
        async with session_factory() as session:
            reminder_service = ReminderService(session)
            await reminder_service.backfill_missed(now)
            due = await reminder_service.collect_due_reminders(now)
            await session.commit()
        for event in due:
            dedupe_key = f"reminder:{event.activity_id}:{event.target_date.isoformat()}:{event.reminder_time.isoformat()}"
            if await redis.setnx(dedupe_key, "1"):
                await redis.expire(dedupe_key, 7200)
                await bot.send_message(
                    event.telegram_id,
                    translate("reminder_message", event.locale, title=event.title),
                )
        await asyncio.sleep(60)


def main() -> None:
    asyncio.run(run_worker())


if __name__ == "__main__":
    main()

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand

from trackerbot.bot.handlers import create_router
from trackerbot.config import get_settings
from trackerbot.db.session import create_session_factory


async def run_bot() -> None:
    settings = get_settings()
    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
    session_factory = create_session_factory(settings.database_url)
    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Start the bot"),
            BotCommand(command="today", description="Show today's activities"),
            BotCommand(command="stats", description="Show statistics"),
            BotCommand(command="achievements", description="Show achievements"),
            BotCommand(command="settings", description="Open settings"),
        ]
    )
    dispatcher = Dispatcher()
    dispatcher.include_router(create_router(session_factory, settings))
    await dispatcher.start_polling(bot)


def main() -> None:
    asyncio.run(run_bot())


if __name__ == "__main__":
    main()

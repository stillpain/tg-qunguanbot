from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from redis.asyncio import Redis

from app.config import settings
from app.database import init_db
from app.handlers import setup_routers
from app.middlewares import DatabaseMiddleware, ServicesMiddleware
from app.tasks import lottery_draw_scheduler


async def main() -> None:
    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is required. Copy .env.example to .env and set BOT_TOKEN.")

    await init_db()
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    bot = Bot(
        settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode(settings.bot_parse_mode)),
    )
    dp = Dispatcher()
    dp.update.middleware(DatabaseMiddleware())
    dp.update.middleware(ServicesMiddleware(redis))
    dp.include_router(setup_routers())

    scheduler = asyncio.create_task(lottery_draw_scheduler(bot, redis))
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.cancel()
        try:
            await scheduler
        except asyncio.CancelledError:
            pass
        await redis.aclose()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())

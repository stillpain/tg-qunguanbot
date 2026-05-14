from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from aiogram import Bot
from redis.asyncio import Redis
from sqlalchemy import select

from app.database import SessionLocal
from app.models import Lottery
from app.services.lottery import LotteryService
from app.services.points import PointsService

logger = logging.getLogger(__name__)


async def lottery_draw_scheduler(bot: Bot, redis: Redis, interval_seconds: int = 30) -> None:
    points = PointsService(redis)
    service = LotteryService(redis, points)
    while True:
        try:
            async with SessionLocal() as session:
                now = datetime.now(timezone.utc)
                lotteries = (
                    await session.scalars(
                        select(Lottery).where(
                            Lottery.status == "open",
                            Lottery.draw_at.is_not(None),
                            Lottery.draw_at <= now,
                        )
                    )
                ).all()
                for lottery in lotteries:
                    winners = await service.draw(session, lottery)
                    if winners:
                        await bot.send_message(
                            lottery.chat_id,
                            f"Lottery {lottery.title} has drawn. "
                            f"Winners: {', '.join(map(str, winners))}",
                        )
                    else:
                        await bot.send_message(
                            lottery.chat_id,
                            f"Lottery {lottery.title} closed with no participants.",
                        )
                await session.commit()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("lottery scheduler failed")
        await asyncio.sleep(interval_seconds)

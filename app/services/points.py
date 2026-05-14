from __future__ import annotations

from datetime import date

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app import repositories as repo


class PointsService:
    def __init__(self, redis: Redis):
        self.redis = redis

    async def sign(self, session: AsyncSession, chat_id: int, user_id: int, points: int) -> tuple[bool, int]:
        today = date.today().isoformat()
        stats = await repo.get_or_create_stats(session, chat_id, user_id)
        if stats.last_sign_date == today:
            return False, stats.points
        stats.last_sign_date = today
        stats.points += points
        await repo.add_log(session, chat_id, "points.sign", actor_id=user_id, detail=f"+{points}")
        return True, stats.points

    async def add_message_points(
        self,
        session: AsyncSession,
        chat_id: int,
        user_id: int,
        points: int,
        cooldown: int,
    ) -> bool:
        key = f"points:message:{chat_id}:{user_id}"
        if await self.redis.get(key):
            return False
        await self.redis.set(key, "1", ex=cooldown)
        stats = await repo.get_or_create_stats(session, chat_id, user_id)
        stats.message_count += 1
        stats.points += points
        await repo.add_log(session, chat_id, "points.message", actor_id=user_id, detail=f"+{points}")
        return True

    async def change(
        self,
        session: AsyncSession,
        chat_id: int,
        actor_id: int | None,
        user_id: int,
        delta: int,
        event_type: str = "points.admin",
    ) -> int:
        stats = await repo.get_or_create_stats(session, chat_id, user_id)
        stats.points += delta
        await repo.add_log(
            session,
            chat_id,
            event_type,
            actor_id=actor_id,
            target_id=user_id,
            detail=str(delta),
        )
        return stats.points

    async def consume(
        self,
        session: AsyncSession,
        chat_id: int,
        user_id: int,
        amount: int,
    ) -> bool:
        if amount <= 0:
            return True
        stats = await repo.get_or_create_stats(session, chat_id, user_id)
        if stats.points < amount:
            return False
        stats.points -= amount
        await repo.add_log(session, chat_id, "points.consume", actor_id=user_id, detail=f"-{amount}")
        return True


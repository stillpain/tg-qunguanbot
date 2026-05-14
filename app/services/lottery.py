from __future__ import annotations

import random

from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import repositories as repo
from app.models import Lottery, LotteryParticipant
from app.services.points import PointsService


class LotteryService:
    def __init__(self, redis: Redis, points: PointsService):
        self.redis = redis
        self.points = points

    async def join(
        self,
        session: AsyncSession,
        lottery: Lottery,
        user_id: int,
    ) -> tuple[bool, str]:
        stats = await repo.get_or_create_stats(session, lottery.chat_id, user_id)
        if lottery.lottery_type == "active" and stats.message_count < lottery.min_messages:
            return False, f"Not active enough. Need at least {lottery.min_messages} messages."
        if lottery.lottery_type == "invite" and stats.invite_count < lottery.min_invites:
            return False, f"Not enough invites. Need at least {lottery.min_invites} invites."
        if lottery.cost_points and not await self.points.consume(
            session, lottery.chat_id, user_id, lottery.cost_points
        ):
            return False, f"Not enough points. Need {lottery.cost_points} points."

        existing = await session.scalar(
            select(LotteryParticipant).where(
                LotteryParticipant.lottery_id == lottery.id,
                LotteryParticipant.user_id == user_id,
            )
        )
        if existing:
            return False, "You already joined this lottery."

        session.add(LotteryParticipant(lottery_id=lottery.id, user_id=user_id))
        await repo.add_log(session, lottery.chat_id, "lottery.join", actor_id=user_id, detail=lottery.title)
        return True, "Joined successfully."

    async def draw(self, session: AsyncSession, lottery: Lottery) -> list[int]:
        lock_key = f"lottery:draw:{lottery.id}"
        if not await self.redis.set(lock_key, "1", nx=True, ex=60):
            return []

        participants = (
            await session.scalars(
                select(LotteryParticipant).where(LotteryParticipant.lottery_id == lottery.id)
            )
        ).all()
        if not participants:
            lottery.status = "closed"
            return []

        winners_count = min(lottery.winners_count, len(participants))
        winners = random.sample([item.user_id for item in participants], winners_count)
        lottery.status = "closed"
        await repo.add_log(
            session,
            lottery.chat_id,
            "lottery.draw",
            detail=f"{lottery.title}: {','.join(map(str, winners))}",
        )
        return winners

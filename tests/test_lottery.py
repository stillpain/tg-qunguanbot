from __future__ import annotations

import fakeredis.aioredis

from app import repositories as repo
from app.models import Lottery
from app.services.lottery import LotteryService
from app.services.points import PointsService


async def test_points_lottery_consumes_points(session):
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    points = PointsService(redis)
    service = LotteryService(redis, points)
    await repo.upsert_user(session, 1, "alice", "Alice")
    await points.change(session, -100, None, 1, 20)
    lottery = Lottery(chat_id=-100, title="test", lottery_type="points", prize="VIP", cost_points=10)
    session.add(lottery)
    await session.flush()

    ok, reason = await service.join(session, lottery, 1)
    stats = await repo.get_or_create_stats(session, -100, 1)

    assert ok is True
    assert reason == "Joined successfully."
    assert stats.points == 10


async def test_lottery_draw_closes_once(session):
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    points = PointsService(redis)
    service = LotteryService(redis, points)
    for user_id in (1, 2, 3):
        await repo.upsert_user(session, user_id, None, str(user_id))
    lottery = Lottery(chat_id=-100, title="test", lottery_type="normal", prize="VIP", winners_count=2)
    session.add(lottery)
    await session.flush()
    for user_id in (1, 2, 3):
        ok, _ = await service.join(session, lottery, user_id)
        assert ok is True

    winners = await service.draw(session, lottery)
    second = await service.draw(session, lottery)

    assert len(winners) == 2
    assert lottery.status == "closed"
    assert second == []

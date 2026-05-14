from __future__ import annotations

import fakeredis.aioredis

from app import repositories as repo
from app.services.points import PointsService


async def test_sign_is_once_per_day(session):
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    service = PointsService(redis)
    await repo.upsert_user(session, 1, "alice", "Alice")

    first_ok, first_total = await service.sign(session, -100, 1, 5)
    second_ok, second_total = await service.sign(session, -100, 1, 5)

    assert first_ok is True
    assert first_total == 5
    assert second_ok is False
    assert second_total == 5


async def test_message_points_use_cooldown(session):
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    service = PointsService(redis)
    await repo.upsert_user(session, 1, "alice", "Alice")

    first = await service.add_message_points(session, -100, 1, 1, 60)
    second = await service.add_message_points(session, -100, 1, 1, 60)
    stats = await repo.get_or_create_stats(session, -100, 1)

    assert first is True
    assert second is False
    assert stats.points == 1
    assert stats.message_count == 1


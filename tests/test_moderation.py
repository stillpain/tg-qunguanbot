from __future__ import annotations

import fakeredis.aioredis

from app.services.moderation import ModerationService
from app.utils import matches


def test_match_modes():
    assert matches("hello", "hello", "exact")
    assert matches("ell", "hello", "contains")
    assert matches(r"h.llo", "hello", "regex")
    assert not matches("hello", "hi", "contains")


async def test_spam_window_and_repeat_detection():
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    service = ModerationService(redis)

    assert (await service.check_spam(-100, 1, "a", 10, 2, 3)).is_spam is False
    assert (await service.check_spam(-100, 1, "b", 10, 2, 3)).is_spam is False
    decision = await service.check_spam(-100, 1, "c", 10, 2, 3)

    assert decision.is_spam is True
    assert decision.reason == "messages_per_window"


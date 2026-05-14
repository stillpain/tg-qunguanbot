from __future__ import annotations

from dataclasses import dataclass

from redis.asyncio import Redis

from app.utils import matches


@dataclass(slots=True)
class SpamDecision:
    is_spam: bool
    reason: str | None = None


class ModerationService:
    def __init__(self, redis: Redis):
        self.redis = redis

    async def check_spam(
        self,
        chat_id: int,
        user_id: int,
        text: str,
        window_seconds: int,
        max_messages: int,
        repeat_max_messages: int,
    ) -> SpamDecision:
        count_key = f"spam:count:{chat_id}:{user_id}"
        count = await self.redis.incr(count_key)
        if count == 1:
            await self.redis.expire(count_key, window_seconds)
        if int(count) > max_messages:
            return SpamDecision(True, "messages_per_window")

        if text:
            repeat_key = f"spam:repeat:{chat_id}:{user_id}:{hash(text)}"
            repeat = await self.redis.incr(repeat_key)
            if repeat == 1:
                await self.redis.expire(repeat_key, window_seconds)
            if int(repeat) > repeat_max_messages:
                return SpamDecision(True, "repeat_message")

        return SpamDecision(False)

    def find_rule(self, rules, text: str):
        for rule in rules:
            if matches(rule.pattern, text, rule.match_type):
                return rule
        return None


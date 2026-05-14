from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import Select, desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    AuditLog,
    BannedWord,
    ChatConfig,
    ChatMemberStats,
    InviteLink,
    KeywordReply,
    Lottery,
    LotteryParticipant,
    User,
)


async def get_or_create_config(session: AsyncSession, chat_id: int, title: str | None = None) -> ChatConfig:
    config = await session.get(ChatConfig, chat_id)
    if config is None:
        config = ChatConfig(chat_id=chat_id, title=title)
        session.add(config)
        await session.flush()
    elif title and config.title != title:
        config.title = title
    return config


async def upsert_user(session: AsyncSession, user_id: int, username: str | None, full_name: str) -> User:
    user = await session.get(User, user_id)
    if user is None:
        user = User(id=user_id, username=username, full_name=full_name)
        session.add(user)
    else:
        user.username = username
        user.full_name = full_name
    await session.flush()
    return user


async def get_or_create_stats(session: AsyncSession, chat_id: int, user_id: int) -> ChatMemberStats:
    stmt: Select[tuple[ChatMemberStats]] = select(ChatMemberStats).where(
        ChatMemberStats.chat_id == chat_id,
        ChatMemberStats.user_id == user_id,
    )
    stats = await session.scalar(stmt)
    if stats is None:
        stats = ChatMemberStats(chat_id=chat_id, user_id=user_id)
        session.add(stats)
        await session.flush()
    return stats


async def top_points(session: AsyncSession, chat_id: int, limit: int = 10) -> Sequence[ChatMemberStats]:
    stmt = (
        select(ChatMemberStats)
        .options(selectinload(ChatMemberStats.user))
        .where(ChatMemberStats.chat_id == chat_id)
        .order_by(desc(ChatMemberStats.points), desc(ChatMemberStats.message_count))
        .limit(limit)
    )
    return (await session.scalars(stmt)).all()


async def active_lottery(session: AsyncSession, chat_id: int, keyword: str | None = None) -> Lottery | None:
    stmt = select(Lottery).where(Lottery.chat_id == chat_id, Lottery.status == "open")
    if keyword:
        stmt = stmt.where(Lottery.keyword == keyword)
    return await session.scalar(stmt.order_by(desc(Lottery.created_at)))


async def add_log(
    session: AsyncSession,
    chat_id: int,
    event_type: str,
    actor_id: int | None = None,
    target_id: int | None = None,
    detail: str | None = None,
) -> None:
    session.add(
        AuditLog(
            chat_id=chat_id,
            actor_id=actor_id,
            target_id=target_id,
            event_type=event_type,
            detail=detail,
        )
    )


async def list_keyword_replies(session: AsyncSession, chat_id: int) -> Sequence[KeywordReply]:
    return (
        await session.scalars(
            select(KeywordReply).where(KeywordReply.chat_id == chat_id, KeywordReply.enabled.is_(True))
        )
    ).all()


async def list_banned_words(session: AsyncSession, chat_id: int) -> Sequence[BannedWord]:
    return (
        await session.scalars(
            select(BannedWord).where(BannedWord.chat_id == chat_id, BannedWord.enabled.is_(True))
        )
    ).all()


async def save_invite_link(
    session: AsyncSession,
    chat_id: int,
    user_id: int,
    invite_link: str,
) -> InviteLink:
    link = InviteLink(chat_id=chat_id, user_id=user_id, invite_link=invite_link)
    session.add(link)
    await session.flush()
    return link


async def find_inviter(session: AsyncSession, chat_id: int, invite_link: str) -> InviteLink | None:
    stmt = select(InviteLink).where(
        InviteLink.chat_id == chat_id,
        InviteLink.invite_link == invite_link,
    )
    return await session.scalar(stmt)


async def lottery_participant_count(session: AsyncSession, lottery_id: int) -> int:
    rows = await session.scalars(
        select(LotteryParticipant).where(LotteryParticipant.lottery_id == lottery_id)
    )
    return len(rows.all())

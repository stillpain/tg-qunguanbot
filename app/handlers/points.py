from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app import repositories as repo
from app.handlers.common import require_admin, target_from_reply
from app.services.points import PointsService

router = Router(name="points")
POINTS_TEXT = "\u79ef\u5206"
POINTS_RANK_TEXT = "\u79ef\u5206\u6392\u540d"


@router.message(Command("start", "help"))
async def help_message(message: Message) -> None:
    await message.answer("Commands: /sign, /points, /points_rank, /link, /lottery.")


@router.message(Command("sign", "sign_in"))
async def sign(message: Message, session: AsyncSession, points_service: PointsService) -> None:
    if not message.from_user:
        return
    config = await repo.get_or_create_config(session, message.chat.id, message.chat.title)
    await repo.upsert_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)
    ok, total = await points_service.sign(session, message.chat.id, message.from_user.id, config.sign_points)
    if ok:
        await message.reply(f"Sign-in complete. +{config.sign_points} points. Total: {total}")
    else:
        await message.reply(f"You already signed in today. Total: {total}")


@router.message(Command("points"))
@router.message(F.text == POINTS_TEXT)
async def points(message: Message, bot: Bot, session: AsyncSession, points_service: PointsService) -> None:
    if not message.from_user:
        return
    args = (message.text or "").split(maxsplit=1)
    if len(args) == 2 and args[1].lstrip("-").isdigit():
        if not await require_admin(message, bot):
            return
        target_id = target_from_reply(message)
        if not target_id:
            await message.reply("Reply to the user whose points should be changed.")
            return
        total = await points_service.change(
            session,
            message.chat.id,
            message.from_user.id,
            target_id,
            int(args[1]),
        )
        await message.reply(f"Points changed. Current total: {total}")
        return

    await repo.upsert_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)
    stats = await repo.get_or_create_stats(session, message.chat.id, message.from_user.id)
    await message.reply(
        f"Points: {stats.points}\nMessages: {stats.message_count}\nInvites: {stats.invite_count}"
    )


@router.message(Command("points_rank"))
@router.message(F.text == POINTS_RANK_TEXT)
async def points_rank(message: Message, session: AsyncSession) -> None:
    rows = await repo.top_points(session, message.chat.id)
    if not rows:
        await message.reply("No points data yet.")
        return
    lines = ["Points ranking:"]
    for index, stats in enumerate(rows, start=1):
        name = stats.user.full_name if stats.user else str(stats.user_id)
        lines.append(f"{index}. {name}: {stats.points}")
    await message.reply("\n".join(lines))


@router.message(Command("link"))
async def invite_link(message: Message, bot: Bot, session: AsyncSession) -> None:
    if not message.from_user:
        return
    link = await bot.create_chat_invite_link(
        chat_id=message.chat.id,
        name=f"invite-{message.from_user.id}",
        creates_join_request=False,
    )
    await repo.save_invite_link(session, message.chat.id, message.from_user.id, link.invite_link)
    await message.reply(f"Your invite link:\n{link.invite_link}")

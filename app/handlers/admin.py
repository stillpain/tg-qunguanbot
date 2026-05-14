from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, ChatPermissions, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app import repositories as repo
from app.handlers.common import require_admin, require_admin_user, target_from_reply
from app.keyboards import admin_keyboard
from app.models import BannedWord, KeywordReply, Lottery
from app.utils import mute_until

router = Router(name="admin")


class AdminStates(StatesGroup):
    welcome = State()
    keyword = State()
    banned = State()
    spam = State()
    points = State()
    lottery = State()
    channel = State()


@router.message(Command("admin"))
async def admin_panel(message: Message, bot: Bot) -> None:
    if await require_admin(message, bot):
        await message.answer("Admin panel", reply_markup=admin_keyboard())


@router.callback_query(F.data.startswith("admin:"))
async def admin_choose(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    message = callback.message
    if not message or not callback.from_user:
        return
    if not await require_admin_user(message, bot, callback.from_user.id):
        await callback.answer()
        return
    action = callback.data.split(":", 1)[1]
    prompts = {
        "welcome": ("Send welcome text. Variables: {mention}, {chat_title}", AdminStates.welcome),
        "keyword": ("Send: keyword | reply text | contains/exact/regex", AdminStates.keyword),
        "banned": ("Send: banned word | warn/mute/kick/ban | contains/exact/regex", AdminStates.banned),
        "spam": (
            "Send: window seconds | max messages | max repeats, for example 8 | 6 | 3",
            AdminStates.spam,
        ),
        "points": (
            "Send: sign points | message points | cooldown seconds | invite points",
            AdminStates.points,
        ),
        "lottery": (
            "Send: title | prize | normal/points/active/invite | winners | keyword | "
            "max participants | draw minutes",
            AdminStates.lottery,
        ),
        "channel": (
            "Send channel username, for example @mychannel. Send off to disable.",
            AdminStates.channel,
        ),
    }
    prompt, next_state = prompts[action]
    await state.set_state(next_state)
    await callback.message.answer(prompt)
    await callback.answer()


@router.message(AdminStates.welcome)
async def set_welcome(message: Message, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    if not await require_admin(message, bot):
        return
    config = await repo.get_or_create_config(session, message.chat.id, message.chat.title)
    config.welcome_text = message.text or ""
    config.welcome_enabled = bool(config.welcome_text)
    await state.clear()
    await message.reply("Welcome text updated.")


@router.message(AdminStates.keyword)
async def add_keyword(message: Message, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    if not await require_admin(message, bot):
        return
    parts = [item.strip() for item in (message.text or "").split("|")]
    if len(parts) < 2:
        await message.reply("Invalid format: keyword | reply text | contains/exact/regex")
        return
    session.add(
        KeywordReply(
            chat_id=message.chat.id,
            pattern=parts[0],
            response_text=parts[1],
            match_type=parts[2] if len(parts) > 2 else "contains",
        )
    )
    await state.clear()
    await message.reply("Keyword reply added.")


@router.message(AdminStates.banned)
async def add_banned(message: Message, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    if not await require_admin(message, bot):
        return
    parts = [item.strip() for item in (message.text or "").split("|")]
    if len(parts) < 1:
        await message.reply("Invalid format: banned word | warn/mute/kick/ban | contains/exact/regex")
        return
    session.add(
        BannedWord(
            chat_id=message.chat.id,
            pattern=parts[0],
            action=parts[1] if len(parts) > 1 else "warn",
            match_type=parts[2] if len(parts) > 2 else "contains",
        )
    )
    await state.clear()
    await message.reply("Banned word added.")


@router.message(AdminStates.spam)
async def set_spam(message: Message, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    if not await require_admin(message, bot):
        return
    parts = [int(item.strip()) for item in (message.text or "").split("|")]
    if len(parts) != 3:
        await message.reply("Invalid format: window seconds | max messages | max repeats")
        return
    config = await repo.get_or_create_config(session, message.chat.id, message.chat.title)
    config.spam_window_seconds, config.spam_max_messages, config.repeat_max_messages = parts
    await state.clear()
    await message.reply("Anti-spam rule updated.")


@router.message(AdminStates.points)
async def set_points_rule(message: Message, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    if not await require_admin(message, bot):
        return
    parts = [int(item.strip()) for item in (message.text or "").split("|")]
    if len(parts) != 4:
        await message.reply("Invalid format: sign points | message points | cooldown seconds | invite points")
        return
    config = await repo.get_or_create_config(session, message.chat.id, message.chat.title)
    config.sign_points, config.message_points, config.message_points_cooldown, config.invite_points = parts
    await state.clear()
    await message.reply("Points rule updated.")


@router.message(AdminStates.lottery)
async def create_lottery(message: Message, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    if not await require_admin(message, bot):
        return
    parts = [item.strip() for item in (message.text or "").split("|")]
    if len(parts) < 5:
        await message.reply(
            "Invalid format: title | prize | normal/points/active/invite | winners | keyword | "
            "max participants | draw minutes"
        )
        return
    config = await repo.get_or_create_config(session, message.chat.id, message.chat.title)
    max_participants = int(parts[5]) if len(parts) > 5 and parts[5] else None
    draw_minutes = int(parts[6]) if len(parts) > 6 and parts[6] else None
    lottery = Lottery(
        chat_id=message.chat.id,
        title=parts[0],
        prize=parts[1],
        lottery_type=parts[2],
        winners_count=int(parts[3]),
        keyword=parts[4] or None,
        max_participants=max_participants,
        cost_points=10 if parts[2] == "points" else 0,
        min_messages=10 if parts[2] == "active" else 0,
        min_invites=1 if parts[2] == "invite" else 0,
        required_channel=config.check_channel,
    )
    if draw_minutes:
        from datetime import datetime, timedelta, timezone

        lottery.draw_at = datetime.now(timezone.utc) + timedelta(minutes=draw_minutes)
    session.add(lottery)
    await state.clear()
    await message.reply("Lottery created. Users can join by keyword or /lottery.")


@router.message(AdminStates.channel)
async def set_channel(message: Message, state: FSMContext, session: AsyncSession, bot: Bot) -> None:
    if not await require_admin(message, bot):
        return
    config = await repo.get_or_create_config(session, message.chat.id, message.chat.title)
    value = (message.text or "").strip()
    config.check_channel = None if value.lower() == "off" else value
    await state.clear()
    await message.reply("Channel check updated.")


@router.message(Command("del"))
async def delete_replied(message: Message, bot: Bot, session: AsyncSession) -> None:
    if not await require_admin(message, bot) or not message.reply_to_message:
        return
    await message.reply_to_message.delete()
    await repo.add_log(session, message.chat.id, "moderation.delete", actor_id=message.from_user.id)


@router.message(Command("mute"))
async def mute_user(message: Message, bot: Bot, session: AsyncSession) -> None:
    if not await require_admin(message, bot):
        return
    target_id = target_from_reply(message)
    if not target_id:
        await message.reply("Reply to the user you want to mute.")
        return
    await bot.restrict_chat_member(
        message.chat.id,
        target_id,
        permissions=ChatPermissions(can_send_messages=False),
        until_date=mute_until(60),
    )
    await repo.add_log(session, message.chat.id, "moderation.mute", message.from_user.id, target_id)
    await message.reply("Muted for 60 minutes.")


@router.message(Command("unmute"))
async def unmute_user(message: Message, bot: Bot, session: AsyncSession) -> None:
    if not await require_admin(message, bot):
        return
    target_id = target_from_reply(message)
    if not target_id:
        await message.reply("Reply to the user you want to unmute.")
        return
    await bot.restrict_chat_member(message.chat.id, target_id, permissions=ChatPermissions(can_send_messages=True))
    await repo.add_log(session, message.chat.id, "moderation.unmute", message.from_user.id, target_id)
    await message.reply("Unmuted.")


@router.message(Command("ban"))
async def ban_user(message: Message, bot: Bot, session: AsyncSession) -> None:
    if not await require_admin(message, bot):
        return
    target_id = target_from_reply(message)
    if not target_id:
        await message.reply("Reply to the user you want to ban.")
        return
    await bot.ban_chat_member(message.chat.id, target_id)
    await repo.add_log(session, message.chat.id, "moderation.ban", message.from_user.id, target_id)
    await message.reply("Banned.")


@router.message(Command("unban"))
async def unban_user(message: Message, bot: Bot, session: AsyncSession) -> None:
    if not await require_admin(message, bot):
        return
    target_id = target_from_reply(message)
    if not target_id:
        await message.reply("Reply to the user you want to unban.")
        return
    await bot.unban_chat_member(message.chat.id, target_id)
    await repo.add_log(session, message.chat.id, "moderation.unban", message.from_user.id, target_id)
    await message.reply("Unbanned.")


@router.message(Command("kick"))
async def kick_user(message: Message, bot: Bot, session: AsyncSession) -> None:
    if not await require_admin(message, bot):
        return
    target_id = target_from_reply(message)
    if not target_id:
        await message.reply("Reply to the user you want to kick.")
        return
    await bot.ban_chat_member(message.chat.id, target_id)
    await bot.unban_chat_member(message.chat.id, target_id)
    await repo.add_log(session, message.chat.id, "moderation.kick", message.from_user.id, target_id)
    await message.reply("Kicked.")

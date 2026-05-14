from __future__ import annotations

from aiogram import Bot, Router
from aiogram.types import ChatPermissions, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app import repositories as repo
from app.services.lottery import LotteryService
from app.services.moderation import ModerationService
from app.services.points import PointsService
from app.utils import matches, mention_html, mute_until, parse_buttons

router = Router(name="group")


@router.message(lambda m: bool(m.new_chat_members))
async def welcome_new_members(
    message: Message,
    bot: Bot,
    session: AsyncSession,
    points_service: PointsService,
) -> None:
    config = await repo.get_or_create_config(session, message.chat.id, message.chat.title)
    invite_link = message.invite_link.invite_link if message.invite_link else None
    inviter = await repo.find_inviter(session, message.chat.id, invite_link) if invite_link else None

    for member in message.new_chat_members or []:
        await repo.upsert_user(session, member.id, member.username, member.full_name)
        stats = await repo.get_or_create_stats(session, message.chat.id, member.id)
        if inviter and stats.joined_by_user_id is None and inviter.user_id != member.id:
            stats.joined_by_user_id = inviter.user_id
            inviter_stats = await repo.get_or_create_stats(session, message.chat.id, inviter.user_id)
            inviter_stats.invite_count += 1
            await points_service.change(
                session,
                message.chat.id,
                None,
                inviter.user_id,
                config.invite_points,
                "points.invite",
            )
        if config.welcome_enabled:
            text = config.welcome_text.format(
                mention=mention_html(member),
                chat_title=message.chat.title or "",
                user_id=member.id,
            )
            await message.answer(text)


@router.message()
async def group_message(
    message: Message,
    bot: Bot,
    session: AsyncSession,
    moderation_service: ModerationService,
    points_service: PointsService,
    lottery_service: LotteryService,
) -> None:
    if not message.from_user or message.from_user.is_bot:
        return
    text = message.text or message.caption or ""
    await repo.upsert_user(session, message.from_user.id, message.from_user.username, message.from_user.full_name)
    config = await repo.get_or_create_config(session, message.chat.id, message.chat.title)

    if config.anti_spam_enabled:
        decision = await moderation_service.check_spam(
            message.chat.id,
            message.from_user.id,
            text,
            config.spam_window_seconds,
            config.spam_max_messages,
            config.repeat_max_messages,
        )
        if decision.is_spam:
            await message.delete()
            await bot.restrict_chat_member(
                message.chat.id,
                message.from_user.id,
                permissions=ChatPermissions(can_send_messages=False),
                until_date=mute_until(10),
            )
            await repo.add_log(
                session,
                message.chat.id,
                "moderation.spam",
                actor_id=message.from_user.id,
                detail=decision.reason,
            )
            return

    if config.banned_words_enabled and text:
        rule = moderation_service.find_rule(await repo.list_banned_words(session, message.chat.id), text)
        if rule:
            await message.delete()
            stats = await repo.get_or_create_stats(session, message.chat.id, message.from_user.id)
            stats.warning_count += 1
            if rule.action == "mute":
                await bot.restrict_chat_member(
                    message.chat.id,
                    message.from_user.id,
                    permissions=ChatPermissions(can_send_messages=False),
                    until_date=mute_until(rule.mute_minutes),
                )
            elif rule.action == "kick":
                await bot.ban_chat_member(message.chat.id, message.from_user.id)
                await bot.unban_chat_member(message.chat.id, message.from_user.id)
            elif rule.action == "ban":
                await bot.ban_chat_member(message.chat.id, message.from_user.id)
            await repo.add_log(
                session,
                message.chat.id,
                "moderation.banned_word",
                actor_id=message.from_user.id,
                detail=rule.pattern,
            )
            return

    await points_service.add_message_points(
        session,
        message.chat.id,
        message.from_user.id,
        config.message_points,
        config.message_points_cooldown,
    )

    if text:
        lottery = await repo.active_lottery(session, message.chat.id, text)
        if lottery:
            if lottery.required_channel:
                try:
                    member = await bot.get_chat_member(lottery.required_channel, message.from_user.id)
                    if member.status in {"left", "kicked"}:
                        await message.reply(
                            f"Please follow {lottery.required_channel} before joining the lottery."
                        )
                        return
                except Exception:
                    await message.reply(
                        "Cannot check channel membership. Make sure the bot has channel permission."
                    )
                    return
            ok, reason = await lottery_service.join(session, lottery, message.from_user.id)
            await message.reply(reason)
            count = await repo.lottery_participant_count(session, lottery.id)
            if ok and lottery.max_participants and count >= lottery.max_participants:
                winners = await lottery_service.draw(session, lottery)
                if winners:
                    await message.answer(
                        f"Lottery {lottery.title} has drawn. Winners: {', '.join(map(str, winners))}"
                    )
            return

        for item in await repo.list_keyword_replies(session, message.chat.id):
            if matches(item.pattern, text, item.match_type):
                if item.delete_trigger:
                    await message.delete()
                markup = parse_buttons(item.buttons)
                if item.response_photo:
                    await message.answer_photo(item.response_photo, caption=item.response_text, reply_markup=markup)
                else:
                    await message.answer(item.response_text or "", reply_markup=markup)
                return

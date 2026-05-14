from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app import repositories as repo
from app.keyboards import lottery_keyboard
from app.models import Lottery
from app.services.lottery import LotteryService

router = Router(name="lottery")


async def channel_ok(bot: Bot, channel: str | None, user_id: int) -> tuple[bool, str | None]:
    if not channel:
        return True, None
    try:
        member = await bot.get_chat_member(channel, user_id)
    except Exception:
        return False, "Cannot check channel membership. Make sure the bot has channel permission."
    if member.status in {"left", "kicked"}:
        return False, f"Please follow {channel} before joining."
    return True, None


@router.message(Command("lottery"))
async def show_lottery(message: Message, session: AsyncSession) -> None:
    lottery = await repo.active_lottery(session, message.chat.id)
    if not lottery:
        await message.reply("No active lottery.")
        return
    text = (
        f"Lottery: {lottery.title}\nPrize: {lottery.prize}\nType: {lottery.lottery_type}\n"
        f"Winners: {lottery.winners_count}"
    )
    await message.reply(text, reply_markup=lottery_keyboard(lottery.id))


@router.callback_query(F.data.startswith("lottery:join:"))
async def join_lottery(
    callback: CallbackQuery,
    bot: Bot,
    session: AsyncSession,
    lottery_service: LotteryService,
) -> None:
    lottery_id = int(callback.data.rsplit(":", 1)[1])
    lottery = await session.get(Lottery, lottery_id)
    if not lottery or lottery.status != "open":
        await callback.answer("Lottery does not exist or already ended.", show_alert=True)
        return
    ok, reason = await channel_ok(bot, lottery.required_channel, callback.from_user.id)
    if not ok:
        await callback.answer(reason, show_alert=True)
        return
    ok, reason = await lottery_service.join(session, lottery, callback.from_user.id)
    await callback.answer(reason, show_alert=not ok)

    count = await repo.lottery_participant_count(session, lottery.id)
    if lottery.max_participants and count >= lottery.max_participants:
        winners = await lottery_service.draw(session, lottery)
        if winners and callback.message:
            await callback.message.answer(
                f"Lottery {lottery.title} has drawn. Winners: {', '.join(map(str, winners))}"
            )

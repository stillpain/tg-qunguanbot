from __future__ import annotations

from aiogram import Bot
from aiogram.types import ChatMemberAdministrator, ChatMemberOwner, Message


async def is_admin(bot: Bot, chat_id: int, user_id: int) -> bool:
    member = await bot.get_chat_member(chat_id, user_id)
    return isinstance(member, (ChatMemberAdministrator, ChatMemberOwner))


async def require_admin_user(message: Message, bot: Bot, user_id: int) -> bool:
    if not await is_admin(bot, message.chat.id, user_id):
        await message.reply("Admin permission is required.")
        return False
    return True


async def require_admin(message: Message, bot: Bot) -> bool:
    if not message.from_user or not await is_admin(bot, message.chat.id, message.from_user.id):
        await message.reply("Admin permission is required.")
        return False
    return True


def target_from_reply(message: Message) -> int | None:
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user.id
    return None

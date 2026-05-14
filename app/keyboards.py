from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def admin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Welcome", callback_data="admin:welcome"),
                InlineKeyboardButton(text="Keywords", callback_data="admin:keyword"),
            ],
            [
                InlineKeyboardButton(text="Banned words", callback_data="admin:banned"),
                InlineKeyboardButton(text="Anti-spam", callback_data="admin:spam"),
            ],
            [
                InlineKeyboardButton(text="Points", callback_data="admin:points"),
                InlineKeyboardButton(text="Lottery", callback_data="admin:lottery"),
            ],
            [InlineKeyboardButton(text="Channel check", callback_data="admin:channel")],
        ]
    )


def lottery_keyboard(lottery_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Join lottery", callback_data=f"lottery:join:{lottery_id}")]
        ]
    )

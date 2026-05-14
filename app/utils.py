from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, User


def matches(pattern: str, text: str, match_type: str = "contains") -> bool:
    if not text:
        return False
    if match_type == "exact":
        return text.strip() == pattern
    if match_type == "regex":
        return re.search(pattern, text, flags=re.IGNORECASE) is not None
    return pattern.lower() in text.lower()


def mention_html(user: User) -> str:
    name = user.full_name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<a href="tg://user?id={user.id}">{name}</a>'


def parse_buttons(raw: str | None) -> InlineKeyboardMarkup | None:
    if not raw:
        return None
    rows: list[list[InlineKeyboardButton]] = []
    for line in raw.splitlines():
        buttons: list[InlineKeyboardButton] = []
        for chunk in line.split("|"):
            if "-" not in chunk:
                continue
            text, url = chunk.split("-", 1)
            buttons.append(InlineKeyboardButton(text=text.strip(), url=url.strip()))
        if buttons:
            rows.append(buttons)
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


def mute_until(minutes: int) -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)


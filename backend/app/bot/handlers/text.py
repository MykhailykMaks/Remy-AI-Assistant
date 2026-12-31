"""Telegram text messages."""

from aiogram import F, Router
from aiogram.types import Message

from app.bot.handlers.request import PROFILE_ERROR, reply_to_request

router = Router(name="text")


@router.message(F.text & ~F.text.startswith("/"))
async def handle_text(message: Message, user: dict | None) -> None:
    if not user:
        await message.answer(PROFILE_ERROR, parse_mode=None)
        return

    await reply_to_request(message, user, message.text)

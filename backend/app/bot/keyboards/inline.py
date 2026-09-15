"""Инлайн-клавиатуры и кнопки для бота."""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

from app.core.config import settings


def _is_valid_url(url: str) -> bool:
    """Повертає True тільки якщо URL є валідним https посиланням."""
    return bool(url) and url.strip().startswith("https://")


def get_start_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура приветствия: кнопка открытия Mini App."""
    buttons = []

    if _is_valid_url(settings.MINI_APP_URL):
        buttons.append(
            [
                InlineKeyboardButton(
                    text="🚀 Відкрити Remy App",
                    web_app=WebAppInfo(url=settings.MINI_APP_URL.strip()),
                )
            ]
        )



    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_limit_warning_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура при превышении лимита."""
    buttons = []

    if settings.MINI_APP_URL:
        buttons.append(
            [
                InlineKeyboardButton(
                    text="⭐ Отримати Premium",
                    web_app=WebAppInfo(url=f"{settings.MINI_APP_URL}?tab=premium"),
                )
            ]
        )

    return InlineKeyboardMarkup(inline_keyboard=buttons)

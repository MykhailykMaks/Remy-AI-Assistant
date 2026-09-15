"""
UserMiddleware — авто-регистрация + прокидывание объекта user в хэндлеры.

При каждом update:
1. Достаём telegram_id из Message / CallbackQuery
2. Ищем юзера в БД. Нет — создаём с дефолтными лимитами и персонажем "Кент"
3. Прокидываем `user` dict в data["user"] для хэндлеров
"""
import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject, Update

from app.services.user_service import UserService

logger = logging.getLogger(__name__)


class UserMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        telegram_user = None

        if isinstance(event, Message) and event.from_user:
            telegram_user = event.from_user
        elif isinstance(event, CallbackQuery) and event.from_user:
            telegram_user = event.from_user

        if telegram_user:
            try:
                user = await UserService.get_or_create(
                    telegram_id=telegram_user.id,
                    username=telegram_user.username,
                    full_name=telegram_user.full_name,
                )
                data["user"] = user
                data["user_id"] = user["id"]
            except Exception as exc:
                logger.error("UserMiddleware error for tg_id=%s: %s", telegram_user.id, exc)
                data["user"] = None
                data["user_id"] = None
        else:
            data["user"] = None
            data["user_id"] = None

        return await handler(event, data)

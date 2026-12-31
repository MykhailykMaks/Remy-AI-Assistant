"""
Telegram Mini App authentication — валидация initData.

Telegram отправляет initData как строку в WebApp.initData.
Мы проверяем HMAC-SHA256 подпись, чтобы убедиться что данные пришли от Telegram.

Документация: https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
"""
import hashlib
import hmac
import json
import logging
import time
import urllib.parse

from fastapi import Depends, HTTPException, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings
from app.core import database as db

logger = logging.getLogger(__name__)
security = HTTPBearer()
INIT_DATA_MAX_AGE = 3600


def _parse_init_data(init_data: str) -> dict:
    """Разобрать строку initData в словарь."""
    params = urllib.parse.parse_qs(init_data, keep_blank_values=True)
    return {k: v[0] for k, v in params.items()}


def _validate_init_data(init_data: str) -> bool:
    """
    Проверить подпись initData через HMAC-SHA256.
    Returns True если данные валидны.
    """
    try:
        parsed = _parse_init_data(init_data)
        received_hash = parsed.pop("hash", None)

        if not received_hash:
            return False

        # Строим строку для проверки: ключи отсортированы
        data_check_string = "\n".join(
            f"{k}={v}" for k, v in sorted(parsed.items())
        )

        # HMAC-SHA256 ключ: HMAC-SHA256("WebAppData", bot_token)
        secret_key = hmac.new(
            b"WebAppData",
            settings.TELEGRAM_BOT_TOKEN.encode(),
            hashlib.sha256,
        ).digest()

        # Вычислить ожидаемый hash
        expected_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_hash, received_hash):
            return False
        issued_at = int(parsed.get("auth_date", "0"))
        return -60 <= time.time() - issued_at <= INIT_DATA_MAX_AGE

    except Exception as exc:
        logger.warning("initData validation error: %s", exc)
        return False


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """
    FastAPI dependency — валидировать initData и вернуть объект пользователя.

    Использование:
        @router.get("/me")
        async def me(user: dict = Depends(get_current_user)): ...
    """
    init_data = credentials.credentials

    # В dev режиме пропускаем валидацию для удобства тестирования
    if not settings.is_production and init_data.startswith("dev:"):
        telegram_id = int(init_data.replace("dev:", ""))
        user = await _get_or_create_dev_user(telegram_id)
        return user

    if not _validate_init_data(init_data):
        raise HTTPException(status_code=401, detail="Invalid Telegram initData")

    parsed = _parse_init_data(init_data)
    user_json = parsed.get("user")

    if not user_json:
        raise HTTPException(status_code=401, detail="No user data in initData")

    try:
        tg_user = json.loads(user_json)
    except json.JSONDecodeError:
        raise HTTPException(status_code=401, detail="Malformed user data")

    from app.services.user_service import UserService

    user = await UserService.get_or_create(
        telegram_id=tg_user["id"],
        username=tg_user.get("username"),
        full_name=(tg_user.get("first_name", "") + " " + tg_user.get("last_name", "")).strip(),
    )

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


async def _get_or_create_dev_user(telegram_id: int) -> dict:
    """Dev-only: получить или создать юзера без валидации подписи."""
    from app.services.user_service import UserService
    return await UserService.get_or_create(telegram_id=telegram_id, username="dev")

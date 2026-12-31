"""
UserService — бизнес-логика пользователей и лимитов.
Все запросы к БД через asyncpg helpers.
"""
import json
import logging
import random
import string
from datetime import datetime, timezone, timedelta

from app.core import database as db

logger = logging.getLogger(__name__)

# Дефолтные лимиты по тарифам
_PLAN_LIMITS = {
    "free":    {"mini": 50,  "smart": 5},
    "premium": {"mini": 200, "smart": 30},
    "byok":    {"mini": 9999, "smart": 9999},
}


class UserService:
    @staticmethod
    async def get_or_create(
        telegram_id: int,
        username: str | None = None,
        full_name: str | None = None,
    ) -> dict:
        """
        Найти пользователя по telegram_id или создать нового.
        Возвращает dict с данными юзера включая character_system_prompt.
        """
        # Попробуем найти существующего
        row = await db.fetchrow(
            """
            SELECT
                u.*,
                c.name AS character_name,
                c.system_prompt AS character_system_prompt,
                c.voice_id AS character_voice_id
            FROM users u
            LEFT JOIN characters c ON c.id = u.selected_character_id
            WHERE u.telegram_id = $1
            """,
            telegram_id,
        )

        if row:
            user = dict(row)
            # Обновим username/full_name если изменились
            if (username and user.get("username") != username) or \
               (full_name and user.get("full_name") != full_name):
                await db.execute(
                    "UPDATE users SET username=$1, full_name=$2 WHERE id=$3",
                    username, full_name, user["id"],
                )
            return user

        # Создаём нового юзера
        # Получаем дефолтного персонажа "Кент"
        kent = await db.fetchrow(
            "SELECT id FROM characters WHERE slug = 'kent' LIMIT 1"
        )
        kent_id = kent["id"] if kent else None

        referral_code = _generate_referral_code()
        limits = _PLAN_LIMITS["free"]

        mini_limits = {
            "daily_limit": limits["mini"],
            "used_today": 0,
            "reset_at": _next_midnight_iso(),
        }
        smart_limits = {
            "daily_limit": limits["smart"],
            "used_today": 0,
            "reset_at": _next_midnight_iso(),
        }

        new_row = await db.fetchrow(
            """
            INSERT INTO users (
                telegram_id, username, full_name,
                plan, selected_character_id,
                mini_limits, smart_limits, referral_code
            )
            VALUES ($1, $2, $3, 'free', $4, $5::jsonb, $6::jsonb, $7)
            RETURNING *
            """,
            telegram_id, username, full_name,
            kent_id,
            mini_limits,
            smart_limits,
            referral_code,
        )

        user = dict(new_row)
        user["character_name"] = "Кент"
        user["character_system_prompt"] = None  # Загружается отдельно в middleware если нужно
        user["character_voice_id"] = "onyx"

        logger.info("New user created: id=%s tg_id=%s", user["id"], telegram_id)
        return user

    @staticmethod
    async def get_by_id(user_id: str) -> dict | None:
        row = await db.fetchrow(
            """
            SELECT u.*, c.name AS character_name,
                   c.system_prompt AS character_system_prompt,
                   c.voice_id AS character_voice_id
            FROM users u
            LEFT JOIN characters c ON c.id = u.selected_character_id
            WHERE u.id = $1
            """,
            user_id,
        )
        return dict(row) if row else None

    @staticmethod
    async def update(user_id: str, **fields) -> dict | None:
        """Обновить поля юзера динамически."""
        if not fields:
            return await UserService.get_by_id(user_id)

        set_parts = []
        values = []
        for i, (key, val) in enumerate(fields.items(), start=1):
            set_parts.append(f"{key} = ${i}")
            values.append(val)

        values.append(user_id)
        query = f"UPDATE users SET {', '.join(set_parts)} WHERE id = ${len(values)} RETURNING *"

        row = await db.fetchrow(query, *values)
        return dict(row) if row else None

    @staticmethod
    async def check_and_decrement_limit(
        user_id: str, limit_type: str = "mini"
    ) -> bool:
        """
        Проверить лимит и декрементировать при наличии.

        Returns:
            True если запрос разрешён, False если лимит исчерпан
        """
        col = "mini_limits" if limit_type == "mini" else "smart_limits"

        row = await db.fetchrow(
            f"SELECT {col}, plan FROM users WHERE id = $1 FOR UPDATE",
            user_id,
        )
        if not row:
            return False

        plan = row["plan"]
        limits = row[col]
        if isinstance(limits, str):
            limits = json.loads(limits)

        # BYOK — без лимитов
        if plan == "byok":
            return True

        # Проверяем и сбрасываем ежедневный лимит если нужно
        limits = _maybe_reset_limits(limits, plan, limit_type)

        if limits["used_today"] >= limits["daily_limit"]:
            return False

        limits["used_today"] += 1
        await db.execute(
            f"UPDATE users SET {col} = $1::jsonb WHERE id = $2",
            limits,
            user_id,
        )
        return True

    @staticmethod
    async def consume_voice_attempt(user_id: str) -> bool:
        """Reserve one paid transcription attempt without changing the neuron balance."""
        async with (await db.get_pool()).acquire() as conn, conn.transaction():
            row = await conn.fetchrow(
                "SELECT mini_limits, plan, COALESCE(byok_key, '') <> '' AS has_own_key "
                "FROM users WHERE id = $1 FOR UPDATE",
                user_id,
            )
            if row is None:
                return False

            plan = row["plan"]
            if plan == "byok":
                if row["has_own_key"]:
                    return True
                plan = "free"

            limits = row["mini_limits"]
            if isinstance(limits, str):
                limits = json.loads(limits)

            today = datetime.now(timezone.utc).date().isoformat()
            voice_usage = limits.get("voice_transcriptions", {})
            used_today = voice_usage.get("count", 0) if voice_usage.get("utc_date") == today else 0
            if used_today >= _PLAN_LIMITS.get(plan, _PLAN_LIMITS["free"])["mini"]:
                return False

            limits["voice_transcriptions"] = {"utc_date": today, "count": used_today + 1}
            await conn.execute("UPDATE users SET mini_limits = $1 WHERE id = $2", limits, user_id)
        return True

    @staticmethod
    async def get_all_characters() -> list[dict]:
        rows = await db.fetch(
            "SELECT id, name, slug, voice_id FROM characters WHERE is_active = TRUE ORDER BY name"
        )
        return [dict(r) for r in rows]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _generate_referral_code(length: int = 8) -> str:
    chars = string.ascii_uppercase + string.digits
    return "REMY" + "".join(random.choices(chars, k=length - 4))


def _next_midnight_iso() -> str:
    now = datetime.now(tz=timezone(timedelta(hours=3)))  # UTC+3 Kyiv
    midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight.isoformat()


def _maybe_reset_limits(limits: dict, plan: str, limit_type: str) -> dict:
    """Сбросить used_today если прошла дата reset_at."""
    reset_at_str = limits.get("reset_at")
    if not reset_at_str:
        return limits

    try:
        reset_at = datetime.fromisoformat(reset_at_str)
        now = datetime.now(tz=timezone.utc)
        if now >= reset_at:
            plan_limits = _PLAN_LIMITS.get(plan, _PLAN_LIMITS["free"])
            col_key = "mini" if limit_type == "mini" else "smart"
            limits["used_today"] = 0
            limits["daily_limit"] = plan_limits[col_key]
            limits["reset_at"] = _next_midnight_iso()
    except (ValueError, TypeError):
        pass

    return limits

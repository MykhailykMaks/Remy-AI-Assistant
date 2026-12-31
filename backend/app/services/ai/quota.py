"""Durable, per-organization Chat Completions budget for Remy's system key."""
import json
import logging
from dataclasses import dataclass
from datetime import date

from app.core import database as db
from app.core import openai_config as config
from app.core.config import settings

logger = logging.getLogger(__name__)


class ProviderError(RuntimeError):
    """Only safe, user-facing messages may be passed to this exception."""

    status = 503


class QuotaExceeded(ProviderError):
    status = 429

    def __init__(self):
        super().__init__("Недостатньо денного ліміту AI для запиту. Ліміт оновиться о 00:00 UTC.")


class RateLimited(ProviderError):
    status = 429


@dataclass(frozen=True)
class Reservation:
    day: date
    tier: str
    amount: int


def estimate(payload: dict) -> int:
    # Text only. UTF-8 byte count deliberately overestimates ordinary BPE input.
    # Include history, function definitions, arguments, tool results and framing.
    size = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    framing = 256 + 16 * len(payload["messages"]) + 64 * len(payload.get("tools", []))
    return size + framing + payload["max_completion_tokens"]


async def reserve(model: str, amount: int, api_key: str) -> tuple[str, Reservation | None]:
    if model not in config.MODEL_TIERS or amount <= 0:
        raise ProviderError("Некоректні налаштування моделі.")
    if api_key != settings.OPENAI_API_KEY:  # Independent BYOK billing.
        return model, None

    candidates = [model]
    if config.MODEL_TIERS[model] == "senior":
        candidates.append(config.JUNIOR_MODEL)

    for candidate in candidates:
        tier = config.MODEL_TIERS[candidate]
        try:
            # Each statement commits before HTTP. PostgreSQL checks the conflict
            # predicate against the latest locked row, even for concurrent workers.
            day = await db.fetchval(
                """
                INSERT INTO openai_daily_usage AS u (day_utc, tier, reserved_tokens)
                SELECT (statement_timestamp() AT TIME ZONE 'UTC')::date, $1, $2::bigint
                WHERE $2::bigint <= $3::bigint
                ON CONFLICT (day_utc, tier) DO UPDATE
                  SET reserved_tokens = u.reserved_tokens + EXCLUDED.reserved_tokens
                  WHERE u.used_tokens + u.reserved_tokens + EXCLUDED.reserved_tokens <= $3
                RETURNING day_utc
                """,
                tier, amount, config.token_limit(tier),
            )
        except Exception:
            logger.error("Cannot reserve OpenAI quota. Check database and migration 003")
            raise ProviderError("Не вдалося перевірити ліміт AI. Спробуй пізніше.") from None
        if day is not None:
            return candidate, Reservation(day, tier, amount)
    raise QuotaExceeded()


async def settle(hold: Reservation | None, total: int) -> None:
    if hold is None:
        return
    if total > hold.amount:
        logger.error("OpenAI usage exceeded estimate for %s", hold.tier)
    try:
        status = await db.execute(
            """
            UPDATE openai_daily_usage
               SET reserved_tokens = reserved_tokens - $3, used_tokens = used_tokens + $4
             WHERE day_utc = $1 AND tier = $2
            """,
            hold.day, hold.tier, hold.amount, total,
        )
        if status != "UPDATE 1":
            logger.error("OpenAI reservation missing during settlement")
    except Exception:
        # Never retry an ambiguous commit or send another request to recover it.
        logger.error("Could not reconcile OpenAI usage for %s", hold.tier)


async def check_audio(api_key: str) -> None:
    """Audio is separately billed. Stop even audio when both chat budgets run out."""
    if api_key != settings.OPENAI_API_KEY:
        return
    if not settings.OPENAI_PAID_AUDIO:
        raise ProviderError("Голосові функції вимкнено. Напиши повідомлення.")
    try:
        rows = await db.fetch(
            """SELECT tier, used_tokens + reserved_tokens AS spent FROM openai_daily_usage
               WHERE day_utc = (statement_timestamp() AT TIME ZONE 'UTC')::date"""
        )
    except Exception:
        raise ProviderError("Не вдалося перевірити ліміт AI. Спробуй пізніше.") from None
    spent = {row["tier"]: row["spent"] for row in rows}
    if all(config.token_limit(t) - spent.get(t, 0) <= config.CHAT.max_completion_tokens
           for t in ("senior", "junior")):
        raise QuotaExceeded()

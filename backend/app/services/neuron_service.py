"""
neuron_service.py — Управління балансом "Нейронів" (внутрішня валюта).

Вартість запитів:
  SIMPLE      (Mini, без tools)          → 1 Нейрон
  TOOL_USE    (Mini + tools: погода etc) → 5 Нейронів
  COMPLEX     (senior, аналітика)               → 25 Нейронів
  TTS_ADDON   (голосова озвучка відповіді)      → +10 Нейронів

Денний бонус по тарифу (нараховується при першому запиті дня):
  free    → 100 нейронів/день
  plus    → 500 нейронів/день
  pro     → 2000 нейронів/день
  byok    → необмежено (перевірки не потрібні)
"""

import logging
from datetime import datetime, timezone, timedelta

from app.core import database as db

logger = logging.getLogger(__name__)

# Вартість запиту в нейронах по типу складності
NEURON_COST = {
    "simple":   1,
    "tool_use": 5,
    "complex":  25,
    "tts":      10,  # Додатково до базової вартості
}

# Денний бонус по тарифу
DAILY_BONUS = {
    "free":    100,
    "plus":    500,
    "pro":     2000,
    "byok":    0,     # BYOK — без лімітів, перевірки не потрібні
}

# Мінімальний баланс для кожного типу запиту (щоб відповісти "недостатньо нейронів")
MIN_REQUIRED = {
    "simple":   1,
    "tool_use": 5,
    "complex":  25,
}


class NeuronService:

    @staticmethod
    async def get_balance(user_id: str) -> int:
        """Отримати поточний баланс нейронів."""
        row = await db.fetchrow(
            "SELECT neuron_balance, plan FROM users WHERE id = $1",
            user_id,
        )
        if not row:
            return 0
        if row["plan"] == "byok":
            return 999999
        return row["neuron_balance"]

    @staticmethod
    def bonus_due(user: dict) -> bool:
        reset_at = user.get("neuron_reset_at")
        return user.get("plan") != "byok" and (
            reset_at is None or reset_at <= datetime.now(tz=timezone.utc)
        )

    @staticmethod
    async def apply_daily_bonus_if_needed(user_id: str) -> int:
        """
        Нарахувати денний бонус якщо з моменту останнього нарахування
        пройшло більше 24 годин. Повертає поточний баланс після нарахування.
        """
        row = await db.fetchrow(
            "SELECT neuron_balance, neuron_reset_at, plan FROM users WHERE id = $1",
            user_id,
        )
        if not row:
            return 0

        plan = row["plan"]
        if plan == "byok":
            return 999999

        now = datetime.now(tz=timezone.utc)
        reset_at = row["neuron_reset_at"]

        # Нараховуємо бонус якщо ще не нараховували сьогодні
        needs_bonus = (reset_at is None) or (now >= reset_at)
        if not needs_bonus:
            return row["neuron_balance"]

        bonus = DAILY_BONUS.get(plan, DAILY_BONUS["free"])
        next_reset = (now + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        updated = await db.fetchrow(
            """
            UPDATE users
            SET
                neuron_balance    = GREATEST(neuron_balance, 0) + $1,
                neuron_daily_bonus = $1,
                neuron_reset_at   = $2
            WHERE id = $3 AND (neuron_reset_at IS NULL OR neuron_reset_at <= NOW())
            RETURNING neuron_balance
            """,
            bonus, next_reset, user_id,
        )
        if updated is None:
            return await NeuronService.get_balance(user_id)
        new_balance = updated["neuron_balance"]
        logger.info(
            "Daily bonus applied: user=%s plan=%s bonus=%d new_balance=%d",
            user_id, plan, bonus, new_balance,
        )
        return new_balance

    @staticmethod
    async def can_afford(user_id: str, complexity: str) -> bool:
        """
        Перевірити чи вистачає нейронів для запиту вказаної складності.
        Для BYOK — завжди True.
        """
        row = await db.fetchrow(
            "SELECT neuron_balance, plan FROM users WHERE id = $1",
            user_id,
        )
        if not row:
            return False
        if row["plan"] == "byok":
            return True

        required = MIN_REQUIRED.get(complexity, 1)
        return row["neuron_balance"] >= required

    @staticmethod
    async def spend(user_id: str, complexity: str, with_tts: bool = False) -> int:
        """
        Списати нейрони за запит. Повертає кількість списаних нейронів.
        Якщо баланс недостатній — списуємо до 0 але не в мінус.
        """
        cost = NEURON_COST.get(complexity, 1)
        if with_tts:
            cost += NEURON_COST["tts"]

        changed = await db.execute(
            """
            UPDATE users
            SET neuron_balance = GREATEST(0, neuron_balance - $1)
            WHERE id = $2 AND plan <> 'byok'
            """,
            cost, user_id,
        )
        if changed != "UPDATE 1":
            return 0
        logger.info(
            "Neurons spent: user=%s complexity=%s tts=%s cost=%d",
            user_id, complexity, with_tts, cost,
        )
        return cost

    @staticmethod
    def get_low_balance_message(complexity: str, balance: int) -> str:
        """Повідомлення юзеру якщо нейронів не вистачає."""
        required = MIN_REQUIRED.get(complexity, 1)
        if complexity == "complex":
            return (
                f"⚡ На цей глибокий аналіз потрібно {required} нейронів, "
                f"а в тебе зараз {balance}. Поповни баланс або почекай "
                f"до наступного дня — нейрони поновляться автоматично 🔋"
            )
        return (
            f"⚡ Нейрони вичерпано ({balance} з {required} потрібних). "
            f"Вони поновляться завтра або можна придбати додатковий пакет."
        )

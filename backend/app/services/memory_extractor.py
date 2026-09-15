"""
memory_extractor.py — Витягування довгострокової пам'яті ("підкірки") юзера.

Логіка:
- Після кожного повідомлення юзера аналізуємо чи є особисті факти
- Факти зберігаються в users.user_memory (JSONB) під ключами категорій
- Доступно тільки для Plus / Pro юзерів

Категорії пам'яті:
  name      - як звуть юзера (якщо назвав себе)
  work      - робота, посада, сфера діяльності
  location  - місто, район де живе
  family    - родина (є дружина/чоловік, діти, батьки)
  hobbies   - хобі, захоплення
  friends   - друзі яких згадував
  prefs     - вподобання (люблю/не люблю щось)
  goals     - цілі, плани на майбутнє
"""

import json
import logging
import re

import httpx

from app.core.config import settings
from app.core import database as db

logger = logging.getLogger(__name__)

_CHAT_URL = "https://api.openai.com/v1/chat/completions"

# Плани у яких є довгострокова пам'ять
_MEMORY_PLANS = {"plus", "pro", "premium", "byok"}

_EXTRACTION_PROMPT = """Ти — система аналізу тексту. Твоя задача: знайти особисті факти про юзера у його повідомленні.

Факти мають бути ЯВНИМИ (юзер прямо говорить про себе), не надуманими.

Відповідай ТІЛЬКИ у форматі JSON. Якщо фактів немає — поверни пустий об'єкт {}.

Категорії для пошуку:
- "name": як звуть юзера (якщо назвав себе)
- "work": робота, посада, сфера
- "location": місто або район де живе
- "family": родина (є дружина/чоловік, діти тощо)
- "hobbies": хобі, захоплення
- "prefs": вподобання (що любить або не любить)
- "goals": плани, цілі

Приклад відповіді: {"work": "розробник Python", "location": "Київ"}
Або якщо нічого немає: {}

Повідомлення юзера для аналізу:
"""


async def extract_and_save(
    user_id: str,
    user_message: str,
    current_memory: dict,
    plan: str,
    api_key: str,
) -> dict:
    """
    Витягнути нові факти з повідомлення і зберегти в БД.
    Повертає оновлений словник пам'яті.

    Пропускає аналіз якщо:
    - Тариф не підтримує пам'ять
    - Повідомлення коротше 10 символів
    - Виглядає як команда (починається з дієслова-наказу)
    """
    if plan not in _MEMORY_PLANS:
        return current_memory

    if len(user_message.strip()) < 10:
        return current_memory

    # Короткі команди пропускаємо (запиши, постав, нагадай, etc.)
    command_verbs = r"^(запиш|постав|нагадай|покажи|скажи|відкрий|зроби|перевір|глянь|what|get|show|tell)"
    if re.match(command_verbs, user_message.lower().strip()):
        return current_memory

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                _CHAT_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {
                            "role": "user",
                            "content": _EXTRACTION_PROMPT + user_message,
                        }
                    ],
                    "temperature": 0.1,
                    "max_tokens": 200,
                },
            )
        if resp.status_code != 200:
            return current_memory

        content = resp.json()["choices"][0]["message"]["content"].strip()

        # Парсимо JSON з відповіді
        # Іноді модель обертає в ```json ... ```
        json_match = re.search(r"\{.*\}", content, re.DOTALL)
        if not json_match:
            return current_memory

        new_facts = json.loads(json_match.group())
        if not new_facts or not isinstance(new_facts, dict):
            return current_memory

        # Мержимо нові факти з існуючою пам'яттю
        updated_memory = {**current_memory, **new_facts}

        # Зберігаємо в БД (тільки якщо щось нове знайшли)
        if updated_memory != current_memory:
            await db.execute(
                "UPDATE users SET user_memory = $1::jsonb WHERE id = $2",
                json.dumps(updated_memory, ensure_ascii=False),
                user_id,
            )
            logger.info(
                "Memory updated for user %s: new_facts=%s", user_id, new_facts
            )

        return updated_memory

    except Exception as exc:
        logger.warning("Memory extraction failed for user %s: %s", user_id, exc)
        return current_memory


def build_memory_context(memory: dict) -> str:
    """
    Перетворити словник пам'яті на текстовий блок для system prompt.
    """
    if not memory:
        return ""

    lines = ["Що ти знаєш про цього юзера (використовуй для персоналізації):"]
    labels = {
        "name": "Ім'я",
        "work": "Робота/сфера",
        "location": "Місто/локація",
        "family": "Родина",
        "hobbies": "Хобі",
        "prefs": "Вподобання",
        "goals": "Цілі/плани",
        "friends": "Друзі",
    }
    for key, label in labels.items():
        if key in memory and memory[key]:
            lines.append(f"- {label}: {memory[key]}")

    return "\n".join(lines) if len(lines) > 1 else ""

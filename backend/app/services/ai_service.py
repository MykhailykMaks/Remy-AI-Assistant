"""
ai_service.py — Головний AI сервіс v0.3 (Stage 2).

Pipeline на кожен запит:
  1. Нарахування денного бонусу нейронів (якщо потрібно)
  2. Класифікація складності запиту (local, без API)
  3. Перевірка балансу нейронів
  4. Побудова system prompt (персонаж + довгострокова пам'ять)
  5. Завантаження контексту (conversation history)
  6. Виклик OpenAI з function calling (до 3 ітерацій)
  7. [Для complex] Self-Reflection: перевірка відповіді на помилки
  8. Списання нейронів
  9. Витягування пам'яті (async, не блокує відповідь)
  10. Збереження повідомлень в БД
"""

import asyncio
import json
import logging
from datetime import datetime, timezone

import httpx

from app.core.config import settings
from app.core.characters import build_system_prompt, get_character
from app.services.tools import ALL_TOOLS, execute_tool
from app.services.neuron_service import NeuronService
from app.services.complexity_classifier import classify_complexity, get_model
from app.services.memory_extractor import extract_and_save, build_memory_context

logger = logging.getLogger(__name__)

_CHAT_URL = "https://api.openai.com/v1/chat/completions"

# Кількість повідомлень контексту по плану
_CONTEXT_WINDOW = {
    "free":    10,
    "plus":    30,
    "pro":     50,
    "premium": 30,   # legacy назва
    "byok":    100,
}

_REFLECTION_PROMPT = """Ти перевіряєш власну відповідь на помилки перед тим як відправити юзеру.

Оригінальна відповідь:
{response}

Перевір:
1. Чи відповідь точно відповідає на питання юзера?
2. Чи немає галюцинацій або вигаданих фактів?
3. Чи немає зайвого або неточного?

Якщо відповідь OK — поверни її без змін.
Якщо є проблеми — виправ і поверни покращену версію.
Відповідай ТІЛЬКИ фінальним текстом відповіді, без пояснень що ти виправив."""


class AIService:

    # ── Допоміжні методи ──────────────────────────────────────────────────────

    @staticmethod
    async def get_history(user_id: str, limit: int) -> list[dict]:
        """Завантажити останні N повідомлень для контексту."""
        try:
            from app.core import database as db
            rows = await db.fetch(
                "SELECT role, content FROM messages "
                "WHERE user_id=$1 ORDER BY created_at DESC LIMIT $2",
                user_id, limit,
            )
            return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]
        except Exception as exc:
            logger.warning("Could not load history for %s: %s", user_id, exc)
            return []

    @staticmethod
    async def save_message(
        user_id: str,
        role: str,
        content: str,
        complexity: str = "simple",
        model_used: str = "",
        neurons_spent: int = 0,
    ) -> None:
        """Зберегти повідомлення в БД."""
        try:
            from app.core import database as db
            await db.execute(
                """INSERT INTO messages (user_id, role, content, complexity, model_used, neurons_spent)
                   VALUES ($1, $2, $3, $4, $5, $6)""",
                user_id, role, content, complexity, model_used, neurons_spent,
            )
        except Exception as exc:
            logger.warning("Could not save message for %s: %s", user_id, exc)

    @staticmethod
    def _resolve_api_key(user: dict) -> str:
        if user.get("plan") == "byok" and user.get("byok_key"):
            return user["byok_key"]
        return settings.OPENAI_API_KEY

    # ── Виклик OpenAI з function calling ─────────────────────────────────────

    @staticmethod
    async def _call_openai(
        messages: list[dict],
        model: str,
        api_key: str,
        use_tools: bool = True,
        max_iterations: int = 3,
    ) -> str:
        """
        Виклик OpenAI з підтримкою function calling.
        Повертає фінальний текст відповіді.
        """
        for iteration in range(max_iterations):
            payload: dict = {
                "model": model,
                "messages": messages,
                "temperature": 0.75,
                "max_tokens": 1500,
            }
            if use_tools:
                payload["tools"] = ALL_TOOLS
                payload["tool_choice"] = "auto"

            try:
                async with httpx.AsyncClient(timeout=60.0) as client:
                    resp = await client.post(
                        _CHAT_URL,
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                        json=payload,
                    )
            except Exception as exc:
                logger.error("OpenAI request failed: %s", exc)
                raise RuntimeError(f"Не вдалося з'єднатися з OpenAI: {exc}")

            if resp.status_code != 200:
                logger.error("OpenAI error %d: %s", resp.status_code, resp.text[:300])
                raise RuntimeError(f"OpenAI API error {resp.status_code}")

            data = resp.json()
            choice = data["choices"][0]
            finish_reason = choice.get("finish_reason")
            assistant_msg = choice["message"]

            # Якщо GPT хоче викликати tools
            if use_tools and finish_reason == "tool_calls" and assistant_msg.get("tool_calls"):
                messages.append(assistant_msg)

                for tool_call in assistant_msg["tool_calls"]:
                    fn_name = tool_call["function"]["name"]
                    fn_args = json.loads(tool_call["function"].get("arguments") or "{}")
                    logger.info("Tool call: %s args=%s", fn_name, fn_args)

                    # Нам потрібен user для tools — він передається через closure
                    # Тут використовуємо глобальний _current_user (встановлюється нижче)
                    tool_result = await execute_tool(fn_name, fn_args, _current_user.get())

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": tool_result,
                    })
                continue  # Ще один цикл після виконання tools

            # Фінальна відповідь
            return assistant_msg.get("content", "").strip()

        return "Зробив що міг 👍"

    # ── Self-Reflection для складних запитів ─────────────────────────────────

    @staticmethod
    async def _reflect(response: str, model: str, api_key: str) -> str:
        """
        Перевірити відповідь на помилки і галюцинації.
        Викликається тільки для складних запитів (complex).
        """
        reflection_messages = [
            {
                "role": "user",
                "content": _REFLECTION_PROMPT.format(response=response),
            }
        ]
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    _CHAT_URL,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "messages": reflection_messages,
                        "temperature": 0.2,
                        "max_tokens": 1500,
                    },
                )
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"].strip() or response
        except Exception as exc:
            logger.warning("Reflection failed: %s", exc)
        return response

    # ── Головний метод ────────────────────────────────────────────────────────

    @staticmethod
    async def ask(user: dict, user_message: str) -> tuple[str, int]:
        """
        Головний метод: отримати відповідь AI.

        Returns:
            (response_text, neurons_spent)
        """
        user_id = str(user["id"])
        plan = user.get("plan", "free")
        api_key = AIService._resolve_api_key(user)

        # 1. Нарахування денного бонусу (якщо потрібно)
        await NeuronService.apply_daily_bonus_if_needed(user_id)

        # 2. Класифікація складності
        complexity = classify_complexity(user_message)
        model = get_model(complexity, plan, user.get("byok_key"))

        logger.info(
            "Request: user=%s plan=%s complexity=%s model=%s",
            user_id, plan, complexity, model,
        )

        # 3. Перевірка балансу нейронів
        if not await NeuronService.can_afford(user_id, complexity):
            balance = await NeuronService.get_balance(user_id)
            return NeuronService.get_low_balance_message(complexity, balance), 0

        # 4. System prompt (персонаж + пам'ять)
        character_slot = user.get("character_slot") or user.get("character_id") or "itasist"
        character_name = user.get("character_custom_name") or user.get("character_name") or None
        system_prompt = build_system_prompt(character_slot, character_name)

        # Поточний час
        now_str = datetime.now(tz=timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
        system_prompt += f"\n\nПоточний час: {now_str}"

        # Довгострокова пам'ять (тільки для Plus/Pro)
        if plan in ("plus", "pro", "premium", "byok"):
            memory = user.get("user_memory") or {}
            if isinstance(memory, str):
                try:
                    memory = json.loads(memory)
                except Exception:
                    memory = {}
            memory_context = build_memory_context(memory)
            if memory_context:
                system_prompt += f"\n\n{memory_context}"

        # 5. Контекст (conversation history)
        context_limit = _CONTEXT_WINDOW.get(plan, 10)
        history = await AIService.get_history(user_id, context_limit)

        # 6. Будуємо messages
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history)
        messages.append({"role": "user", "content": user_message})

        # Встановлюємо user для tools (через contextvars)
        token = _current_user.set(user)

        try:
            # Виклик OpenAI
            final_response = await AIService._call_openai(
                messages, model, api_key, use_tools=True
            )

            # 7. Self-Reflection для складних запитів
            if complexity == "complex" and final_response:
                logger.info("Running self-reflection for complex request")
                final_response = await AIService._reflect(final_response, model, api_key)

        finally:
            _current_user.reset(token)

        # 8. Списання нейронів
        neurons_spent = await NeuronService.spend(user_id, complexity)

        # 9. Витягування пам'яті (async, в фоні — не блокує відповідь)
        if plan in ("plus", "pro", "premium", "byok"):
            asyncio.create_task(
                extract_and_save(
                    user_id=user_id,
                    user_message=user_message,
                    current_memory=user.get("user_memory") or {},
                    plan=plan,
                    api_key=api_key,
                )
            )

        # 10. Збереження в БД
        await AIService.save_message(user_id, "user", user_message, complexity, model, 0)
        if final_response:
            await AIService.save_message(
                user_id, "assistant", final_response, complexity, model, neurons_spent
            )

        return final_response, neurons_spent

    @staticmethod
    async def synthesize_voice(text: str, user: dict) -> bytes | None:
        """
        TTS — для Premium/Pro/BYOK.
        Повертає MP3 bytes або None.
        """
        plan = user.get("plan", "free")
        if plan not in ("premium", "plus", "pro", "byok"):
            return None

        api_key = AIService._resolve_api_key(user)
        char = get_character(user.get("character_slot") or "itasist")
        voice = char.voice_id

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/audio/speech",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={"model": "tts-1", "voice": voice, "input": text[:4096]},
                )
            if resp.status_code == 200:
                return resp.content
        except Exception as exc:
            logger.warning("TTS failed: %s", exc)

        return None


# ── ContextVar для передачі user в tools ──────────────────────────────────────
from contextvars import ContextVar
_current_user: ContextVar[dict] = ContextVar("_current_user", default={})

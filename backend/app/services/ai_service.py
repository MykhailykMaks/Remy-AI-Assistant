"""
ai_service.py — Головний AI сервіс v0.4.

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
from dataclasses import dataclass
from uuid import uuid4
from datetime import datetime, timezone

from app.core import openai_config as config
from app.services.ai import llm, quota

from app.core.config import settings
from app.core.characters import build_system_prompt, get_character, reply_style
from app.services.tools import ALL_TOOLS, execute_tool
from app.services.neuron_service import NeuronService
from app.services.note_service import NoteService
from app.services.complexity_classifier import classify_complexity, get_model
from app.services.memory_extractor import extract_and_save, build_memory_context

logger = logging.getLogger(__name__)

NOTE_SAVED_PREFIX = "✅ Нотатку збережено.\n"
_NOTE_COMMANDS = {"запиши", "запиши нотатку", "збережи нотатку", "запиши заметку", "сохрани заметку"}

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


@dataclass(frozen=True)
class _NoteReply:
    text: str
    created: bool = False


def _note_receipt(note: dict, slot: str | None) -> str:
    prefix = {
        "itasist": "✅ Записав.\n",
        "surzhyk": "✅ Є, закинув у нотатки.\n",
    }.get(slot, NOTE_SAVED_PREFIX)
    return prefix + note["content"]


async def _save_note(
    note_id: str | None, user: dict, content: object, title: object = None,
) -> _NoteReply:
    if not isinstance(content, str) or not content.strip():
        return _NoteReply("Що саме записати в нотатку?")

    user_id = str(user["id"])
    content = content.strip()
    normalized_title = title.strip()[:500] if isinstance(title, str) else ""
    try:
        note, created = await NoteService.create_for_telegram_message(
            note_id or str(uuid4()), user_id, content, normalized_title or content.splitlines()[0][:80],
        )
    except Exception:
        logger.exception("Could not save Telegram note for user %s", user_id)
        return _NoteReply("❌ Не вдалося зберегти нотатку. Перевір список нотаток і за потреби спробуй ще раз.")

    return _NoteReply(_note_receipt(note, user.get("character_slot")), created)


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

    @staticmethod
    async def find_telegram_note(note_request_id: str, user_id: str, slot: str | None = None) -> str | None:
        note = await NoteService.get_by_id(note_request_id, user_id)
        return _note_receipt(note, slot) if note is not None else None

    # ── Виклик OpenAI з function calling ─────────────────────────────────────

    @staticmethod
    async def _call_openai(
        messages: list[dict],
        model: str,
        api_key: str,
        user: dict,
        max_iterations: int = config.MAX_TOOL_ROUNDS,
        *,
        note_request_id: str | None = None,
    ) -> tuple[str | _NoteReply, str]:
        """
        Виклик OpenAI з підтримкою function calling.
        Повертає фінальний текст відповіді.
        """
        for _ in range(max_iterations):
            choice, model = await llm.complete(messages, model, api_key, config.CHAT, tools=ALL_TOOLS)
            finish_reason = choice.get("finish_reason")
            assistant_msg = choice["message"]

            tool_calls = assistant_msg.get("tool_calls")
            if finish_reason == "tool_calls" and tool_calls:
                if any(call["function"]["name"] == "create_note" for call in tool_calls):
                    if len(tool_calls) != 1:
                        return _NoteReply("Яку дію виконати першою? Опиши її одним повідомленням."), model
                    arguments = tool_calls[0]["function"].get("arguments") or "{}"
                    try:
                        args = json.loads(arguments)
                    except ValueError:
                        args = None
                    if not isinstance(args, dict):
                        return _NoteReply("Що саме записати в нотатку?"), model
                    return await _save_note(
                        note_request_id, user, args.get("content"), args.get("title"),
                    ), model

                messages.append(assistant_msg)
                for tool_call in tool_calls:
                    fn_name = tool_call["function"]["name"]
                    try:
                        fn_args = json.loads(tool_call["function"].get("arguments") or "{}")
                        if not isinstance(fn_args, dict):
                            raise ValueError()
                    except (ValueError, TypeError):
                        raise quota.ProviderError("Некоректні аргументи інструмента.") from None
                    logger.info("Tool call: %s", fn_name)

                    tool_result = await execute_tool(fn_name, fn_args, user)

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": tool_result,
                    })
                continue  # Ще один цикл після виконання tools

            return llm.reply_text(choice), model

        raise quota.ProviderError("OpenAI did not finish the tool request")

    # ── Self-Reflection для складних запитів ─────────────────────────────────

    @staticmethod
    async def _reflect(response: str, model: str, api_key: str, *, role: str = "", question: str = "") -> tuple[str, str]:
        """
        Перевірити відповідь на помилки і галюцинації.
        Викликається тільки для складних запитів (complex).
        """
        reflection_messages = [
            {"role": "system", "content": role + "\nПеревір чернетку, збережи стиль ролі. Інструменти повторно не викликай."},
            {"role": "user", "content": question},
            {
                "role": "user",
                "content": _REFLECTION_PROMPT.format(response=response),
            }
        ]
        try:
            choice, selected = await llm.complete(reflection_messages, model, api_key, config.REFLECTION)
            return llm.reply_text(choice), selected
        except quota.ProviderError:
            logger.warning("Reflection unavailable, keeping original answer")
            return response, model

    # ── Головний метод ────────────────────────────────────────────────────────

    @staticmethod
    async def ask(
        user: dict, user_message: str, *, note_request_id: str | None = None,
    ) -> tuple[str, int]:
        """
        Головний метод: отримати відповідь AI.

        Returns:
            (response_text, neurons_spent)
        """
        user_id = str(user["id"])
        plan = user.get("plan", "free")
        api_key = AIService._resolve_api_key(user)

        explicit_note = None
        if note_request_id:
            existing = await AIService.find_telegram_note(note_request_id, user_id, user.get("character_slot"))
            if existing is not None:
                return existing, 0
        command, _, content = user_message.partition(":")
        if command.strip().rstrip(".!?").casefold() in _NOTE_COMMANDS:
            explicit_note = content.strip()
            if not explicit_note:
                clarification = "Що саме записати в нотатку?"
                await AIService.save_message(user_id, "user", user_message, "tool_use")
                await AIService.save_message(user_id, "assistant", clarification, "tool_use")
                return clarification, 0

        # 1. Нарахування денного бонусу (якщо потрібно)
        if NeuronService.bonus_due(user):
            await NeuronService.apply_daily_bonus_if_needed(user_id)

        # 2. Класифікація складності
        complexity = "tool_use" if explicit_note is not None else classify_complexity(user_message)
        model = get_model(complexity, plan, user.get("byok_key"))

        logger.info(
            "Request: user=%s plan=%s complexity=%s model=%s",
            user_id, plan, complexity, model,
        )

        # 3. Перевірка балансу нейронів
        if not await NeuronService.can_afford(user_id, complexity):
            balance = await NeuronService.get_balance(user_id)
            return NeuronService.get_low_balance_message(complexity, balance), 0

        if explicit_note is not None:
            model = ""
            result = await _save_note(note_request_id, user, explicit_note)
        else:
            result, model = await AIService._ask_model(user, user_message, model, api_key, note_request_id)

        if isinstance(result, _NoteReply):
            final_response = result.text
            neurons_spent = 0
            if result.created:
                try:
                    neurons_spent = await NeuronService.spend(user_id, complexity)
                except Exception:
                    logger.exception("Could not charge for saved note for user %s", user_id)
        else:
            final_response = result
            if complexity == "complex" and final_response:
                logger.info("Running self-reflection for complex request")
                slot = user.get("character_slot") or user.get("character_id") or "itasist"
                final_response, model = await AIService._reflect(
                    final_response, model, api_key,
                    role=build_system_prompt(slot, user.get("character_custom_name")) + "\n" + reply_style(slot, user_message),
                    question=user_message,
                )
            neurons_spent = await NeuronService.spend(user_id, complexity)

        if explicit_note is None and plan in ("plus", "pro", "premium", "byok"):
            asyncio.create_task(
                extract_and_save(
                    user_id=user_id,
                    user_message=user_message,
                    current_memory=user.get("user_memory") or {},
                    plan=plan,
                    api_key=api_key,
                )
            )

        await AIService.save_message(user_id, "user", user_message, complexity, model, 0)
        if final_response:
            await AIService.save_message(
                user_id, "assistant", final_response, complexity, model, neurons_spent
            )
        return final_response, neurons_spent

    @staticmethod
    async def _ask_model(
        user: dict, user_message: str, model: str, api_key: str, note_request_id: str | None,
    ) -> tuple[str | _NoteReply, str]:
        plan = user.get("plan", "free")
        # System prompt (персонаж + пам'ять)
        character_slot = user.get("character_slot") or user.get("character_id") or "itasist"
        character_name = user.get("character_custom_name")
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
        history = await AIService.get_history(user["id"], context_limit)

        # 6. Будуємо messages
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history)
        # The conversation can span several roles. Keep facts, refresh the active register.
        messages.append({
            "role": "system",
            "content": "Стиль поточної відповіді. " + reply_style(character_slot, user_message),
        })
        messages.append({"role": "user", "content": user_message})

        return await AIService._call_openai(
            messages, model, api_key, user, note_request_id=note_request_id,
        )

    @staticmethod
    async def synthesize_voice(text: str, user: dict) -> bytes | None:
        """
        TTS — для Plus/Pro/Premium/BYOK, якщо озвучення увімкнено.
        Повертає MP3 bytes або None.
        """
        if not settings.OPENAI_TTS_ENABLED:
            return None

        plan = user.get("plan", "free")
        if plan not in ("premium", "plus", "pro", "byok"):
            return None

        api_key = AIService._resolve_api_key(user)
        char = get_character(user.get("character_slot") or "itasist")
        voice = char.voice_id

        try:
            await quota.check_audio(api_key)
            resp = await llm.post(
                "https://api.openai.com/v1/audio/speech", api_key, config.TTS_TIMEOUT,
                json={"model": config.TTS_MODEL, "voice": voice, "input": text[:config.TTS_MAX_CHARS]},
            )
            llm.check_status(resp)
            return resp.content
        except quota.ProviderError:
            logger.warning("TTS unavailable, keeping text reply")
            return None

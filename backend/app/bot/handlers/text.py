"""
handlers/text.py — Текстові повідомлення → AI → відповідь v0.2
"""
import logging

from aiogram import Router, F
from aiogram.types import Message

from app.bot.keyboards.inline import get_limit_warning_keyboard
from app.services.ai_service import AIService
from app.services.user_service import UserService

logger = logging.getLogger(__name__)
router = Router(name="text")

MAX_MESSAGE_LENGTH = 4000


@router.message(F.text & ~F.text.startswith("/"))
async def handle_text(message: Message, user: dict) -> None:
    if not user:
        await message.answer("❌ Помилка авторизації. Спробуй /start")
        return

    text = message.text.strip()

    if len(text) > MAX_MESSAGE_LENGTH:
        await message.answer(
            f"📏 Повідомлення завелике (макс. {MAX_MESSAGE_LENGTH} символів). "
            "Скороти та надішли знову."
        )
        return

    # ── 1. Перевірка лімітів ─────────────────────────────────────────────────
    if not await UserService.check_and_decrement_limit(user["id"], limit_type="mini"):
        await message.answer(
            "⚠️ *Ліміт вичерпано* на сьогодні.\n\n"
            "Оновлення о 00:00 або перейди на Premium 👇",
            parse_mode="Markdown",
            reply_markup=get_limit_warning_keyboard(),
        )
        return

    # ── 2. AI відповідь ───────────────────────────────────────────────────────
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        response, _ = await AIService.ask(user=user, user_message=text)
    except Exception as exc:
        logger.error("AI error for user %s: %s", user["id"], exc)
        await message.answer("❌ Помилка ШІ. Спробуй пізніше.")
        return

    # ── 3. Відповідь (+ TTS для premium) ─────────────────────────────────────
    try:
        for chunk in _split_message(response):
            await message.answer(chunk, parse_mode="Markdown")
    except Exception as e:
        logger.warning("Markdown parse error %s. Falling back to plain text", e)
        for chunk in _split_message(response):
            try:
                await message.answer(chunk)
            except Exception as e2:
                logger.error("Failed to send even plain text: %s", e2)

    # TTS голосова відповідь (тільки premium/byok, не для коротких)
    if len(response) > 20:
        try:
            audio_bytes = await AIService.synthesize_voice(response, user)
            if audio_bytes:
                from aiogram.types import BufferedInputFile
                await message.answer_voice(
                    voice=BufferedInputFile(audio_bytes, filename="response.mp3"),
                    caption="🔊"
                )
        except Exception as exc:
            logger.warning("TTS send failed: %s", exc)

    logger.info("Text handled for user %s, len=%d", user["id"], len(text))


def _split_message(text: str, max_len: int = 4000) -> list[str]:
    if len(text) <= max_len:
        return [text]
    chunks = []
    while len(text) > max_len:
        split_at = text.rfind("\n\n", 0, max_len)
        if split_at == -1:
            split_at = text.rfind("\n", 0, max_len)
        if split_at == -1:
            split_at = max_len
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip()
    if text:
        chunks.append(text)
    return chunks

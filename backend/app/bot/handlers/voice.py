"""
handlers/voice.py — Голосові повідомлення → Whisper → AI → відповідь v0.2
"""
import logging

from aiogram import Router, Bot, F
from aiogram.types import Message

from app.bot.keyboards.inline import get_limit_warning_keyboard
from app.services.ai.whisper import WhisperService
from app.services.ai_service import AIService
from app.services.user_service import UserService
from app.core.config import settings

logger = logging.getLogger(__name__)
router = Router(name="voice")


@router.message(F.voice | F.audio)
async def handle_voice(message: Message, bot: Bot, user: dict) -> None:
    if not user:
        await message.answer("❌ Помилка авторизації. Спробуй /start")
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

    # ── 2. Завантаження аудіо ─────────────────────────────────────────────────
    processing_msg = await message.answer("🎙 Розшифровую...")

    try:
        file_obj = message.voice or message.audio
        file_info = await bot.get_file(file_obj.file_id)
        file_bytes = await bot.download_file(file_info.file_path)
        audio_data = file_bytes.read() if hasattr(file_bytes, "read") else file_bytes
    except Exception as exc:
        logger.error("Download voice error for %s: %s", user["id"], exc)
        await processing_msg.edit_text("❌ Не вдалося завантажити аудіо. Спробуй ще раз.")
        return

    # ── 3. Whisper STT ────────────────────────────────────────────────────────
    api_key = _resolve_api_key(user)
    try:
        transcript = await WhisperService.transcribe(audio_data, api_key=api_key)
    except Exception as exc:
        logger.error("Whisper error for %s: %s", user["id"], exc)
        await processing_msg.edit_text("❌ Не вдалося розшифрувати аудіо. Спробуй ще раз.")
        return

    if not transcript.strip():
        await processing_msg.edit_text("🤔 Не почув нічого. Спробуй ще раз.")
        return

    await processing_msg.edit_text(
        f"🎙 *Ти сказав:*\n_{transcript}_\n\n⏳ Думаю...",
        parse_mode="Markdown"
    )

    # ── 4. AI відповідь ───────────────────────────────────────────────────────
    try:
        response, _ = await AIService.ask(user=user, user_message=transcript)
    except Exception as exc:
        logger.error("AI error for %s: %s", user["id"], exc)
        await processing_msg.edit_text("❌ Помилка ШІ. Спробуй пізніше.")
        return

    # ── 5. Відправляємо відповідь ─────────────────────────────────────────────
    reply_text = f"🎙 _{transcript}_\n\n{response}"
    
    try:
        # Обрізаємо якщо завелике
        if len(reply_text) > 4000:
            await processing_msg.edit_text(
                f"🎙 _{transcript[:200]}..._\n\n", parse_mode="Markdown"
            )
            for chunk in _split_message(response):
                await message.answer(chunk, parse_mode="Markdown")
        else:
            await processing_msg.edit_text(reply_text, parse_mode="Markdown")
    except Exception as e:
        logger.warning("Markdown parse error %s. Falling back to plain text", e)
        # Fallback to plain text without Markdown
        try:
            if len(reply_text) > 4000:
                await processing_msg.edit_text(f"🎙 {transcript[:200]}...\n\n")
                for chunk in _split_message(response):
                    await message.answer(chunk)
            else:
                await processing_msg.edit_text(reply_text)
        except Exception as e2:
            logger.error("Failed to send even plain text: %s", e2)

    # TTS голосова відповідь (тільки premium/byok)
    if len(response) > 20:
        try:
            audio_bytes = await AIService.synthesize_voice(response, user)
            if audio_bytes:
                from aiogram.types import BufferedInputFile
                await message.answer_voice(
                    voice=BufferedInputFile(audio_bytes, filename="response.mp3"),
                    caption="🔊 Голосова відповідь"
                )
        except Exception as exc:
            logger.warning("TTS send failed: %s", exc)

    logger.info("Voice handled for %s, transcript_len=%d", user["id"], len(transcript))


def _resolve_api_key(user: dict) -> str:
    if user.get("plan") == "byok" and user.get("byok_key"):
        return user["byok_key"]
    return settings.OPENAI_API_KEY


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

"""Transcribe Telegram voice and audio messages before answering them."""

import logging
from pathlib import PurePosixPath

from aiogram import Bot, F, Router
from aiogram.types import Message

from app.bot.handlers.request import PROFILE_ERROR, REPLY_ERROR, note_id_for_message, reply_to_request, split_message
from app.services.ai.whisper import WhisperService
from app.services.ai.quota import ProviderError
from app.services.ai_service import AIService
from app.services.neuron_service import MIN_REQUIRED, NeuronService
from app.services.user_service import UserService

logger = logging.getLogger(__name__)
router = Router(name="voice")


@router.message(F.voice | F.audio)
async def handle_voice(message: Message, bot: Bot, user: dict | None) -> None:
    if not user:
        await message.answer(PROFILE_ERROR, parse_mode=None)
        return

    try:
        saved_note = await AIService.find_telegram_note(
            note_id_for_message(message), user["id"], user.get("character_slot"),
        )
        if saved_note is None:
            balance = await NeuronService.apply_daily_bonus_if_needed(user["id"])
    except Exception:
        logger.exception("Could not check audio budget for user %s", user["id"])
        await message.answer(REPLY_ERROR, parse_mode=None)
        return

    if saved_note is not None:
        for chunk in split_message(saved_note):
            await message.answer(chunk, parse_mode=None)
        return

    if balance < MIN_REQUIRED["simple"]:
        await message.answer(NeuronService.get_low_balance_message("simple", balance), parse_mode=None)
        return

    progress = await message.answer("🎙 Розшифровую...", parse_mode=None)
    file = message.voice or message.audio
    try:
        file_info = await bot.get_file(file.file_id)
        if not file_info.file_path:
            raise ValueError("Telegram returned no file path")
        download = await bot.download_file(file_info.file_path)
        if download is None:
            raise ValueError("Telegram returned no audio")
        audio = download.read()
    except Exception:
        logger.exception("Could not download audio for user %s", user["id"])
        await progress.edit_text("❌ Не вдалося завантажити аудіо. Спробуй надіслати його ще раз.", parse_mode=None)
        return

    if not audio:
        await progress.edit_text("🎙 Аудіо порожнє. Запиши повідомлення ще раз.", parse_mode=None)
        return

    try:
        allowed = await UserService.consume_voice_attempt(user["id"])
    except Exception:
        logger.exception("Could not reserve a transcription attempt for user %s", user["id"])
        await progress.edit_text(REPLY_ERROR, parse_mode=None)
        return
    if not allowed:
        await progress.edit_text("🎙 Досягнуто денного ліміту розшифрувань. Спробуй завтра або напиши повідомлення.", parse_mode=None)
        return

    try:
        filename = PurePosixPath(file_info.file_path).name
        transcript = await WhisperService.transcribe(
            audio,
            api_key=AIService._resolve_api_key(user),
            filename=filename,
        )
    except ProviderError as exc:
        await progress.edit_text(str(exc), parse_mode=None)
        return
    except Exception:
        logger.error("Could not transcribe audio for user %s", user["id"])
        await progress.edit_text("❌ Не вдалося розшифрувати аудіо. Спробуй записати його ще раз.", parse_mode=None)
        return

    if not transcript.strip():
        await progress.edit_text("🎙 Не почув слів. Спробуй записати повідомлення ще раз.", parse_mode=None)
        return

    await progress.edit_text("🎙 Розшифрував. Готую відповідь...", parse_mode=None)
    await reply_to_request(message, user, transcript, progress=progress)

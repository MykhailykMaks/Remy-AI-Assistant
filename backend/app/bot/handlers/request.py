"""Process a Telegram request after reading its text or transcribing audio."""

import logging
from uuid import NAMESPACE_URL, uuid5

from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.types import BufferedInputFile, Message

from app.services.ai.quota import ProviderError
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)

MAX_MESSAGE_LENGTH = 4000
PROFILE_ERROR = "❌ Не вдалося завантажити твій профіль. Спробуй трохи пізніше."
REPLY_ERROR = "❌ Не вдалося отримати відповідь. Спробуй трохи пізніше."


def note_id_for_message(message: Message) -> str:
    # The same Telegram message gets the same note ID on webhook retries.
    return str(uuid5(
        NAMESPACE_URL,
        f"urn:remy:telegram:note:{message.bot.id}:{message.chat.id}:{message.message_id}",
    ))


async def reply_to_request(
    message: Message,
    user: dict,
    request: str,
    *,
    progress: Message | None = None,
) -> None:
    request = request.strip()
    send_first = progress.edit_text if progress else message.answer
    if not request:
        await send_first("Напиши або скажи, з чим допомогти.", parse_mode=None)
        return

    if len(request) > MAX_MESSAGE_LENGTH:
        await send_first(
            f"📏 Запит задовгий (макс. {MAX_MESSAGE_LENGTH} символів). Скороти його й надішли ще раз.",
            parse_mode=None,
        )
        return

    bot = message.bot
    if progress is None:
        try:
            await bot.send_chat_action(message.chat.id, "typing")
        except TelegramAPIError:
            logger.warning("Could not send typing status")

    try:
        response, _ = await AIService.ask(
            user=user,
            user_message=request,
            note_request_id=note_id_for_message(message),
        )
    except ProviderError as exc:
        await send_first(str(exc), parse_mode=None)
        return
    except Exception:
        logger.exception("Request failed for user %s", user["id"])
        await send_first(REPLY_ERROR, parse_mode=None)
        return

    reply = f"🎙 Ти сказав:\n{request}\n\n{response}" if progress else response
    plain_text = progress is not None or response.startswith("✅")
    for index, chunk in enumerate(split_message(reply)):
        send = message.answer if index else send_first
        try:
            await send(chunk, parse_mode=None if plain_text else "Markdown")
        except TelegramBadRequest as exc:
            if plain_text or "can't parse entities" not in exc.message.lower():
                raise
            await send(chunk, parse_mode=None)

    if len(response) > 20:
        try:
            audio = await AIService.synthesize_voice(response, user)
            if audio:
                await message.answer_voice(
                    voice=BufferedInputFile(audio, filename="response.mp3"),
                    caption="🔊 Голосова відповідь" if progress else "🔊",
                )
        except Exception:
            logger.exception("Could not send synthesized reply for user %s", user["id"])


def split_message(text: str) -> list[str]:
    chunks = []
    while len(text) > MAX_MESSAGE_LENGTH:
        split_at = text.rfind("\n\n", 0, MAX_MESSAGE_LENGTH + 1)
        if split_at <= 0:
            split_at = text.rfind("\n", 0, MAX_MESSAGE_LENGTH + 1)
        if split_at <= 0:
            split_at = MAX_MESSAGE_LENGTH
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip()
    if text:
        chunks.append(text)
    return chunks

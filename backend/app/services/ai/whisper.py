"""
WhisperService — транскрипция аудио через OpenAI Whisper API.
Принимает bytes, возвращает строку с текстом.
"""
import io
import logging

import httpx

logger = logging.getLogger(__name__)

_WHISPER_URL = "https://api.openai.com/v1/audio/transcriptions"
_MODEL = "whisper-1"

# language=None = авто-визначення. Це критично для суржику:
# якщо поставити "uk" — Whisper ігнорує рос. слова і може помилятись.
# якщо поставити "ru" — ігнорує укр. слова.
# None = сам визначає і правильно обробляє обидві мови одночасно (code-switching).
_LANGUAGE = None

# Whisper prompt — "прогрівання" моделі під Ukrainian context (до 224 токенів).
# Whisper використовує це як стиль/контекст, а не пряму інструкцію.
# Включаємо реальні зразки мовлення ЦА: суржик, сленг, IT, побутові фрази.
_UA_CONTEXT_PROMPT = (
    "Суржик. Шо, нє, та, ну, ладно, давай, окей, зрозумів, типу, короч, слухай, "
    "кайф, фарт, збс, хз, лан, пофіг, чек, прив, єп, зашло, поїхали, йой, ото, аяяй, "
    "чиназес, вайб, крінж, рофл, база, бро, задеплоїти, пушнути, скедулити, скіпнути, "
    "нагадай, нотатка, погода, таймер, будильник, нагадування, "
    "Кременчук, Харків, Дніпро, Одеса, Київ, Львів, Запоріжжя. "
    "Фрази: ну шо там, як справи, зроби нотатку, поставь будильник, яка погода."
)


class WhisperService:
    @staticmethod
    async def transcribe(
        audio_bytes: bytes,
        api_key: str,
        language: str | None = _LANGUAGE,
        filename: str = "voice.ogg",
    ) -> str:
        """
        Отправить аудио в Whisper API и получить транскрипцию.

        Args:
            audio_bytes: Сырые байты аудиофайла (ogg/mp3/wav/m4a)
            api_key: OpenAI API ключ (системный или BYOK)
            language: ISO 639-1 код языка или None (авто)
            filename: Имя файла (влияет на определение кодека)

        Returns:
            Транскрибированный текст

        Raises:
            RuntimeError: При ошибке API
        """
        data = {"model": _MODEL, "prompt": _UA_CONTEXT_PROMPT, "temperature": "0"}
        if language:
            data["language"] = language

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                _WHISPER_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                files={
                    "file": (filename, io.BytesIO(audio_bytes), _get_content_type(filename)),
                },
                data=data,
            )

        if response.status_code != 200:
            logger.error("Whisper API error %d: %s", response.status_code, response.text)
            raise RuntimeError(f"Whisper API returned {response.status_code}: {response.text}")

        result = response.json()
        transcript = result.get("text", "").strip()
        logger.debug("Whisper transcript (%d chars): %s...", len(transcript), transcript[:50])
        return transcript


def _get_content_type(filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower()
    return {
        "ogg": "audio/ogg",
        "mp3": "audio/mpeg",
        "wav": "audio/wav",
        "m4a": "audio/mp4",
        "webm": "audio/webm",
    }.get(ext, "audio/ogg")

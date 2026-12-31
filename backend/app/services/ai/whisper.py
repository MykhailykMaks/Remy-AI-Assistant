"""
WhisperService — транскрипция аудио через OpenAI Whisper API.
Принимает bytes, возвращает строку с текстом.
"""
import io

from app.core import openai_config as config
from app.services.ai import llm, quota

_WHISPER_URL = "https://api.openai.com/v1/audio/transcriptions"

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
        data = {"model": config.WHISPER_MODEL, "prompt": _UA_CONTEXT_PROMPT, "temperature": config.WHISPER_TEMPERATURE}
        if language:
            data["language"] = language

        await quota.check_audio(api_key)
        response = await llm.post(
            _WHISPER_URL, api_key, config.WHISPER_TIMEOUT,
            files={"file": (filename, io.BytesIO(audio_bytes), _get_content_type(filename))},
            data=data,
        )
        llm.check_status(response)
        try:
            return response.json()["text"].strip()
        except (ValueError, TypeError, AttributeError, KeyError):
            raise quota.ProviderError("Некоректна відповідь Whisper.") from None


def _get_content_type(filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower()
    return {
        "ogg": "audio/ogg",
        "mp3": "audio/mpeg",
        "wav": "audio/wav",
        "m4a": "audio/mp4",
        "webm": "audio/webm",
    }.get(ext, "audio/ogg")

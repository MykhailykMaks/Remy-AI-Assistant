"""
TTSService — Text-to-Speech через OpenAI TTS API.

v0.1.0: ЗАГЛУШКА — только Free тариф, TTS не реализован.
v0.2.0: Полная реализация для Premium / BYOK юзеров.
"""
import logging

logger = logging.getLogger(__name__)


class TTSService:
    @staticmethod
    async def synthesize(
        text: str,
        voice: str = "onyx",
        api_key: str = "",
    ) -> bytes:
        """
        Синтезировать речь из текста.

        Args:
            text: Текст для синтеза
            voice: Голос OpenAI TTS (onyx, echo, alloy, fable, nova, shimmer)
            api_key: API ключ

        Returns:
            MP3 байты

        Note:
            v0.1.0: Не реализован. Всегда выбрасывает NotImplementedError.
            v0.2.0: Полная реализация через api.openai.com/v1/audio/speech
        """
        raise NotImplementedError(
            "TTS is available starting from Premium plan (v0.2.0). "
            "Current version: v0.1.0 — text responses only."
        )

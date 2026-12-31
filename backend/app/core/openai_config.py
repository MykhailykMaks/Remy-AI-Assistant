"""OpenAI routing and request profiles. Only list verified complimentary chat models."""
from dataclasses import dataclass

from app.core.config import settings

SENIOR_MODEL = "gpt-5.4"
JUNIOR_MODEL = "gpt-5.4-mini"
MODEL_TIERS = {
    SENIOR_MODEL: "senior",
    JUNIOR_MODEL: "junior",
    "gpt-5.4-nano": "junior",
}
MEMORY_MODEL = JUNIOR_MODEL


def token_limit(tier: str) -> int:
    daily = {
        "senior": settings.OPENAI_SENIOR_DAILY_TOKENS,
        "junior": settings.OPENAI_JUNIOR_DAILY_TOKENS,
    }[tier]
    return daily * (100 - settings.OPENAI_RESERVE_PERCENT) // 100


@dataclass(frozen=True)
class Generation:
    max_completion_tokens: int
    timeout: float
    temperature: float | None
    reasoning_effort: str = "none"


CHAT = Generation(1500, 60, 0.75)
REFLECTION = Generation(1500, 30, 0.2)
MEMORY = Generation(200, 15, 0.1)
LEGACY_CHAT = Generation(1024, 30, 0.75)
MAX_TOOL_ROUNDS = 3

WHISPER_MODEL = "whisper-1"
WHISPER_TIMEOUT = 60
WHISPER_TEMPERATURE = "0"
TTS_MODEL = "tts-1"
TTS_TIMEOUT = 30
TTS_MAX_CHARS = 4096

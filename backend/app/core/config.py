from functools import lru_cache
from typing import Annotated, Any, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        hide_input_in_errors=True,
    )

    # ── App ───────────────────────────────────────────────────────────────
    APP_ENV: Literal["development", "production"] = "development"
    APP_VERSION: str = "0.4.0-rc.1"

    # ── Telegram ──────────────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_MODE: Literal["polling", "webhook"] | None = None
    MINI_APP_URL: str = ""
    WEBHOOK_URL: str = ""
    WEBHOOK_SECRET: str = Field(default="", repr=False)

    # ── OpenAI ────────────────────────────────────────────────────────────
    OPENAI_API_KEY: str = Field(repr=False, min_length=1)
    OPENAI_SENIOR_DAILY_TOKENS: int = Field(default=250_000, ge=0, le=250_000)
    OPENAI_JUNIOR_DAILY_TOKENS: int = Field(default=2_500_000, ge=0, le=2_500_000)
    OPENAI_RESERVE_PERCENT: int = Field(default=5, ge=1, le=100)
    OPENAI_PAID_AUDIO: bool = True
    OPENAI_TTS_ENABLED: bool = False

    # ── Database ──────────────────────────────────────────────────────────
    DATABASE_URL: str = Field(repr=False)
    DB_POOL_MIN_SIZE: int = 2
    DB_POOL_MAX_SIZE: int = 10

    # ── Weather ───────────────────────────────────────────────────────────
    WEATHER_API_KEY: str = ""
    WEATHER_DEFAULT_CITY: str = "Kremenchuk"

    # ── CORS ──────────────────────────────────────────────────────────────
    CORS_ORIGINS: str = "*"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors(cls, v: Any) -> str:
        # Принимаем как строку — FastAPI получит через property
        return str(v) if v else "*"

    @property
    def cors_origins_list(self) -> list[str]:
        """Возвращает список origins для FastAPI CORSMiddleware."""
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def use_webhook(self) -> bool:
        if self.TELEGRAM_MODE is None:
            return self.is_production
        return self.TELEGRAM_MODE == "webhook"

    @property
    def webhook_path(self) -> str:
        return "/webhook/telegram"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings: Settings = get_settings()

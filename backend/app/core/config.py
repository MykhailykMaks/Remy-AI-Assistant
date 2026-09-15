from functools import lru_cache
from typing import Annotated, Any, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── App ───────────────────────────────────────────────────────────────
    APP_ENV: Literal["development", "production"] = "development"
    APP_VERSION: str = "0.1.0"

    # ── Telegram ──────────────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str
    MINI_APP_URL: str = ""
    WEBHOOK_URL: str = ""
    WEBHOOK_SECRET: str = ""

    # ── OpenAI ────────────────────────────────────────────────────────────
    OPENAI_API_KEY: str

    # ── Database ──────────────────────────────────────────────────────────
    DATABASE_URL: str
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
    def webhook_path(self) -> str:
        return f"/webhook/{self.TELEGRAM_BOT_TOKEN}"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings: Settings = get_settings()

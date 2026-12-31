"""
Remy — FastAPI + Aiogram 3.x entrypoint.

Режимы:
  APP_ENV=development → polling (удобно для локальной разработки)
  APP_ENV=production  → webhook (для VPS)
  TELEGRAM_MODE=polling → запуск без webhook с сохранением проверок APP_ENV

Lifespan:
  startup:  DB pool → Scheduler → Aiogram dispatcher → Webhook/Polling
  shutdown: Webhook delete → Scheduler stop → DB pool close
"""
import asyncio
import logging
import sys
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

import app.providers.weather          # noqa: F401
import app.providers.notes_provider   # noqa: F401

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Update

from app.api.v1 import users as users_router
from app.api.v1 import notes as notes_router
from app.api.v1 import reminders as reminders_router
from app.api.v1 import integrations as integrations_router
from app.api.v1 import chat as chat_router
from app.bot.handlers import start, voice, text as text_handler
from app.bot.middlewares.user_middleware import UserMiddleware
from app.core.config import settings
from app.core.database import create_pool, close_pool
from app.core.scheduler import start_scheduler, stop_scheduler
from app.services.reminder_service import ReminderService
from app.services.ai import llm

# ── Логирование ───────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
# Provider URLs may contain keys in their query string.
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


# ── Aiogram setup ─────────────────────────────────────────────────────────────

def build_dispatcher() -> Dispatcher:
    dp = Dispatcher()

    # Middleware (порядок важен — UserMiddleware первый)
    dp.message.middleware(UserMiddleware())
    dp.callback_query.middleware(UserMiddleware())

    # Хэндлеры (порядок определяет приоритет)
    dp.include_router(start.router)    # /start, /help, /limits
    dp.include_router(voice.router)    # voice, audio
    dp.include_router(text_handler.router)  # text

    return dp


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Remy v%s starting up [%s]", settings.APP_VERSION, settings.APP_ENV)

    # 1. База данных
    await create_pool()
    llm.start_client()

    # 2. APScheduler
    start_scheduler()

    # 3. Aiogram Bot & Dispatcher
    bot = Bot(
        token=settings.TELEGRAM_BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN),
    )
    dp = build_dispatcher()

    # Прокидываем bot в app.state для использования в REST хэндлерах
    app.state.bot = bot
    app.state.dp = dp

    # 4. Восстановить напоминания после рестарта
    try:
        restored = await ReminderService.restore_jobs(bot)
        logger.info("Restored %d reminder jobs", restored)
    except Exception as exc:
        logger.warning("Could not restore reminders: %s", exc)

    # 5. Webhook или Polling
    polling = None
    if settings.use_webhook:
        webhook_url = settings.WEBHOOK_URL.rstrip("/") + settings.webhook_path
        await bot.set_webhook(
            url=webhook_url,
            secret_token=settings.WEBHOOK_SECRET,
            drop_pending_updates=True,
        )
        logger.info("Webhook set")
    else:
        await bot.me()
        polling = asyncio.create_task(dp.start_polling(
            bot, allowed_updates=["message", "callback_query"],
            handle_signals=False, close_bot_session=False,
        ))
        logger.info("Polling started")

    yield

    # ── Shutdown ──
    logger.info("Shutting down Remy...")
    if polling is not None:
        polling.cancel()
        with suppress(asyncio.CancelledError):
            await polling
    else:
        await bot.delete_webhook()
    await bot.session.close()
    stop_scheduler()
    await llm.close_client()
    await close_pool()
    logger.info("Remy stopped cleanly")


# ── FastAPI App ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="Remy API",
    description="AI Voice Assistant for Telegram — REST API for Mini App",
    version=settings.APP_VERSION,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url=None,
    openapi_url=None if settings.is_production else "/openapi.json",
    lifespan=lifespan,
)

# CORS — разрешаем Mini App домен
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API Routers ───────────────────────────────────────────────────────────────

API_PREFIX = "/api/v1"

app.include_router(users_router.router, prefix=API_PREFIX)
app.include_router(chat_router.router, prefix=API_PREFIX)
app.include_router(notes_router.router, prefix=API_PREFIX)
app.include_router(reminders_router.router, prefix=API_PREFIX)
app.include_router(integrations_router.router, prefix=API_PREFIX)


# ── Telegram Webhook Endpoint ─────────────────────────────────────────────────

async def telegram_webhook(request: Request) -> Response:
    """
    Принимаем updates от Telegram.
    Проверяем отдельный секрет Telegram перед обработкой данных.
    """
    from hmac import compare_digest

    token_header = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not settings.WEBHOOK_SECRET or not compare_digest(
        token_header.encode(), settings.WEBHOOK_SECRET.encode()
    ):
        return Response(status_code=403)

    body = await request.json()
    update = Update.model_validate(body)

    dp: Dispatcher = request.app.state.dp
    bot: Bot = request.app.state.bot

    await dp.feed_update(bot, update)
    return Response(status_code=200)


if settings.use_webhook:
    import re

    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,256}", settings.WEBHOOK_SECRET) or settings.WEBHOOK_SECRET == "your_random_secret_token":
        raise RuntimeError("Set an independent WEBHOOK_SECRET before using Telegram webhooks.")
    app.post(settings.webhook_path, include_in_schema=False)(telegram_webhook)


# ── Health Check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["system"])
async def health() -> dict:
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "env": settings.APP_ENV,
    }


@app.get("/", include_in_schema=False)
async def root() -> dict:
    return {"name": "Remy API", "version": settings.APP_VERSION}

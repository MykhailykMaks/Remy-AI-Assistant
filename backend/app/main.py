"""
Remy v0.1.0 — FastAPI + Aiogram 3.x entrypoint.

Режимы:
  APP_ENV=development → polling (удобно для локальной разработки)
  APP_ENV=production  → webhook (для VPS)

Lifespan:
  startup:  DB pool → Scheduler → Aiogram dispatcher → Webhook/Polling
  shutdown: Webhook delete → Scheduler stop → DB pool close
"""
import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

import app.providers.weather          # noqa: F401
import app.providers.notes_provider   # noqa: F401

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Update
from aiogram.webhook.aiohttp_server import SimpleRequestHandler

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

# ── Логирование ───────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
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
    if settings.is_production:
        webhook_url = settings.WEBHOOK_URL.rstrip("/") + settings.webhook_path
        await bot.set_webhook(
            url=webhook_url,
            secret_token=settings.WEBHOOK_SECRET or None,
            drop_pending_updates=True,
        )
        logger.info("Webhook set: %s", webhook_url)
    else:
        # Dev: запустить polling в фоне
        import asyncio
        asyncio.create_task(dp.start_polling(bot, allowed_updates=["message", "callback_query"]))
        logger.info("Polling started (dev mode)")

    yield

    # ── Shutdown ──
    logger.info("Shutting down Remy...")
    if settings.is_production:
        await bot.delete_webhook()
    await bot.session.close()
    stop_scheduler()
    await close_pool()
    logger.info("Remy stopped cleanly")


# ── FastAPI App ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="Remy API",
    description="AI Voice Assistant for Telegram — REST API for Mini App",
    version=settings.APP_VERSION,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url=None,
    lifespan=lifespan,
)

# CORS — разрешаем Mini App домен
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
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

@app.post(settings.webhook_path, include_in_schema=False)
async def telegram_webhook(request: Request) -> Response:
    """
    Принимаем updates от Telegram.
    Проверяем secret_token если WEBHOOK_SECRET задан.
    """
    if settings.WEBHOOK_SECRET:
        token_header = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if token_header != settings.WEBHOOK_SECRET:
            return Response(status_code=403)

    body = await request.json()
    update = Update.model_validate(body)

    dp: Dispatcher = request.app.state.dp
    bot: Bot = request.app.state.bot

    await dp.feed_update(bot, update)
    return Response(status_code=200)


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

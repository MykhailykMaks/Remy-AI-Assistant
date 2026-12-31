"""
Async database pool via asyncpg.
Используй get_pool() для получения пула соединений в хэндлерах и сервисах.
"""
import logging
import ssl
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import asyncpg
from asyncpg import Pool, Record

from app.core.config import settings

logger = logging.getLogger(__name__)

_pool: Pool | None = None


def _supabase_tls(dsn: str) -> ssl.SSLContext | None:
    """Verify Supabase and pooler hostnames. Preserve DSN defaults elsewhere."""
    host = urlsplit(dsn).hostname or ""
    if host.endswith((".supabase.co", ".supabase.com")):
        return ssl.create_default_context(cafile=str(Path(__file__).with_name("supabase-root.cer")))
    return None


async def create_pool() -> Pool:
    """Создать и сохранить глобальный пул соединений."""
    global _pool
    _pool = await asyncpg.create_pool(
        dsn=settings.DATABASE_URL,
        ssl=_supabase_tls(settings.DATABASE_URL),
        min_size=settings.DB_POOL_MIN_SIZE,
        max_size=settings.DB_POOL_MAX_SIZE,
        command_timeout=30,
        # Кодек для автоматического маппинга UUID ↔ str
        init=_init_connection,
    )
    logger.info(
        "DB pool created [min=%d, max=%d]",
        settings.DB_POOL_MIN_SIZE,
        settings.DB_POOL_MAX_SIZE,
    )
    return _pool


async def _init_connection(conn: asyncpg.Connection) -> None:
    """Инициализация соединения: кодеки для UUID и JSONB."""
    await conn.set_type_codec(
        "uuid",
        encoder=str,
        decoder=str,
        schema="pg_catalog",
        format="text",
    )
    await conn.set_type_codec(
        "jsonb",
        encoder=lambda v: __import__("json").dumps(v),
        decoder=lambda v: __import__("json").loads(v),
        schema="pg_catalog",
        format="text",
    )


async def get_pool() -> Pool:
    """Получить пул. Вызывать только после create_pool()."""
    if _pool is None:
        raise RuntimeError("DB pool is not initialized. Call create_pool() first.")
    return _pool


async def close_pool() -> None:
    """Graceful shutdown пула."""
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
        logger.info("DB pool closed")


# ── Helpers ───────────────────────────────────────────────────────────────────

async def fetchrow(query: str, *args: Any) -> Record | None:
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchrow(query, *args)


async def fetch(query: str, *args: Any) -> list[Record]:
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetch(query, *args)


async def execute(query: str, *args: Any) -> str:
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.execute(query, *args)


async def fetchval(query: str, *args: Any) -> Any:
    pool = await get_pool()
    async with pool.acquire() as conn:
        return await conn.fetchval(query, *args)

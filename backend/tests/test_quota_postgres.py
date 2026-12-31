"""Opt-in PostgreSQL tests. Use an isolated local server, never the app DSN."""
import asyncio
import os
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import asyncpg

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "12345:test")
os.environ.setdefault("OPENAI_API_KEY", "test")
os.environ.setdefault("DATABASE_URL", "postgresql://localhost/remy")

from app.core import database as db
from app.core.config import settings
from app.services.ai import quota
from app.services.ai.quota import QuotaExceeded

PORT = os.getenv("REMY_TEST_PG_PORT")
MIGRATION = Path(__file__).parents[1] / "app/db/migrations/003_openai_usage.sql"


@unittest.skipUnless(PORT, "Set REMY_TEST_PG_PORT for local PostgreSQL integration tests")
class PostgresQuotaTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.schema = "test_" + uuid4().hex
        self.options = dict(host="127.0.0.1", port=int(PORT), user="remy_test", database="postgres")
        admin = await asyncpg.connect(**self.options)
        self.addAsyncCleanup(admin.close)
        await admin.execute(f"CREATE SCHEMA {self.schema}")
        self.addAsyncCleanup(admin.execute, f"DROP SCHEMA {self.schema} CASCADE")
        self.pool = await self.connect()
        self.addAsyncCleanup(self.close_pool)
        self.enterContext(patch.object(db, "_pool", self.pool))
        self.enterContext(patch.object(settings, "OPENAI_API_KEY", "test"))
        self.enterContext(patch.object(settings, "OPENAI_SENIOR_DAILY_TOKENS", 1000))
        self.enterContext(patch.object(settings, "OPENAI_JUNIOR_DAILY_TOKENS", 2000))
        self.enterContext(patch.object(settings, "OPENAI_RESERVE_PERCENT", 5))
        await db.execute(MIGRATION.read_text(encoding="utf-8"))

    async def connect(self):
        return await asyncpg.create_pool(
            **self.options, min_size=1, max_size=6,
            server_settings={"search_path": self.schema, "timezone": "Pacific/Kiritimati"},
        )

    async def close_pool(self):
        await self.pool.close()

    async def test_concurrent_fallback_exact_boundary_and_restart(self):
        results = await asyncio.gather(
            *(quota.reserve("gpt-5.4", 95, "test") for _ in range(48)), return_exceptions=True
        )
        accepted = [r for r in results if isinstance(r, tuple)]
        self.assertEqual(sum(m == "gpt-5.4" for m, _ in accepted), 10)
        self.assertEqual(sum(m == "gpt-5.4-mini" for m, _ in accepted), 20)
        self.assertEqual(sum(isinstance(r, QuotaExceeded) for r in results), 18)
        await self.pool.close()
        self.pool = await self.connect()
        db._pool = self.pool
        await db.execute(MIGRATION.read_text(encoding="utf-8"))
        with self.assertRaises(QuotaExceeded):
            await quota.reserve("gpt-5.4", 1, "test")
        await asyncio.gather(*(quota.settle(hold, 20) for _, hold in accepted))
        rows = await db.fetch("SELECT tier, used_tokens, reserved_tokens FROM openai_daily_usage")
        self.assertEqual({tuple(r) for r in rows}, {("senior", 200, 0), ("junior", 400, 0)})

    async def test_first_insert_too_large_and_utc_rollover(self):
        with self.assertRaises(QuotaExceeded):
            await quota.reserve("gpt-5.4", 1901, "test")
        today = await db.fetchval("SELECT (now() AT TIME ZONE 'UTC')::date")
        yesterday = today - timedelta(days=1)
        await db.execute(
            "INSERT INTO openai_daily_usage VALUES ($1, 'junior', 0, 1900)", yesterday
        )
        _, hold = await quota.reserve("gpt-5.4-nano", 1900, "test")
        self.assertEqual(hold.day, today)
        await quota.settle(quota.Reservation(yesterday, "junior", 1900), 100)
        with self.assertRaises(QuotaExceeded):
            await quota.reserve("gpt-5.4-mini", 1, "test")
        rows = await db.fetch("SELECT * FROM openai_daily_usage ORDER BY day_utc")
        self.assertEqual([tuple(r) for r in rows], [
            (yesterday, "junior", 100, 0), (today, "junior", 0, 1900),
        ])

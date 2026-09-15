"""Apply migration 002_stage2_core.sql"""
import asyncio
import os
import sys

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
import asyncpg

MIGRATION_FILE = os.path.join(
    os.path.dirname(__file__), "app", "db", "migrations", "002_stage2_core.sql"
)

async def run():
    url = os.environ["DATABASE_URL"]
    print("Connecting...")
    conn = await asyncpg.connect(dsn=url, timeout=15)
    print("Connected!")

    with open(MIGRATION_FILE, encoding="utf-8") as f:
        sql = f.read()

    print("Applying 002_stage2_core.sql...")
    await conn.execute(sql)
    print("Migration 002 applied successfully!")

    # Verify columns
    cols = await conn.fetch(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_name='users' AND column_name IN "
        "('neuron_balance','character_slot','user_memory','character_custom_name') "
        "ORDER BY column_name"
    )
    print("\nNew columns in users:")
    for c in cols:
        print(f"  OK  users.{c['column_name']}")

    # Verify messages table
    tbl = await conn.fetchrow(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename='messages'"
    )
    print(f"\n  OK  table messages: {'exists' if tbl else 'MISSING!'}")

    # Verify characters
    chars = await conn.fetch("SELECT name, slug FROM characters ORDER BY name")
    print("\nCharacters in DB:")
    for c in chars:
        print(f"  OK  {c['name']} ({c['slug']})")

    await conn.close()
    print("\nDone! Stage 2 DB ready.")

if __name__ == "__main__":
    asyncio.run(run())

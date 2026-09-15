"""
Migration runner via asyncpg (no psql required).
Run: python run_migration.py
"""
import asyncio
import os
import sys

# Force UTF-8 output on Windows
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

import asyncpg

MIGRATION_FILE = os.path.join(
    os.path.dirname(__file__), 'app', 'db', 'migrations', '001_initial.sql'
)

async def run():
    db_url = os.environ.get('DATABASE_URL')
    if not db_url:
        print("ERROR: DATABASE_URL not found in .env")
        sys.exit(1)

    print("Connecting to database...")

    try:
        conn = await asyncpg.connect(dsn=db_url, timeout=15)
    except Exception as e:
        print(f"ERROR connecting: {e}")
        sys.exit(1)

    print("Connected!")

    with open(MIGRATION_FILE, 'r', encoding='utf-8') as f:
        sql = f.read()

    print("Applying migration 001_initial.sql...")

    try:
        await conn.execute(sql)
        print("Migration applied successfully!")
    except Exception as e:
        print(f"Migration error: {e}")
        await conn.close()
        sys.exit(1)

    # Check tables
    tables = await conn.fetch(
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
    )
    print("\nTables in database:")
    for t in tables:
        print(f"  OK  {t['tablename']}")

    # Check characters seed
    chars = await conn.fetch("SELECT name, slug FROM characters")
    print("\nCharacters seeded:")
    for c in chars:
        print(f"  OK  {c['name']} ({c['slug']})")

    await conn.close()
    print("\nDone! Database is ready.")

if __name__ == '__main__':
    asyncio.run(run())

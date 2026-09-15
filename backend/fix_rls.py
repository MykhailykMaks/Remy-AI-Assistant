import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv(".env")
DATABASE_URL = os.getenv("DATABASE_URL")

async def main():
    conn = await asyncpg.connect(DATABASE_URL)
    queries = [
        "ALTER TABLE characters ENABLE ROW LEVEL SECURITY;",
        "ALTER TABLE user_integrations ENABLE ROW LEVEL SECURITY;",
        "ALTER TABLE users ENABLE ROW LEVEL SECURITY;",
        "ALTER TABLE notes ENABLE ROW LEVEL SECURITY;",
        "ALTER TABLE reminders ENABLE ROW LEVEL SECURITY;",
        "ALTER TABLE messages ENABLE ROW LEVEL SECURITY;",
        "ALTER FUNCTION update_updated_at_column() SET search_path = public;",
    ]
    for q in queries:
        try:
            await conn.execute(q)
            print(f"Success: {q}")
        except Exception as e:
            print(f"Error: {e}")
    await conn.close()

if __name__ == "__main__":
    asyncio.run(main())

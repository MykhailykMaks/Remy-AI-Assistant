"""NoteService — CRUD заметок."""
import logging

from app.core import database as db

logger = logging.getLogger(__name__)


class NoteService:
    @staticmethod
    async def get_all(user_id: str, limit: int = 50, offset: int = 0) -> list[dict]:
        rows = await db.fetch(
            """
            SELECT id, title, content, tags, created_at, updated_at
            FROM notes
            WHERE user_id = $1
            ORDER BY created_at DESC
            LIMIT $2 OFFSET $3
            """,
            user_id, limit, offset,
        )
        return [dict(r) for r in rows]

    @staticmethod
    async def get_by_id(note_id: str, user_id: str) -> dict | None:
        row = await db.fetchrow(
            "SELECT * FROM notes WHERE id = $1 AND user_id = $2",
            note_id, user_id,
        )
        return dict(row) if row else None

    @staticmethod
    async def create(
        user_id: str,
        content: str,
        title: str | None = None,
        tags: list[str] | None = None,
    ) -> dict:
        row = await db.fetchrow(
            """
            INSERT INTO notes (user_id, title, content, tags)
            VALUES ($1, $2, $3, $4)
            RETURNING *
            """,
            user_id, title, content, tags or [],
        )
        logger.info("Note created for user %s", user_id)
        return dict(row)

    @staticmethod
    async def create_for_telegram_message(
        note_id: str, user_id: str, content: str, title: str | None,
    ) -> tuple[dict, bool]:
        row = await db.fetchrow(
            """
            INSERT INTO notes (id, user_id, content, title)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (id) DO NOTHING
            RETURNING title, content
            """,
            note_id, user_id, content, title,
        )
        if row is not None:
            return dict(row), True

        existing = await NoteService.get_by_id(note_id, user_id)
        if existing is None:
            raise RuntimeError("Could not retrieve note for the same Telegram message")
        return existing, False

    @staticmethod
    async def update(
        note_id: str,
        user_id: str,
        content: str | None = None,
        title: str | None = None,
        tags: list[str] | None = None,
    ) -> dict | None:
        updates = {}
        if content is not None:
            updates["content"] = content
        if title is not None:
            updates["title"] = title
        if tags is not None:
            updates["tags"] = tags

        if not updates:
            return await NoteService.get_by_id(note_id, user_id)

        set_parts = [f"{k} = ${i+1}" for i, k in enumerate(updates)]
        values = list(updates.values()) + [note_id, user_id]

        row = await db.fetchrow(
            f"""
            UPDATE notes SET {', '.join(set_parts)}
            WHERE id = ${len(values)-1} AND user_id = ${len(values)}
            RETURNING *
            """,
            *values,
        )
        return dict(row) if row else None

    @staticmethod
    async def delete(note_id: str, user_id: str) -> bool:
        result = await db.execute(
            "DELETE FROM notes WHERE id = $1 AND user_id = $2",
            note_id, user_id,
        )
        deleted = result == "DELETE 1"
        if deleted:
            logger.info("Note %s deleted for user %s", note_id, user_id)
        return deleted

    @staticmethod
    async def count(user_id: str) -> int:
        return await db.fetchval("SELECT COUNT(*) FROM notes WHERE user_id = $1", user_id)

"""
tools/notes.py — Інструменти для роботи з нотатками.
"""
import logging
from app.core import database as db

logger = logging.getLogger(__name__)

NOTES_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_note",
            "description": "Створити нову нотатку для користувача",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Заголовок нотатки"},
                    "content": {"type": "string", "description": "Текст нотатки"},
                },
                "required": ["title", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_notes",
            "description": "Показати список нотаток користувача (останні 10)",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_note",
            "description": "Видалити нотатку по номеру зі списку",
            "parameters": {
                "type": "object",
                "properties": {
                    "note_index": {"type": "integer", "description": "Номер нотатки (1-based)"},
                },
                "required": ["note_index"],
            },
        },
    },
]


async def execute_notes_tool(name: str, args: dict, user: dict) -> str:
    user_id = user["id"]

    if name == "create_note":
        await db.execute(
            "INSERT INTO notes (user_id, title, content) VALUES ($1, $2, $3)",
            user_id, args["title"], args.get("content", ""),
        )
        return f"✅ Нотатку «{args['title']}» збережено"

    elif name == "list_notes":
        rows = await db.fetch(
            "SELECT id, title, content, created_at FROM notes WHERE user_id=$1 ORDER BY created_at DESC LIMIT 10",
            user_id,
        )
        if not rows:
            return "📝 Нотаток поки немає"
        lines = [f"{i+1}. **{r['title']}** — {r['content'][:60]}{'…' if len(r['content'])>60 else ''}"
                 for i, r in enumerate(rows)]
        return "📝 Твої нотатки:\n" + "\n".join(lines)

    elif name == "delete_note":
        idx = args.get("note_index", 1) - 1
        rows = await db.fetch(
            "SELECT id, title FROM notes WHERE user_id=$1 ORDER BY created_at DESC LIMIT 10",
            user_id,
        )
        if not rows or idx < 0 or idx >= len(rows):
            return "❌ Нотатку не знайдено"
        note = rows[idx]
        await db.execute("DELETE FROM notes WHERE id=$1", note["id"])
        return f"🗑 Нотатку «{note['title']}» видалено"

    return f"❓ Невідома notes-команда: {name}"

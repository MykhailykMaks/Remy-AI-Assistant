"""
tools/reminders.py — Інструменти для нагадувань.
"""
import logging
from datetime import datetime, timezone
from app.core import database as db

logger = logging.getLogger(__name__)

REMINDERS_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_reminder",
            "description": "Встановити нагадування на конкретний час",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Текст нагадування"},
                    "remind_at": {
                        "type": "string",
                        "description": "Час нагадування у форматі ISO 8601 (напр. 2026-08-04T09:00:00)",
                    },
                },
                "required": ["text", "remind_at"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_reminders",
            "description": "Показати майбутні нагадування",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_reminder",
            "description": "Видалити нагадування по номеру зі списку",
            "parameters": {
                "type": "object",
                "properties": {
                    "reminder_index": {"type": "integer", "description": "Номер нагадування (1-based)"},
                },
                "required": ["reminder_index"],
            },
        },
    },
]


async def execute_reminders_tool(name: str, args: dict, user: dict) -> str:
    from app.services.reminder_service import ReminderService

    user_id = user["id"]

    if name == "create_reminder":
        text = args["text"]
        remind_at_str = args["remind_at"]
        try:
            remind_at = datetime.fromisoformat(remind_at_str)
        except ValueError:
            return "❌ Невірний формат часу. Використовуй ISO 8601 (напр. 2026-08-04T09:00:00)"

        reminder = await ReminderService.create(user_id=user_id, text=text, remind_at=remind_at)
        time_str = remind_at.strftime("%d.%m.%Y о %H:%M")
        return f"⏰ Нагадування встановлено: «{text}» — {time_str}"

    elif name == "list_reminders":
        rows = await db.fetch(
            "SELECT id, text, remind_at FROM reminders WHERE user_id=$1 AND remind_at > NOW() "
            "ORDER BY remind_at LIMIT 10",
            user_id,
        )
        if not rows:
            return "⏰ Активних нагадувань немає"
        lines = [
            f"{i+1}. «{r['text']}» — {r['remind_at'].strftime('%d.%m %H:%M')}"
            for i, r in enumerate(rows)
        ]
        return "⏰ Твої нагадування:\n" + "\n".join(lines)

    elif name == "delete_reminder":
        idx = args.get("reminder_index", 1) - 1
        rows = await db.fetch(
            "SELECT id, text FROM reminders WHERE user_id=$1 AND remind_at > NOW() ORDER BY remind_at LIMIT 10",
            user_id,
        )
        if not rows or idx < 0 or idx >= len(rows):
            return "❌ Нагадування не знайдено"
        r = rows[idx]
        await db.execute("DELETE FROM reminders WHERE id=$1", r["id"])
        return f"🗑 Нагадування «{r['text']}» видалено"

    return f"❓ Невідома reminders-команда: {name}"

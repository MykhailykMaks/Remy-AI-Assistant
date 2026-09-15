"""
tools/calendar.py — Інструменти для подій календаря.
"""
import logging
from datetime import datetime
from app.core import database as db

logger = logging.getLogger(__name__)

CALENDAR_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_calendar_event",
            "description": "Створити подію в календарі",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Назва події"},
                    "event_at": {
                        "type": "string",
                        "description": "Час події у форматі ISO 8601 (напр. 2026-08-05T14:00:00)",
                    },
                    "description": {
                        "type": "string",
                        "description": "Опис події (необов'язково)",
                    },
                },
                "required": ["title", "event_at"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_calendar_events",
            "description": "Показати найближчі події календаря",
            "parameters": {
                "type": "object",
                "properties": {
                    "days_ahead": {
                        "type": "integer",
                        "description": "На скільки днів вперед дивитися (за замовч. 7)",
                    }
                },
                "required": [],
            },
        },
    },
]


async def execute_calendar_tool(name: str, args: dict, user: dict) -> str:
    user_id = user["id"]

    if name == "create_calendar_event":
        title = args["title"]
        desc = args.get("description", "")
        try:
            event_at = datetime.fromisoformat(args["event_at"])
        except ValueError:
            return "❌ Невірний формат часу. Використовуй ISO 8601 (напр. 2026-08-05T14:00:00)"

        await db.execute(
            "INSERT INTO calendar_events (user_id, title, description, event_at) VALUES ($1, $2, $3, $4)",
            user_id, title, desc, event_at,
        )
        time_str = event_at.strftime("%d.%m.%Y о %H:%M")
        return f"📅 Подію «{title}» додано на {time_str}"

    elif name == "list_calendar_events":
        days = args.get("days_ahead", 7)
        rows = await db.fetch(
            f"SELECT title, description, event_at FROM calendar_events "
            f"WHERE user_id=$1 AND event_at >= NOW() AND event_at <= NOW() + INTERVAL '{days} days' "
            f"ORDER BY event_at LIMIT 10",
            user_id,
        )
        if not rows:
            return f"📅 Подій на найближчі {days} днів немає"
        lines = [
            f"{i+1}. **{r['title']}** — {r['event_at'].strftime('%d.%m о %H:%M')}"
            + (f"\n   {r['description']}" if r["description"] else "")
            for i, r in enumerate(rows)
        ]
        return f"📅 Найближчі події:\n" + "\n".join(lines)

    return f"❓ Невідома calendar-команда: {name}"

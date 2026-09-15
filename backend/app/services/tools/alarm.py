"""
tools/alarm.py — Будильник через APScheduler + Telegram push.
"""
import logging
from datetime import datetime
from app.core import database as db

logger = logging.getLogger(__name__)

ALARM_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "set_alarm",
            "description": "Встановити будильник — бот надішле повідомлення в потрібний час",
            "parameters": {
                "type": "object",
                "properties": {
                    "label": {"type": "string", "description": "Підпис будильника (напр. 'Встати', 'Мітинг')"},
                    "alarm_at": {
                        "type": "string",
                        "description": "Час будильника у форматі ISO 8601 (напр. 2026-08-04T07:30:00)",
                    },
                },
                "required": ["label", "alarm_at"],
            },
        },
    }
]


async def execute_alarm_tool(name: str, args: dict, user: dict) -> str:
    if name != "set_alarm":
        return f"❓ Невідома alarm-команда: {name}"

    label = args.get("label", "Будильник")
    alarm_at_str = args.get("alarm_at", "")

    try:
        alarm_at = datetime.fromisoformat(alarm_at_str)
    except ValueError:
        return "❌ Невірний формат часу. Використовуй ISO 8601"

    # Зберігаємо будильник як нагадування з міткою [alarm]
    await db.execute(
        "INSERT INTO reminders (user_id, text, remind_at) VALUES ($1, $2, $3)",
        user["id"],
        f"⏰ {label}",
        alarm_at,
    )

    # Планувальник підхопить його під час наступної перевірки
    time_str = alarm_at.strftime("%d.%m.%Y о %H:%M")
    return f"⏰ Будильник «{label}» встановлено на {time_str}"

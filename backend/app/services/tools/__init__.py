"""
tools/__init__.py — Реєстр AI Tools для function calling.

Кожен інструмент описується через OpenAI tool schema та має
відповідний async handler що виконує реальну логіку.
"""
from .notes import NOTES_TOOLS, execute_notes_tool
from .reminders import REMINDERS_TOOLS, execute_reminders_tool
from .weather import WEATHER_TOOLS, execute_weather_tool
from .calendar import CALENDAR_TOOLS, execute_calendar_tool
from .alarm import ALARM_TOOLS, execute_alarm_tool

# Всі доступні tools для OpenAI
ALL_TOOLS: list[dict] = (
    NOTES_TOOLS
    + REMINDERS_TOOLS
    + WEATHER_TOOLS
    + CALENDAR_TOOLS
    + ALARM_TOOLS
)

# Диспетчер: ім'я функції → handler
_TOOL_EXECUTORS = {
    **{t["function"]["name"]: execute_notes_tool for t in NOTES_TOOLS},
    **{t["function"]["name"]: execute_reminders_tool for t in REMINDERS_TOOLS},
    **{t["function"]["name"]: execute_weather_tool for t in WEATHER_TOOLS},
    **{t["function"]["name"]: execute_calendar_tool for t in CALENDAR_TOOLS},
    **{t["function"]["name"]: execute_alarm_tool for t in ALARM_TOOLS},
}


async def execute_tool(name: str, args: dict, user: dict) -> str:
    """
    Виконати інструмент по імені.
    Повертає рядок-результат для вставки в conversation.
    """
    handler = _TOOL_EXECUTORS.get(name)
    if not handler:
        return f"❌ Інструмент '{name}' не знайдено"
    try:
        return await handler(name, args, user)
    except Exception as exc:
        return f"❌ Помилка інструменту {name}: {exc}"

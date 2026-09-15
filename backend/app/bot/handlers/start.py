"""/start и /help хэндлеры."""
import logging

from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from app.bot.keyboards.inline import get_start_keyboard

logger = logging.getLogger(__name__)
router = Router(name="start")

_WELCOME = """
👋 *Привіт, {name}!*

Я — *Remy*, твій AI-асистент в Telegram.

*Що я вмію:*
🎙 Розшифрую голосові повідомлення
💬 Відповім на будь-яке питання
📝 Збережу нотатки й нагадування
🌤 Розкажу погоду

*Як користуватись:*
• Просто надішли голосове або текстове повідомлення
• Відкрий Mini App для налаштувань і дашборду

*Твій тариф:* {plan_emoji} `{plan}`
*Персонаж:* {character}
""".strip()

_PLAN_EMOJI = {
    "free": "🆓",
    "premium": "⭐",
    "byok": "🔑",
}

_HELP = """
*Команди Remy:*

/start — Перезапустити бота
/help — Це повідомлення
/limits — Переглянути ліміти
/character — Змінити персонажа

*Типи запитів:*
🎙 Голосові — розшифровка + відповідь ІІ
💬 Текстові — відповідь ІІ
""".strip()


@router.message(CommandStart())
async def cmd_start(message: Message, user: dict) -> None:
    character_name = user.get("character_name") or "Кент"
    plan = user.get("plan", "free")

    text = _WELCOME.format(
        name=message.from_user.full_name or "друже",
        plan_emoji=_PLAN_EMOJI.get(plan, "🆓"),
        plan=plan.upper(),
        character=character_name,
    )

    await message.answer(
        text,
        parse_mode="Markdown",
        reply_markup=get_start_keyboard(),
    )
    logger.info("User %s started bot (plan=%s)", user.get("id"), plan)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(_HELP, parse_mode="Markdown")


@router.message(Command("limits"))
async def cmd_limits(message: Message, user: dict) -> None:
    mini = user.get("mini_limits", {})
    smart = user.get("smart_limits", {})

    used_mini = mini.get("used_today", 0)
    limit_mini = mini.get("daily_limit", 50)
    used_smart = smart.get("used_today", 0)
    limit_smart = smart.get("daily_limit", 5)

    text = (
        f"📊 *Твої ліміти сьогодні:*\n\n"
        f"⚡ Швидкі запити: `{used_mini}/{limit_mini}`\n"
        f"🧠 Розумні запити: `{used_smart}/{limit_smart}`\n\n"
        f"Тариф: `{user.get('plan', 'free').upper()}`"
    )
    await message.answer(text, parse_mode="Markdown")

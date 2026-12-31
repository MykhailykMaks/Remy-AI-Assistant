"""/start и /help хэндлеры."""
import logging

from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from app.bot.handlers.request import PROFILE_ERROR
from app.bot.keyboards.inline import get_start_keyboard
from app.services.neuron_service import NeuronService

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
async def cmd_start(message: Message, user: dict | None) -> None:
    if not user:
        await message.answer(PROFILE_ERROR, parse_mode=None)
        return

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
async def cmd_limits(message: Message, user: dict | None) -> None:
    if not user:
        await message.answer(PROFILE_ERROR, parse_mode=None)
        return

    plan = user.get("plan", "free")
    try:
        balance = await NeuronService.apply_daily_bonus_if_needed(user["id"])
    except Exception:
        logger.exception("Could not load neuron balance for user %s", user["id"])
        await message.answer("❌ Не вдалося перевірити баланс. Спробуй трохи пізніше.", parse_mode=None)
        return

    available = "без обмежень" if plan == "byok" else str(balance)
    await message.answer(f"⚡ Доступно нейронів: {available}\nТариф: {plan.upper()}", parse_mode=None)

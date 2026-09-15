"""
ReminderService — CRUD напоминаний + регистрация/отмена APScheduler jobs.
"""
import logging
import uuid
from datetime import datetime, timezone

from apscheduler.triggers.date import DateTrigger

from app.core import database as db
from app.core.scheduler import scheduler

logger = logging.getLogger(__name__)


class ReminderService:
    @staticmethod
    async def get_all(user_id: str) -> list[dict]:
        rows = await db.fetch(
            """
            SELECT id, text, remind_at, is_sent, created_at
            FROM reminders
            WHERE user_id = $1
            ORDER BY remind_at ASC
            """,
            user_id,
        )
        return [dict(r) for r in rows]

    @staticmethod
    async def get_pending() -> list[dict]:
        """Получить все несрабатывавшие напоминания (для восстановления после рестарта)."""
        rows = await db.fetch(
            """
            SELECT r.*, u.telegram_id
            FROM reminders r
            JOIN users u ON u.id = r.user_id
            WHERE r.is_sent = FALSE AND r.remind_at > NOW()
            """,
        )
        return [dict(r) for r in rows]

    @staticmethod
    async def create(
        user_id: str,
        text: str,
        remind_at: datetime,
        bot,  # aiogram.Bot instance
    ) -> dict:
        """
        Создать напоминание и добавить APScheduler job.
        """
        job_id = f"reminder_{uuid.uuid4().hex}"

        row = await db.fetchrow(
            """
            INSERT INTO reminders (user_id, text, remind_at, job_id)
            VALUES ($1, $2, $3, $4)
            RETURNING *
            """,
            user_id, text, remind_at, job_id,
        )
        reminder = dict(row)

        # Получим telegram_id юзера для отправки сообщения
        tg_row = await db.fetchrow("SELECT telegram_id FROM users WHERE id = $1", user_id)
        telegram_id = tg_row["telegram_id"] if tg_row else None

        if telegram_id and remind_at > datetime.now(tz=timezone.utc):
            scheduler.add_job(
                _send_reminder_job,
                trigger=DateTrigger(run_date=remind_at),
                id=job_id,
                kwargs={
                    "bot": bot,
                    "telegram_id": telegram_id,
                    "reminder_id": reminder["id"],
                    "text": text,
                },
            )
            logger.info("Reminder job %s scheduled for %s", job_id, remind_at)

        return reminder

    @staticmethod
    async def delete(reminder_id: str, user_id: str) -> bool:
        row = await db.fetchrow(
            "SELECT job_id FROM reminders WHERE id = $1 AND user_id = $2",
            reminder_id, user_id,
        )
        if not row:
            return False

        job_id = row["job_id"]
        if job_id and scheduler.get_job(job_id):
            scheduler.remove_job(job_id)
            logger.info("Reminder job %s cancelled", job_id)

        result = await db.execute(
            "DELETE FROM reminders WHERE id = $1 AND user_id = $2",
            reminder_id, user_id,
        )
        return result == "DELETE 1"

    @staticmethod
    async def restore_jobs(bot) -> int:
        """
        Восстановить APScheduler jobs при рестарте сервера.
        Вызывать в lifespan FastAPI после старта шедулера.
        """
        pending = await ReminderService.get_pending()
        restored = 0

        for reminder in pending:
            job_id = reminder.get("job_id")
            telegram_id = reminder.get("telegram_id")

            if not job_id or not telegram_id:
                continue

            if scheduler.get_job(job_id):
                continue  # Уже есть

            remind_at = reminder["remind_at"]
            if isinstance(remind_at, str):
                remind_at = datetime.fromisoformat(remind_at)

            try:
                scheduler.add_job(
                    _send_reminder_job,
                    trigger=DateTrigger(run_date=remind_at),
                    id=job_id,
                    kwargs={
                        "bot": bot,
                        "telegram_id": telegram_id,
                        "reminder_id": reminder["id"],
                        "text": reminder["text"],
                    },
                )
                restored += 1
            except Exception as e:
                logger.warning("Failed to restore job %s: %s", job_id, e)

        logger.info("Restored %d reminder jobs", restored)
        return restored


async def _send_reminder_job(
    bot,
    telegram_id: int,
    reminder_id: str,
    text: str,
) -> None:
    """APScheduler job: отправить напоминание и пометить как отправленное."""
    try:
        await bot.send_message(
            telegram_id,
            f"🔔 *Нагадування:*\n\n{text}",
            parse_mode="Markdown",
        )
        await db.execute(
            "UPDATE reminders SET is_sent = TRUE WHERE id = $1",
            reminder_id,
        )
        logger.info("Reminder %s sent to tg_id=%s", reminder_id, telegram_id)
    except Exception as exc:
        logger.error("Failed to send reminder %s: %s", reminder_id, exc)

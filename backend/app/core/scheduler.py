"""
APScheduler setup — AsyncIOScheduler для фоновых задач.
В v0.1.0: крон-джоб проверки напоминаний каждые 30 секунд.
"""
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.memory import MemoryJobStore

logger = logging.getLogger(__name__)

# Глобальный инстанс шедулера
scheduler = AsyncIOScheduler(
    jobstores={"default": MemoryJobStore()},
    job_defaults={
        "coalesce": True,       # Если пропустили несколько запусков — запустить 1 раз
        "max_instances": 1,     # Не запускать джоб если предыдущий ещё работает
        "misfire_grace_time": 60,
    },
    timezone="Europe/Kiev",
)


def start_scheduler() -> None:
    """Запустить шедулер. Вызывать в lifespan FastAPI."""
    if not scheduler.running:
        scheduler.start()
        logger.info("APScheduler started")


def stop_scheduler() -> None:
    """Остановить шедулер."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler stopped")

"""APScheduler - jobs periodicos (varredura batch + simulador)."""

from apscheduler.schedulers.background import BackgroundScheduler

from src.config import settings
from src.ingestion import scan_inbox
from src.logger import logger
from src.simulator import generate_batch


def build_scheduler():
    scheduler = BackgroundScheduler(timezone="UTC")

    scheduler.add_job(
        scan_inbox,
        trigger="interval",
        seconds=settings.BATCH_INTERVAL_SECONDS,
        id="inbox_scan",
        name="Varredura periodica da inbox",
        max_instances=1,
        coalesce=True,
    )
    logger.info(
        "Scheduler | job 'inbox_scan' a cada {}s",
        settings.BATCH_INTERVAL_SECONDS,
    )

    if settings.ENABLE_SIMULATOR:
        scheduler.add_job(
            generate_batch,
            trigger="interval",
            seconds=settings.SIMULATOR_INTERVAL_SECONDS,
            id="simulator",
            name="Gerador de leituras simuladas",
            max_instances=1,
            coalesce=True,
        )
        logger.info(
            "Scheduler | job 'simulator' a cada {}s",
            settings.SIMULATOR_INTERVAL_SECONDS,
        )
    else:
        logger.info("Scheduler | simulador DESABILITADO via .env")

    return scheduler

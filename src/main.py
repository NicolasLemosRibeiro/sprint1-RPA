"""Entrypoint da automacao."""

import signal
import sys
import time

from src.database import init_db
from src.logger import logger, setup_logger
from src.scheduler import build_scheduler
from src.seed import seed_assets
from src.watcher import start_watcher


def main():
    setup_logger()
    logger.info("=========== RPA Motor Monitor - INICIO ===========")

    init_db()
    seed_assets()

    observer = start_watcher()
    scheduler = build_scheduler()
    scheduler.start()
    logger.info("Scheduler iniciado.")

    def _shutdown(signum, _frame):
        logger.warning("Sinal {} recebido - encerrando...", signum)
        try:
            scheduler.shutdown(wait=False)
        except Exception:
            pass
        try:
            observer.stop()
            observer.join(timeout=3)
        except Exception:
            pass
        logger.info("=========== RPA Motor Monitor - FIM ===========")
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    logger.success("Automacao rodando. Pressione Ctrl+C para parar.")
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        _shutdown(signal.SIGINT, None)


if __name__ == "__main__":
    main()

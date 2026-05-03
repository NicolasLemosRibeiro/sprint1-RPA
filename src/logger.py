"""Configuração do loguru (console + arquivo rotativo)."""

import sys
from loguru import logger

from src.config import settings


def setup_logger():
    logger.remove()

    logger.add(
        sys.stdout,
        level=settings.LOG_LEVEL,
        colorize=True,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{module}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
    )

    logger.add(
        settings.LOG_DIR / "rpa.log",
        level=settings.LOG_LEVEL,
        rotation="10 MB",
        retention=7,
        encoding="utf-8",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {module}:{function}:{line} - {message}",
    )

    logger.info("Logger inicializado | nivel={}", settings.LOG_LEVEL)


__all__ = ["logger", "setup_logger"]

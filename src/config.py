"""Configurações da aplicação carregadas do .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _resolve_path(env_var, default):
    raw = os.getenv(env_var, default)
    p = Path(raw)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    p.mkdir(parents=True, exist_ok=True)
    return p


class Settings:
    DATABASE_URL = os.getenv(
        "DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'db' / 'motor_monitor.db'}"
    )

    INBOX_DIR = _resolve_path("INBOX_DIR", "data/inbox")
    PROCESSED_DIR = _resolve_path("PROCESSED_DIR", "data/processed")
    ERROR_DIR = _resolve_path("ERROR_DIR", "data/error")
    SEED_DIR = _resolve_path("SEED_DIR", "data/seed")
    LOG_DIR = _resolve_path("LOG_DIR", "logs")

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

    BATCH_INTERVAL_SECONDS = int(os.getenv("BATCH_INTERVAL_SECONDS", "30"))
    SIMULATOR_INTERVAL_SECONDS = int(os.getenv("SIMULATOR_INTERVAL_SECONDS", "15"))
    ENABLE_SIMULATOR = os.getenv("ENABLE_SIMULATOR", "true").lower() == "true"

    # Faixas aceitáveis para validação (motor industrial padrão)
    TEMP_MIN_C = float(os.getenv("TEMP_MIN_C", "-10"))
    TEMP_MAX_C = float(os.getenv("TEMP_MAX_C", "150"))
    VIBRACAO_MAX_MM_S = float(os.getenv("VIBRACAO_MAX_MM_S", "20"))
    RPM_MIN = float(os.getenv("RPM_MIN", "0"))
    RPM_MAX = float(os.getenv("RPM_MAX", "4000"))


settings = Settings()

"""Carga inicial do cadastro de motores (le data/seed/assets.csv)."""

from datetime import datetime

import pandas as pd

from src.config import settings
from src.database import SessionLocal
from src.logger import logger
from src.persistence import upsert_asset
from src.schemas import AssetSchema


def seed_assets():
    """Le o CSV de cadastro e popula/atualiza a tabela assets (idempotente)."""
    seed_file = settings.SEED_DIR / "assets.csv"
    if not seed_file.exists():
        logger.warning("Arquivo de seed nao encontrado: {}", seed_file)
        return 0

    df = pd.read_csv(seed_file)
    logger.info("Seed | {} ativo(s) encontrado(s) em {}", len(df), seed_file.name)

    inseridos = 0
    with SessionLocal() as session:
        for _, row in df.iterrows():
            data = row.to_dict()
            data = {k: (None if pd.isna(v) else v) for k, v in data.items()}
            if data.get("data_instalacao"):
                try:
                    data["data_instalacao"] = datetime.strptime(
                        str(data["data_instalacao"]), "%Y-%m-%d"
                    )
                except ValueError:
                    data["data_instalacao"] = None

            try:
                schema = AssetSchema(**data)
                upsert_asset(session, schema)
                inseridos += 1
            except Exception as exc:
                logger.error("Falha no seed da linha {}: {}", data, exc)
        session.commit()

    logger.success("Seed concluido | {} ativos processados.", inseridos)
    return inseridos


if __name__ == "__main__":
    from src.database import init_db
    from src.logger import setup_logger

    setup_logger()
    init_db()
    seed_assets()

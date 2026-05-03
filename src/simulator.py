"""Simulador de leituras de sensor.

Gera arquivos CSV/JSON na pasta inbox para o RPA processar.
Substitui a chegada real de telemetria de motor em ambiente industrial.
"""

import csv
import json
import random
from datetime import datetime
from pathlib import Path

from src.config import settings
from src.database import SessionLocal
from src.logger import logger
from src.models import Asset


def _generate_reading(asset, anomaly=False):
    """Gera uma leitura para um motor. Se anomaly=True, valores 'feios'."""
    rpm_nom = asset.rpm_nominal or 1750
    corr_nom = asset.corrente_nominal_a or 25
    tens_nom = asset.tensao_nominal_v or 380

    if anomaly:
        # Anomalia: alta temperatura e/ou alta vibracao
        temp = round(random.uniform(95, 130), 2)
        vib = round(random.uniform(8, 14), 2)
    else:
        temp = round(random.gauss(60, 8), 2)
        vib = round(abs(random.gauss(2.8, 0.8)), 2)

    reading = {
        "tag": asset.tag,
        "timestamp_leitura": datetime.utcnow().isoformat(timespec="seconds"),
        "temperatura_c": temp,
        "vibracao_mm_s": vib,
        "corrente_a": round(random.gauss(corr_nom, 2), 2),
        "tensao_v": round(random.gauss(tens_nom, 4), 2),
        "rpm": round(random.gauss(rpm_nom, 15), 1),
        "fator_potencia": round(random.uniform(0.82, 0.95), 3),
    }

    # 30% de chance de mandar em unidade "exotica" pra testar a transformacao
    if random.random() < 0.3:
        reading["temperatura_f"] = round(reading["temperatura_c"] * 9 / 5 + 32, 2)
        del reading["temperatura_c"]
    if random.random() < 0.3:
        reading["vibracao_in_s"] = round(reading["vibracao_mm_s"] / 25.4, 4)
        del reading["vibracao_mm_s"]

    return reading


def _write_csv(rows, path: Path):
    fieldnames = sorted({k for r in rows for k in r.keys()})
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_json(rows, path: Path):
    with path.open("w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


def generate_batch():
    """Gera um lote de leituras (uma por motor) e dropa na inbox."""
    with SessionLocal() as session:
        assets = session.query(Asset).all()
        if not assets:
            logger.warning("Simulator | nenhum asset cadastrado, nada a gerar.")
            return {"arquivos": 0, "leituras": 0}

        rows = [
            _generate_reading(a, anomaly=(random.random() < 0.05))
            for a in assets
        ]

    fmt = random.choice(["csv", "json"])
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"sensor_{ts}.{fmt}"
    out_path = settings.INBOX_DIR / filename

    if fmt == "csv":
        _write_csv(rows, out_path)
    else:
        _write_json(rows, out_path)

    logger.info("Simulator | gerado {} ({} leituras)", filename, len(rows))
    return {"arquivos": 1, "leituras": len(rows), "arquivo": filename}


if __name__ == "__main__":
    from src.logger import setup_logger
    setup_logger()
    generate_batch()

"""Pipeline de ingestao de arquivos.

Fluxo: le CSV/JSON -> normaliza -> valida -> persiste -> move o arquivo.
"""

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

import pandas as pd
from pydantic import ValidationError

from src.config import settings
from src.database import SessionLocal
from src.logger import logger
from src.models import DataQualityEvent
from src.persistence import (
    add_quality_events,
    create_ingestion_log,
    finalize_ingestion_log,
    get_asset_by_tag,
    insert_reading,
)
from src.schemas import SensorReadingSchema
from src.transformation import normalize_columns, normalize_row

SUPPORTED_EXTENSIONS = {".csv", ".json"}


def _read_raw(path: Path) -> pd.DataFrame:
    """Le CSV ou JSON num DataFrame. JSON aceita lista ou objeto unico."""
    ext = path.suffix.lower()
    if ext == ".csv":
        return pd.read_csv(path)
    if ext == ".json":
        with path.open("r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, dict):
            payload = [payload]
        return pd.DataFrame(payload)
    raise ValueError(f"Extensao nao suportada: {ext}")


def process_file(path: Path) -> Tuple[int, int]:
    """Processa um arquivo. Retorna (ok, erro)."""
    logger.info("===== Iniciando ingestao | arquivo={} =====", path.name)

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        logger.warning("Arquivo ignorado (extensao nao suportada): {}", path.name)
        _move_to(path, settings.ERROR_DIR)
        return (0, 0)

    session = SessionLocal()
    log_entry = None
    ok_count = 0
    err_count = 0
    quality_events: List[DataQualityEvent] = []

    try:
        log_entry = create_ingestion_log(
            session, arquivo=path.name, formato=path.suffix.lstrip(".").lower()
        )
        session.commit()  # garante que o log persiste mesmo se falhar adiante

        df = _read_raw(path)
        if df.empty:
            logger.warning("Arquivo vazio: {}", path.name)
            finalize_ingestion_log(
                session, log_entry,
                processados=0, com_erro=0,
                status="SUCCESS", mensagem="Arquivo vazio",
            )
            session.commit()
            _move_to(path, settings.PROCESSED_DIR)
            return (0, 0)

        df = normalize_columns(df)

        for idx, raw_row in enumerate(df.to_dict(orient="records"), start=1):
            try:
                normalized = normalize_row(raw_row)
                schema = SensorReadingSchema(**normalized)
            except (ValidationError, ValueError, TypeError) as exc:
                err_count += 1
                quality_events.append(
                    DataQualityEvent(
                        ingestion_log_id=log_entry.id,
                        arquivo=path.name,
                        linha=idx,
                        campo="(validacao geral)",
                        valor_recebido=str(raw_row)[:240],
                        erro=str(exc)[:1000],
                    )
                )
                logger.warning("Linha {} invalida: {}", idx, exc)
                continue

            asset = get_asset_by_tag(session, schema.tag)
            if asset is None:
                err_count += 1
                quality_events.append(
                    DataQualityEvent(
                        ingestion_log_id=log_entry.id,
                        arquivo=path.name,
                        linha=idx,
                        campo="tag",
                        valor_recebido=schema.tag,
                        erro=f"Asset com tag '{schema.tag}' nao cadastrado",
                    )
                )
                logger.warning("Tag '{}' nao cadastrada (linha {})", schema.tag, idx)
                continue

            insert_reading(session, schema, asset_id=asset.id, fonte_arquivo=path.name)
            ok_count += 1

        add_quality_events(session, quality_events)

        if ok_count > 0 and err_count == 0:
            status = "SUCCESS"
            destino = settings.PROCESSED_DIR
        elif ok_count > 0 and err_count > 0:
            status = "PARTIAL"
            destino = settings.PROCESSED_DIR
        else:
            status = "FAILED"
            destino = settings.ERROR_DIR

        finalize_ingestion_log(
            session, log_entry,
            processados=ok_count, com_erro=err_count,
            status=status,
            mensagem=f"{ok_count} ok / {err_count} erro",
        )
        session.commit()

        _move_to(path, destino)
        logger.success(
            "Ingestao concluida | arquivo={} status={} ok={} erro={}",
            path.name, status, ok_count, err_count,
        )
        return (ok_count, err_count)

    except Exception as exc:
        logger.exception("Erro fatal processando {}: {}", path.name, exc)
        session.rollback()
        if log_entry is not None:
            try:
                with SessionLocal() as s2:
                    log_entry2 = s2.merge(log_entry)
                    finalize_ingestion_log(
                        s2, log_entry2,
                        processados=ok_count, com_erro=err_count,
                        status="FAILED", mensagem=f"Erro fatal: {exc}",
                    )
                    s2.commit()
            except Exception:
                logger.exception("Falha ao registrar log de erro fatal.")
        _move_to(path, settings.ERROR_DIR)
        return (ok_count, err_count)
    finally:
        session.close()


def _move_to(path: Path, destino_dir: Path):
    """Move arquivo, evitando colisao de nome (acrescenta timestamp se existir)."""
    if not path.exists():
        return
    destino_dir.mkdir(parents=True, exist_ok=True)
    destino = destino_dir / path.name
    if destino.exists():
        suffix = datetime.utcnow().strftime("_%Y%m%d_%H%M%S_%f")
        destino = destino_dir / f"{path.stem}{suffix}{path.suffix}"
    shutil.move(str(path), str(destino))
    logger.debug("Arquivo movido | de={} para={}", path.name, destino)


def scan_inbox():
    """Processa todos os arquivos atualmente na inbox."""
    inbox = settings.INBOX_DIR
    arquivos = sorted(
        [p for p in inbox.iterdir() if p.is_file() and not p.name.startswith(".")]
    )

    if not arquivos:
        logger.debug("scan_inbox | nenhum arquivo pendente em {}", inbox)
        return {"arquivos": 0, "ok": 0, "erro": 0}

    logger.info("scan_inbox | {} arquivo(s) pendente(s)", len(arquivos))
    total_ok = 0
    total_err = 0
    for arq in arquivos:
        ok, err = process_file(arq)
        total_ok += ok
        total_err += err

    return {"arquivos": len(arquivos), "ok": total_ok, "erro": total_err}

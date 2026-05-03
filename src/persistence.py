"""CRUD do banco - traduz schemas validados em registros."""

from datetime import datetime
from typing import Optional

from src.logger import logger
from src.models import (
    Asset,
    DataQualityEvent,
    IngestionLog,
    SensorReading,
)
from src.schemas import AssetSchema, SensorReadingSchema


# ---------- Assets ----------

def upsert_asset(session, data: AssetSchema) -> Asset:
    """Insere ou atualiza pelo tag (chave de negocio)."""
    asset = session.query(Asset).filter_by(tag=data.tag).one_or_none()
    if asset is None:
        asset = Asset(**data.model_dump())
        session.add(asset)
        logger.info("Asset criado | tag={}", data.tag)
    else:
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(asset, field, value)
        asset.updated_at = datetime.utcnow()
        logger.info("Asset atualizado | tag={}", data.tag)
    session.flush()
    return asset


def get_asset_by_tag(session, tag: str) -> Optional[Asset]:
    return session.query(Asset).filter_by(tag=tag.strip().upper()).one_or_none()


# ---------- Leituras ----------

def insert_reading(session, data: SensorReadingSchema, asset_id: int, fonte_arquivo: str):
    status = _classify_status(data)
    reading = SensorReading(
        asset_id=asset_id,
        timestamp_leitura=data.timestamp_leitura,
        temperatura_c=data.temperatura_c,
        vibracao_mm_s=data.vibracao_mm_s,
        corrente_a=data.corrente_a,
        tensao_v=data.tensao_v,
        rpm=data.rpm,
        fator_potencia=data.fator_potencia,
        status=status,
        fonte_arquivo=fonte_arquivo,
    )
    session.add(reading)
    return reading


def _classify_status(data: SensorReadingSchema) -> str:
    """Heuristica simples baseada na ISO 10816 + temperatura.
    A IA das proximas sprints vai substituir/complementar isso."""
    if (data.temperatura_c is not None and data.temperatura_c >= 110) or \
       (data.vibracao_mm_s is not None and data.vibracao_mm_s >= 11.2):
        return "CRITICAL"
    if (data.temperatura_c is not None and data.temperatura_c >= 85) or \
       (data.vibracao_mm_s is not None and data.vibracao_mm_s >= 7.1):
        return "WARNING"
    return "OK"


# ---------- Logs de ingestao ----------

def create_ingestion_log(session, arquivo: str, formato: str) -> IngestionLog:
    log = IngestionLog(arquivo=arquivo, formato=formato, status="RUNNING")
    session.add(log)
    session.flush()
    return log


def finalize_ingestion_log(session, log, *, processados, com_erro, status, mensagem=""):
    log.fim = datetime.utcnow()
    log.duracao_ms = int((log.fim - log.inicio).total_seconds() * 1000)
    log.registros_processados = processados
    log.registros_com_erro = com_erro
    log.status = status
    log.mensagem = mensagem


def add_quality_events(session, events):
    for ev in events:
        session.add(ev)

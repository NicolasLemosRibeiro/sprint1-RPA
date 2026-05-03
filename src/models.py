"""Tabelas do banco (SQLAlchemy)."""

from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Asset(Base):
    """Cadastro de cada motor (Digital Twin estatico)."""

    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tag = Column(String(32), unique=True, nullable=False, index=True)
    nome = Column(String(120), nullable=False)
    fabricante = Column(String(80))
    modelo = Column(String(80))
    potencia_kw = Column(Float)
    tensao_nominal_v = Column(Float)
    corrente_nominal_a = Column(Float)
    rpm_nominal = Column(Float)
    localizacao = Column(String(120))
    data_instalacao = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    readings = relationship("SensorReading", back_populates="asset")

    def __repr__(self):
        return f"<Asset tag={self.tag} nome={self.nome}>"


class SensorReading(Base):
    """Leitura de sensor (uma linha = um snapshot no tempo)."""

    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False, index=True)
    timestamp_leitura = Column(DateTime, nullable=False, index=True)

    temperatura_c = Column(Float)
    vibracao_mm_s = Column(Float)
    corrente_a = Column(Float)
    tensao_v = Column(Float)
    rpm = Column(Float)
    fator_potencia = Column(Float)

    status = Column(String(16), default="OK")  # OK / WARNING / CRITICAL
    fonte_arquivo = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    asset = relationship("Asset", back_populates="readings")


class IngestionLog(Base):
    """Registro de cada execucao de ingestao de arquivo."""

    __tablename__ = "ingestion_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    arquivo = Column(String(255), nullable=False)
    formato = Column(String(10))  # csv / json
    registros_processados = Column(Integer, default=0)
    registros_com_erro = Column(Integer, default=0)
    status = Column(String(16))  # SUCCESS / PARTIAL / FAILED
    mensagem = Column(Text)
    inicio = Column(DateTime, default=datetime.utcnow)
    fim = Column(DateTime)
    duracao_ms = Column(Integer)


class DataQualityEvent(Base):
    """Erro de validacao em uma linha/campo especifico."""

    __tablename__ = "data_quality_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ingestion_log_id = Column(Integer, ForeignKey("ingestion_logs.id"), index=True)
    arquivo = Column(String(255))
    linha = Column(Integer)
    campo = Column(String(80))
    valor_recebido = Column(String(255))
    erro = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

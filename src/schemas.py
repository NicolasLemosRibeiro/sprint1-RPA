"""Schemas Pydantic - validacao das entradas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from src.config import settings


class AssetSchema(BaseModel):
    tag: str = Field(min_length=1, max_length=32)
    nome: str = Field(min_length=1, max_length=120)
    fabricante: Optional[str] = None
    modelo: Optional[str] = None
    potencia_kw: Optional[float] = None
    tensao_nominal_v: Optional[float] = None
    corrente_nominal_a: Optional[float] = None
    rpm_nominal: Optional[float] = None
    localizacao: Optional[str] = None
    data_instalacao: Optional[datetime] = None


class SensorReadingSchema(BaseModel):
    tag: str = Field(min_length=1, max_length=32)
    timestamp_leitura: datetime
    temperatura_c: Optional[float] = None
    vibracao_mm_s: Optional[float] = None
    corrente_a: Optional[float] = None
    tensao_v: Optional[float] = None
    rpm: Optional[float] = None
    fator_potencia: Optional[float] = None

    @field_validator("temperatura_c")
    @classmethod
    def _check_temp(cls, v):
        if v is None:
            return v
        if not (settings.TEMP_MIN_C <= v <= settings.TEMP_MAX_C):
            raise ValueError(
                f"temperatura_c={v} fora da faixa "
                f"[{settings.TEMP_MIN_C}, {settings.TEMP_MAX_C}]"
            )
        return v

    @field_validator("vibracao_mm_s")
    @classmethod
    def _check_vib(cls, v):
        if v is None:
            return v
        if v < 0 or v > settings.VIBRACAO_MAX_MM_S:
            raise ValueError(
                f"vibracao_mm_s={v} fora da faixa [0, {settings.VIBRACAO_MAX_MM_S}]"
            )
        return v

    @field_validator("rpm")
    @classmethod
    def _check_rpm(cls, v):
        if v is None:
            return v
        if not (settings.RPM_MIN <= v <= settings.RPM_MAX):
            raise ValueError(
                f"rpm={v} fora da faixa [{settings.RPM_MIN}, {settings.RPM_MAX}]"
            )
        return v

    @field_validator("fator_potencia")
    @classmethod
    def _check_fp(cls, v):
        if v is None:
            return v
        if not (0 <= v <= 1):
            raise ValueError(f"fator_potencia={v} fora da faixa [0, 1]")
        return v

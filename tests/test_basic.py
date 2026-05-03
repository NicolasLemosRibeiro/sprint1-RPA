"""Testes básicos das partes mais críticas (transformação e validação)."""

from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import ValidationError

from src.schemas import SensorReadingSchema
from src.transformation import (
    fahrenheit_to_celsius,
    in_s_to_mm_s,
    normalize_columns,
    normalize_row,
    parse_timestamp,
)
import pandas as pd


# ---------------- Conversões de unidade ----------------

def test_fahrenheit_to_celsius():
    assert fahrenheit_to_celsius(32) == pytest.approx(0)
    assert fahrenheit_to_celsius(212) == pytest.approx(100)


def test_in_s_to_mm_s():
    assert in_s_to_mm_s(1) == pytest.approx(25.4)


# ---------------- Timestamp ----------------

def test_parse_timestamp_iso():
    ts = parse_timestamp("2024-09-01T10:30:00")
    assert ts == datetime(2024, 9, 1, 10, 30, 0)


def test_parse_timestamp_br():
    ts = parse_timestamp("01/09/2024 10:30:00")
    assert ts == datetime(2024, 9, 1, 10, 30, 0)


def test_parse_timestamp_epoch_seconds():
    # 2024-09-01 10:30:00 UTC = 1725186600
    ts = parse_timestamp(1725186600)
    assert ts.year == 2024 and ts.month == 9 and ts.day == 1


# ---------------- Normalização de colunas ----------------

def test_normalize_columns_aliases():
    df = pd.DataFrame(
        [{"asset_tag": "MOT-001", "temperature": 60, "ts": "2024-09-01T10:00:00"}]
    )
    out = normalize_columns(df)
    assert "tag" in out.columns
    assert "temperatura_c" in out.columns
    assert "timestamp_leitura" in out.columns


def test_normalize_row_converte_fahrenheit():
    raw = {
        "tag": "mot-001",
        "timestamp_leitura": "2024-09-01T10:00:00",
        "temperatura_f": 212,
    }
    n = normalize_row(raw)
    assert n["tag"] == "MOT-001"
    assert n["temperatura_c"] == pytest.approx(100)
    assert "temperatura_f" not in n


def test_normalize_row_converte_in_s():
    raw = {
        "tag": "mot-002",
        "timestamp_leitura": "2024-09-01T10:00:00",
        "vibracao_in_s": 1.0,
    }
    n = normalize_row(raw)
    assert n["vibracao_mm_s"] == pytest.approx(25.4)


def test_normalize_row_json_heterogeneo_pandas_nan():
    """
    Quando o pandas lê um JSON misto (algumas linhas em °F, outras em °C),
    ele preenche as colunas ausentes com NaN. A normalização precisa tratar
    NaN como ausente para ainda fazer a conversão.
    """
    import math
    raw = {
        "tag": "MOT-001",
        "timestamp_leitura": "2024-09-01T10:00:00",
        "temperatura_c": float("nan"),  # como o pandas devolve
        "temperatura_f": 212,
    }
    n = normalize_row(raw)
    assert n["temperatura_c"] == pytest.approx(100)


# ---------------- Validação Pydantic ----------------

def test_schema_valido():
    s = SensorReadingSchema(
        tag="MOT-001",
        timestamp_leitura=datetime(2024, 9, 1, 10, 0, 0),
        temperatura_c=65.0,
        vibracao_mm_s=2.5,
        rpm=1750,
        fator_potencia=0.9,
    )
    assert s.tag == "MOT-001"


def test_schema_temperatura_fora_da_faixa():
    with pytest.raises(ValidationError):
        SensorReadingSchema(
            tag="MOT-001",
            timestamp_leitura=datetime.utcnow(),
            temperatura_c=999,  # fora da faixa
        )


def test_schema_fp_fora_da_faixa():
    with pytest.raises(ValidationError):
        SensorReadingSchema(
            tag="MOT-001",
            timestamp_leitura=datetime.utcnow(),
            fator_potencia=2.5,
        )

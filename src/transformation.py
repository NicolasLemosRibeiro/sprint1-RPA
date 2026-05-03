"""Normalizacao de colunas e conversao de unidades."""

from datetime import datetime
from typing import Any, Dict

import pandas as pd

# Aliases que aceitamos para cada coluna canonica.
# Cada sensor/sistema legado pode mandar a mesma info com nome diferente.
COLUMN_ALIASES = {
    "tag": ["tag", "asset_tag", "motor_tag", "asset", "motor", "id_ativo"],
    "timestamp_leitura": [
        "timestamp_leitura", "timestamp", "ts", "datetime", "data_hora", "data", "time",
    ],
    "temperatura_c": ["temperatura_c", "temperatura", "temp_c", "temperature", "temp"],
    "temperatura_f": ["temperatura_f", "temp_f", "temperature_f"],
    "vibracao_mm_s": ["vibracao_mm_s", "vibracao", "vibration", "vib_mm_s", "vib"],
    "vibracao_in_s": ["vibracao_in_s", "vib_in_s", "vibration_in_s"],
    "corrente_a": ["corrente_a", "corrente", "current", "current_a", "amp"],
    "tensao_v": ["tensao_v", "tensao", "voltage", "voltage_v", "volt"],
    "rpm": ["rpm", "rotation", "rotacao", "speed"],
    "fator_potencia": ["fator_potencia", "fp", "power_factor", "pf"],
}

# Mapa reverso (alias -> nome canonico) usado em normalize_columns
_REVERSE = {}
for canonical, aliases in COLUMN_ALIASES.items():
    for a in aliases:
        _REVERSE[a.lower()] = canonical


def normalize_columns(df):
    """Renomeia colunas para o nome canonico, ignorando case."""
    rename_map = {
        col: _REVERSE[col.lower()]
        for col in df.columns
        if col.lower() in _REVERSE
    }
    return df.rename(columns=rename_map)


def fahrenheit_to_celsius(f):
    return (f - 32) * 5.0 / 9.0


def in_s_to_mm_s(v):
    return v * 25.4


def parse_timestamp(value):
    """Aceita ISO, epoch (s ou ms) e formato brasileiro."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, (int, float)):
        if value > 10_000_000_000:  # heuristica: numero grande -> ms
            value = value / 1000
        return datetime.utcfromtimestamp(value)
    if isinstance(value, str):
        for fmt in (
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%d %H:%M:%S",
            "%d/%m/%Y %H:%M:%S",
            "%d/%m/%Y %H:%M",
        ):
            try:
                return datetime.strptime(value.strip().replace("Z", ""), fmt)
            except ValueError:
                continue
        # ultimo recurso
        return pd.to_datetime(value).to_pydatetime()
    raise ValueError(f"Timestamp nao reconhecido: {value!r}")


def normalize_row(row):
    """Aplica conversoes de unidade em uma linha (depois do normalize_columns)."""
    out = dict(row)

    # Importante: tirar NaN ANTES das checagens, porque pandas cria a coluna
    # com NaN quando o JSON eh heterogeneo (linha 1 manda °F, linha 2 manda °C).
    for k, v in list(out.items()):
        if isinstance(v, float) and pd.isna(v):
            out[k] = None

    def has(k):
        return out.get(k) is not None

    # Temperatura: se nao tem °C mas tem °F, converte
    if not has("temperatura_c") and has("temperatura_f"):
        out["temperatura_c"] = fahrenheit_to_celsius(float(out["temperatura_f"]))
    out.pop("temperatura_f", None)

    # Vibracao: se nao tem mm/s mas tem in/s, converte
    if not has("vibracao_mm_s") and has("vibracao_in_s"):
        out["vibracao_mm_s"] = in_s_to_mm_s(float(out["vibracao_in_s"]))
    out.pop("vibracao_in_s", None)

    if has("timestamp_leitura"):
        out["timestamp_leitura"] = parse_timestamp(out["timestamp_leitura"])

    if "tag" in out and isinstance(out["tag"], str):
        out["tag"] = out["tag"].strip().upper()

    return out

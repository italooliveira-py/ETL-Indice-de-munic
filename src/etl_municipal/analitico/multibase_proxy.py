"""Construção isolada de junções município-ano com disponibilidade presumida."""
from __future__ import annotations

from typing import Any

import pandas as pd


def classificar_elegibilidade(
    *,
    data_disponibilidade: Any,
    data_assinatura: Any,
    valor_presente: bool,
    evidencia: str,
) -> dict[str, Any]:
    """Classifica a célula sem promover proxy a PIT comprovado."""
    available = pd.Timestamp(data_disponibilidade) if data_disponibilidade is not None else pd.NaT
    signature = pd.Timestamp(data_assinatura) if data_assinatura is not None else pd.NaT
    if not valor_presente or pd.isna(available) or pd.isna(signature):
        level, eligible = "D", False
    elif available > signature:
        level, eligible = "D", False
    elif evidencia == "pit_comprovado":
        level, eligible = "A", True
    elif evidencia == "evento_parcial":
        level, eligible = "B", True
    elif evidencia == "proxy_calibrada":
        level, eligible = "C", True
    else:
        level, eligible = "D", False
    return {"nivel_evidencia": level, "elegivel": eligible, "data_disponibilidade_estimada": available, "idade_dias": (signature - available).days if eligible else None}


def selecionar_municipio_ano_asof(
    observacoes: pd.DataFrame,
    instrumentos: pd.DataFrame,
    *,
    value_cols: list[str],
    municipio_col: str = "codigo_ibge",
    assinatura_col: str = "data_assinatura",
) -> pd.DataFrame:
    """Seleciona a observação mais recente com valor e data antes da assinatura."""
    required_obs = {municipio_col, "data_disponibilidade_estimada", "nivel_evidencia", *value_cols}
    required_inst = {"nr_convenio", municipio_col, assinatura_col}
    if missing := required_obs - set(observacoes.columns):
        raise ValueError(f"observações sem colunas: {sorted(missing)}")
    if missing := required_inst - set(instrumentos.columns):
        raise ValueError(f"instrumentos sem colunas: {sorted(missing)}")
    obs = observacoes.copy()
    inst = instrumentos.copy()
    obs[municipio_col] = obs[municipio_col].astype("string")
    inst[municipio_col] = inst[municipio_col].astype("string")
    obs["_available"] = pd.to_datetime(obs["data_disponibilidade_estimada"], errors="coerce")
    inst["_signature"] = pd.to_datetime(inst[assinatura_col], errors="coerce")
    obs = obs.loc[obs["_available"].notna() & obs[value_cols].notna().any(axis=1) & obs["nivel_evidencia"].isin(["A", "B", "C"])].copy()
    joined = inst.merge(obs, on=municipio_col, how="left", suffixes=("", "_obs"))
    joined = joined.loc[joined["_available"].notna() & (joined["_available"] <= joined["_signature"])].copy()
    if joined.empty:
        return inst.iloc[0:0].copy().drop(columns=["_signature"], errors="ignore")
    joined = joined.sort_values(["nr_convenio", "_available"], kind="mergesort")
    return joined.drop_duplicates("nr_convenio", keep="last").drop(columns=["_signature", "_available"], errors="ignore").reset_index(drop=True)

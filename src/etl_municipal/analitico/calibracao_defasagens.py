"""Mecanismo genérico para cenários de disponibilidade temporal.

Proxies são hipóteses de disponibilidade e nunca são promovidas a evidência A.
"""
from __future__ import annotations

from typing import Any

import pandas as pd


VALID_LEVELS = {"A", "B", "C", "D"}


def estimar_disponibilidade(
    *,
    fonte: str,
    variavel: str,
    periodo_referencia_fim: Any,
    regra: dict[str, Any],
    data_previsao: Any,
    nivel_evidencia: str,
    data_observada: Any = None,
    politica_revisao: str = "desconhecida",
    municipio: Any = None,
) -> dict[str, Any]:
    """Estima disponibilidade e retorna o contrato auditável da regra."""
    if nivel_evidencia not in VALID_LEVELS:
        raise ValueError("nivel_evidencia deve ser A, B, C ou D")
    reference = pd.Timestamp(periodo_referencia_fim)
    forecast = pd.Timestamp(data_previsao)
    observed = pd.Timestamp(data_observada) if data_observada is not None else pd.NaT
    rule_type = regra.get("tipo")
    if rule_type == "observada":
        estimated = observed
    elif rule_type == "lag_dias":
        estimated = reference + pd.Timedelta(days=int(regra["dias"]))
    else:
        raise ValueError(f"tipo de regra não suportado: {rule_type}")
    level = nivel_evidencia
    eligible = bool(pd.notna(estimated) and estimated <= forecast and level != "D")
    if pd.notna(observed) and observed > forecast:
        level = "D"
        eligible = False
    return {
        "fonte": fonte,
        "variavel": variavel,
        "municipio": municipio,
        "periodo_referencia_fim": reference,
        "data_disponibilidade_estimada": estimated,
        "tipo_regra": rule_type,
        "defasagem_aplicada_dias": (estimated - reference).days if pd.notna(estimated) else None,
        "nivel_evidencia": level,
        "politica_revisao": politica_revisao,
        "elegivel_presumida": eligible,
        "justificativa": "observada" if rule_type == "observada" else "proxy explícita; não é comprovação documental",
        "id_regra": regra.get("id"),
        "data_previsao": forecast,
        "data_observada": observed,
    }


def calcular_metricas_proxy(
    frame: pd.DataFrame,
    *,
    data_estimada: str,
    data_observada: str,
) -> dict[str, Any]:
    """Mede erro somente nos pares observada/estimada comparáveis."""
    estimated = pd.to_datetime(frame[data_estimada], errors="coerce")
    observed = pd.to_datetime(frame[data_observada], errors="coerce")
    mask = estimated.notna() & observed.notna()
    if not mask.any():
        return {"observacoes_comparaveis": 0, "validacao": "inconclusiva", "antecipacao_indevida": None}
    errors = (estimated[mask] - observed[mask]).dt.days
    return {
        "observacoes_comparaveis": int(mask.sum()),
        "validacao": "completa" if mask.all() else "parcial",
        "erro_absoluto_mediano_dias": float(errors.abs().median()),
        "antecipacao_indevida": float((errors < 0).mean()),
    }


def quantis_lag(frame: pd.DataFrame, *, lag_col: str, group_cols: list[str] | None = None) -> pd.DataFrame:
    """Calcula quantis apenas sobre lags numéricos observáveis."""
    groups = group_cols or []
    valid = frame.loc[pd.to_numeric(frame[lag_col], errors="coerce").notna()].copy()
    valid[lag_col] = pd.to_numeric(valid[lag_col], errors="coerce")
    if valid.empty:
        return pd.DataFrame(columns=[*groups, "observacoes", "mediana", "p75", "p90", "p95", "maximo"])
    grouped = valid.groupby(groups, dropna=False) if groups else [((), valid)]
    rows = []
    for key, part in grouped:
        if not isinstance(key, tuple):
            key = (key,)
        row = dict(zip(groups, key))
        row.update({
            "observacoes": len(part),
            "mediana": part[lag_col].median(),
            "p75": part[lag_col].quantile(.75),
            "p90": part[lag_col].quantile(.90),
            "p95": part[lag_col].quantile(.95),
            "maximo": part[lag_col].max(),
        })
        rows.append(row)
    return pd.DataFrame(rows)

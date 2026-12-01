"""Contratos isolados para recuperação histórica DCA do SICONFI (Etapa 4P)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd

INDICATOR_COLUMNS = [
    "receita_corrente_bruta_realizada",
    "despesa_corrente_liquidada",
    "caixa_equivalentes",
    "restos_pagar_processados_inscritos",
    "restos_pagar_nao_processados_inscritos",
]


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _pick(items: pd.DataFrame, *, anexo: str, conta: str, coluna: str | None = None) -> pd.Series:
    mask = items["anexo"].eq(anexo) & items["cod_conta"].eq(conta)
    if coluna is not None:
        mask &= items["coluna"].astype("string").str.contains(coluna, case=False, regex=True, na=False)
    selected = items.loc[mask]
    if selected.empty:
        return pd.Series(dtype="object")
    # A conta-raiz e a coluna semântica formam uma chave única no DCA.
    if len(selected) > 1:
        selected = selected.drop_duplicates(subset=["cod_conta", "coluna"], keep="first")
    return selected.iloc[0]


def normalize_dca_items(payload: dict[str, Any], *, source_file: str | None = None, source_hash: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extrai os cinco indicadores sem somar contas agregadas e componentes."""
    items = pd.DataFrame(payload.get("items", []))
    if items.empty:
        return pd.DataFrame(columns=["codigo_ibge", "ano_consulta", *INDICATOR_COLUMNS]), pd.DataFrame()
    required = {"exercicio", "cod_ibge", "anexo", "cod_conta", "coluna", "valor"}
    missing = required.difference(items.columns)
    if missing:
        raise ValueError(f"resposta DCA sem campos: {sorted(missing)}")
    first = items.iloc[0]
    base = {"codigo_ibge": str(int(first["cod_ibge"])), "ano_consulta": int(first["exercicio"]),
            "periodo_referencia_fim": f"{int(first['exercicio'])}-12-31", "nivel_evidencia": "B",
            "tipo_proxy": "dca_evento_historico", "risco_revisao": "possivel",
            "arquivo_origem": source_file, "hash_origem": source_hash}
    specs = {
        "receita_corrente_bruta_realizada": ("DCA-Anexo I-C", "RO1.0.0.0.00.0.0", "Receitas Brutas Realizadas"),
        "despesa_corrente_liquidada": ("DCA-Anexo I-D", "DO3.0.00.00.00.00", "Despesas Liquidadas"),
        "caixa_equivalentes": ("DCA-Anexo I-AB", "P1.1.1.0.0.00.00", None),
        "restos_pagar_processados_inscritos": ("DCA-Anexo I-D", "DO3.0.00.00.00.00", "Restos a Pagar Processados"),
        "restos_pagar_nao_processados_inscritos": ("DCA-Anexo I-D", "DO3.0.00.00.00.00", "Restos a Pagar N.o Processados"),
    }
    row = dict(base)
    traces = []
    for name, (anexo, conta, coluna) in specs.items():
        hit = _pick(items, anexo=anexo, conta=conta, coluna=coluna)
        row[name] = pd.to_numeric(hit.get("valor"), errors="coerce") if not hit.empty else pd.NA
        traces.append({"indicador": name, "anexo": anexo, "cod_conta": conta, "coluna": coluna,
                       "status": "recuperado" if not hit.empty else "ausente",
                       "tipo_valor": "estoque_31_12" if name == "caixa_equivalentes" else "fluxo_ou_inscricao_anual"})
    return pd.DataFrame([row]), pd.DataFrame(traces)


def select_asof_observations(observations: pd.DataFrame, instruments: pd.DataFrame, *, scenario_days: int) -> pd.DataFrame:
    """Seleciona o último DCA disponível presumidamente antes da assinatura."""
    required_obs = {"codigo_ibge", "periodo_referencia_fim", "nivel_evidencia", *INDICATOR_COLUMNS}
    required_inst = {"nr_convenio", "codigo_ibge", "data_assinatura"}
    if missing := required_obs.difference(observations.columns):
        raise ValueError(f"observações sem colunas: {sorted(missing)}")
    if missing := required_inst.difference(instruments.columns):
        raise ValueError(f"instrumentos sem colunas: {sorted(missing)}")
    obs = observations.copy()
    inst = instruments.copy()
    obs["codigo_ibge"] = obs["codigo_ibge"].astype("string")
    inst["codigo_ibge"] = inst["codigo_ibge"].astype("string")
    obs["data_disponibilidade_estimada"] = pd.to_datetime(obs["periodo_referencia_fim"]) + pd.to_timedelta(scenario_days, unit="D")
    inst["data_assinatura"] = pd.to_datetime(inst["data_assinatura"], errors="coerce")
    joined = inst.merge(obs, on="codigo_ibge", how="left", suffixes=("", "_fiscal"))
    joined = joined.loc[joined["data_disponibilidade_estimada"].notna() & (joined["data_disponibilidade_estimada"] <= joined["data_assinatura"])].copy()
    if joined.empty:
        return inst.iloc[0:0].copy()
    joined["idade_dias_siconfi"] = (joined["data_assinatura"] - joined["data_disponibilidade_estimada"]).dt.days
    joined = joined.sort_values(["nr_convenio", "periodo_referencia_fim"], kind="mergesort")
    return joined.drop_duplicates("nr_convenio", keep="last").reset_index(drop=True)


def build_experimental_matrix(e06: pd.DataFrame, selected: pd.DataFrame, *, scenario: str) -> pd.DataFrame:
    if e06["nr_convenio"].duplicated().any():
        raise ValueError("E06 possui IDs duplicados")
    fiscal = selected.drop_duplicates("nr_convenio", keep="last").copy()
    fiscal = fiscal[["nr_convenio", *INDICATOR_COLUMNS, "periodo_referencia_fim", "data_disponibilidade_estimada", "idade_dias_siconfi"]]
    out = e06.copy().merge(fiscal, on="nr_convenio", how="left", validate="one_to_one", suffixes=("", "_siconfi"))
    out["cenario_siconfi"] = scenario
    return out


def diagnose_coverage(matrix: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for split, frame in matrix.groupby("split", dropna=False):
        for col in INDICATOR_COLUMNS:
            rows.append({"split": split, "indicador": col, "instrumentos": len(frame), "com_valor": int(frame[col].notna().sum()),
                         "municipios": int(frame.loc[frame[col].notna(), "codigo_ibge"].nunique()),
                         "y1": int(frame.loc[frame[col].notna(), "y_1_sem_desembolso_365"].eq(True).sum()),
                         "y0": int(frame.loc[frame[col].notna(), "y_1_sem_desembolso_365"].eq(False).sum())})
    return pd.DataFrame(rows)

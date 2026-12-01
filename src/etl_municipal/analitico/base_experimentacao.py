"""Contratos isolados para a base de experimentação da Entrega 3.

Este módulo prepara candidatos para experimentos futuros. Não treina modelos e não
altera nenhuma base publicada. Valores ausentes permanecem ausentes.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


def _dates(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    result = frame.copy()
    for column in columns:
        if column in result:
            result[column] = pd.to_datetime(result[column], errors="coerce")
    return result


def select_capag_point_in_time(capag: pd.DataFrame, municipalities: list[int] | None = None,
                               cutoff: pd.Timestamp | None = None) -> pd.DataFrame:
    """Remove revisões duplicadas, mantendo apenas publicações disponíveis no corte."""
    result = _dates(capag, ["data_disponibilidade", "data_publicacao"])
    if municipalities is not None:
        result = result[result["codigo_ibge"].isin(municipalities)]
    if cutoff is not None:
        result = result[result["data_disponibilidade"].notna() & (result["data_disponibilidade"] <= cutoff)]
    sort_columns = [c for c in ["codigo_ibge", "ano_base", "data_disponibilidade", "data_publicacao", "resource_id"] if c in result]
    result = result.sort_values(sort_columns, kind="mergesort")
    return result.drop_duplicates(["codigo_ibge", "ano_base"], keep="last").reset_index(drop=True)


def _capag_for_observation(capag: pd.DataFrame, code: Any, year: int) -> pd.Series | None:
    candidates = capag[(capag["codigo_ibge"].astype("string") == str(code)) & (capag["ano_base"] <= year)]
    candidates = candidates[candidates["data_disponibilidade"].notna() & (candidates["data_disponibilidade"] <= pd.Timestamp(year=year, month=12, day=31))]
    if candidates.empty:
        return None
    return candidates.sort_values(["ano_base", "data_disponibilidade", "data_publicacao"], kind="mergesort").iloc[-1]


def build_municipality_year_base(index: pd.DataFrame, capag: pd.DataFrame,
                                 execution: pd.DataFrame) -> pd.DataFrame:
    """Integra a grade publicada 223x5 e mantém os blocos separados."""
    base = index.copy()
    if "ano_referencia_indice" in base and "ano" not in base:
        base["ano"] = base["ano_referencia_indice"]
    base["ano"] = pd.to_numeric(base["ano"], errors="coerce").astype("Int64")
    base["codigo_ibge"] = pd.to_numeric(base["codigo_ibge"], errors="coerce").astype("Int64")
    base = base[base["ano"].between(2020, 2024)].copy()
    base = _dates(base, ["data_corte_indice"])
    cap = _dates(capag, ["data_disponibilidade", "data_publicacao"])
    cap = select_capag_point_in_time(cap, cutoff=pd.Timestamp("2024-12-31")) if not cap.empty else cap
    capag_fields = ["capag_classificacao", "endividamento_classificacao", "poupanca_corrente_classificacao", "liquidez_classificacao", "divida_consolidada_bruta", "receita_corrente_liquida", "disponibilidades", "insuficiencia_caixa", "obrigacoes_financeiras", "ano_base", "data_publicacao", "data_disponibilidade"]
    for field in capag_fields:
        base[f"capag_{field}"] = pd.NA
    for idx, row in base.iterrows():
        selected = _capag_for_observation(cap, int(row["codigo_ibge"]), int(row["ano"])) if {"codigo_ibge", "ano_base", "data_disponibilidade"}.issubset(cap.columns) else None
        if selected is not None:
            for field in capag_fields:
                base.at[idx, f"capag_{field}"] = selected.get(field, pd.NA)
    if not execution.empty:
        exec_frame = execution.copy()
        exec_frame["codigo_ibge"] = pd.to_numeric(exec_frame["codigo_ibge"], errors="coerce").astype("Int64")
        exec_frame["ano"] = pd.to_numeric(exec_frame["ano"], errors="coerce").astype("Int64")
        exec_frame = exec_frame.add_prefix("exec_").rename(columns={"exec_codigo_ibge": "codigo_ibge", "exec_ano": "ano"})
        base = base.merge(exec_frame, on=["codigo_ibge", "ano"], how="left", validate="one_to_one")
    base["capag_point_in_time_disponivel"] = base["capag_data_disponibilidade"].notna()
    base["emendas_incluidas_no_benchmark"] = False
    base["chave_municipio_ano"] = base["codigo_ibge"].astype("string") + "-" + base["ano"].astype("string")
    if base[["codigo_ibge", "ano"]].duplicated().any():
        raise ValueError("chave municipio-ano duplicada")
    return base.sort_values(["codigo_ibge", "ano"]).reset_index(drop=True)


def build_instrument_base(instruments: pd.DataFrame, prior_history: pd.DataFrame,
                          fiscal: pd.DataFrame) -> pd.DataFrame:
    """Consolida snapshots em uma linha por instrumento, preservando censura."""
    frame = _dates(instruments, ["data_assinatura", "data_maturidade_365", "data_corte", "data_proposta", "data_publicacao"])
    sort_columns = [c for c in ["nr_convenio", "data_assinatura", "data_corte"] if c in frame]
    frame = frame.sort_values(sort_columns, kind="mergesort")
    frame = frame.drop_duplicates("nr_convenio", keep="first").copy()
    frame["data_origem"] = frame["data_assinatura"]
    frame["data_corte_previsao"] = frame["data_origem"]
    frame["instrumento_censurado"] = frame["desfecho_365"].isna() | frame["estado_maturidade"].astype("string").str.startswith("censurado", na=False)
    frame["instrumento_maduro"] = ~frame["instrumento_censurado"]
    frame.loc[frame["instrumento_censurado"], "desfecho_365"] = pd.NA
    frame["elegibilidade_estatistica"] = frame["instrumento_maduro"]
    frame["motivo_elegibilidade"] = frame["instrumento_maduro"].map({True: "maduro_365", False: "censurado_365"})
    frame["preditores_temporais_status"] = "parcial_disponibilidade_exata_das_fontes"
    frame["emendas_incluidas_no_benchmark"] = False
    frame["historico_proprio_excluido"] = True
    keep = [c for c in frame.columns if c not in {"assinatura"}]
    result = frame[keep].reset_index(drop=True)
    if result["nr_convenio"].duplicated().any():
        raise ValueError("instrumento duplicado após consolidação")
    return result


def diagnostics(municipality_year: pd.DataFrame, instruments: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any], dict[str, Any]]:
    numeric = municipality_year.select_dtypes(include="number")
    correlations = numeric.corr(min_periods=10).stack().reset_index()
    correlations.columns = ["variavel_a", "variavel_b", "correlacao"]
    correlations = correlations[correlations["variavel_a"] < correlations["variavel_b"]]
    coverage = pd.DataFrame([{"base": "municipio_ano", "variavel": c, "n_observado": int(municipality_year[c].notna().sum()), "n_total": len(municipality_year), "cobertura": float(municipality_year[c].notna().mean())} for c in municipality_year.columns])
    mature = instruments[instruments["instrumento_maduro"]]
    stats = {
        "municipios": int(municipality_year["codigo_ibge"].nunique()),
        "anos": sorted(int(x) for x in municipality_year["ano"].dropna().unique()),
        "municipio_ano_observacoes": int(len(municipality_year)),
        "instrumentos_unicos": int(instruments["nr_convenio"].nunique()),
        "instrumentos_maduros": int(instruments["instrumento_maduro"].sum()),
        "instrumentos_censurados": int(instruments["instrumento_censurado"].sum()),
        "desfecho_positivo_maduro": int(mature["desfecho_365"].fillna(False).sum()),
        "desfecho_negativo_maduro": int((~mature["desfecho_365"].fillna(False)).sum()),
        "treinamento_executado": False,
        "emendas_no_benchmark": False,
    }
    splits = {"status": "proposta_condicionada", "embargo_dias": 365, "grupos": ["codigo_ibge"], "observacao": "validar tamanho por classe antes de qualquer treino", "periodos": [{"nome": "treino", "anos": [2020, 2021, 2022]}, {"nome": "validacao", "anos": [2023]}, {"nome": "teste", "anos": [2024]}]}
    return coverage, stats, {"correlacoes": correlations.to_dict(orient="records"), "splits": splits}


def write_package(package: dict[str, Any], destination: str | Path) -> dict[str, Any]:
    root = Path(destination)
    root.mkdir(parents=True, exist_ok=True)
    package["municipio_ano"].to_parquet(root / "municipio_ano_experimentacao.parquet", index=False)
    package["instrumentos"].to_parquet(root / "instrumentos_elegiveis.parquet", index=False)
    package["cobertura"].to_csv(root / "diagnostico_cobertura.csv", index=False)
    (root / "diagnostico_estatistico.json").write_text(json.dumps(package["diagnostico"], ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n", encoding="utf-8")
    (root / "proposta_splits_temporais.json").write_text(json.dumps(package["splits"], ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    manifest = {"schema": "experimentacao.v1", "linhas_municipio_ano": len(package["municipio_ano"]), "linhas_instrumentos": len(package["instrumentos"]), "hashes": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}}
    (root / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return manifest

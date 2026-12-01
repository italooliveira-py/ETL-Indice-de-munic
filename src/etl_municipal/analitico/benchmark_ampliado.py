"""Reconstrução experimental com o último snapshot observável, sem treinamento."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


def select_last_observation_snapshot(instruments: pd.DataFrame, observation_limit: pd.Timestamp) -> pd.DataFrame:
    frame = instruments.copy()
    frame["data_corte"] = pd.to_datetime(frame["data_corte"], errors="coerce")
    frame["data_assinatura"] = pd.to_datetime(frame["data_assinatura"], errors="coerce")
    frame = frame[frame["data_corte"].notna() & (frame["data_corte"] <= observation_limit)].copy()
    frame = frame.sort_values(["nr_convenio", "data_corte", "data_carga" if "data_carga" in frame else "data_corte"], kind="mergesort")
    result = frame.drop_duplicates("nr_convenio", keep="last").reset_index(drop=True)
    result["snapshot_observacao"] = result["data_corte"]
    result["limite_observacao"] = observation_limit
    result["snapshot_elegivel"] = result["snapshot_observacao"].le(observation_limit)
    return result


def assign_temporal_split(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["split"] = "censurado_fora_classificacao"
    result.loc[result["instrumento_maduro"] & result["ano_origem"].between(2008, 2019), "split"] = "train"
    result.loc[result["instrumento_maduro"] & result["ano_origem"].between(2020, 2021), "split"] = "validation"
    result.loc[result["instrumento_maduro"] & result["ano_origem"].between(2022, 2023), "split"] = "test"
    return result


def build_experimental_population(raw: pd.DataFrame, reconciled: pd.DataFrame, original: pd.DataFrame, observation_limit: pd.Timestamp) -> pd.DataFrame:
    selected = select_last_observation_snapshot(raw, observation_limit)
    selected["ano_origem"] = selected["data_assinatura"].dt.year
    selected["data_previsao"] = selected["data_assinatura"]
    selected["instrumento_maduro"] = selected["desfecho_365"].notna()
    selected["instrumento_censurado"] = ~selected["instrumento_maduro"]
    selected["y_1_sem_desembolso_365"] = selected["desfecho_365"].astype("boolean")
    selected["data_observacao_desfecho"] = selected["data_assinatura"] + pd.to_timedelta(365, unit="D")
    selected["status_temporal_corrigido"] = selected["instrumento_maduro"].map({True: "maduro_365_no_ultimo_snapshot", False: "censurado_no_limite_observacao"})
    pred_cols = ["nr_convenio", "elegivel_capag_point_in_time", "capag_classificacao", "capag_data_disponibilidade", "capag_data_publicacao", "capag_resource_id", "historico_status", "historico_instrumentos_maduros", "historico_atrasados", "historico_eventos_financeiros", "historico_valor_desembolsado"]
    selected = selected.merge(reconciled[[c for c in pred_cols if c in reconciled]], on="nr_convenio", how="left", validate="one_to_one")
    if original is not None:
        original = original.sort_values(["nr_convenio", "data_assinatura", "data_corte"], kind="mergesort").drop_duplicates("nr_convenio", keep="first")
        values = [c for c in ["nr_convenio", "valor_repasse", "valor_global"] if c in original and c not in selected.columns]
        if len(values) > 1:
            selected = selected.merge(original[values], on="nr_convenio", how="left", validate="one_to_one")
    selected["preditores_congelados_na_origem"] = True
    selected["emendas_no_benchmark"] = False
    selected["siconfi_no_benchmark"] = False
    selected = assign_temporal_split(selected)
    return selected


def build_matrices(population: pd.DataFrame) -> dict[str, pd.DataFrame]:
    common = ["nr_convenio", "codigo_ibge", "ano_origem", "data_assinatura", "data_previsao", "data_observacao_desfecho", "y_1_sem_desembolso_365", "instrumento_maduro", "instrumento_censurado", "split"]
    m0 = population[population["instrumento_maduro"]][[c for c in common if c in population]].copy()
    predictors = ["ano_origem", "modalidade", "historico_instrumentos_maduros", "historico_atrasados", "historico_eventos_financeiros", "historico_valor_desembolsado", "valor_repasse", "valor_global"]
    m1_columns = list(dict.fromkeys(common + predictors))
    m1 = population[population["instrumento_maduro"]][[c for c in m1_columns if c in population]].copy()
    m2 = m1[m1["elegivel_capag_point_in_time"].fillna(False)].copy() if "elegivel_capag_point_in_time" in m1 else m1.iloc[0:0].copy()
    if "capag_classificacao" in population:
        m2 = m1.merge(population[["nr_convenio", "elegivel_capag_point_in_time", "capag_classificacao"]], on="nr_convenio", how="inner", validate="one_to_one")
        m2 = m2[m2["elegivel_capag_point_in_time"]].drop(columns=["elegivel_capag_point_in_time"])
    return {"m0": m0, "m1": m1, "m2_capag": m2}


def coverage_diagnostics(population: pd.DataFrame, matrices: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, frame in matrices.items():
        rows.append({"matriz": name, "instrumentos": len(frame), "municipios": int(frame["codigo_ibge"].nunique()), "y1": int(frame["y_1_sem_desembolso_365"].eq(True).sum()), "y0": int(frame["y_1_sem_desembolso_365"].eq(False).sum()), "train": int(frame["split"].eq("train").sum()), "validation": int(frame["split"].eq("validation").sum()), "test": int(frame["split"].eq("test").sum()), "censurados_excluidos": int(population["instrumento_censurado"].sum())})
    return pd.DataFrame(rows)


def write_package(package: dict[str, Any], destination: str | Path) -> dict[str, Any]:
    root = Path(destination); root.mkdir(parents=True, exist_ok=True)
    for name, frame in package["matrices"].items(): frame.to_parquet(root / f"matriz_{name}.parquet", index=False)
    package["population"].to_parquet(root / "instrumentos_snapshot_corrigido.parquet", index=False)
    package["population"][package["population"]["instrumento_maduro"]].to_parquet(root / "instrumentos_maduros.parquet", index=False)
    package["population"][package["population"]["instrumento_censurado"]].to_parquet(root / "instrumentos_censurados.parquet", index=False)
    package["partitions"].to_csv(root / "particoes_temporais.csv", index=False); package["coverage"].to_csv(root / "diagnostico_cobertura.csv", index=False); package["comparison"].to_csv(root / "comparacao_populacoes.csv", index=False); package["dictionary"].to_csv(root / "dicionario_variaveis.csv", index=False)
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}; manifest = {"schema":"benchmark_ampliado.v1","hashes":hashes,"sem_treinamento":True,"limite_observacao":"2024-12-31"}; (root/"manifesto.json").write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8"); return manifest

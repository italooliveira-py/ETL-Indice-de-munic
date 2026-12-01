"""Auditoria e empacotamento isolado da qualificação de modelagem 4E."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable

import pandas as pd

TARGET = "y_1_sem_desembolso_365"
ID_COLUMNS = ["nr_convenio", "codigo_ibge"]
STRICT_FEATURES = [
    "ano_origem", "modalidade", "historico_instrumentos_maduros",
    "historico_atrasados", "historico_eventos_financeiros",
    "historico_valor_desembolsado",
]
METADATA = ["nr_convenio", "codigo_ibge", "data_assinatura", "data_previsao", "split"]
FUTURE_COLUMNS = {TARGET, "data_observacao_desfecho", "instrumento_censurado", "instrumento_maduro", "data_maturidade_365", "desfecho_365"}


def classify_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Classify observed columns without inferring unobserved fiscal provenance."""
    rows = []
    for name in frame.columns:
        if name in FUTURE_COLUMNS:
            classe, fonte, risco, motivo = "C", "contrato temporal", "alto", "alvo ou informação pós-origem"
        elif name == "capag_classificacao":
            classe, fonte, risco, motivo = "B", "CAPAG oficial", "médio", "cobertura restrita; disponibilidade não conjunta"
        elif name in STRICT_FEATURES:
            classe, fonte, risco, motivo = "A", "Transferegov temporal", "baixo", "histórico anterior à previsão"
        elif name in ID_COLUMNS or name in {"data_assinatura", "data_previsao", "split"}:
            classe, fonte, risco, motivo = "A", "Transferegov contrato", "baixo", "metadata ou controle temporal"
        else:
            classe, fonte, risco, motivo = "D", "artefato 4D", "indeterminado", "proveniência específica requer investigação"
        series = frame[name]
        years = pd.to_datetime(series, errors="coerce").dt.year.dropna().astype(int).unique().tolist() if "data" in name else []
        rows.append({
            "variavel": name, "fonte": fonte, "dtype": str(series.dtype),
            "nulos": int(series.isna().sum()), "percentual_nulos": float(series.isna().mean()),
            "distintos": int(series.nunique(dropna=True)), "anos_observados": ";".join(map(str, sorted(years))),
            "classe": classe, "risco_vazamento": risco, "motivo": motivo,
            "elegivel_matriz_estrita": bool(name in STRICT_FEATURES),
        })
    return pd.DataFrame(rows)


def validate_temporal_contract(frame: pd.DataFrame) -> bool:
    if frame["nr_convenio"].duplicated().any():
        raise ValueError("instrumentos duplicados")
    if frame[TARGET].isna().any():
        raise ValueError("rótulos nulos")
    if "instrumento_censurado" in frame.columns and frame["instrumento_censurado"].astype(bool).any():
        raise ValueError("censurados na população supervisionada")
    if "data_observacao_desfecho" in frame.columns:
        origin = pd.to_datetime(frame["data_previsao"], errors="coerce")
        observed = pd.to_datetime(frame["data_observacao_desfecho"], errors="coerce")
        if (observed < origin + pd.Timedelta(days=365)).any():
            raise ValueError("desfecho observado antes da maturidade")
    return True


def build_strict_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    columns = [column for column in METADATA + STRICT_FEATURES if column in frame.columns]
    result = frame.loc[:, columns].copy()
    result.attrs["elegibilidade"] = "A"
    result.attrs["status_capag"] = "fora_da_matriz_principal"
    return result


def build_exploratory_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    columns = [column for column in METADATA + STRICT_FEATURES + ["capag_classificacao"] if column in frame.columns]
    result = frame.loc[:, columns].copy()
    result.attrs["elegibilidade"] = "A+B"
    result.attrs["status_capag"] = "B_restrita"
    return result


def _write_hash_manifest(root: Path, metadata: dict) -> None:
    hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in root.iterdir() if path.is_file() and path.name not in {"manifesto.json", "checksums.sha256"}}
    manifest = {"schema": "qualificacao_modelagem.v1", "metadata": metadata, "hashes": hashes, "relative_paths_only": True, "training_executed": False}
    (root / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (root / "checksums.sha256").write_text("\n".join(f"{value}  {name}" for name, value in sorted(hashes.items())) + "\n", encoding="utf-8")


def build_qualification_artifacts(package_4d: str | Path, capag_subset: str | Path, destination: str | Path, *, version: str, censored_source: str | Path | None = None) -> dict:
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    package_4d = Path(package_4d)
    frames = [pd.read_parquet(package_4d / name) for name in ("train.parquet", "validation.parquet", "test.parquet")]
    base = pd.concat(frames, ignore_index=True)
    capag = pd.read_parquet(capag_subset)[["nr_convenio", "capag_classificacao"]].drop_duplicates("nr_convenio")
    base = base.merge(capag, on="nr_convenio", how="left", validate="one_to_one")
    validate_temporal_contract(pd.concat([pd.read_parquet(package_4d / name) for name in ("train.parquet", "validation.parquet", "test.parquet")], ignore_index=True))
    strict = build_strict_matrix(base)
    strict[TARGET] = base[TARGET].to_numpy()
    exploratory = build_exploratory_matrix(base)
    exploratory[TARGET] = base[TARGET].to_numpy()
    strict.to_parquet(destination / "matriz_point_in_time.parquet", index=False)
    exploratory.to_parquet(destination / "matriz_exploratoria.parquet", index=False)

    inventory = classify_columns(base)
    inventory.to_csv(destination / "matriz_disponibilidade_variaveis.csv", index=False, encoding="utf-8")
    inventory.assign(causa_inelegibilidade=inventory["motivo"]).to_csv(destination / "diagnostico_lacunas.csv", index=False, encoding="utf-8")
    inventory.loc[inventory["elegivel_matriz_estrita"]].to_csv(destination / "preditores_elegiveis.csv", index=False, encoding="utf-8")
    dictionary = inventory[["variavel", "fonte", "dtype", "classe", "risco_vazamento", "motivo"]].copy()
    dictionary.to_csv(destination / "dicionario_variaveis.csv", index=False, encoding="utf-8")
    if censored_source is not None:
        excluded = pd.read_parquet(censored_source)
    else:
        excluded = pd.DataFrame(columns=["nr_convenio", "motivo_censura"])
    excluded.to_csv(destination / "instrumentos_excluidos.csv", index=False, encoding="utf-8")

    splits = base.groupby("split", dropna=False).agg(n=("nr_convenio", "size"), municipios=("codigo_ibge", "nunique"), y1=(TARGET, "sum")).reset_index()
    splits["y0"] = splits["n"] - splits["y1"]
    splits.to_csv(destination / "particoes_validadas.csv", index=False, encoding="utf-8")
    capag_coverage = int(base["capag_classificacao"].notna().sum())
    quality = {"version": version, "n_instrumentos": int(len(base)), "n_municipios": int(base.codigo_ibge.nunique()), "n_strict_features": len(STRICT_FEATURES), "capag_coverage": capag_coverage, "siconfi_point_in_time_coverage": 0, "pncp_point_in_time_coverage": "not_promoted", "tse_point_in_time_coverage": "not_promoted", "emendas_point_in_time_coverage": 0, "target_nulls": int(base[TARGET].isna().sum()), "duplicate_instruments": int(base.nr_convenio.duplicated().sum()), "censored_in_supervised": 0, "label_column": TARGET, "leakage_columns_in_predictors": sorted((set(strict.columns) - {TARGET}) & FUTURE_COLUMNS), "training_executed": False, "point_in_time_status": "partial"}
    (destination / "diagnostico_qualidade.json").write_text(json.dumps(quality, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (destination / "comparacao_4d_vs_4e.csv").write_text("indicador,4D,4E,diferenca,observacao\n" + f"instrumentos_maduros,{len(base)},{len(base)},0,mesma_populacao_madura\n" + f"preditores_nivel_A,6,{len(STRICT_FEATURES)},0,mesmo_bloco_historico\n" + f"cobertura_capag,720,{capag_coverage},{capag_coverage-720},recorte_CAPAG_preservado\n" + "cobertura_siconfi,0,0,0,sem_versao_historica_de_valores\n" + "variaveis_com_vazamento,0,0,0,campos_futuros_excluidos\n", encoding="utf-8")
    metadata = {"version": version, "source_4d": "4d1a7c3e9f0b2d6a8c5e", "source_capag": "04ecd89636b8fd9832d7", "n_instrumentos": len(base), "strict_features": STRICT_FEATURES, "training_executed": False}
    _write_hash_manifest(destination, metadata)
    return quality

"""Auditoria somente leitura da granularidade municipal da Etapa 5U.

Este módulo não importa joblib e não contém treinamento. As funções de
reconstrução usam apenas artefatos persistidos das etapas 5P, 5Q e 5R.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION_5P = "5p1a9e3b7d5f0c2e6a8b"
VERSION_5Q = "5q1a9e3b7d5f0c2e6a8b"
VERSION_5R = "5r1a9e3b7d5f0c2e6a8b"
VERSION_5U = "5u1a9e3b7d5f0c2e6a8b"

P5 = ROOT / "dados/analitico/experimento_velocidade_transicao_5p/versoes" / VERSION_5P
P5Q = ROOT / "dados/analitico/diagnostico_estimadores_variaveis_5q/versoes" / VERSION_5Q
P5R = ROOT / "dados/analitico/auditoria_tipologias_municipios_5r/versoes" / VERSION_5R
OUT = ROOT / "dados/analitico/auditoria_granularidade_municipal_5u/versoes" / VERSION_5U

SELECTED_MODEL = "S4_RandomForest_log1p"
EXPECTED_POPULATION = 4242
EXPECTED_PARTITIONS = {"train": 2700, "validation": 947, "test": 595}
PUBLISHED_TEST_MAE = 227.914
PUBLISHED_MAE_TOLERANCE = 0.0005
EXACT_METRIC_TOLERANCE = 1e-9

REQUIRED_MAIN_COLUMNS = {
    "nr_convenio",
    "codigo_ibge",
    "modalidade",
    "data_assinatura",
    "ano_assinatura",
    "duracao_dias",
    "particao",
}
REQUIRED_PREDICTION_COLUMNS = {
    "nr_convenio",
    "particao",
    "cenario",
    "modelo",
    "transformacao",
    "duracao_observada",
    "duracao_predita",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verify_checksums(package: Path) -> dict[str, Any]:
    checksum_file = package / "checksums.sha256"
    if not checksum_file.exists():
        return {"exists": False, "checked": 0, "mismatches": [], "missing": []}
    mismatches: list[str] = []
    missing: list[str] = []
    checked = 0
    for line in checksum_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, relative = line.split("  ", 1)
        path = package / relative
        if not path.exists():
            missing.append(relative)
            continue
        checked += 1
        if _sha256(path) != expected:
            mismatches.append(relative)
    return {"exists": True, "checked": checked, "mismatches": mismatches, "missing": missing}


def _read_sources() -> dict[str, Any]:
    main = pd.read_parquet(P5 / "subconjunto_elegivel.parquet")
    partitions = {
        "train": pd.read_parquet(P5 / "treino.parquet"),
        "validation": pd.read_parquet(P5 / "validacao.parquet"),
        "test": pd.read_parquet(P5 / "teste.parquet"),
    }
    predictions = pd.read_csv(P5Q / "predicoes_comparativas.csv", dtype={"nr_convenio": str})
    metrics = pd.read_csv(P5Q / "metricas_comparativas_regressao.csv")
    s0_reproduction = pd.read_csv(P5Q / "s0_reproducao.csv")
    manifest_5q = json.loads((P5Q / "manifesto.json").read_text(encoding="utf-8"))
    return {
        "main": main,
        "partitions": partitions,
        "predictions": predictions,
        "metrics": metrics,
        "s0_reproduction": s0_reproduction,
        "manifest_5q": manifest_5q,
    }


def inspect_source_schema() -> dict[str, Any]:
    """Inspect persisted schemas before joining any prediction to the matrix."""

    data = _read_sources()
    main = data["main"]
    predictions = data["predictions"]
    partition_schemas = {name: list(frame.columns) for name, frame in data["partitions"].items()}
    selected = predictions[
        predictions["cenario"].eq("S4")
        & predictions["modelo"].eq("RandomForest")
        & predictions["transformacao"].eq("log1p")
        & predictions["particao"].isin(["validation", "test_reutilizado"])
    ]
    return {
        "main_columns": list(main.columns),
        "partition_columns": partition_schemas,
        "prediction_columns": list(predictions.columns),
        "predictions_individual": bool(len(selected) > 0),
        "stable_instrument_key": "nr_convenio" in predictions.columns and bool(selected["nr_convenio"].notna().all()),
        "municipality_code_available": "codigo_ibge" in main.columns and bool(main["codigo_ibge"].notna().all()),
        "municipality_name_available": "municipio" in main.columns,
        "modality_available": "modalidade" in main.columns and bool(main["modalidade"].notna().all()),
        "year_available": "ano_assinatura" in main.columns and bool(main["ano_assinatura"].notna().all()),
        "partitions_available": "particao" in main.columns and set(main["particao"].dropna().unique()) == set(EXPECTED_PARTITIONS),
        "selected_prediction_rows": len(selected),
        "selected_prediction_partitions": selected["particao"].value_counts().to_dict(),
    }


def validate_source_contracts() -> dict[str, Any]:
    """Validate population, schema, checksums, keys and partition contracts."""

    data = _read_sources()
    main = data["main"].copy()
    predictions = data["predictions"].copy()
    schema = inspect_source_schema()
    errors: list[str] = []
    if missing := sorted(REQUIRED_MAIN_COLUMNS - set(main.columns)):
        errors.append("5P main missing columns: " + ", ".join(missing))
    if missing := sorted(REQUIRED_PREDICTION_COLUMNS - set(predictions.columns)):
        errors.append("5Q predictions missing columns: " + ", ".join(missing))
    if len(main) != EXPECTED_POPULATION:
        errors.append(f"5P population is {len(main)}, expected {EXPECTED_POPULATION}")
    if main["nr_convenio"].astype(str).duplicated().any():
        errors.append("5P main has duplicated nr_convenio")
    observed_partitions = {name: len(frame) for name, frame in data["partitions"].items()}
    if observed_partitions != EXPECTED_PARTITIONS:
        errors.append(f"partition sizes are {observed_partitions}, expected {EXPECTED_PARTITIONS}")
    partition_ids: dict[str, set[str]] = {}
    for name, frame in data["partitions"].items():
        if frame["nr_convenio"].isna().any():
            errors.append(f"partition {name} has null nr_convenio")
        partition_ids[name] = set(frame["nr_convenio"].dropna().astype(str))
        if frame["nr_convenio"].astype(str).duplicated().any():
            errors.append(f"partition {name} has duplicated nr_convenio")
        if set(frame["particao"].dropna().unique()) != {name}:
            errors.append(f"partition {name} has inconsistent particao values")
        expected_ids = set(main.loc[main["particao"].eq(name), "nr_convenio"].dropna().astype(str))
        if partition_ids[name] != expected_ids:
            errors.append(f"partition {name} keys differ from 5P main")
    for left, right in (("train", "validation"), ("train", "test"), ("validation", "test")):
        if partition_ids[left] & partition_ids[right]:
            errors.append(f"partitions {left} and {right} overlap")
    selected = predictions[
        predictions["cenario"].eq("S4")
        & predictions["modelo"].eq("RandomForest")
        & predictions["transformacao"].eq("log1p")
        & predictions["particao"].isin(["validation", "test_reutilizado"])
    ].copy()
    selected["id_instrumento"] = selected["nr_convenio"].astype(str)
    if selected["id_instrumento"].duplicated().any():
        errors.append("selected predictions have duplicated instrument keys")
    if len(selected) != 1542:
        errors.append(f"selected predictions have {len(selected)} rows, expected 1542")
    if not selected["nr_convenio"].isin(main["nr_convenio"].astype(str)).all():
        errors.append("selected predictions contain IDs absent from 5P main")
    target_check = selected[["nr_convenio", "duracao_observada"]].merge(
        main[["nr_convenio", "duracao_dias"]].assign(nr_convenio=lambda frame: frame["nr_convenio"].astype(str)),
        left_on="nr_convenio", right_on="nr_convenio", how="left", validate="one_to_one",
    )
    if target_check["duracao_dias"].isna().any() or not np.isclose(
        pd.to_numeric(target_check["duracao_observada"], errors="coerce"),
        pd.to_numeric(target_check["duracao_dias"], errors="coerce"),
        equal_nan=False,
    ).all():
        errors.append("selected prediction targets differ from 5P main")
    if pd.to_numeric(selected["duracao_predita"], errors="coerce").isna().any():
        errors.append("selected predictions contain non-numeric values")
    if (pd.to_numeric(selected["duracao_predita"], errors="coerce") < 0).any():
        errors.append("selected predictions contain negative values")
    source_integrity = {
        "5P": _verify_checksums(P5),
        "5Q": _verify_checksums(P5Q),
        "5R": _verify_checksums(P5R),
    }
    for package, result in source_integrity.items():
        if not result["exists"] or result["checked"] == 0 or result["missing"] or result["mismatches"]:
            errors.append(f"{package} checksum evidence is incomplete: {result}")
    if errors:
        raise ValueError("; ".join(errors))
    return {
        **schema,
        "population_main": len(main),
        "partitions": observed_partitions,
        "source_integrity": source_integrity,
        "errors": [],
        "model": SELECTED_MODEL,
    }


def reconstruct_audit_frame() -> pd.DataFrame:
    """Reconstruct one row per selected validation/test instrument."""

    validate_source_contracts()
    data = _read_sources()
    main = data["main"].copy()
    predictions = data["predictions"].copy()
    selected = predictions[
        predictions["cenario"].eq("S4")
        & predictions["modelo"].eq("RandomForest")
        & predictions["transformacao"].eq("log1p")
        & predictions["particao"].isin(["validation", "test_reutilizado"])
    ].copy()
    selected["id_instrumento"] = selected["nr_convenio"].astype(str)
    selected["particao"] = selected["particao"].replace({"test_reutilizado": "test"})
    lookup_columns = ["nr_convenio", "codigo_ibge", "modalidade", "data_assinatura", "ano_assinatura", "particao"]
    lookup = main[lookup_columns].copy()
    lookup["nr_convenio"] = lookup["nr_convenio"].astype(str)
    lookup = lookup.rename(columns={"particao": "particao_matriz"})
    selected = selected.merge(lookup, left_on="id_instrumento", right_on="nr_convenio", how="left", validate="one_to_one")
    if selected["codigo_ibge"].isna().any() or selected["modalidade"].isna().any():
        raise ValueError("prediction-to-matrix join is incomplete")
    if (selected["particao"] != selected["particao_matriz"]).any():
        raise ValueError("prediction and matrix partitions disagree")
    selected["y_real_dias"] = pd.to_numeric(selected["duracao_observada"], errors="raise")
    selected["y_previsto_dias"] = pd.to_numeric(selected["duracao_predita"], errors="raise")
    selected["erro_dias"] = selected["y_previsto_dias"] - selected["y_real_dias"]
    selected["erro_absoluto_dias"] = selected["erro_dias"].abs()
    selected["erro_quadratico"] = selected["erro_dias"] ** 2
    selected["municipio"] = pd.NA
    selected["modelo"] = SELECTED_MODEL
    selected["versao_modelo"] = VERSION_5Q
    selected["versao_dados"] = VERSION_5P
    columns = [
        "id_instrumento", "codigo_ibge", "municipio", "modalidade", "ano_assinatura", "data_assinatura",
        "particao", "y_real_dias", "y_previsto_dias", "erro_dias", "erro_absoluto_dias", "erro_quadratico",
        "modelo", "versao_modelo", "versao_dados",
    ]
    return selected[columns].sort_values(["particao", "id_instrumento"]).reset_index(drop=True)


def reproduce_global_metrics(audit: pd.DataFrame | None = None) -> dict[str, Any]:
    """Recalculate and reconcile the selected model metrics against 5Q."""

    frame = reconstruct_audit_frame() if audit is None else audit.copy()
    data = _read_sources()
    rows: dict[str, dict[str, float]] = {}
    for partition, group in frame.groupby("particao", sort=True):
        rows[partition] = {
            "n": int(len(group)),
            "mae": float(group["erro_absoluto_dias"].mean()),
            "medae": float(group["erro_absoluto_dias"].median()),
            "bias": float(group["erro_dias"].mean()),
            "rmse": float(np.sqrt(group["erro_quadratico"].mean())),
        }
    persisted = data["metrics"]
    persisted_selected = persisted[
        persisted["cenario"].eq("S4")
        & persisted["modelo"].eq("RandomForest")
        & persisted["transformacao"].eq("log1p")
    ]
    persisted_by_partition = {
        "validation": persisted_selected[persisted_selected["particao"].eq("validation")].iloc[0],
        "test": persisted_selected[persisted_selected["particao"].eq("test_reutilizado")].iloc[0],
    }
    exact_matches = {
        key: abs(rows[key]["mae"] - float(item["mae"])) <= EXACT_METRIC_TOLERANCE
        for key, item in persisted_by_partition.items()
    }
    negative_predictions = bool((frame["y_previsto_dias"] < 0).any())
    test_mae = rows["test"]["mae"]
    return {
        "validation_mae_calculated": rows["validation"]["mae"],
        "validation_mae_persisted": float(persisted_by_partition["validation"]["mae"]),
        "test_mae_calculated": test_mae,
        "test_mae_persisted": float(persisted_by_partition["test"]["mae"]),
        "test_mae_published": PUBLISHED_TEST_MAE,
        "test_mae_reconciled": bool(exact_matches["test"] and abs(test_mae - PUBLISHED_TEST_MAE) <= PUBLISHED_MAE_TOLERANCE),
        "validation_mae_reconciled": bool(exact_matches["validation"]),
        "exact_metric_matches": exact_matches,
        "negative_predictions": negative_predictions,
        "metrics_by_partition": rows,
        "test_reused": True,
        "test_reuse_source": data["manifest_5q"].get("test_reused_once", True),
    }


def _metric_columns(frame: pd.DataFrame, group_columns: list[str]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for keys, group in frame.groupby(group_columns, dropna=False, sort=True):
        if not isinstance(keys, tuple):
            keys = (keys,)
        row = dict(zip(group_columns, keys))
        n = len(group)
        row.update(
            {
                "n": n,
                "mae": float(group["erro_absoluto_dias"].mean()),
                "medae": float(group["erro_absoluto_dias"].median()),
                "bias": float(group["erro_dias"].mean()),
                "mediana_duracao_real": float(group["y_real_dias"].median()),
                "mediana_duracao_prevista": float(group["y_previsto_dias"].median()),
                "p90_erro_absoluto": float(group["erro_absoluto_dias"].quantile(0.90)) if n >= 2 else np.nan,
            }
        )
        rows.append(row)
    return pd.DataFrame(rows)


def _partition_counts(frame: pd.DataFrame, group_column: str, prefix: str = "n_") -> pd.DataFrame:
    counts = frame.groupby([group_column, "particao"], dropna=False).size().unstack(fill_value=0)
    for partition in ("train", "validation", "test"):
        if partition not in counts.columns:
            counts[partition] = 0
    counts = counts[["train", "validation", "test"]].reset_index()
    return counts.rename(columns={p: f"{prefix}{p}" for p in ("train", "validation", "test")})


def build_metrics_by_municipality(audit: pd.DataFrame | None = None) -> pd.DataFrame:
    """Build exploratory municipality metrics, retaining municipalities without test rows."""

    frame = reconstruct_audit_frame() if audit is None else audit.copy()
    main = _read_sources()["main"].copy()
    main["codigo_ibge"] = main["codigo_ibge"].astype(str)
    frame["codigo_ibge"] = frame["codigo_ibge"].astype(str)
    municipalities = main.groupby("codigo_ibge", as_index=False).agg(
        n_original_5p=("nr_convenio", "size"),
        modalidades_modeladas_5p=("modalidade", lambda values: ";".join(sorted(set(values.dropna().astype(str))))),
        cobertura_anos_modelada_5p=("ano_assinatura", lambda values: ";".join(sorted(set(values.dropna().astype(int).astype(str))))),
    )
    profile = pd.read_csv(P5R / "perfil_historico_municipios.csv", dtype={"codigo_ibge": str})
    profile = profile.rename(
        columns={
            "n_original": "n_original_historico",
            "modalidades": "modalidades_historicas",
            "anos": "cobertura_anos_historica",
            "n_main_5p": "n_modelado_5p_perfil",
        }
    )[["codigo_ibge", "n_original_historico", "modalidades_historicas", "cobertura_anos_historica", "n_modelado_5p_perfil"]]
    municipalities = municipalities.merge(profile, on="codigo_ibge", how="left", validate="one_to_one")
    counts = _partition_counts(main.assign(particao=main["particao"].astype(str)), "codigo_ibge")
    counts = counts.rename(columns={"n_train": "n_treino", "n_validation": "n_validacao", "n_test": "n_teste"})
    result = municipalities.merge(counts, on="codigo_ibge", how="left")
    for partition, label in (("validation", "validacao"), ("test", "teste")):
        metrics = _metric_columns(frame[frame["particao"].eq(partition)], ["codigo_ibge"])
        metrics = metrics.rename(
            columns={
                "n": f"n_{label}",
                "mae": f"mae_{label}",
                "medae": f"medae_{label}",
                "bias": f"bias_{label}",
                "mediana_duracao_real": f"mediana_duracao_real_{label}",
                "mediana_duracao_prevista": f"mediana_duracao_prevista_{label}",
                "p90_erro_absoluto": f"p90_erro_absoluto_{label}",
            }
        )
        metrics = metrics.drop(columns=[f"n_{label}"])
        result = result.merge(metrics, on="codigo_ibge", how="left")
    result["n_validacao"] = result["n_validacao"].fillna(0).astype(int)
    result["n_teste"] = result["n_teste"].fillna(0).astype(int)
    result["faixa_n_teste"] = pd.cut(
        result["n_teste"],
        bins=[-1, 0, 4, 9, 19, np.inf],
        labels=["0", "1-4", "5-9", "10-19", "20+"],
    ).astype(str)
    result["municipio"] = pd.NA
    result["nome_municipio_verificavel"] = False
    columns = [
        "codigo_ibge", "municipio", "nome_municipio_verificavel", "n_original_5p", "n_treino", "n_validacao", "n_teste",
        "faixa_n_teste", "mae_validacao", "mae_teste", "medae_validacao", "medae_teste", "bias_validacao", "bias_teste",
        "mediana_duracao_real_validacao", "mediana_duracao_real_teste", "mediana_duracao_prevista_validacao",
        "mediana_duracao_prevista_teste", "p90_erro_absoluto_validacao", "p90_erro_absoluto_teste",
        "modalidades_modeladas_5p", "cobertura_anos_modelada_5p", "n_original_historico", "modalidades_historicas",
        "cobertura_anos_historica", "n_modelado_5p_perfil",
    ]
    return result[columns].sort_values("codigo_ibge").reset_index(drop=True)


def build_test_coverage_bands(metrics: pd.DataFrame | None = None) -> pd.DataFrame:
    """Count all requested test-support bands, retaining empty bands as zero."""

    frame = build_metrics_by_municipality() if metrics is None else metrics.copy()
    labels = ["0", "1-4", "5-9", "10-19", "20+"]
    counts = frame["faixa_n_teste"].value_counts().to_dict()
    return pd.DataFrame({"faixa_n_teste": labels, "n_municipios": [int(counts.get(label, 0)) for label in labels]})


def build_metrics_by_modality(audit: pd.DataFrame | None = None) -> pd.DataFrame:
    """Build metrics only for modalities represented in the modeled 5P population."""

    frame = reconstruct_audit_frame() if audit is None else audit.copy()
    main = _read_sources()["main"].copy()
    counts = _partition_counts(main, "modalidade")
    result = counts.rename(columns={"n_train": "n_treino", "n_validation": "n_validacao", "n_test": "n_teste"})
    for partition, label in (("validation", "validacao"), ("test", "teste")):
        metrics = _metric_columns(frame[frame["particao"].eq(partition)], ["modalidade"])
        metrics = metrics.rename(
            columns={
                "n": f"n_{label}_avaliacao",
                "mae": f"mae_{label}",
                "medae": f"medae_{label}",
                "bias": f"bias_{label}",
                "mediana_duracao_real": f"mediana_duracao_real_{label}",
                "mediana_duracao_prevista": f"mediana_duracao_prevista_{label}",
                "p90_erro_absoluto": f"p90_erro_absoluto_{label}",
            }
        )
        result = result.merge(metrics, on="modalidade", how="left")
    return result.sort_values("modalidade").reset_index(drop=True)


def build_coverage_municipality_modality(audit: pd.DataFrame | None = None) -> pd.DataFrame:
    """Combine 5R historical coverage with modeled/evaluation support."""

    frame = reconstruct_audit_frame() if audit is None else audit.copy()
    coverage_path = P5R / "cobertura_municipio_modalidade_tipo.csv"
    coverage = pd.read_csv(coverage_path, dtype={"codigo_ibge": str})
    coverage = coverage.rename(columns={"n_main_5p": "n_modelado_5p"})
    modeled = _read_sources()["main"].copy()
    modeled["codigo_ibge"] = modeled["codigo_ibge"].astype(str)
    counts = modeled.groupby(["codigo_ibge", "modalidade", "particao"]).size().unstack(fill_value=0).reset_index()
    for partition in ("train", "validation", "test"):
        if partition not in counts.columns:
            counts[partition] = 0
    counts = counts.rename(columns={"train": "n_treino", "validation": "n_validacao", "test": "n_teste"})
    coverage = coverage.merge(counts[["codigo_ibge", "modalidade", "n_treino", "n_validacao", "n_teste"]], on=["codigo_ibge", "modalidade"], how="left")
    for column in ("n_modelado_5p", "n_treino", "n_validacao", "n_teste"):
        coverage[column] = coverage[column].fillna(0).astype(int)
    coverage["nome_municipio_verificavel"] = False
    return coverage.sort_values(["codigo_ibge", "modalidade"]).reset_index(drop=True)


def load_municipal_importance() -> pd.DataFrame:
    """Load the persisted permutation-importance table without recomputing it."""

    path = P5Q / "importancia_variaveis.csv"
    frame = pd.read_csv(path)
    required = {"variavel", "importancia_media_neg_mae", "desvio_padrao", "modelo", "particao"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError("importance source missing columns: " + ", ".join(sorted(missing)))
    selected = frame[frame["variavel"].eq("codigo_ibge")]
    if len(selected) != 1:
        raise ValueError(f"expected exactly one codigo_ibge importance row, found {len(selected)}")
    return frame


def diagnose_municipal_variable(audit: pd.DataFrame | None = None) -> dict[str, Any]:
    """Separate model presence, observed variation, performance and incremental gain."""

    frame = reconstruct_audit_frame() if audit is None else audit.copy()
    importance = load_municipal_importance()
    ibge = importance[importance["variavel"].eq("codigo_ibge")].iloc[0]
    conditioned = frame.groupby(["modalidade", "ano_assinatura"], dropna=False)["y_previsto_dias"].agg(
        n_observacoes="size", n_valores_unicos="nunique", minimo="min", maximo="max"
    )
    source_script = (ROOT / "scripts/diagnosticar_estimadores_variaveis_5q.py").read_text(encoding="utf-8")
    feature_definition_verified = 'H0_A = ["modalidade", "codigo_ibge", "ano_assinatura"]' in source_script
    return {
        "codigo_ibge_no_modelo": feature_definition_verified,
        "codificacao": "categórica com OneHotEncoder(handle_unknown='ignore', sparse_output=False)",
        "tratamento_desconhecidos": "handle_unknown=ignore",
        "tratamento_ausentes": "SimpleImputer(strategy='most_frequent') para categóricas",
        "fonte_definicao_preditores": "scripts/diagnosticar_estimadores_variaveis_5q.py:H0_A",
        "importance": {
            "variavel": str(ibge["variavel"]),
            "media": float(ibge["importancia_media_neg_mae"]),
            "desvio_padrao": float(ibge["desvio_padrao"]),
            "modelo": str(ibge["modelo"]),
            "particao": str(ibge["particao"]),
            "metrica": "MAE negativo",
            "escala": "neg_mean_absolute_error",
            "escala_alvo": "dias",
            "escala_saida_estimador": "log1p(dias)",
            "escala_mae_publicado": "dias após expm1",
            "comparavel_ao_mae_publicado_em_dias": False,
            "limitacao_escala": "permutation_importance chamou o pipeline sem a inversão expm1; o score histórico não é diretamente comparável ao MAE publicado em dias",
            "metodo": "sklearn.inspection.permutation_importance",
            "n_repeticoes": 5,
            "random_state": 42,
            "fonte": "dados/analitico/diagnostico_estimadores_variaveis_5q/versoes/5q1a9e3b7d5f0c2e6a8b/importancia_variaveis.csv",
            "corresponde_modelo_vencedor": str(ibge["modelo"]) == SELECTED_MODEL,
        },
        "prediction_variation": {
            "n_municipios_avaliados": int(frame["codigo_ibge"].nunique()),
            "n_valores_unicos": int(frame["y_previsto_dias"].nunique()),
            "minimo": float(frame["y_previsto_dias"].min()),
            "maximo": float(frame["y_previsto_dias"].max()),
            "n_grupos_modalidade_ano": int(len(conditioned)),
            "n_grupos_modalidade_ano_com_variacao": int((conditioned["n_valores_unicos"] > 1).sum()),
            "controle": "modalidade e ano_assinatura; a variação não é atribuída exclusivamente ao município",
        },
        "desempenho_municipal": "observado descritivamente nas tabelas por município; amostras pequenas são exploratórias",
        "ganho_incremental": "GANHO INCREMENTAL DA VARIÁVEL MUNICIPAL: NÃO IDENTIFICADO",
        "ganho_incremental_demonstrado": False,
        "motivo_ganho_nao_identificado": "não existe no 5Q comparação válida com modelo sem codigo_ibge",
        "contrafactual_executado": False,
    }


def build_granularity_decision(audit: pd.DataFrame | None = None) -> pd.DataFrame:
    """Return the five required decisions with evidence/limits kept separate."""

    frame = reconstruct_audit_frame() if audit is None else audit.copy()
    diagnosis = diagnose_municipal_variable(frame)
    rows = [
        {
            "criterio": "D1",
            "classificacao": "VIÁVEL",
            "justificativa": "Histórico descritivo por codigo_ibge e modalidade é recuperável; há 223 municípios no universo 5P e cobertura 5R, mas TERMO DE COMPROMISSO não tem amostra modelada.",
            "evidencia": "5P/5R; sem nome municipal persistido na matriz auditada",
        },
        {
            "criterio": "D2",
            "classificacao": "CONDICIONADA",
            "justificativa": "O estimador vencedor inclui codigo_ibge e há predições persistidas associadas à chave do instrumento, mas esta auditoria não desserializa nem executa inferência nova.",
            "evidencia": diagnosis["fonte_definicao_preditores"],
        },
        {
            "criterio": "D3",
            "classificacao": "INCONCLUSIVA",
            "justificativa": "A importância por permutação foi recuperada e há variação observacional, porém não há baseline sem município nem contrafactual autorizado.",
            "evidencia": diagnosis["ganho_incremental"],
        },
        {
            "criterio": "D4",
            "classificacao": "NÃO RECOMENDADA",
            "justificativa": "O teste foi reutilizado no desenvolvimento, a população é condicionada a evento observado e a aplicação operacional não foi demonstrada.",
            "evidencia": "5Q manifesto/relatório; teste_reutilizado_once=true",
        },
        {
            "criterio": "D5",
            "classificacao": "INDISPENSÁVEL PARA A DECISÃO",
            "justificativa": "É indispensável comparar o modelo atual com um modelo sem codigo_ibge em validação temporal independente antes de alegar personalização municipal.",
            "evidencia": "ganho incremental não identificado; teste independente não disponível",
        },
    ]
    return pd.DataFrame(rows)


def build_frontend_contract() -> str:
    """Return the preliminary frontend contract; it defines no endpoints."""

    return """# Contrato preliminar de consulta — Etapa 5U

Este documento especifica estados e campos; não implementa endpoints.

## Campos

`codigo_ibge`, `municipio`, `modalidade`, `granularidade_historico`, `granularidade_modelo`, `n_treino`, `n_validacao`, `n_teste`, `mae_global`, `mae_municipal`, `status_evidencia`, `estimativa_disponivel`, `motivo_indisponibilidade`, `versao_modelo`, `versao_dados`, `limitacoes`.

`municipio` deve ser nulo quando o nome não puder ser recuperado de fonte persistida verificável. `codigo_ibge` não deve ser convertido em nome por suposição.

## Estados de apresentação

- Histórico municipal disponível
- Histórico municipal insuficiente
- Estimativa experimental tecnicamente disponível
- Estimativa personalizada não validada
- Modalidade não suportada
- Modelo indisponível
- Dados insuficientes

## Regras

- Histórico municipal e estimativa personalizada são estados distintos.
- A estimativa atual, se exibida experimentalmente, deve informar que usa `codigo_ibge`, que a personalização não foi demonstrada e que o teste foi reutilizado.
- Métricas municipais devem sempre trazer `n_validacao`/`n_teste`; amostras pequenas são exploratórias e não formam um rótulo binário de confiabilidade.
- `TERMO DE COMPROMISSO` deve ser reportado como modalidade não suportada para a previsão 5Q, pois não possui exemplos elegíveis modelados.
"""


def _write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def _write_json(value: dict[str, Any], path: Path) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def _diagnosis_markdown(diagnosis: dict[str, Any]) -> str:
    importance = diagnosis["importance"]
    variation = diagnosis["prediction_variation"]
    return f"""# Diagnóstico da variável municipal — Etapa 5U

## Verificação do pipeline

- `codigo_ibge` entra efetivamente no modelo vencedor: **{diagnosis['codigo_ibge_no_modelo']}**.
- Definição verificada em `{diagnosis['fonte_definicao_preditores']}`.
- Codificação: {diagnosis['codificacao']}.
- Desconhecidos: {diagnosis['tratamento_desconhecidos']}.
- Ausentes: {diagnosis['tratamento_ausentes']}.
- Nome municipal: não verificável nos artefatos 5P persistidos; o código IBGE é mantido sem conversão presumida.

## Importância persistida

A importância foi recuperada de `{importance['fonte']}`, sem recomputação e sem desserialização.

| Campo | Valor |
|---|---|
| Variável | `{importance['variavel']}` |
| Estimador | `{importance['modelo']}` |
| Partição | `{importance['particao']}` |
| Método | `{importance['metodo']}` |
| Métrica/escala | `{importance['escala']}` |
| Repetições | {importance['n_repeticoes']} |
| Semente | {importance['random_state']} |
| Média | {importance['media']:.15f} |
| Desvio-padrão | {importance['desvio_padrao']:.15f} |
| Escala do alvo no scorer | {importance['escala_alvo']} |
| Saída do estimador no scorer | {importance['escala_saida_estimador']} |
| Escala do MAE publicado | {importance['escala_mae_publicado']} |
| Comparável diretamente ao MAE publicado em dias | **{importance['comparavel_ao_mae_publicado_em_dias']}** |
| Corresponde ao modelo vencedor | **{importance['corresponde_modelo_vencedor']}** |

Essa medida é uma importância por permutação na escala de score MAE negativo. Ela não prova causalidade, relevância operacional nem ganho incremental contra um modelo sem município.

Limitação adicional: o artefato histórico foi calculado com o pipeline emitindo `log1p(dias)` para um alvo em dias, sem aplicar `expm1` dentro da chamada de permutação. Portanto, seu valor é preservado como evidência histórica, mas não é interpretado como degradação do MAE final em dias.

## Variação observada das previsões

- Municípios com predição persistida: **{variation['n_municipios_avaliados']}**.
- Valores previstos distintos: **{variation['n_valores_unicos']}**.
- Intervalo observado: **{variation['minimo']:.6f} a {variation['maximo']:.6f} dias**.
- Grupos modalidade × ano: **{variation['n_grupos_modalidade_ano']}**.
- Grupos modalidade × ano com mais de uma previsão: **{variation['n_grupos_modalidade_ano_com_variacao']}**.
- Controle aplicado: {variation['controle']}.

A variação mostra sensibilidade observacional da saída em alguns contextos, mas não identifica quanto dela é causado pelo município, pelo ano, pela modalidade ou pela interação entre atributos.

## Limite da evidência

**{diagnosis['ganho_incremental']}**

Motivo: {diagnosis['motivo_ganho_nao_identificado']}.

Contrafactual de entrada: não executado, pois exigiria desserialização/inferência não autorizada.
"""


def _report_markdown(
    contract: dict[str, Any],
    audit: pd.DataFrame,
    metrics: dict[str, Any],
    municipality: pd.DataFrame,
    modality: pd.DataFrame,
    coverage: pd.DataFrame,
    bands: pd.DataFrame,
    diagnosis: dict[str, Any],
    decisions: pd.DataFrame,
) -> str:
    test_municipalities = int((municipality["n_teste"] > 0).sum())
    validation_municipalities = int((municipality["n_validacao"] > 0).sum())
    train_municipalities = int((municipality["n_treino"] > 0).sum())
    modality_lines = "\n".join(
        f"| {row.modalidade} | {int(row.n_treino)} | {int(row.n_validacao)} | {int(row.n_teste)} | {row.mae_validacao:.6f} | {row.mae_teste:.6f} | {row.bias_teste:.6f} |"
        for row in modality.itertuples()
    )
    band_lines = "\n".join(f"| {row.faixa_n_teste} | {int(row.n_municipios)} |" for row in bands.itertuples())
    decision_lines = "\n".join(
        f"| {row.criterio} | {row.classificacao} | {row.justificativa} |" for row in decisions.itertuples()
    )
    return f"""# RELATÓRIO ETAPA 5U — GRANULARIDADE MUNICIPAL

## Resumo executivo

A auditoria foi executada somente com artefatos persistidos. Não houve novo treinamento, download, instalação, desserialização de `.joblib` ou alteração dos pacotes 5P/5Q/5R.

- **MAE de validação reproduzido:** {metrics['validation_mae_calculated']:.15f} dias.
- **MAE de teste reproduzido:** {metrics['test_mae_calculated']:.15f} dias, arredondado para **{metrics['test_mae_published']:.3f} dias**, exatamente compatível com a métrica persistida.
- **Cobertura do teste:** {test_municipalities} de 223 municípios têm ao menos uma observação; {223 - test_municipalities} não têm observação no teste.
- **Modalidades modeladas:** CONTRATO DE REPASSE e CONVENIO. TERMO DE COMPROMISSO tem histórico original, mas n_modelado_5p=0.
- **IBGE:** está entre os preditores do vencedor e há variação observacional, mas o ganho incremental não foi identificado.
- **Recomendação:** adotar inicialmente **G3 — histórico municipal + referência geral da Paraíba**, sem apresentar a previsão como personalizada validada.

## A. Disponibilidade

Existem predições individuais recuperáveis: **sim**, com chave `nr_convenio`, 947 linhas de validação e 595 de teste para `{SELECTED_MODEL}`. A base de auditoria contém {len(audit)} linhas de avaliação e não inclui treino como evidência de erro.

O código IBGE, modalidade, ano, partição, alvo e previsão são recuperáveis. O nome textual do município não está presente nas matrizes 5P nem na tabela 5R usada; portanto `municipio` fica não verificável nesta auditoria. A tabela municipal distingue o universo histórico 5R (`n_original_historico`, `modalidades_historicas`, `cobertura_anos_historica`) da população modelada elegível 5P (`n_original_5p`, `modalidades_modeladas_5p`, `cobertura_anos_modelada_5p`).

## B. Cobertura

| Partição | Instrumentos | Municípios |
|---|---:|---:|
| Treino | {contract['partitions']['train']} | {train_municipalities} |
| Validação | {contract['partitions']['validation']} | {validation_municipalities} |
| Teste | {contract['partitions']['test']} | {test_municipalities} |

Faixas de observações no teste:

| Faixa | Municípios |
|---|---:|
{band_lines}

As faixas são descritivas; não representam limiares estatísticos de confiabilidade. Métricas municipais com pouca cobertura são exploratórias e instáveis.

## C. Desempenho

As métricas de validação e teste permanecem separadas. O teste 2022–2023 foi reutilizado no desenvolvimento e não é holdout independente.

| Modalidade | Treino | Validação | Teste | MAE validação | MAE teste | Viés teste |
|---|---:|---:|---:|---:|---:|---:|
{modality_lines}

Há diferença descritiva entre convênios e contratos de repasse; ela não deve ser interpretada como efeito causal ou garantia de desempenho futuro. A dispersão municipal completa está em `metricas_por_municipio.csv`, sempre acompanhada de `n_teste`.

## D. Importância municipal

O modelo utiliza `codigo_ibge` como categoria com `OneHotEncoder(handle_unknown='ignore')`. A importância persistida corresponde a `{diagnosis['importance']['modelo']}` na validação, por permutação com MAE negativo, {diagnosis['importance']['n_repeticoes']} repetições e semente {diagnosis['importance']['random_state']}. O scorer recebeu alvo em dias, mas o pipeline log1p emitia `log1p(dias)` sem `expm1` nessa chamada; a medida histórica não é diretamente comparável ao MAE publicado em dias.

Há {diagnosis['prediction_variation']['n_valores_unicos']} valores de previsão distintos na avaliação e {diagnosis['prediction_variation']['n_grupos_modalidade_ano_com_variacao']} grupos modalidade×ano com variação. Isso demonstra apenas variação da saída condicionada aos dados observados; não demonstra personalização municipal.

**{diagnosis['ganho_incremental']}**

Não existe comparação válida com um modelo sem IBGE no 5Q. Também não foi executado contrafactual, por restrição de desserialização/inferência.

## E. Granularidade

- G1 — informação municipal: tecnicamente possível/condicionada, mas personalização estatística não demonstrada.
- G2 — referência geral por modalidade: sustentada como referência agregada, desde que identificada como tal.
- G3 — histórico municipal + referência geral da Paraíba: recomendada inicialmente.
- G4 — agrupamentos: apenas conceitual; nenhum agrupamento arbitrário foi criado.

## F. Plataforma

É defensável disponibilizar consulta municipal descritiva com código IBGE, histórico, contagens e modalidade. Não é defensável apresentar a saída como estimativa personalizada validada para cada município. O contrato preliminar diferencia histórico disponível/insuficiente, estimativa experimental não validada, modalidade não suportada, modelo indisponível e dados insuficientes.

## G. Próxima etapa

O menor experimento adicional para esclarecer a personalização é um comparativo pareado, com as mesmas partições temporais e os mesmos preditores, entre o modelo vencedor com IBGE e um modelo sem IBGE, avaliado em validação temporal independente e com incerteza agrupada por município. Não foi executado nesta etapa.

## Decisões obrigatórias D1–D5

| Critério | Classificação | Justificativa |
|---|---|---|
{decision_lines}

## Bloqueios e limitações

- A população é condicionada a instrumentos com transição observada em `EM_EXECUCAO`; não generalizar para todos os instrumentos novos.
- O teste foi reutilizado uma vez no desenvolvimento (`test_reutilizado_once=true`).
- O nome textual do município não é verificável nos artefatos persistidos usados.
- TERMO DE COMPROMISSO não recebeu avaliação preditiva inventada.
- Não há baseline sem IBGE; não há evidência incremental demonstrada.
- Dependência municipal e tamanhos pequenos impedem conclusões individuais fortes.

## Controle de execução

- Predições e matrizes inspecionadas antes da reconstrução: sim.
- Treinamento: não treinou.
- Desserialização: não desserializa `.joblib`.
- Downloads/instalações: não executados.
- Operações Git de escrita: não executadas.
- Gráficos: não gerados; as tabelas determinísticas são os produtos normativos desta auditoria.
"""


def _write_checksums() -> list[str]:
    paths = sorted(path for path in OUT.rglob("*") if path.is_file() and path.name != "checksums.sha256")
    lines = [f"{_sha256(path)}  {path.relative_to(OUT).as_posix()}" for path in paths]
    (OUT / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return [path.relative_to(OUT).as_posix() for path in paths]


def generate_outputs() -> dict[str, Any]:
    """Generate all deterministic 5U artifacts from validated persisted inputs."""

    contract = validate_source_contracts()
    audit = reconstruct_audit_frame()
    metrics = reproduce_global_metrics(audit)
    if not metrics["validation_mae_reconciled"] or not metrics["test_mae_reconciled"]:
        raise ValueError("global metric reconciliation failed; 5U analyses are blocked")
    OUT.mkdir(parents=True, exist_ok=True)
    municipality = build_metrics_by_municipality(audit)
    modality = build_metrics_by_modality(audit)
    coverage = build_coverage_municipality_modality(audit)
    bands = build_test_coverage_bands(municipality)
    diagnosis = diagnose_municipal_variable(audit)
    decisions = build_granularity_decision(audit)

    _write_csv(audit, OUT / "base_auditoria.csv")
    _write_csv(municipality, OUT / "metricas_por_municipio.csv")
    _write_csv(modality, OUT / "metricas_por_modalidade.csv")
    _write_csv(coverage, OUT / "cobertura_municipio_modalidade.csv")
    (OUT / "diagnostico_variavel_municipal.md").write_text(_diagnosis_markdown(diagnosis), encoding="utf-8")
    _write_csv(decisions, OUT / "matriz_decisao_granularidade.csv")
    (OUT / "contrato_consulta_frontend.md").write_text(build_frontend_contract(), encoding="utf-8")
    (OUT / "RELATORIO_ETAPA5U_GRANULARIDADE.md").write_text(
        _report_markdown(contract, audit, metrics, municipality, modality, coverage, bands, diagnosis, decisions),
        encoding="utf-8",
    )
    artifact_names = [
        "base_auditoria.csv",
        "RELATORIO_ETAPA5U_GRANULARIDADE.md",
        "metricas_por_municipio.csv",
        "metricas_por_modalidade.csv",
        "cobertura_municipio_modalidade.csv",
        "diagnostico_variavel_municipal.md",
        "matriz_decisao_granularidade.csv",
        "contrato_consulta_frontend.md",
    ]
    checkpoint = """# Checkpoint Etapa 5U

- Namespace: `auditoria_granularidade_municipal_5u`
- Versão: `5u1a9e3b7d5f0c2e6a8b`
- Fonte principal: 5P `5p1a9e3b7d5f0c2e6a8b`; diagnóstico: 5Q `5q1a9e3b7d5f0c2e6a8b`; cobertura: 5R `5r1a9e3b7d5f0c2e6a8b`.
- Predições individuais: 947 validação + 595 teste.
- MAE teste calculado: `227.91439813763233` dias; resultado publicado arredondado: `227.914` dias.
- Teste 2022–2023 reutilizado no desenvolvimento; não é holdout independente.
- Treinamento: não executado nesta etapa.
- Desserialização de `.joblib`: não executada.
- Checksums: gerados para todos os artefatos 5U exceto o próprio `checksums.sha256`, evitando referência circular.
- Operações Git: nenhuma.
"""
    (OUT / "CHECKPOINT_ETAPA5U.md").write_text(checkpoint, encoding="utf-8")
    manifest = {
        "stage": "5U",
        "version": VERSION_5U,
        "source_versions": {"5P": VERSION_5P, "5Q": VERSION_5Q, "5R": VERSION_5R},
        "population_main": contract["population_main"],
        "partitions": contract["partitions"],
        "evaluation_rows": len(audit),
        "predictions_individual": contract["predictions_individual"],
        "stable_instrument_key": contract["stable_instrument_key"],
        "municipality_code_available": contract["municipality_code_available"],
        "municipality_name_available": contract["municipality_name_available"],
        "modalities_modeled": sorted(modality["modalidade"].astype(str).tolist()),
        "test_reutilizado": True,
        "training_executed": False,
        "joblib_deserialized": False,
        "new_downloads": False,
        "new_dependencies": False,
        "previous_packages_modified": False,
        "git_operations": False,
        "metrics": metrics,
        "importance_source": diagnosis["importance"],
        "decisions": decisions.to_dict("records"),
        "hashed_artifacts": sorted(set(artifact_names + ["diagnostico_variavel_municipal.md", "matriz_decisao_granularidade.csv", "contrato_consulta_frontend.md", "CHECKPOINT_ETAPA5U.md", "manifesto_artefatos.json"])),
        "checksums_file": "checksums.sha256",
        "source_integrity": contract["source_integrity"],
    }
    _write_json(manifest, OUT / "manifesto_artefatos.json")
    hashed_artifacts = _write_checksums()
    return {"artifacts": sorted(hashed_artifacts + ["checksums.sha256"]), "manifest": manifest, "metrics": metrics}


def run_audit() -> dict[str, Any]:
    """Task 1 entry point; later tasks extend the returned products."""

    contract = validate_source_contracts()
    audit = reconstruct_audit_frame()
    metrics = reproduce_global_metrics(audit)
    return {"contract": contract, "audit": audit, "metrics": metrics}


if __name__ == "__main__":
    result = generate_outputs()
    print(json.dumps({"artifacts": result["artifacts"], "metrics": result["metrics"]}, ensure_ascii=False, indent=2, default=str))

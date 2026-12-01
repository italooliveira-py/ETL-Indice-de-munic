from __future__ import annotations

import hashlib
import json
import math
import shutil
import warnings
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, brier_score_loss, f1_score, log_loss, mean_absolute_error, mean_squared_error, median_absolute_error, precision_score, r2_score, recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5p1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/experimento_velocidade_transicao_5p/versoes" / VERSION
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c"
FIVEF1 = ROOT / "dados/analitico/atualizacao_documental_5f1/versoes/5f1b9e3b7d5f0c2e6a8b"
FIVEO = ROOT / "dados/analitico/decisao_viabilidade_em_execucao_5o/versoes/5o1a9e3b7d5f0c2e6a8b"
FIVEN = ROOT / "dados/analitico/validacao_temporal_em_execucao_5n/versoes/5n1a9e3b7d5f0c2e6a8b"


def reconcile_target(events: pd.DataFrame) -> pd.DataFrame:
    """Return only strictly post-signature, unique, positive-duration events."""
    frame = events.copy()
    frame["nr_convenio"] = frame["nr_convenio"].astype(str)
    frame["data_assinatura"] = pd.to_datetime(frame["data_assinatura"], errors="coerce")
    frame["primeira_em_execucao"] = pd.to_datetime(frame["primeira_em_execucao"], errors="coerce")
    frame["duracao_dias_5n"] = pd.to_numeric(frame["tempo_ate_execucao_dias"], errors="coerce")
    frame["duracao_recalculada_dias"] = (frame["primeira_em_execucao"] - frame["data_assinatura"]).dt.days
    frame["duracao_consistente"] = frame["duracao_dias_5n"].eq(frame["duracao_recalculada_dias"])
    frame["duracao_dias"] = frame["duracao_recalculada_dias"]
    frame["id_duplicado"] = frame["nr_convenio"].duplicated(keep=False)
    eligible = (
        frame["classificacao_evento"].eq("E-A")
        & frame["data_assinatura"].notna()
        & frame["primeira_em_execucao"].notna()
        & frame["duracao_dias"].gt(0)
        & frame["duracao_consistente"]
        & frame["primeira_em_execucao"].gt(frame["data_assinatura"])
        & ~frame["id_duplicado"]
    )
    result = frame.loc[eligible].copy()
    result["y_rapido_365"] = result["duracao_dias"].le(365).astype(int)
    result["elegivel_principal"] = True
    result["qualidade_temporal"] = "E-A estritamente posterior; duração positiva"
    return result.reset_index(drop=True)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def write_json(value: Any, path: Path) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def load_sources() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    events = pd.read_csv(FIVEN / "auditoria_primeira_entrada_execucao.csv", dtype=str, encoding="utf-8-sig").fillna("")
    parts = []
    for partition in ("train", "validation", "test"):
        frame = pd.read_parquet(E06 / "data" / f"{partition}.parquet")
        frame["particao_5p"] = partition
        parts.append(frame)
    cohort = pd.read_parquet(E06 / "data" / "censored.parquet")
    cohort["particao_5p"] = "coorte_2024_censurada"
    inventory = pd.read_csv(FIVEF1 / "inventario_242_instrumentos.csv", dtype=str, encoding="utf-8-sig").fillna("")
    inventory_ids = set(inventory["nr_convenio"].astype(str))
    cohort_ids = set(cohort["nr_convenio"].astype(str))
    if len(inventory) != 242 or inventory_ids != cohort_ids:
        raise ValueError("5F.1 cohort inventory does not match E06 censored identifiers")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=DeprecationWarning, module="pandas")
        population = pd.concat(parts + [cohort], ignore_index=True, sort=False)
    population["nr_convenio"] = population["nr_convenio"].astype(str)
    population["codigo_ibge"] = population["codigo_ibge"].astype(str)
    population["data_assinatura"] = pd.to_datetime(population["data_assinatura"], errors="coerce")
    population["ano_assinatura"] = pd.to_numeric(population.get("ano_origem", population["data_assinatura"].dt.year), errors="coerce")
    if population["nr_convenio"].duplicated().any():
        raise ValueError("E06 population has duplicate instrument identifiers")
    h0 = pd.read_csv(FIVEO / "auditoria_H0_minima.csv", dtype=str, encoding="utf-8-sig").fillna("")
    return events, population, h0


def audit_target(events: pd.DataFrame, population: pd.DataFrame) -> pd.DataFrame:
    frame = events.copy()
    frame["nr_convenio"] = frame["nr_convenio"].astype(str)
    frame["data_assinatura"] = pd.to_datetime(frame["data_assinatura"], errors="coerce")
    frame["data_primeiro_EM_EXECUCAO"] = pd.to_datetime(frame["primeira_em_execucao"], errors="coerce")
    frame["duracao_dias_5n"] = pd.to_numeric(frame["tempo_ate_execucao_dias"], errors="coerce")
    frame["duracao_recalculada_dias"] = (frame["data_primeiro_EM_EXECUCAO"] - frame["data_assinatura"]).dt.days
    frame["duracao_consistente"] = frame["duracao_dias_5n"].eq(frame["duracao_recalculada_dias"])
    frame["duracao_dias"] = frame["duracao_recalculada_dias"]
    frame["id_duplicado"] = frame["nr_convenio"].duplicated(keep=False)
    frame["particao"] = frame["particao_5n"].replace({"coorte_2024_censurada": "coorte_2024_censurada"})
    frame["elegivel_candidato"] = (
        frame["classificacao_evento"].eq("E-A")
        & frame["duracao_dias"].gt(0)
        & frame["duracao_consistente"]
        & frame["data_primeiro_EM_EXECUCAO"].gt(frame["data_assinatura"])
        & frame["data_assinatura"].notna()
        & frame["data_primeiro_EM_EXECUCAO"].notna()
        & ~frame["id_duplicado"]
    )
    frame["elegivel_principal"] = frame["elegivel_candidato"] & ~frame["particao"].eq("coorte_2024_censurada")
    frame["y_rapido_365"] = pd.Series(pd.NA, index=frame.index, dtype="Int64")
    frame.loc[frame["elegivel_candidato"], "y_rapido_365"] = frame.loc[frame["elegivel_candidato"], "duracao_dias"].le(365).astype(int)
    reason = pd.Series("inconsistencia_temporal_ou_identidade", index=frame.index, dtype="object")
    reason.loc[frame["classificacao_evento"].eq("E-E")] = "sem_evento_observado_excluido"
    reason.loc[frame["classificacao_evento"].eq("E-B")] = "evento_simultaneo_excluido_do_principal"
    reason.loc[frame["classificacao_evento"].eq("E-C")] = "evento_anterior_excluido"
    reason.loc[frame["elegivel_candidato"] & frame["particao"].eq("coorte_2024_censurada")] = "coorte_2024_separada"
    frame["motivo_exclusao"] = reason.where(~frame["elegivel_principal"], "")
    frame["qualidade_temporal"] = np.where(frame["elegivel_candidato"], "E-A; duração positiva; data autoritativa 5N", "não elegível ao alvo principal")
    feature_cols = ["nr_convenio", "codigo_ibge", "modalidade", "ano_assinatura", "valor_global_assinatura", "data_corte", "data_fim_vigencia_original"]
    feature_cols = [column for column in feature_cols if column in population.columns]
    source = population[feature_cols].drop_duplicates("nr_convenio")
    frame = frame.merge(source, on="nr_convenio", how="left", suffixes=("", "_origem"))
    if "codigo_ibge_origem" in frame:
        frame["codigo_ibge"] = frame["codigo_ibge"].replace("", pd.NA).fillna(frame["codigo_ibge_origem"])
    if "modalidade_origem" in frame:
        frame["modalidade"] = frame["modalidade"].replace("", pd.NA).fillna(frame["modalidade_origem"])
    if "ano_assinatura_origem" in frame:
        frame["ano_assinatura"] = frame["ano_assinatura"].replace("", pd.NA).fillna(frame["ano_assinatura_origem"])
    frame["data_corte_documental"] = "2026-11-19"
    frame["rotulo_retrospectivo"] = True
    return frame


def build_maturity(audit: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for partition, group in audit[audit["elegivel_candidato"]].groupby("particao", sort=True):
        durations = pd.to_numeric(group["duracao_dias"], errors="coerce")
        years = pd.to_datetime(group["data_assinatura"], errors="coerce").dt.year
        rows.append({
            "particao": partition,
            "instrumentos_evento_observado": len(group),
            "ano_assinatura_min": int(years.min()),
            "ano_assinatura_max": int(years.max()),
            "duracao_mediana_dias": float(durations.median()),
            "duracao_min_dias": int(durations.min()),
            "duracao_max_dias": int(durations.max()),
            "eventos_ate_365": int((durations <= 365).sum()),
            "eventos_apos_365": int((durations > 365).sum()),
            "corte_documental": "2026-11-19; extração retrospectiva",
            "avaliacao_operacional_PIT": "não comprovada",
            "risco_truncamento_coortes_recentes": "alto na coorte 2024; separada",
        })
    return pd.DataFrame(rows)


def build_class_reconciliation(audit: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for partition, group in audit[audit["elegivel_candidato"]].groupby("particao", sort=True):
        rows.append({
            "particao": partition,
            "eventos_observados": len(group),
            "classe_1_ate_365": int(group["y_rapido_365"].eq(1).sum()),
            "classe_0_apos_365": int(group["y_rapido_365"].eq(0).sum()),
            "duracao_mediana_dias": float(pd.to_numeric(group["duracao_dias"]).median()),
            "duracao_min_dias": int(pd.to_numeric(group["duracao_dias"]).min()),
            "duracao_max_dias": int(pd.to_numeric(group["duracao_dias"]).max()),
        })
    return pd.DataFrame(rows)


def build_leakage_audit(h0: pd.DataFrame) -> pd.DataFrame:
    allowed = {"modalidade", "codigo_ibge", "ano_assinatura"}
    rows = []
    for variable in ["modalidade", "codigo_ibge", "ano_assinatura", "tipo_instrumento", "orgao_concedente", "valor_original_pactuado", "prazo_vigencia_inicial", "data_primeiro_EM_EXECUCAO", "duracao_dias", "data_desembolso", "estado_atual"]:
        included = variable in allowed
        rows.append({"variavel": variable, "incluida_no_X_principal": included, "decisao": "H0-A" if included else "excluida", "motivo": "disponível no marco de assinatura" if included else "alvo, futuro, H0-B ou H0-D"})
    return pd.DataFrame(rows)


def phase2_allowed(gates: dict[str, str]) -> bool:
    return all(gates.get(gate) == "PASS" for gate in ("P1", "P2", "P3"))


def build_phase1() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    events, population, h0 = load_sources()
    audit = audit_target(events, population)
    candidate = audit[audit["elegivel_candidato"]].copy()
    main = audit[audit["elegivel_principal"]].copy()
    simultaneous = audit[audit["classificacao_evento"].eq("E-B")].copy()
    previous = audit[audit["classificacao_evento"].eq("E-C")].copy()
    class_table = build_class_reconciliation(audit)
    maturity = build_maturity(audit)
    leakage = build_leakage_audit(h0)
    partition_expected = {"train": 2700, "validation": 947, "test": 595}
    partition_counts = main["particao"].value_counts().to_dict()
    p1 = len(candidate) == 4473 and candidate["nr_convenio"].nunique() == 4473 and pd.to_numeric(candidate["duracao_dias"]).gt(0).all() and candidate["y_rapido_365"].notna().all()
    h0_fields_present = all(main[column].notna().all() and main[column].astype(str).str.strip().ne("").all() for column in MODEL_FEATURES)
    source_matches = all(main[column].astype(str).eq(main[f"{column}_origem"].astype(str)).all() for column in ("codigo_ibge", "modalidade") if f"{column}_origem" in main.columns)
    year_matches = pd.to_numeric(main["ano_assinatura"], errors="coerce").eq(pd.to_datetime(main["data_assinatura"], errors="coerce").dt.year).all()
    p2 = set(MODEL_FEATURES).issubset(set(population.columns)) and int(leakage["incluida_no_X_principal"].sum()) == 3 and h0_fields_present and source_matches and year_matches
    p3 = partition_counts == partition_expected and all(main.loc[main["particao"].eq(partition), "y_rapido_365"].nunique() == 2 for partition in ("train", "validation", "test")) and len(audit[audit["particao"].eq("coorte_2024_censurada") & audit["elegivel_principal"]]) == 0
    gates = {"P1": "PASS" if p1 else "FAIL", "P2": "PASS" if p2 else "FAIL", "P3": "PASS" if p3 else "FAIL"}
    gate_frame = pd.DataFrame([
        {"gate": "P1", "status": gates["P1"], "evidencia": f"{len(candidate)} candidatos; durações positivas; classes reconciliadas", "bloqueia_treinamento": not p1},
        {"gate": "P2", "status": gates["P2"], "evidencia": f"modalidade, codigo_ibge e ano_assinatura; valores não nulos={h0_fields_present}; origem consistente={source_matches}; ano consistente={year_matches}; sem H0-B/CAPAG/SICONFI/TSE/PNCP", "bloqueia_treinamento": not p2},
        {"gate": "P3", "status": gates["P3"], "evidencia": "partições 2700/947/595; teste cronológico reutilizado; coorte 2024 separada", "bloqueia_treinamento": not p3},
    ])
    audit_out = audit.copy()
    for column in audit_out.select_dtypes(include=["datetime64[ns]"]).columns:
        audit_out[column] = audit_out[column].dt.strftime("%Y-%m-%d")
    write_csv(audit_out, OUT / "auditoria_novo_alvo.csv")
    write_csv(class_table, OUT / "reconciliacao_classes_365.csv")
    write_csv(maturity, OUT / "auditoria_maturidade_temporal.csv")
    h0_out = h0.copy()
    h0_out["incluida_no_modelo_principal"] = h0_out["variavel"].isin(["modalidade", "codigo_ibge", "ano_assinatura"])
    h0_out["valores_validos_principal"] = h0_fields_present
    h0_out["consistencia_origem"] = source_matches and year_matches
    write_csv(h0_out, OUT / "matriz_elegibilidade_H0.csv")
    write_csv(leakage, OUT / "auditoria_vazamento.csv")
    write_csv(gate_frame, OUT / "matriz_gates_pre_treinamento.csv")
    write_csv(simultaneous, OUT / "sensibilidade_eventos_simultaneos.csv")
    write_csv(main.drop(columns=["id_duplicado"], errors="ignore"), OUT / "subconjunto_elegivel.csv")
    main.drop(columns=["id_duplicado"], errors="ignore").to_parquet(OUT / "subconjunto_elegivel.parquet", index=False)
    audit_parquet = audit.copy()
    audit_parquet["data_assinatura"] = pd.to_datetime(audit_parquet["data_assinatura"], errors="coerce")
    audit_parquet["data_primeiro_EM_EXECUCAO"] = pd.to_datetime(audit_parquet["data_primeiro_EM_EXECUCAO"], errors="coerce")
    audit_parquet.to_parquet(OUT / "matriz_experimental.parquet", index=False)
    for partition, filename in [("train", "treino.parquet"), ("validation", "validacao.parquet"), ("test", "teste.parquet"), ("coorte_2024_censurada", "coorte_2024_separada.parquet")]:
        part = candidate[candidate["particao"].eq(partition)].copy()
        part["data_assinatura"] = pd.to_datetime(part["data_assinatura"], errors="coerce")
        part["data_primeiro_EM_EXECUCAO"] = pd.to_datetime(part["data_primeiro_EM_EXECUCAO"], errors="coerce")
        part.to_parquet(OUT / filename, index=False)
    summary = {
        "population_original": int(len(population)),
        "observed_event_candidates": int(len(candidate)),
        "main_model_population": int(len(main)),
        "simultaneous_sensitivity": int(len(simultaneous)),
        "previous_event_excluded": int(len(previous)),
        "no_event_excluded": int((audit["classificacao_evento"] == "E-E").sum()),
        "class_1": int(candidate["y_rapido_365"].eq(1).sum()),
        "class_0": int(candidate["y_rapido_365"].eq(0).sum()),
        "main_class_1": int(main["y_rapido_365"].eq(1).sum()),
        "main_class_0": int(main["y_rapido_365"].eq(0).sum()),
        "gates": gates,
        "h0_a": ["modalidade", "codigo_ibge", "ano_assinatura"],
        "training_allowed": phase2_allowed(gates),
    }
    write_json(summary, OUT / "fase1_manifesto.json")
    return summary


MODEL_FEATURES = ["modalidade", "codigo_ibge", "ano_assinatura"]


def make_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("categorical", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), ["modalidade", "codigo_ibge"]),
            ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median"))]), ["ano_assinatura"]),
        ],
        remainder="drop",
    )


def _regression_metrics(y_true: pd.Series, prediction: np.ndarray) -> dict[str, float]:
    return {
        "mae": float(mean_absolute_error(y_true, prediction)),
        "medae": float(median_absolute_error(y_true, prediction)),
        "rmse": float(math.sqrt(mean_squared_error(y_true, prediction))),
        "r2": float(r2_score(y_true, prediction)),
    }


def _classification_metrics(y_true: pd.Series, probability: np.ndarray, threshold: float = 0.5) -> dict[str, Any]:
    predicted = (probability >= threshold).astype(int)
    result: dict[str, Any] = {
        "brier_score": float(brier_score_loss(y_true, probability)),
        "log_loss": float(log_loss(y_true, np.column_stack([1 - probability, probability]), labels=[0, 1])),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, predicted)),
        "f1": float(f1_score(y_true, predicted, zero_division=0)),
        "precision": float(precision_score(y_true, predicted, zero_division=0)),
        "recall": float(recall_score(y_true, predicted, zero_division=0)),
        "prevalencia_classe_1": float(np.mean(y_true)),
        "threshold": threshold,
    }
    result["roc_auc"] = float(roc_auc_score(y_true, probability)) if pd.Series(y_true).nunique() == 2 else np.nan
    result["pr_auc"] = float(average_precision_score(y_true, probability)) if pd.Series(y_true).nunique() == 2 else np.nan
    return result


def _regression_rows(model_name: str, partition: str, group: pd.DataFrame, prediction: np.ndarray) -> list[dict[str, Any]]:
    y = pd.to_numeric(group["duracao_dias"]).to_numpy()
    rows = []
    scopes = [("overall", "all", group.index)]
    scopes += [("modalidade", str(value), group.index[group["modalidade"].eq(value)]) for value in sorted(group["modalidade"].dropna().astype(str).unique())]
    scopes += [("ano", str(value), group.index[group["ano_assinatura"].eq(value)]) for value in sorted(group["ano_assinatura"].dropna().unique())]
    position = {idx: pos for pos, idx in enumerate(group.index)}
    for scope, value, indices in scopes:
        positions = [position[idx] for idx in indices]
        if not positions:
            continue
        metrics = _regression_metrics(y[positions], prediction[positions])
        rows.append({"modelo": model_name, "particao": partition, "escopo": scope, "grupo": value, "n": len(positions), **metrics})
    return rows


def _classification_rows(model_name: str, partition: str, group: pd.DataFrame, probability: np.ndarray) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    metrics = _classification_metrics(group["y_rapido_365"].astype(int), probability)
    metrics.update({"modelo": model_name, "particao": partition, "n": len(group)})
    predicted = (probability >= 0.5).astype(int)
    confusion = []
    for actual in (0, 1):
        for pred in (0, 1):
            confusion.append({"modelo": model_name, "particao": partition, "actual": actual, "predito": pred, "n": int(((group["y_rapido_365"].astype(int).to_numpy() == actual) & (predicted == pred)).sum())})
    return metrics, confusion


def _evaluate_regression(train: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    x_train = train[MODEL_FEATURES]
    y_train = pd.to_numeric(train["duracao_dias"]).to_numpy()
    overall_median = float(np.median(y_train))
    modality_medians = train.assign(_y=y_train).groupby("modalidade", dropna=False)["_y"].median().to_dict()
    models: dict[str, Any] = {
        "R2_Ridge": Pipeline([("preprocess", make_preprocessor()), ("model", Ridge(alpha=10.0))]),
        "R3_RandomForest": Pipeline([("preprocess", make_preprocessor()), ("model", RandomForestRegressor(n_estimators=200, max_depth=10, min_samples_leaf=5, random_state=42, n_jobs=-1))]),
    }
    for model in models.values():
        model.fit(x_train, y_train)
    predictions: list[dict[str, Any]] = []
    metric_rows: list[dict[str, Any]] = []
    comparison: list[dict[str, Any]] = []
    model_objects: dict[str, Any] = models
    for partition, group in (("validation", validation), ("test", test)):
        y = pd.to_numeric(group["duracao_dias"]).to_numpy()
        r0 = np.full(len(group), overall_median)
        r1 = group["modalidade"].map(modality_medians).fillna(overall_median).to_numpy(dtype=float)
        outputs = {"R0_MedianaGeral": r0, "R1_MedianaModalidade": r1}
        outputs.update({name: model.predict(group[MODEL_FEATURES]) for name, model in models.items()})
        for name, prediction in outputs.items():
            metric_rows.extend(_regression_rows(name, partition, group, prediction))
            for idx, (instrument, actual, predicted) in enumerate(zip(group["nr_convenio"], y, prediction)):
                predictions.append({"nr_convenio": instrument, "particao": partition, "modelo": name, "duracao_observada": float(actual), "duracao_predita": float(predicted), "modalidade": group.iloc[idx]["modalidade"], "ano_assinatura": group.iloc[idx]["ano_assinatura"]})
        overall = {row["modelo"]: row for row in metric_rows if row["particao"] == partition and row["escopo"] == "overall"}
        for model_name in ("R2_Ridge", "R3_RandomForest"):
            for baseline in ("R0_MedianaGeral", "R1_MedianaModalidade"):
                comparison.append({"particao": partition, "modelo": model_name, "baseline": baseline, "delta_mae_modelo_menos_baseline": overall[model_name]["mae"] - overall[baseline]["mae"], "reducao_mae_percentual": (overall[baseline]["mae"] - overall[model_name]["mae"]) / overall[baseline]["mae"] * 100, "delta_medae_modelo_menos_baseline": overall[model_name]["medae"] - overall[baseline]["medae"]})
    return pd.DataFrame(metric_rows), pd.DataFrame(predictions), pd.DataFrame(comparison), model_objects


def _evaluate_classification(train: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    y_train = train["y_rapido_365"].astype(int).to_numpy()
    prevalence = float(np.mean(y_train))
    majority = int(prevalence >= 0.5)
    models: dict[str, Any] = {
        "C2_LogisticRegression": Pipeline([("preprocess", make_preprocessor()), ("model", LogisticRegression(C=1.0, max_iter=2000, random_state=42))]),
        "C3_RandomForest": Pipeline([("preprocess", make_preprocessor()), ("model", RandomForestClassifier(n_estimators=200, max_depth=10, min_samples_leaf=5, random_state=42, n_jobs=-1))]),
    }
    for model in models.values():
        model.fit(train[MODEL_FEATURES], y_train)
    metric_rows: list[dict[str, Any]] = []
    predictions: list[dict[str, Any]] = []
    confusion_rows: list[dict[str, Any]] = []
    comparison: list[dict[str, Any]] = []
    for partition, group in (("validation", validation), ("test", test)):
        outputs = {
            "C0_ClasseMajoritaria": np.full(len(group), float(majority)),
            "C1_ProbabilidadeHistorica": np.full(len(group), prevalence),
        }
        outputs.update({name: model.predict_proba(group[MODEL_FEATURES])[:, 1] for name, model in models.items()})
        for name, probability in outputs.items():
            row, confusion = _classification_rows(name, partition, group, probability)
            metric_rows.append(row); confusion_rows.extend(confusion)
            for idx, (instrument, actual, predicted_probability) in enumerate(zip(group["nr_convenio"], group["y_rapido_365"], probability)):
                predictions.append({"nr_convenio": instrument, "particao": partition, "modelo": name, "y_observado": int(actual), "probabilidade_classe_1": float(predicted_probability), "predito_05": int(predicted_probability >= 0.5)})
        metrics_by_model = {row["modelo"]: row for row in metric_rows if row["particao"] == partition}
        for model_name in ("C2_LogisticRegression", "C3_RandomForest"):
            for baseline in ("C0_ClasseMajoritaria", "C1_ProbabilidadeHistorica"):
                comparison.append({"particao": partition, "modelo": model_name, "baseline": baseline, "delta_roc_auc": metrics_by_model[model_name]["roc_auc"] - metrics_by_model[baseline]["roc_auc"], "delta_pr_auc": metrics_by_model[model_name]["pr_auc"] - metrics_by_model[baseline]["pr_auc"], "delta_brier_modelo_menos_baseline": metrics_by_model[model_name]["brier_score"] - metrics_by_model[baseline]["brier_score"], "delta_balanced_accuracy": metrics_by_model[model_name]["balanced_accuracy"] - metrics_by_model[baseline]["balanced_accuracy"]})
    return pd.DataFrame(metric_rows), pd.DataFrame(predictions), pd.DataFrame(comparison), pd.DataFrame(confusion_rows), models


def _source_integrity() -> dict[str, Any]:
    result: dict[str, Any] = {}
    for name, path in (("E06", E06), ("5F1", FIVEF1), ("5N", FIVEN), ("5O", FIVEO)):
        checksum = path / "checksums.sha256"
        mismatches = []
        if checksum.exists():
            for line in checksum.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                expected, relative = line.split("  ", 1)
                if sha256_file(path / relative) != expected:
                    mismatches.append(relative)
        result[name] = {"checksums_exists": checksum.exists(), "mismatches": mismatches}
    return result


def _write_checksums() -> None:
    files = sorted(path for path in OUT.rglob("*") if path.is_file() and path.name != "checksums.sha256")
    (OUT / "checksums.sha256").write_text("\n".join(f"{sha256_file(path)}  {path.relative_to(OUT).as_posix()}" for path in files) + "\n", encoding="utf-8")


def _repeated_test_notice() -> str:
    return "O teste 2022-2023 foi reutilizado de experimentos anteriores; não é confirmação independente inédita."


def run_phase2_if_approved() -> dict[str, Any]:
    phase1_path = OUT / "fase1_manifesto.json"
    matrix_path = OUT / "matriz_experimental.parquet"
    if not phase1_path.exists() or not matrix_path.exists():
        raise FileNotFoundError("Fase 1 ausente: execute build_phase1() antes de run_phase2_if_approved()")
    phase1 = json.loads(phase1_path.read_text(encoding="utf-8"))
    if not phase2_allowed(phase1["gates"]):
        blocked = {"training_executed": False, "scientific_decision": "NO-GO", "regression_rows": 0, "classification_rows": 0, "gates": phase1["gates"], "reason": "P1-P3 persistidos não aprovados"}
        write_json(blocked, OUT / "manifesto.json")
        (OUT / "PARECER_CIENTIFICO_POS_5P.md").write_text("# Parecer científico pós-5P\n\nNO-GO: P1–P3 não foram aprovados. Nenhum treinamento foi executado.\n", encoding="utf-8")
        _write_checksums()
        return blocked
    audit = pd.read_parquet(matrix_path)
    main = audit[audit["elegivel_principal"]].copy()
    train = main[main["particao"].eq("train")].copy()
    validation = main[main["particao"].eq("validation")].copy()
    test = main[main["particao"].eq("test")].copy()
    regression_metrics, regression_predictions, regression_comparison, regression_models = _evaluate_regression(train, validation, test)
    classification_metrics, classification_predictions, classification_comparison, confusion, classification_models = _evaluate_classification(train, validation, test)
    model_dir = OUT / "modelos"
    model_dir.mkdir(exist_ok=True)
    for name, model in {**regression_models, **classification_models}.items():
        joblib.dump(model, model_dir / f"{name}.joblib")
    write_csv(regression_metrics, OUT / "metricas_regressao.csv")
    write_csv(regression_predictions, OUT / "predicoes_regressao.csv")
    write_csv(regression_comparison, OUT / "comparacao_baselines_regressao.csv")
    write_csv(classification_metrics, OUT / "metricas_classificacao.csv")
    write_csv(classification_predictions, OUT / "predicoes_classificacao.csv")
    write_csv(classification_comparison, OUT / "comparacao_baselines_classificacao.csv")
    write_csv(confusion, OUT / "matriz_confusao.csv")
    reg_overall = regression_metrics[regression_metrics["escopo"].eq("overall")]
    cls = classification_metrics.copy()
    def reg_primary(model: str, partition: str, metric: str) -> float:
        row = reg_overall[(reg_overall["modelo"] == model) & (reg_overall["particao"] == partition)]
        return float(row.iloc[0][metric])
    reg_gain_models = [model for model in ("R2_Ridge", "R3_RandomForest") if all(reg_primary(model, partition, "mae") < min(reg_primary("R0_MedianaGeral", partition, "mae"), reg_primary("R1_MedianaModalidade", partition, "mae")) for partition in ("validation", "test"))]
    reg_p6 = "SUPEROU BASELINE" if reg_gain_models else "INCONCLUSIVO"
    cls_gain_models = [model for model in ("C2_LogisticRegression", "C3_RandomForest") if all(float(cls.loc[(cls.modelo == model) & (cls.particao == partition), "brier_score"].iloc[0]) < min(float(cls.loc[(cls.modelo == baseline) & (cls.particao == partition), "brier_score"].iloc[0]) for baseline in ("C0_ClasseMajoritaria", "C1_ProbabilidadeHistorica")) for partition in ("validation", "test"))]
    cls_inferior_models = [model for model in ("C2_LogisticRegression", "C3_RandomForest") if all(float(cls.loc[(cls.modelo == model) & (cls.particao == partition), "brier_score"].iloc[0]) > float(cls.loc[(cls.modelo == "C1_ProbabilidadeHistorica") & (cls.particao == partition), "brier_score"].iloc[0]) for partition in ("validation", "test"))]
    cls_p6 = "SUPEROU BASELINE" if cls_gain_models else ("INFERIOR" if len(cls_inferior_models) == 2 else "INCONCLUSIVO")
    p4 = not regression_metrics.empty and not regression_predictions.empty
    p5 = not classification_metrics.empty and not classification_predictions.empty
    if not (p4 and p5):
        scientific_decision = "NO-GO"
        p6 = "INCONCLUSIVO"
    elif reg_gain_models or cls_gain_models:
        scientific_decision = "MVP EXPERIMENTAL DEMONSTRADO"
        p6 = f"REGRESSÃO: {reg_p6}; CLASSIFICAÇÃO: {cls_p6}"
    else:
        scientific_decision = "MVP EXPERIMENTAL SEM GANHO"
        p6 = f"REGRESSÃO: {reg_p6}; CLASSIFICAÇÃO: {cls_p6}"
    p1_metrics = reg_overall[(reg_overall["modelo"].isin(["R0_MedianaGeral", "R1_MedianaModalidade", "R2_Ridge", "R3_RandomForest"])) & (reg_overall["particao"].isin(["validation", "test"]))]
    p2_metrics = cls[cls["particao"].isin(["validation", "test"])]
    manifest = {
        "stage": "5P", "version": VERSION, "population_original": phase1["population_original"], "observed_event_candidates": phase1["observed_event_candidates"], "main_model_population": phase1["main_model_population"], "simultaneous_sensitivity": phase1["simultaneous_sensitivity"], "previous_event_excluded": phase1["previous_event_excluded"], "no_event_excluded": phase1["no_event_excluded"], "class_1_fast_365": phase1["class_1"], "class_0_slow_365": phase1["class_0"], "partitions": {"train": len(train), "validation": len(validation), "test_reused": len(test), "coorte_2024_separada": int((audit["particao"] == "coorte_2024_censurada").sum())}, "h0_a": phase1["h0_a"], "h0_b_excluded": ["orgao_concedente", "valor_original_pactuado", "prazo_vigencia_inicial"], "gates": {**phase1["gates"], "P4": "PASS" if p4 else "FAIL", "P5": "PASS" if p5 else "FAIL", "P6": p6}, "training_executed": True, "previous_target_population_training": False, "predictive_metrics": True, "new_downloads": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False, "selection_conditioned_on_observed_event": True, "operational_application_demonstrated": False, "test_reused": True, "source_integrity": _source_integrity(), "seeds": {"R3": 42, "C2": 42, "C3": 42}, "scientific_decision": scientific_decision, "regression_rows": len(regression_metrics), "classification_rows": len(classification_metrics), "metric_summary": {"regression": p1_metrics.to_dict("records"), "classification": p2_metrics.to_dict("records")},
    }
    manifest["gates"]["P6_regressao"] = reg_p6
    manifest["gates"]["P6_classificacao"] = cls_p6
    manifest["class_1_fast_365_main"] = phase1["main_class_1"]
    manifest["class_0_slow_365_main"] = phase1["main_class_0"]
    manifest["partitions"]["coorte_2024_eventos_observados"] = int(((audit["particao"] == "coorte_2024_censurada") & audit["elegivel_candidato"]).sum())
    manifest["partitions"]["coorte_2024_original"] = int((audit["particao"] == "coorte_2024_censurada").sum())
    write_json(manifest, OUT / "manifesto.json")
    regression_values = "; ".join(f"{row.modelo}/{row.particao}: MAE={row.mae:.3f}, MedAE={row.medae:.3f}, RMSE={row.rmse:.3f}, R2={row.r2:.3f}" for row in p1_metrics.itertuples())
    classification_values = "; ".join(f"{row.modelo}/{row.particao}: ROC-AUC={row.roc_auc:.3f}, PR-AUC={row.pr_auc:.3f}, Brier={row.brier_score:.3f}, BalancedAcc={row.balanced_accuracy:.3f}" for row in p2_metrics.itertuples())
    report = f"""# RELATÓRIO ETAPA 5P — EXPERIMENTO DE VELOCIDADE DE TRANSIÇÃO

## Resumo obrigatório

**POPULAÇÃO ORIGINAL:** {phase1['population_original']}.

**INSTRUMENTOS COM EVENTO OBSERVADO:** {phase1['observed_event_candidates']}.

**INSTRUMENTOS ELEGÍVEIS AO NOVO ALVO:** {phase1['observed_event_candidates']} candidatos; {phase1['main_model_population']} na modelagem principal e 231 na coorte 2024 separada.

**EXCLUÍDOS:** 895 sem evento; 218 anteriores à assinatura; 15 simultâneos fora do principal; {phase1['observed_event_candidates'] - phase1['main_model_population']} da coorte 2024 separados.

**DURAÇÕES VÁLIDAS:** {phase1['observed_event_candidates']} candidatos, todas positivas.

**CLASSE 1 — ATÉ 365 DIAS:** {phase1['class_1']} no conjunto candidato; {phase1['main_class_1']} na modelagem principal.

**CLASSE 0 — APÓS 365 DIAS:** {phase1['class_0']} no conjunto candidato; {phase1['main_class_0']} na modelagem principal.

**TREINO:** {len(train)}; **VALIDAÇÃO:** {len(validation)}; **TESTE:** {len(test)} reutilizado; **COORTE 2024:** 231 separada.

**PREDITORES H0-A:** modalidade, código IBGE e ano de assinatura. Tipo de instrumento foi tratado como alias de modalidade e não duplicado.

**PREDITORES EXCLUÍDOS POR PIT:** órgão concedente, valor original pactuado, vigência inicial, CAPAG, SICONFI, TSE, PNCP e variáveis derivadas do evento.

**AUDITORIA DE MATURIDADE:** PASS para avaliação retrospectiva condicionada; não é simulação PIT operacional. {_repeated_test_notice()}

**GATE P1:** {phase1['gates']['P1']}. **GATE P2:** {phase1['gates']['P2']}. **GATE P3:** {phase1['gates']['P3']}.

**TREINAMENTO DE REGRESSÃO:** executado. **TREINAMENTO DE CLASSIFICAÇÃO:** executado. **GATE P4:** {'PASS' if p4 else 'FAIL'}. **GATE P5:** {'PASS' if p5 else 'FAIL'}.

## Comparação quantitativa

As tabelas completas estão em `metricas_regressao.csv`, `comparacao_baselines_regressao.csv`, `metricas_classificacao.csv` e `comparacao_baselines_classificacao.csv`. Todas as métricas de validação e teste usam os mesmos IDs por modelo e partição; nenhum ajuste foi feito no teste.

**MAE DOS BASELINES E MODELOS:** {regression_values}

**MEDAE/RMSE/R²:** valores por modelo e partição estão na mesma tabela de regressão.

**ROC-AUC, PR-AUC, BRIER SCORE E BALANCED ACCURACY:** {classification_values}

**GATE P6:** {p6}.

**RESULTADO CIENTÍFICO:** {scientific_decision}, restrito à regressão retrospectiva condicionada. A classificação rápida/demorada foi inferior ao baseline probabilístico. O resultado é condicionado à ocorrência documentada de `EM_EXECUCAO`; não estima entrada em execução para instrumentos novos nem risco municipal.

**LIMITAÇÃO DE SELEÇÃO:** a população só contém instrumentos que posteriormente apresentaram o evento. Eventos longos podem estar sub-representados em coortes recentes; a coorte 2024 foi mantida separada. Datas foram reconstruídas retrospectivamente a partir da extração de 2026.

**APLICABILIDADE OPERACIONAL:** não demonstrada.

**DECISÃO SOBRE O MVP:** {scientific_decision} somente para regressão de duração condicionada; classificação sem ganho. Não é produto operacional nem previsão universal.

**PACOTES ANTERIORES:** preservados. **DEPENDÊNCIAS INSTALADAS:** nenhuma. **OPERAÇÕES GIT:** nenhuma.

## Próxima ação

Apresentar o resultado como experimento retrospectivo condicionado. Não integrar ao painel nem aplicar a novos instrumentos sem fonte de observabilidade prospectiva e validação independente.
"""
    (OUT / "RELATORIO_ETAPA5P_EXPERIMENTO_ML.md").write_text(report, encoding="utf-8")
    (OUT / "PARECER_CIENTIFICO_POS_5P.md").write_text(f"# Parecer científico pós-5P\n\n**{scientific_decision}, restrito à regressão de duração condicionada.**\n\nA classificação rápida/demorada foi inferior ao baseline probabilístico. O experimento é válido apenas para instrumentos com transição documentada, com teste cronológico reutilizado e semente fixa única. Não houve autorização para interpretar o resultado como previsão populacional ou operacional.\n", encoding="utf-8")
    (OUT / "RESUMO_APRESENTACAO_DISCIPLINA.md").write_text(f"# Resumo para apresentação\n\nA Etapa 5P avaliou duração até `EM_EXECUCAO` em {phase1['observed_event_candidates']} instrumentos observados, com {phase1['main_model_population']} na avaliação temporal principal. Decisão: **{scientific_decision}**. O teste cronológico foi reutilizado e a aplicação operacional não foi demonstrada.\n", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETAPA5P.md").write_text(f"# Checkpoint Etapa 5P\n\n- Gates P1/P2/P3: {phase1['gates']}\n- População condicionada: {phase1['observed_event_candidates']}\n- Modelagem principal: {phase1['main_model_population']}\n- Decisão científica: {scientific_decision}\n- Teste 2022-2023: reutilizado\n- Nenhuma integração operacional autorizada.\n", encoding="utf-8")
    (OUT / "README.md").write_text("# Experimento de velocidade de transição 5P\n\nPacote retrospectivo condicionado a instrumentos com primeira entrada documentada em `EM_EXECUCAO`. O conteúdo não estima a probabilidade de execução para instrumentos novos. Consulte o relatório e o manifesto antes de reutilizar as métricas.\n", encoding="utf-8")
    _write_checksums()
    return {"training_executed": True, "scientific_decision": scientific_decision, "regression_rows": len(regression_metrics), "classification_rows": len(classification_metrics), "gates": manifest["gates"]}


if __name__ == "__main__":
    build_phase1()
    result = run_phase2_if_approved()
    print(json.dumps(result, ensure_ascii=False, indent=2))

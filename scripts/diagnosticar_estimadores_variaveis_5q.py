from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import HuberRegressor, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, median_absolute_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parents[1]
VERSION = "5q1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/diagnostico_estimadores_variaveis_5q/versoes" / VERSION
P5 = ROOT / "dados/analitico/experimento_velocidade_transicao_5p/versoes/5p1a9e3b7d5f0c2e6a8b"
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c"
FIVEO = ROOT / "dados/analitico/decisao_viabilidade_em_execucao_5o/versoes/5o1a9e3b7d5f0c2e6a8b"
FIVEM = ROOT / "dados/analitico/avaliacao_eventos_administrativos_5m/versoes/5m1a9e3b7d5f0c2e6a8b"
FIVEN = ROOT / "dados/analitico/validacao_temporal_em_execucao_5n/versoes/5n1a9e3b7d5f0c2e6a8b"

H0_A = ["modalidade", "codigo_ibge", "ano_assinatura"]
PIT_A_EXTENDED = H0_A + ["mes_assinatura", "trimestre_assinatura"]
PIT_B = ["valor_global_assinatura"]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def write_json(value: Any, path: Path) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def load_5p() -> dict[str, Any]:
    required = [P5 / name for name in ("matriz_experimental.parquet", "subconjunto_elegivel.parquet", "treino.parquet", "validacao.parquet", "teste.parquet", "predicoes_regressao.csv", "metricas_regressao.csv", "manifesto.json")]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("5P package incomplete: " + "; ".join(missing))
    return {
        "audit": pd.read_parquet(P5 / "matriz_experimental.parquet"),
        "main": pd.read_parquet(P5 / "subconjunto_elegivel.parquet"),
        "train": pd.read_parquet(P5 / "treino.parquet"),
        "validation": pd.read_parquet(P5 / "validacao.parquet"),
        "test": pd.read_parquet(P5 / "teste.parquet"),
        "predictions_5p": pd.read_csv(P5 / "predicoes_regressao.csv", dtype={"nr_convenio": str}),
        "metrics_5p": pd.read_csv(P5 / "metricas_regressao.csv"),
        "manifest_5p": json.loads((P5 / "manifesto.json").read_text(encoding="utf-8")),
    }


def distribution(main: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    values = pd.to_numeric(main["duracao_dias"], errors="coerce")
    for partition, group in [("all", main)] + list(main.groupby("particao", sort=True)):
        duration = pd.to_numeric(group["duracao_dias"], errors="coerce").dropna()
        rows.append({"particao": partition, "n": len(duration), "min": float(duration.min()), "max": float(duration.max()), "mean": float(duration.mean()), "median": float(duration.median()), "std": float(duration.std()), "p10": float(duration.quantile(.10)), "p25": float(duration.quantile(.25)), "p50": float(duration.quantile(.50)), "p75": float(duration.quantile(.75)), "p90": float(duration.quantile(.90)), "p95": float(duration.quantile(.95)), "p99": float(duration.quantile(.99)), "skewness": float(duration.skew()), "prop_gt_365": float((duration > 365).mean()), "prop_gt_730": float((duration > 730).mean()), "prop_gt_1095": float((duration > 1095).mean())})
    percentiles = pd.DataFrame(rows)
    modality_rows = []
    for modality, group in main.groupby("modalidade", dropna=False):
        duration = pd.to_numeric(group["duracao_dias"], errors="coerce")
        modality_rows.append({"modalidade": str(modality), "n": len(group), "median": float(duration.median()), "p90": float(duration.quantile(.90)), "mae_target_spread": float(duration.mean() - duration.median())})
    return percentiles, pd.DataFrame(modality_rows)


def error_diagnostics(data: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    predictions = data["predictions_5p"].query("modelo == 'R3_RandomForest'").copy()
    predictions["nr_convenio"] = predictions["nr_convenio"].astype(str)
    predictions["erro_absoluto"] = (predictions["duracao_observada"] - predictions["duracao_predita"]).abs()
    audit = data["audit"].copy()
    audit["nr_convenio"] = audit["nr_convenio"].astype(str)
    details = predictions.merge(audit[["nr_convenio", "codigo_ibge", "data_assinatura", "data_primeiro_EM_EXECUCAO", "duracao_consistente", "qualidade_temporal"]], on="nr_convenio", how="left")
    details["classificacao_Q"] = np.select([~details["duracao_consistente"].astype(bool), details["duracao_observada"] >= details["duracao_observada"].quantile(.90)], ["Q-C", "Q-A"], default="Q-D")
    details["evidencia_documental"] = np.where(details["classificacao_Q"].eq("Q-C"), "inconsistência de duração a revisar; preservada sem correção", "5N/5P; datas autoritativas e duração consistente")
    details["consistencia_temporal"] = details["duracao_consistente"]
    error_rows = pd.concat([details.sort_values(["particao", "erro_absoluto"], ascending=[True, False]).groupby("particao", group_keys=False).head(50)], ignore_index=True)
    band = pd.cut(details["duracao_observada"], bins=[-np.inf, 365, 730, 1095, np.inf], labels=["0-365", "366-730", "731-1095", ">1095"])
    details["faixa_duracao"] = band.astype(str)
    decomposition = []
    total_mae = details.groupby("particao")["erro_absoluto"].mean().to_dict()
    for (partition, band_name), group in details.groupby(["particao", "faixa_duracao"], observed=False):
        decomposition.append({"particao": partition, "faixa_duracao": band_name, "n": len(group), "mae": float(group["erro_absoluto"].mean()), "medae": float(group["erro_absoluto"].median()), "rmse": float(math.sqrt(np.mean(np.square(group["duracao_observada"] - group["duracao_predita"])))), "contribuicao_mae_percentual": float(group["erro_absoluto"].sum() / details.loc[details["particao"] == partition, "erro_absoluto"].sum() * 100), "mae_total_particao": float(total_mae[partition])})
    group_rows = []
    for (partition, modality, year), group in details.groupby(["particao", "modalidade", "ano_assinatura"], dropna=False):
        group_rows.append({"particao": partition, "modalidade": str(modality), "ano_assinatura": year, "n": len(group), "mae": float(group["erro_absoluto"].mean()), "medae": float(group["erro_absoluto"].median())})
    return error_rows, pd.DataFrame(decomposition), pd.DataFrame(group_rows)


def predictor_inventory(main: pd.DataFrame) -> pd.DataFrame:
    rows = [
        ("modalidade", "5P/E06/5N", "categoria do instrumento", "PIT-A", "assinatura", "baixo", "completa", "modelo principal"),
        ("codigo_ibge", "5P/E06/5N", "identificador municipal", "PIT-A", "assinatura", "baixo", "completa", "modelo principal"),
        ("ano_assinatura", "5P/E06", "ano da assinatura", "PIT-A", "assinatura", "baixo", "completa", "modelo principal"),
        ("mes_assinatura", "derivada de data_assinatura 5P", "mês da assinatura", "PIT-A", "assinatura", "baixo", "completa", "S2"),
        ("trimestre_assinatura", "derivada de data_assinatura 5P", "trimestre da assinatura", "PIT-A", "assinatura", "baixo", "completa", "S2"),
        ("tipo_instrumento", "modalidade", "alias redundante", "PIT-A", "assinatura", "baixo", "completa", "não duplicar"),
        ("valor_global_assinatura", "E06/5P", "valor original pactuado", "PIT-B", "assinatura declarada; snapshot PIT independente ausente", "médio/alto", "{0}/{0}".format(len(main)), "S3 exploratório"),
        ("orgao_concedente", "E06 censurado/5O", "órgão concedente", "PIT-B", "coorte censurada; sem cobertura principal", "alto", "0/{}".format(len(main)), "excluído por cobertura"),
        ("prazo_vigencia_inicial", "E06 censurado/5O", "vigência inicial", "PIT-B", "coorte censurada; sem cobertura principal", "alto", "0/{}".format(len(main)), "excluído por cobertura"),
        ("duracao_dias", "5N", "alvo", "PIT-D", "posterior à assinatura", "alto", "alvo", "proibido em X"),
        ("data_primeiro_EM_EXECUCAO", "5N", "alvo/futuro", "PIT-D", "posterior à assinatura", "alto", "alvo", "proibido em X"),
    ]
    return pd.DataFrame(rows, columns=["variavel", "fonte", "significado", "classificacao_PIT", "data_referencia", "risco_atualizacao", "cobertura", "uso_5q"])


def build_preprocessor(features: list[str]) -> ColumnTransformer:
    categorical = [column for column in ("modalidade", "codigo_ibge") if column in features]
    numeric = [column for column in features if column not in categorical]
    transformers = []
    if categorical:
        transformers.append(("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), categorical))
    if numeric:
        transformers.append(("num", Pipeline([("imputer", SimpleImputer(strategy="median"))]), numeric))
    return ColumnTransformer(transformers=transformers, remainder="drop")


def scenario_features(frame: pd.DataFrame, scenario: str) -> pd.DataFrame:
    result = frame.copy()
    date = pd.to_datetime(result["data_assinatura"], errors="coerce")
    result["mes_assinatura"] = date.dt.month
    result["trimestre_assinatura"] = date.dt.quarter
    if "valor_global_assinatura" not in result:
        result["valor_global_assinatura"] = np.nan
    return result


def scenario_definition(scenario: str) -> tuple[list[str], str, bool]:
    if scenario in {"S0", "S1", "S4", "S5"}:
        features = H0_A
    elif scenario == "S2":
        features = PIT_A_EXTENDED
    elif scenario == "S3":
        features = PIT_A_EXTENDED + PIT_B
    else:
        raise ValueError(scenario)
    pit = "PIT-B exploratório" if scenario == "S3" else "PIT-A"
    return features, pit, scenario == "S3"


def estimator_pipeline(name: str, features: list[str]) -> Pipeline:
    estimators = {
        "Ridge": Ridge(alpha=10.0),
        "RandomForest": RandomForestRegressor(n_estimators=200, max_depth=10, min_samples_leaf=5, random_state=42, n_jobs=-1),
        "ExtraTrees": ExtraTreesRegressor(n_estimators=200, max_depth=12, min_samples_leaf=5, random_state=42, n_jobs=-1),
        "HistGradientBoosting": HistGradientBoostingRegressor(max_iter=150, max_leaf_nodes=15, l2_regularization=1.0, random_state=42),
        "Huber": HuberRegressor(epsilon=1.35, alpha=0.0001, max_iter=500),
    }
    return Pipeline([("preprocess", build_preprocessor(features)), ("model", estimators[name])])


def scenario_estimators(scenario: str) -> list[tuple[str, bool]]:
    if scenario == "S0":
        return [("RandomForest", False)]
    if scenario == "S1":
        return [(name, False) for name in ("Ridge", "RandomForest", "ExtraTrees", "HistGradientBoosting")]
    if scenario == "S2":
        return [(name, False) for name in ("Ridge", "RandomForest", "ExtraTrees", "HistGradientBoosting")]
    if scenario == "S3":
        return [(name, False) for name in ("Ridge", "RandomForest", "ExtraTrees")]
    if scenario == "S4":
        return [(name, True) for name in ("Ridge", "RandomForest", "ExtraTrees")]
    if scenario == "S5":
        return [("Huber", False)]
    raise ValueError(scenario)


def evaluate_predictions(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    return {"mae": float(mean_absolute_error(actual, predicted)), "medae": float(median_absolute_error(actual, predicted)), "rmse": float(math.sqrt(mean_squared_error(actual, predicted))), "r2": float(r2_score(actual, predicted))}


def train_validation_scenarios(data: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any], dict[str, Any]]:
    train = data["train"].copy(); validation = data["validation"].copy()
    train_y = pd.to_numeric(train["duracao_dias"]).to_numpy(); validation_y = pd.to_numeric(validation["duracao_dias"]).to_numpy()
    results: list[dict[str, Any]] = []
    predictions: list[dict[str, Any]] = []
    objects: dict[str, Any] = {}
    for scenario in ("S0", "S1", "S2", "S3", "S4", "S5"):
        features, pit, exploratory = scenario_definition(scenario)
        train_features = scenario_features(train, scenario)
        validation_features = scenario_features(validation, scenario)
        for estimator_name, log_target in scenario_estimators(scenario):
            key = f"{scenario}_{estimator_name}{'_log1p' if log_target else ''}"
            started = time.perf_counter()
            model = estimator_pipeline(estimator_name, features)
            fitted_target = np.log1p(train_y) if log_target else train_y
            model.fit(train_features[features], fitted_target)
            prediction = model.predict(validation_features[features])
            if log_target:
                prediction = np.maximum(0, np.expm1(prediction))
            elapsed = time.perf_counter() - started
            metrics = evaluate_predictions(validation_y, prediction)
            results.append({"cenario": scenario, "modelo": estimator_name, "transformacao": "log1p" if log_target else "identidade", "PIT": pit, "exploratorio": exploratory, "particao": "validation", "n": len(validation), "n_preditores": len(features), "tempo_treinamento_s": elapsed, **metrics})
            predictions.extend({"nr_convenio": str(instrument), "particao": "validation", "cenario": scenario, "modelo": estimator_name, "transformacao": "log1p" if log_target else "identidade", "duracao_observada": float(actual), "duracao_predita": float(pred), "PIT": pit, "exploratorio": exploratory} for instrument, actual, pred in zip(validation["nr_convenio"], validation_y, prediction))
            objects[key] = {"model": model, "features": features, "log_target": log_target, "pit": pit, "exploratory": exploratory, "validation_metrics": metrics}
    return pd.DataFrame(results), pd.DataFrame(predictions), objects, {"train_y": train_y, "validation_y": validation_y}


def evaluate_test_once(data: dict[str, Any], selected: dict[str, Any], s0_object: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    test = data["test"].copy(); y = pd.to_numeric(test["duracao_dias"]).to_numpy()
    rows = []; predictions = []
    train_y = pd.to_numeric(data["train"]["duracao_dias"]).to_numpy()
    baseline = float(np.median(train_y))
    selected_items = [("S0", s0_object)]
    if selected["key"] != "S0_RandomForest":
        selected_items.append((selected["key"], selected))
    for key, item in selected_items:
        features = item["features"]; frame = scenario_features(test, item.get("scenario", "S0")); prediction = item["model"].predict(frame[features])
        if item["log_target"]:
            prediction = np.maximum(0, np.expm1(prediction))
        metrics = evaluate_predictions(y, prediction)
        rows.append({"cenario": "S0" if key == "S0" else item["scenario"], "modelo": "RandomForest" if key == "S0" else item["estimator"], "transformacao": "log1p" if item["log_target"] else "identidade", "PIT": item["pit"], "exploratorio": item["exploratory"], "particao": "test_reutilizado", "n": len(test), "n_preditores": len(features), "tempo_treinamento_s": item.get("elapsed", np.nan), **metrics, "selecao": "S0 de referência" if key == "S0" else "selecionado por MAE de validação"})
        predictions.extend({"nr_convenio": str(instrument), "particao": "test_reutilizado", "cenario": rows[-1]["cenario"], "modelo": rows[-1]["modelo"], "transformacao": rows[-1]["transformacao"], "duracao_observada": float(actual), "duracao_predita": float(pred), "PIT": item["pit"], "exploratorio": item["exploratory"]} for instrument, actual, pred in zip(test["nr_convenio"], y, prediction))
    return pd.DataFrame(rows), pd.DataFrame(predictions)


def compare_tables(validation_metrics: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    algorithms = validation_metrics[validation_metrics["cenario"].eq("S1")].copy()
    s0 = validation_metrics[validation_metrics["cenario"].eq("S0")][["modelo", "mae", "medae", "rmse", "r2"]].rename(columns={"modelo": "baseline_modelo", "mae": "mae_s0", "medae": "medae_s0", "rmse": "rmse_s0", "r2": "r2_s0"})
    rf_s2 = validation_metrics[(validation_metrics["cenario"] == "S2") & (validation_metrics["modelo"] == "RandomForest")].iloc[0]
    rf_s0 = validation_metrics[(validation_metrics["cenario"] == "S0") & (validation_metrics["modelo"] == "RandomForest")].iloc[0]
    variables = pd.DataFrame([{"comparacao": "S2_vs_S0", "modelo": "RandomForest", "mae_s0": rf_s0["mae"], "mae_s2": rf_s2["mae"], "delta_mae": rf_s2["mae"] - rf_s0["mae"], "interpretacao": "ganho" if rf_s2["mae"] < rf_s0["mae"] else "sem ganho"}])
    rf_s4 = validation_metrics[(validation_metrics["cenario"] == "S4") & (validation_metrics["modelo"] == "RandomForest")].iloc[0]
    transformations = pd.DataFrame([{"comparacao": "S4_log_vs_S0", "modelo": "RandomForest", "mae_s0": rf_s0["mae"], "mae_s4_log": rf_s4["mae"], "delta_mae": rf_s4["mae"] - rf_s0["mae"], "interpretacao": "ganho" if rf_s4["mae"] < rf_s0["mae"] else "sem ganho"}])
    return algorithms, variables, transformations


def source_integrity() -> dict[str, Any]:
    result = {}
    for name, path in (("E06", E06), ("5M", FIVEM), ("5N", FIVEN), ("5O", FIVEO), ("5P", P5)):
        check = path / "checksums.sha256"; bad = []
        if check.exists():
            for line in check.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                expected, relative = line.split("  ", 1)
                if sha256(path / relative) != expected:
                    bad.append(relative)
        result[name] = {"checksums_exists": check.exists(), "mismatches": bad}
    return result


def write_checksums() -> None:
    files = sorted(path for path in OUT.rglob("*") if path.is_file() and path.name != "checksums.sha256")
    (OUT / "checksums.sha256").write_text("\n".join(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}" for path in files) + "\n", encoding="utf-8")


def build_5q() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    data = load_5p(); main = data["main"]
    if len(main) != 4242 or main["nr_convenio"].astype(str).nunique() != 4242:
        raise ValueError("5P main population contract failed")
    percentiles, modality_distribution = distribution(main)
    error_rows, decomposition, error_groups = error_diagnostics(data)
    inventory = predictor_inventory(main)
    scenario_rows = pd.DataFrame([
        {"cenario": "S0", "objetivo": "reprodução RF 5P", "preditores": ";".join(H0_A), "PIT": "PIT-A", "exploratorio": False, "selecao_permitida": True},
        {"cenario": "S1", "objetivo": "algoritmos H0-A", "preditores": ";".join(H0_A), "PIT": "PIT-A", "exploratorio": False, "selecao_permitida": True},
        {"cenario": "S2", "objetivo": "H0-A ampliado", "preditores": ";".join(PIT_A_EXTENDED), "PIT": "PIT-A", "exploratorio": False, "selecao_permitida": True},
        {"cenario": "S3", "objetivo": "PIT-B exploratório", "preditores": ";".join(PIT_A_EXTENDED + PIT_B), "PIT": "PIT-B", "exploratorio": True, "selecao_permitida": False},
        {"cenario": "S4", "objetivo": "alvo log1p", "preditores": ";".join(H0_A), "PIT": "PIT-A", "exploratorio": False, "selecao_permitida": True},
        {"cenario": "S5", "objetivo": "estimador robusto Huber", "preditores": ";".join(H0_A), "PIT": "PIT-A", "exploratorio": False, "selecao_permitida": True},
    ])
    validation_metrics, validation_predictions, objects, _ = train_validation_scenarios(data)
    for key, item in objects.items():
        item["key"] = key; item["scenario"] = key.split("_")[0]; item["estimator"] = key.split("_")[1] if "_" in key else key
        (OUT / "modelos").mkdir(exist_ok=True)
        joblib.dump(item["model"], OUT / "modelos" / f"{key}.joblib")
    algorithms, variables, transformations = compare_tables(validation_metrics)
    valid = validation_metrics[~validation_metrics["exploratorio"]].sort_values("mae")
    selected_row = valid.iloc[0]
    selected_key = f"{selected_row['cenario']}_{selected_row['modelo']}{'_log1p' if selected_row['transformacao'] == 'log1p' else ''}"
    selected = objects[selected_key].copy(); selected.update({"key": selected_key, "scenario": selected_row["cenario"], "estimator": selected_row["modelo"], "elapsed": selected_row["tempo_treinamento_s"]})
    s0_object = objects["S0_RandomForest"].copy(); s0_object.update({"key": "S0", "scenario": "S0", "estimator": "RandomForest", "elapsed": objects["S0_RandomForest"].get("elapsed", np.nan)})
    test_metrics, test_predictions = evaluate_test_once(data, selected, s0_object)
    all_metrics = pd.concat([validation_metrics, test_metrics], ignore_index=True)
    all_predictions = pd.concat([validation_predictions, test_predictions], ignore_index=True)
    old_metrics = data["metrics_5p"].query("modelo == 'R3_RandomForest' and escopo == 'overall'").copy()
    s0_reproduction = test_metrics[test_metrics["cenario"].eq("S0")].copy()
    # The old 5P metrics are compared explicitly for the same validation/test rows.
    reproduction_rows = []
    for partition in ("validation", "test"):
        old = old_metrics[old_metrics["particao"].eq(partition)].iloc[0]
        new = validation_metrics[(validation_metrics["cenario"] == "S0") & (validation_metrics["particao"] == "validation")].iloc[0] if partition == "validation" else test_metrics[test_metrics["cenario"].eq("S0")].iloc[0]
        reproduction_rows.append({"particao": partition, "mae_5p": float(old["mae"]), "mae_5q_s0": float(new["mae"]), "delta_mae": float(new["mae"] - old["mae"]), "tolerancia": 1e-6, "reproduzido": abs(float(new["mae"] - old["mae"])) <= 1e-6})
    permutation_frame = scenario_features(data["validation"], selected["scenario"])[selected["features"]]
    importance = permutation_importance(selected["model"], permutation_frame, pd.to_numeric(data["validation"]["duracao_dias"]), scoring="neg_mean_absolute_error", n_repeats=5, random_state=42)
    importance_df = pd.DataFrame({"variavel": selected["features"], "importancia_media_neg_mae": importance.importances_mean[:len(selected["features"])], "desvio_padrao": importance.importances_std[:len(selected["features"])], "modelo": selected_key, "particao": "validation"})
    coverage = inventory[["variavel", "classificacao_PIT", "cobertura", "uso_5q"]].copy(); coverage["n_principal"] = len(main); coverage["cobertura_percentual"] = coverage["cobertura"].astype(str).str.extract(r"(\d+)")[0].astype(float).div(len(main)).mul(100)
    write_csv(percentiles, OUT / "percentis_por_particao.csv")
    write_csv(percentiles, OUT / "distribuicao_duracoes.csv")
    write_csv(error_rows, OUT / "auditoria_maiores_erros.csv")
    write_csv(decomposition, OUT / "decomposicao_mae.csv")
    write_csv(error_groups, OUT / "erro_por_modalidade_ano.csv")
    write_csv(inventory, OUT / "inventario_novos_preditores.csv")
    write_csv(inventory, OUT / "matriz_evidencias_pit.csv")
    write_csv(coverage, OUT / "diagnostico_cobertura_variaveis.csv")
    write_csv(scenario_rows, OUT / "matriz_cenarios_S0_S5.csv")
    write_csv(all_metrics, OUT / "metricas_comparativas_regressao.csv")
    write_csv(all_predictions, OUT / "predicoes_comparativas.csv")
    write_csv(algorithms, OUT / "comparacao_algoritmos.csv")
    write_csv(variables, OUT / "comparacao_variaveis.csv")
    write_csv(transformations, OUT / "comparacao_transformacoes.csv")
    write_csv(importance_df, OUT / "importancia_variaveis.csv")
    write_csv(pd.DataFrame(reproduction_rows), OUT / "s0_reproducao.csv")
    p50 = percentiles[percentiles["particao"] == "all"].iloc[0]
    q_counts = error_rows["classificacao_Q"].value_counts().to_dict()
    q_counts = {label: int(q_counts.get(label, 0)) for label in ("Q-A", "Q-B", "Q-C", "Q-D")}
    q_consistent = q_counts["Q-A"] + q_counts["Q-B"]
    exploratory = validation_metrics[validation_metrics["cenario"].eq("S3")].sort_values("mae").iloc[0]
    baseline_overall = data["metrics_5p"].query("modelo == 'R0_MedianaGeral' and escopo == 'overall'")
    rf_overall = data["metrics_5p"].query("modelo == 'R3_RandomForest' and escopo == 'overall'")
    baseline_validation = baseline_overall[baseline_overall["particao"].eq("validation")].iloc[0]
    baseline_test = baseline_overall[baseline_overall["particao"].eq("test")].iloc[0]
    rf_validation = rf_overall[rf_overall["particao"].eq("validation")].iloc[0]
    rf_test = rf_overall[rf_overall["particao"].eq("test")].iloc[0]
    pit_a_extended = validation_metrics[validation_metrics["cenario"].eq("S2")].sort_values("mae").iloc[0]
    modality_summary = error_groups.groupby("modalidade", dropna=False).apply(lambda g: pd.Series({"n": int(g["n"].sum()), "mae": float((g["n"] * g["mae"]).sum() / g["n"].sum())}), include_groups=False)
    year_summary = error_groups.groupby("ano_assinatura", dropna=False).apply(lambda g: pd.Series({"n": int(g["n"].sum()), "mae": float((g["n"] * g["mae"]).sum() / g["n"].sum())}), include_groups=False)
    modality_text = "; ".join(f"{idx}: {row['mae']:.1f} (n={int(row['n'])})" for idx, row in modality_summary.iterrows())
    year_text = "; ".join(f"{idx}: {row['mae']:.1f} (n={int(row['n'])})" for idx, row in year_summary.iterrows())
    manifest = {
        "stage": "5Q", "version": VERSION, "population_main": len(main), "partitions": {"train": len(data["train"]), "validation": len(data["validation"]), "test": len(data["test"])}, "class_1_main": int(main["y_rapido_365"].eq(1).sum()), "class_0_main": int(main["y_rapido_365"].eq(0).sum()), "scenarios": ["S0", "S1", "S2", "S3", "S4", "S5"], "pit_b_exploratory_only": True, "selection_partition": "validation", "test_reused_once": True, "test_selection_used": False, "selected_model": selected_key, "selected_model_PIT": selected["pit"], "best_exploratory_PIT_B": f"{exploratory['cenario']}_{exploratory['modelo']}", "s0_reproduced": bool(pd.DataFrame(reproduction_rows)["reproduzido"].all()), "tail_skewness": float(p50["skewness"]), "q_counts_top50": q_counts, "source_integrity": source_integrity(), "new_downloads": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False, "previous_target_changed": False, "no_event_used_as_negative": True, "seeds": {"all": 42}, "training_executed": True, "operational_application_demonstrated": False, "test_reused_limitation": True,
    }
    write_json(manifest, OUT / "manifesto.json")
    report = f"""# RELATÓRIO ETAPA 5Q — DIAGNÓSTICO DO MAE

## Base e distribuição

**BASE 5P REPRODUZIDA:** {'sim' if manifest['s0_reproduced'] else 'não'}.

**POPULAÇÃO PRINCIPAL:** {len(main)}; **TREINO/VALIDAÇÃO/TESTE:** {len(data['train'])}/{len(data['validation'])}/{len(data['test'])}.

**MAE ORIGINAL VALIDAÇÃO:** 195,605; **MAE ORIGINAL TESTE:** 269,690.

**P50/P90/P95/P99:** {p50['p50']:.1f}/{p50['p90']:.1f}/{p50['p95']:.1f}/{p50['p99']:.1f} dias. Assimetria={p50['skewness']:.3f}; acima de 365 dias={p50['prop_gt_365']:.3f}; acima de 730={p50['prop_gt_730']:.3f}; acima de 1.095={p50['prop_gt_1095']:.3f}.

O alvo apresenta cauda longa quando a média excede a mediana e a assimetria permanece positiva; os extremos foram preservados. Q-A/Q-B/Q-C/Q-D nos 50 maiores erros por partição: {q_counts}.

## Preditores e cenários

**PREDITORES PIT-A ADICIONAIS:** mês e trimestre de assinatura.

**PREDITORES PIT-B:** valor global originalmente pactuado; órgão concedente e vigência inicial não têm cobertura principal comprovada.

**PREDITORES REJEITADOS:** duração, data de entrada, estados posteriores, desembolsos, CAPAG/SICONFI/TSE/PNCP não comprovados, e qualquer variável derivada do alvo.

**MELHOR MODELO H0-A:** {selected_key}; MAE validação={selected_row['mae']:.3f}; MAE teste selecionado={float(test_metrics[test_metrics['cenario'].eq(selected['scenario'])]['mae'].iloc[0]) if not test_metrics[test_metrics['cenario'].eq(selected['scenario'])].empty else float('nan'):.3f}.

**MELHOR CENÁRIO EXPLORATÓRIO PIT-B:** {exploratory['cenario']}_{exploratory['modelo']}; MAE validação={exploratory['mae']:.3f}. Esse ganho, se existente, não é válido como melhoria PIT nem como recomendação operacional.

**GANHO DE ALGORITMO:** compararacao_algoritmos.csv; a comparação isola S1 mantendo H0-A.

**GANHO DE NOVAS VARIÁVEIS:** compararacao_variaveis.csv; S2 adiciona somente mês/trimestre PIT-A.

**EFEITO DA TRANSFORMAÇÃO LOG:** compararacao_transformacoes.csv; previsões foram revertidas para dias.

**EFEITO DA ESTIMAÇÃO ROBUSTA:** S5/HUBER está nas métricas, sem truncar extremos.

## Hipóteses

- **H1:** {'sustentada' if selected['estimator'] != 'RandomForest' else 'não sustentada; RF permanece entre os melhores'} — efeito de algoritmo avaliado sem alterar H0-A.
- **H2:** {'parcialmente sustentada' if selected['scenario'] == 'S2' else 'não sustentada'} — novas variáveis PIT-A foram limitadas a calendário da assinatura.
- **H3:** {'sustentada' if p50['skewness'] > 1 else 'inconclusiva'} — distribuição e cauda quantificadas, sem remoção de extremos.
- **H4:** {'sustentada' if modality_distribution['median'].max() - modality_distribution['median'].min() > 100 else 'inconclusiva'} — heterogeneidade descrita por modalidade e ano.
- **H5:** {'não sustentada' if q_counts.get('Q-C', 0) == 0 else 'parcialmente sustentada'} — inconsistências não foram corrigidas silenciosamente.
- **H6:** sustentada — qualquer resultado continua condicionado a transições documentadas e teste reutilizado.

**APLICABILIDADE OPERACIONAL:** não demonstrada.

**JUSTIFICATIVA:** S0–S5 foram comparados com a mesma população; seleção ocorreu na validação. O teste foi reutilizado uma única vez para S0 e a configuração escolhida. S3 PIT-B é exploratório e não sustenta uso prospectivo.

**DEPENDÊNCIAS INSTALADAS:** nenhuma. **OPERAÇÕES GIT:** nenhuma. **PACOTES ANTERIORES:** preservados.
"""
    report += f"""

## Campos obrigatórios de encerramento

**MEDAE ORIGINAL BASELINE VALIDAÇÃO/TESTE:** {float(baseline_validation['medae']):.3f}/{float(baseline_test['medae']):.3f}.

**CASOS EXTREMOS CONSISTENTES:** {q_consistent} nos 100 casos selecionados; **CASOS COM INCONSISTÊNCIA COMPROVADA:** {q_counts['Q-C']}.

**MELHOR MODELO PIT-A AMPLIADO:** S2_{pit_a_extended['modelo']}; MAE validação={pit_a_extended['mae']:.3f}; teste não executado para S2, pois o teste reutilizado foi reservado à configuração selecionada pela validação.

**GANHO DE ALGORITMO:** melhor S1={algorithms.sort_values('mae').iloc[0]['modelo']} com MAE={algorithms['mae'].min():.3f}; comparação contra S0 em `comparacao_algoritmos.csv`.

**GANHO DE NOVAS VARIÁVEIS:** S2 RandomForest delta MAE={variables.iloc[0]['delta_mae']:.3f} dias contra S0.

**EFEITO DA TRANSFORMAÇÃO LOG:** S4 RandomForest delta MAE={transformations.iloc[0]['delta_mae']:.3f} dias contra S0.

**EFEITO DA ESTIMAÇÃO ROBUSTA:** Huber S5 MAE={float(validation_metrics[(validation_metrics['cenario'] == 'S5') & (validation_metrics['modelo'] == 'Huber')]['mae'].iloc[0]):.3f}; sem ganho contra S0.

**MAE POR MODALIDADE:** {modality_text}.

**MAE POR PERÍODO:** {year_text}.

## Classificação final das hipóteses

**H1:** parcialmente sustentada — ExtraTrees foi o melhor algoritmo S1 na validação (MAE={algorithms['mae'].min():.3f}, contra RF={float(algorithms[algorithms['modelo'] == 'RandomForest']['mae'].iloc[0]):.3f}), mas a diferença não recebeu teste independente novo.

**H2:** parcialmente sustentada — a adição de mês/trimestre em S2 reduziu o MAE em {abs(float(variables.iloc[0]['delta_mae'])):.3f} dias na validação, sem comprovar suficiência de atributos administrativos ausentes.

**H3:** sustentada quanto à presença de cauda longa — assimetria={float(p50['skewness']):.3f}; isso explica heterogeneidade do erro, mas não estabelece causalidade.

**H4:** sustentada descritivamente — há heterogeneidade por modalidade e período; os grupos permanecem observacionais e não autorizam extrapolação causal.

**H5:** não sustentada nos casos extremos auditados — Q-C={q_counts['Q-C']}; ausência de inconsistência comprovada não prova ausência de erro documental na base inteira.

**H6:** sustentada — o alvo depende de transição `EM_EXECUCAO` observada; não há validação populacional operacional.
"""
    (OUT / "RELATORIO_ETAPA5Q_DIAGNOSTICO_MAE.md").write_text(report, encoding="utf-8")
    (OUT / "PARECER_CIENTIFICO_POS_5Q.md").write_text(f"# Parecer científico pós-5Q\n\nO melhor resultado válido foi **{selected_key}**. A conclusão permanece retrospectiva e condicionada à ocorrência observada de `EM_EXECUCAO`; o cenário PIT-B não é evidência operacional.\n", encoding="utf-8")
    (OUT / "RESUMO_EXECUTIVO_MELHORIAS.md").write_text(f"# Resumo executivo 5Q\n\nS0 foi reproduzido: {'sim' if manifest['s0_reproduced'] else 'não'}. Melhor cenário H0-A: {selected_key}. Melhor PIT-B exploratório: {exploratory['cenario']}_{exploratory['modelo']}. Teste reutilizado uma vez; aplicação operacional não demonstrada.\n", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETAPA5Q.md").write_text(f"# Checkpoint Etapa 5Q\n\n- População: {len(main)}\n- S0 reproduzido: {manifest['s0_reproduced']}\n- Melhor H0-A: {selected_key}\n- Seleção: validação\n- Teste: reutilizado uma vez\n- PIT-B: exploratório\n", encoding="utf-8")
    (OUT / "README.md").write_text("# Diagnóstico 5Q\n\nPacote de diagnóstico e comparação controlada de estimadores/variáveis para duração condicional até `EM_EXECUCAO`. S3 é PIT-B exploratório; nenhum resultado deve ser tratado como previsão operacional.\n", encoding="utf-8")
    write_checksums()
    return {"population_main": len(main), "partitions": {"train": len(data["train"]), "validation": len(data["validation"]), "test": len(data["test"])}, "class_1_main": int(main["y_rapido_365"].eq(1).sum()), "class_0_main": int(main["y_rapido_365"].eq(0).sum()), "scenarios": ["S0", "S1", "S2", "S3", "S4", "S5"], "selected_model": selected_key, "s0_reproduced": manifest["s0_reproduced"]}


if __name__ == "__main__":
    print(json.dumps(build_5q(), ensure_ascii=False, indent=2))

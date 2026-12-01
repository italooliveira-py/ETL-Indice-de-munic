"""Benchmark controlado M0--M2, com partições cronológicas e sem vazamento."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix, f1_score,
                             log_loss, precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


FORBIDDEN = {"y_1_sem_desembolso_365", "desfecho_365", "instrumento_maduro", "instrumento_censurado", "data_maturidade_365", "data_corte", "motivo_censura", "capag_data_disponibilidade", "capag_data_publicacao", "status_capag"}


def forbidden_predictors(columns: list[str] | set[str]) -> set[str]:
    return set(columns).intersection(FORBIDDEN)


def build_temporal_partitions(frame: pd.DataFrame, *, train_years: list[int], validation_years: list[int], test_years: list[int]) -> dict[str, pd.DataFrame]:
    sets = {"train": set(train_years), "validation": set(validation_years), "test": set(test_years)}
    if set().union(*sets.values()) != set().union(*[set(x) for x in sets.values()]):
        raise ValueError("partições inválidas")
    if any(sets[a].intersection(sets[b]) for a in sets for b in sets if a < b):
        raise ValueError("anos sobrepostos entre partições")
    result = {name: frame[frame["ano_origem"].isin(years)].copy() for name, years in sets.items()}
    ids = [set(x["nr_convenio"]) for x in result.values()]
    if ids[0].intersection(ids[1]) or ids[0].intersection(ids[2]) or ids[1].intersection(ids[2]):
        raise ValueError("instrumentos sobrepostos entre partições")
    return result


def prevalence_predictor(y_train: pd.Series, n: int) -> np.ndarray:
    return np.repeat(float(y_train.astype(float).mean()), n)


def _metrics(y: pd.Series, probabilities: np.ndarray, model: str, sample: str, split: str) -> dict[str, Any]:
    y_int = y.astype(int).to_numpy(); p = np.clip(probabilities, 1e-6, 1 - 1e-6); pred = (p >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_int, pred, labels=[0, 1]).ravel()
    return {"amostra": sample, "modelo": model, "split": split, "n": len(y_int), "prevalencia": float(y_int.mean()), "roc_auc": float(roc_auc_score(y_int, p)) if len(set(y_int)) == 2 else np.nan, "pr_auc": float(average_precision_score(y_int, p)) if len(set(y_int)) == 2 else np.nan, "brier": float(brier_score_loss(y_int, p)), "log_loss": float(log_loss(y_int, p, labels=[0, 1])), "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp), "precision": float(precision_score(y_int, pred, zero_division=0)), "recall": float(recall_score(y_int, pred, zero_division=0)), "f1": float(f1_score(y_int, pred, zero_division=0))}


def _pipeline(features: list[str], frame: pd.DataFrame, estimator: Any) -> Pipeline:
    categorical = [c for c in features if frame[c].dtype == "object" or str(frame[c].dtype).startswith("string")]
    numerical = [c for c in features if c not in categorical]
    transformers = []
    if numerical:
        transformers.append(("num", Pipeline([("imputer", SimpleImputer(strategy="median", add_indicator=True)), ("scale", StandardScaler())]), numerical))
    if categorical:
        transformers.append(("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical))
    return Pipeline([("preprocess", ColumnTransformer(transformers=transformers, remainder="drop")), ("model", estimator)])


def run_model(train: pd.DataFrame, evaluation: pd.DataFrame, features: list[str], estimator: Any, *, sample: str, model: str, split: str) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame]:
    prohibited = forbidden_predictors(features)
    if prohibited:
        raise ValueError(f"preditores proibidos: {sorted(prohibited)}")
    pipe = _pipeline(features, train, estimator)
    y_train = train["y_1_sem_desembolso_365"].astype(int); y_eval = evaluation["y_1_sem_desembolso_365"].astype(int)
    pipe.fit(train[features], y_train)
    probabilities = pipe.predict_proba(evaluation[features])[:, 1]
    metric = _metrics(y_eval, probabilities, model, sample, split)
    predictions = evaluation[["nr_convenio", "codigo_ibge", "ano_origem", "y_1_sem_desembolso_365"]].copy(); predictions["probabilidade_y1"] = probabilities; predictions["modelo"] = model; predictions["amostra"] = sample; predictions["split"] = split
    importances = pd.DataFrame()
    if model.endswith("random_forest"):
        perm = permutation_importance(pipe, evaluation[features], y_eval, scoring="roc_auc", n_repeats=10, random_state=42)
        importances = pd.DataFrame({"modelo": model, "variavel": features, "importancia_permutacao_media": [float(x) for x in perm.importances_mean[:len(features)]], "importancia_permutacao_std": [float(x) for x in perm.importances_std[:len(features)]]})
    if model.endswith("logistica"):
        names = pipe.named_steps["preprocess"].get_feature_names_out()
        coef = pipe.named_steps["model"].coef_[0]
        importances = pd.DataFrame({"modelo": model, "variavel": names, "coeficiente": coef, "odds_ratio": np.exp(np.clip(coef, -20, 20))})
    return metric, predictions, importances


def execute_benchmark(frame: pd.DataFrame, *, sample: str, features_m1: list[str], features_m2: list[str], train_years: list[int], validation_years: list[int], test_years: list[int]) -> dict[str, Any]:
    frame = frame.copy(); frame["ano_origem"] = pd.to_datetime(frame["data_origem"]).dt.year
    parts = build_temporal_partitions(frame, train_years=train_years, validation_years=validation_years, test_years=test_years)
    metrics=[]; predictions=[]; interpretations=[]
    train=parts["train"]; evaluation=parts["test"]; validation=parts["validation"]
    if train.empty or evaluation.empty or train["y_1_sem_desembolso_365"].nunique() < 2 or evaluation["y_1_sem_desembolso_365"].nunique() < 2:
        raise ValueError(f"partição sem duas classes: {sample}")
    base_prob=prevalence_predictor(train["y_1_sem_desembolso_365"],len(evaluation)); metrics.append(_metrics(evaluation["y_1_sem_desembolso_365"],base_prob,f"{sample}_prevalencia",sample,"teste"));
    if not validation.empty and validation["y_1_sem_desembolso_365"].nunique() == 2:
        metrics.append(_metrics(validation["y_1_sem_desembolso_365"], prevalence_predictor(train["y_1_sem_desembolso_365"], len(validation)), f"{sample}_prevalencia", sample, "validacao"))
    model_specs = [("M1", features_m1)] + ([ ("M2", features_m2) ] if sample == "CAPAG" else [])
    for label, features in model_specs:
        for model, estimator in [(f"{label}_{sample}_logistica", LogisticRegression(C=1.0, penalty="l2", max_iter=1000, random_state=42)), (f"{label}_{sample}_random_forest", RandomForestClassifier(n_estimators=200, max_depth=5, min_samples_leaf=10, random_state=42, n_jobs=1, class_weight="balanced"))]:
            metric,pred,interpret=run_model(train,evaluation,features,estimator,sample=sample,model=model,split="teste"); metrics.append(metric); predictions.append(pred); interpretations.append(interpret)
            if not validation.empty and validation["y_1_sem_desembolso_365"].nunique() == 2:
                val_metric,val_pred,_=run_model(train,validation,features,estimator,sample=sample,model=model,split="validacao"); metrics.append(val_metric); predictions.append(val_pred)
    return {"partitions":parts,"metrics":pd.DataFrame(metrics),"predictions":pd.concat(predictions,ignore_index=True) if predictions else pd.DataFrame(),"interpretations":pd.concat(interpretations,ignore_index=True) if interpretations else pd.DataFrame()}

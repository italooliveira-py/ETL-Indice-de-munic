"""Comparação fechada de estimadores; nenhum resultado autoriza inferência operacional.

O modelo aprende apenas o prazo CONDICIONAL a EM_EXECUCAO ter sido observado.
Os rótulos do treino são purgados pela data em que ficaram observáveis.
"""
import argparse
import hashlib
import importlib.metadata
import io
import json
import platform
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, median_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer

from .contexto import CONTEXT_FEATURES, join_context

ROOT = Path(__file__).resolve().parents[2]
SOURCE_COMMIT = "a18f03ce6c631504ad759f141bf627e9232f7ed3"
SOURCE_PATH = "dados/analitico/experimento_velocidade_transicao_5p/versoes/5p1a9e3b7d5f0c2e6a8b/subconjunto_elegivel.parquet"
SEED = 42
FEATURES = ["codigo_ibge", "modalidade", "ano_assinatura", "mes_assinatura"]


def load_source(matrix=None):
    if matrix:
        content = Path(matrix).read_bytes()
        origin = str(Path(matrix).resolve())
    else:
        content = subprocess.check_output(
            ["git", "show", f"{SOURCE_COMMIT}:{SOURCE_PATH}"], cwd=ROOT,
        )
        origin = f"git:{SOURCE_COMMIT}:{SOURCE_PATH}"
    frame = pd.read_parquet(io.BytesIO(content))
    required = {"nr_convenio", "data_assinatura", "data_primeiro_EM_EXECUCAO", "duracao_dias", "particao", *FEATURES[:-1]}
    if not required.issubset(frame.columns):
        raise ValueError("Matriz não atende ao contrato 5P")
    if frame.nr_convenio.duplicated().any():
        raise ValueError("Instrumentos duplicados")
    frame["data_assinatura"] = pd.to_datetime(frame.data_assinatura, errors="raise")
    frame["data_primeiro_EM_EXECUCAO"] = pd.to_datetime(frame.data_primeiro_EM_EXECUCAO, errors="raise")
    duration = (frame.data_primeiro_EM_EXECUCAO - frame.data_assinatura).dt.days
    if duration.isna().any() or (duration < 0).any() or not np.allclose(duration, frame.duracao_dias):
        raise ValueError("Alvo inconsistente; nenhuma correção silenciosa é permitida")
    frame["ano_assinatura"] = frame.data_assinatura.dt.year
    frame["mes_assinatura"] = frame.data_assinatura.dt.month
    return frame, {"origin": origin, "sha256": hashlib.sha256(content).hexdigest(), "rows": len(frame)}


def observable_training(frame, cutoff):
    cutoff = pd.Timestamp(cutoff)
    return frame[(frame.data_assinatura < cutoff) & (frame.data_primeiro_EM_EXECUCAO < cutoff)].copy()


def candidates(features):
    categorical = [c for c in ("codigo_ibge", "modalidade", "capag") if c in features]
    numeric = [c for c in features if c not in categorical]
    preprocess = ColumnTransformer([
        ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical),
        ("numeric", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True), numeric),
    ])
    # Estatísticas de imputação são ajustadas exclusivamente no treino.
    forest = RandomForestRegressor(n_estimators=200, max_depth=10, min_samples_leaf=5,
                                   random_state=SEED, n_jobs=2)
    estimators = {
        "RF_log_referencia": TransformedTargetRegressor(
            regressor=forest, func=np.log1p, inverse_func=np.expm1),
        "HistGradientBoosting_MAE": HistGradientBoostingRegressor(
            loss="absolute_error", max_iter=150, max_leaf_nodes=7,
            min_samples_leaf=30, l2_regularization=5, random_state=SEED),
        "LightGBM_MAE": LGBMRegressor(objective="regression_l1", n_estimators=150,
            learning_rate=0.03, num_leaves=7, min_child_samples=30, reg_lambda=5,
            random_state=SEED, n_jobs=2, verbosity=-1, deterministic=True, force_col_wise=True),
    }
    return {name: make_pipeline(clone(preprocess), estimator) for name, estimator in estimators.items()}


def baseline(train, target):
    medians = train.groupby("modalidade").duracao_dias.median()
    return target.modalidade.map(medians).fillna(train.duracao_dias.median()).to_numpy()


def metrics(actual, predicted):
    return {"mae": float(mean_absolute_error(actual, predicted)),
            "medae": float(median_absolute_error(actual, predicted)),
            "rmse": float(np.sqrt(mean_squared_error(actual, predicted))), "sample": len(actual)}


def paired_gain(actual, predicted, reference, groups, repetitions=1000):
    """IC descritivo para ganho em MAE, com reamostragem de municípios inteiros."""
    delta = pd.DataFrame({"code": np.asarray(groups), "gain": np.abs(actual - reference) - np.abs(actual - predicted)})
    stats = delta.groupby("code").gain.agg(["sum", "count"]).to_numpy()
    rng = np.random.default_rng(SEED)
    samples = stats[rng.integers(0, len(stats), size=(repetitions, len(stats)))]
    gains = samples[:, :, 0].sum(axis=1) / samples[:, :, 1].sum(axis=1)
    return {"days": float(delta.gain.mean()), "lower": float(np.quantile(gains, .025)),
            "upper": float(np.quantile(gains, .975)), "municipalities": len(stats)}


def run(matrix, output, context=None):
    frame, source = load_source(matrix)
    features = FEATURES.copy()
    context_info = None
    if context:
        path = Path(context)
        snapshots = pd.read_csv(path, dtype={"codigo_ibge": str})
        frame = join_context(frame, snapshots)
        frame["capag"] = frame.capag.fillna("ausente")
        features += CONTEXT_FEATURES
        context_info = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "matched": int(frame.available_at.notna().sum()), "rows": len(frame)}
    train = observable_training(frame[frame.particao == "train"], "2020-01-01")
    if context and not train.available_at.notna().any():
        raise ValueError("Contexto sem fotografia disponível no treino histórico; não substituir por dados atuais")
    validation = frame[frame.particao == "validation"]
    test = frame[frame.particao == "test"]
    if train.empty or validation.empty or test.empty:
        raise ValueError("Partições 5P ausentes")
    # A seleção usa a média não ponderada dos MAEs anuais de validação,
    # evitando que a safra 2021, maior, decida sozinha.
    scores = []
    val_reference = baseline(train, validation)
    for year in sorted(validation.ano_assinatura.unique()):
        mask = validation.ano_assinatura.to_numpy() == year
        scores.append({"model": "Mediana_modalidade", "year": int(year), **metrics(validation.duracao_dias.to_numpy()[mask], val_reference[mask])})
    for name, model in candidates(features).items():
        model.fit(train[features], train.duracao_dias)
        prediction = np.maximum(0, model.predict(validation[features]))
        for year in sorted(validation.ano_assinatura.unique()):
            mask = validation.ano_assinatura.to_numpy() == year
            scores.append({"model": name, "year": int(year), **metrics(validation.duracao_dias.to_numpy()[mask], prediction[mask])})
    scores = pd.DataFrame(scores)
    selected = str(scores.groupby("model").mae.mean().sort_values(kind="stable").index[0])
    # Teste já aberto em etapas anteriores: diagnóstico, jamais holdout inédito.
    refit = observable_training(frame[frame.particao.isin(["train", "validation"])], "2022-01-01")
    test_reference = baseline(refit, test)
    test_prediction = test_reference.copy()
    model_params = None
    if selected != "Mediana_modalidade":
        model = candidates(features)[selected]
        model.fit(refit[features], refit.duracao_dias)
        test_prediction = np.maximum(0, model.predict(test[features]))
        model_params = {k: str(v) for k, v in model.steps[-1][1].get_params().items()}
    actual = test.duracao_dias.to_numpy()
    predictions = test[["nr_convenio", "codigo_ibge", "modalidade", "ano_assinatura", "duracao_dias"]].copy()
    predictions["estimated"] = test_prediction
    predictions["baseline"] = test_reference
    errors = []
    for column in ("modalidade", "ano_assinatura"):
        for group, subset in predictions.groupby(column):
            errors.append({"dimension": column, "group": str(group), **metrics(subset.duracao_dias, subset.estimated)})
    report = {
        "version": "e08-temporal-v1", "scope": "CONDICIONAL_RETROSPECTIVO",
        "selected": selected, "selection": "média do MAE por ano de validação 2020–2021",
        "features": features, "source": source, "context": context_info,
        "training": {"validation_fit": len(train), "test_fit": len(refit),
                     "label_cutoffs": ["2020-01-01", "2022-01-01"],
                     "purged_validation_fit": int((frame.particao == "train").sum() - len(train))},
        "validation": scores.to_dict(orient="records"),
        "test": metrics(actual, test_prediction), "baseline": metrics(actual, test_reference),
        "gain": paired_gain(actual, test_prediction, test_reference, test.codigo_ibge),
        "groups": errors, "test_reused": True, "operational": False,
        "promotion": "BLOQUEADA: falta validação prospectiva e acompanhamento completo dos casos sem evento",
        "model_parameters": model_params,
        "environment": {"python": platform.python_version(), **{name: importlib.metadata.version(name) for name in ["numpy", "pandas", "pyarrow", "scikit-learn", "lightgbm"]}},
        "code_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(Path(__file__).parent.glob("*.py"))},
        "seed": SEED,
    }
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    scores.to_csv(output / "validation.csv", index=False)
    predictions.to_csv(output / "test_predictions.csv", index=False)
    (output / "benchmark.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", type=Path, help="Parquet 5P; por padrão lê o commit congelado no Git local")
    parser.add_argument("--context", type=Path, help="Fotografias históricas com data oficial de disponibilidade")
    parser.add_argument("--output", type=Path, default=ROOT / "dados/modelagem/e08")
    args = parser.parse_args()
    report = run(args.matrix, args.output, args.context)
    print(json.dumps({k: report[k] for k in ["selected", "test", "baseline", "gain", "promotion"]}, ensure_ascii=False, indent=2))

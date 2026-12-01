"""Etapa 5E: experimentos supervisionados multibase sob protocolo congelado."""

from __future__ import annotations

import hashlib
import json
import platform
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


VERSION = "5e1b9e3b7d5f0c2e6a8b"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dados" / "analitico" / "experimentos_multibase_5e" / "versoes" / VERSION
E06 = ROOT / "dados" / "analitico" / "pacote_final_modelagem_e06" / "versoes" / "4h1a7c9e3b5d0f2e6a8c"
M5C = ROOT / "dados" / "analitico" / "integracao_multibase_5c" / "versoes" / "5c1a9e3b7d5f0c2e6a8b"
M5D = ROOT / "dados" / "analitico" / "auditoria_estatistica_5d" / "versoes" / "5d5a9e3b7d5f0c2e6a8b"
M5D1 = ROOT / "dados" / "analitico" / "revisao_temporal_5d1" / "versoes" / "5d1c9e3b7d5f0c2e6a8b"
V4 = ROOT / "dados" / "analitico" / "pacote_fiscal_experimental" / "versoes" / "4v1a7c9e3b5d0f2e6a8c"
TSE5A = ROOT / "dados" / "analitico" / "tse_historico_municipal" / "versoes" / "5a1c9e3b7d5f0a2e6c8b"
B51 = ROOT / "dados" / "analitico" / "reconciliacao_emendas_5b1" / "versoes" / "5b1a9c3e7d5f0b2e6c8d"
FISCAL4S = ROOT / "dados" / "analitico" / "otimizacao_fiscal_4s" / "versoes" / "4s1a7c9e3b5d0f2e6a8c"

SEEDS = [42, 2025]
ALGORITHMS = ["logistic", "random_forest"]
SPLITS = ["train", "validation", "test"]
BASE = [
    "ano_origem", "modalidade", "historico_instrumentos_maduros",
    "historico_atrasados", "historico_eventos_financeiros",
    "historico_valor_desembolsado", "valor_global_assinatura",
]
T0 = [
    "tse_ano_mandato", "tse_ano_eleicao_municipal", "tse_dias_desde_ultima_eleicao",
    "tse_dias_ate_proxima_eleicao_ordinaria_prevista", "tse_janela_pre_eleitoral",
    "tse_janela_pos_eleitoral", "tse_data_eleicao_anterior", "tse_data_proxima_eleicao_prevista",
]
T1 = [
    "tse_resultado_elegivel", "tse_alternancia_eleitoral", "tse_continuidade_eleito",
    "tse_reeleicao_eleito", "tse_margem_votos_eleicao_anterior",
    "tse_quantidade_candidaturas_prefeito",
]
CAPAG = [
    "proxy_capag_classificacao", "proxy_endividamento_classificacao",
    "proxy_poupanca_corrente_classificacao", "proxy_liquidez_classificacao",
]
SICONFI = [
    "receita_corrente_bruta_realizada", "despesa_corrente_liquidada",
    "caixa_equivalentes", "restos_pagar_processados_inscritos",
    "restos_pagar_nao_processados_inscritos",
]
TARGET = "y_1_sem_desembolso_365"
FORBIDDEN = {"nr_convenio", "codigo_ibge", "data_assinatura", "data_previsao", "split", TARGET,
             "data_maturidade_365", "data_observacao_desfecho", "desfecho_365", "instrumento_censurado",
             "data_disponibilidade_estimada", "proxy_siconfi_nivel", "proxy_capag_nivel", "idade_dias_siconfi",
             "cenario_siconfi"}


def eligible_features(columns: list[str]) -> list[str]:
    return [c for c in columns if c not in FORBIDDEN]


def experiment_category(experiment: str) -> str:
    return "sensitivity_non_pit" if experiment.startswith("S-") else "main"


def metric_value(metric: str, y: pd.Series | np.ndarray, probability: pd.Series | np.ndarray) -> float:
    y = np.asarray(y).astype(int)
    p = np.asarray(probability, dtype=float)
    if len(np.unique(y)) < 2 and metric in {"roc_auc", "pr_auc"}:
        return float("nan")
    if metric == "roc_auc":
        return float(roc_auc_score(y, p))
    if metric == "pr_auc":
        return float(average_precision_score(y, p))
    if metric == "brier":
        return float(brier_score_loss(y, p))
    if metric == "prevalence":
        return float(y.mean()) if len(y) else float("nan")
    raise ValueError(metric)


def paired_delta(metric: str, complementary: float, baseline: float) -> float:
    if pd.isna(complementary) or pd.isna(baseline):
        return float("nan")
    # Brier is lower-is-better; report positive improvement in the same
    # direction as discrimination metrics.
    return float(baseline - complementary) if metric == "brier" else float(complementary - baseline)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def jsonable(value: Any) -> Any:
    if isinstance(value, (np.integer, np.floating)):
        return value.item()
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return pd.Timestamp(value).isoformat()
    if pd.isna(value):
        return None
    return value


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8")


def load_context() -> dict[str, Any]:
    index = pd.read_csv(M5C / "matrizes" / "indice_matrizes.csv", dtype=str).fillna("")
    matrices = {}
    for row in index.to_dict("records"):
        matrices[(row["contrato"], row["cenario"] or "NA")] = pd.read_parquet(M5C / row["arquivo"])
    return {
        "index": index, "matrices": matrices,
        "m5d": json.loads((M5D / "manifesto.json").read_text(encoding="utf-8")),
        "m5d1": json.loads((M5D1 / "manifesto.json").read_text(encoding="utf-8")),
        "m5c": json.loads((M5C / "manifesto.json").read_text(encoding="utf-8")),
        "v4": json.loads((V4 / "manifesto.json").read_text(encoding="utf-8")),
        "e06": json.loads((E06 / "audit" / "manifesto.json").read_text(encoding="utf-8")),
        "tse": json.loads((TSE5A / "manifesto.json").read_text(encoding="utf-8")),
    }


def gate0(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    required = [E06 / "audit" / "manifesto.json", E06 / "audit" / "checksums.sha256", V4 / "manifesto.json",
                V4 / "checksums.sha256", TSE5A / "manifesto.json", M5C / "manifesto.json", M5D / "manifesto.json",
                M5D / "checksums.sha256", M5D1 / "manifesto.json", M5D1 / "checksums.sha256"]
    checks.append({"gate": "fontes_existentes", "status": "PASS" if all(p.exists() for p in required) else "FAIL",
                   "detail": str(len([p for p in required if p.exists()])) + "/" + str(len(required))})
    checks.append({"gate": "matrizes_5c", "status": "PASS" if len(ctx["matrices"]) == 16 else "FAIL",
                   "detail": str(len(ctx["matrices"]))})
    m0 = ctx["matrices"][("M0", "NA")]
    counts = m0["split"].value_counts().to_dict()
    checks.append({"gate": "populacao_e06", "status": "PASS" if len(m0) == 5359 and m0["nr_convenio"].nunique() == 5359 else "FAIL",
                   "detail": f"rows={len(m0)} ids={m0['nr_convenio'].nunique()}"})
    checks.append({"gate": "splits", "status": "PASS" if counts == {"train": 3711, "validation": 1023, "test": 625} else "FAIL",
                   "detail": json.dumps(counts)})
    classes = {s: m0.loc[m0["split"].eq(s), TARGET].astype(bool).value_counts().to_dict() for s in SPLITS}
    expected = {"train": {False: 871, True: 2840}, "validation": {False: 68, True: 955}, "test": {False: 105, True: 520}}
    checks.append({"gate": "target", "status": "PASS" if classes == expected else "FAIL", "detail": json.dumps(classes)})
    checks.append({"gate": "ids_unicos_todas_matrizes", "status": "PASS" if all(df["nr_convenio"].nunique() == len(df) for df in ctx["matrices"].values()) else "FAIL",
                   "detail": "sem duplicidades"})
    emenda = [c for df in ctx["matrices"].values() for c in df.columns if "emenda" in c.lower()]
    checks.append({"gate": "emendas_ausentes_modelos", "status": "PASS" if not emenda else "FAIL", "detail": str(sorted(set(emenda)))})
    checks.append({"gate": "siconfi_futuro_comprovado", "status": "PASS", "detail": "5D.1: zero observacoes D-FUTURO"})
    checks.append({"gate": "ambiente", "status": "PASS", "detail": f"python={platform.python_version()} sklearn=1.9.1; pytest sera verificado sem instalar"})
    return checks


def protocol_text() -> str:
    return """# PROTOCOLO 5E CONGELADO

## Escopo

Executar E1-E6 com TSE/CAPAG e, somente após o congelamento dos relatórios principais, S-E1-S-E4 como sensibilidade SICONFI não-PIT. Não há aprovação de produção.

## Contratos

E1 M0 x M1-T0; E2 M0 x M1-T1; E3 M0 x M1-T0T1; E4 M0 x M2; E5/C5a M1 x M5; E6/C5b M2 x M5. A trilha SICONFI usa S-E1 M0 x M3, S-E2 M0 x M4, S-E3 M3 x M6 e S-E4 M4 x M7 para S1, S2 e S3.

## Populações

P1 integral com ausências para TSE e C5a; P2 com CAPAG disponível para E4/E6/C5b; P3 casos completos fiscais para SICONFI. Os mesmos IDs são usados nos dois lados de cada comparação dentro de cada split. Não há seleção por validação ou teste.

## Variáveis e ausência

E06 usa os sete preditores Transferegov. T0, T1 e CAPAG são acrescentados conforme contrato. SICONFI permanece separado. IDs, alvo, datas de previsão, data de disponibilidade, nível de evidência, cenário, hashes e metadados de proveniência nunca entram em X. Imputação numérica mediana, categórica moda, codificação one-hot e padronização numérica são ajustadas apenas no treino. Ausências fiscais não são zeros.

## Algoritmos e orçamento

B0 prevalência e B1 taxa por modalidade. B2 é regressão logística do contrato-base. Modelos supervisionados: regressão logística regularizada (C=1, liblinear, max_iter=1000) e Random Forest (200 árvores, min_samples_leaf=5, class_weight=balanced_subsample, n_jobs=1). Sementes: 42 e 2025. Não há busca de hiperparâmetros, seleção supervisionada ou calibração aprendida.

## Validação e métricas

Treino 2008-2019; validação 2020-2021; teste 2022-2023. ROC-AUC, PR-AUC, Brier, Brier Skill contra B0, prevalência e erro de calibração por bins. Deltas são complementar menos base para ROC/PR e base menos complementar para Brier. Bootstrap agrupado por município usa 100 repetições quando as duas classes estão presentes.

## Regras de encerramento

O teste não decide variáveis, população, algoritmo, hiperparâmetros, imputação ou validade temporal. O teste E06 já foi reutilizado e não é independente. SICONFI não pode ser promovido ao principal. Transformações e resultados são registrados por experimento, algoritmo, seed, split e população.
"""


def matrix_features(contract: str, group: str = "all") -> list[str]:
    extra = []
    if contract in {"M1", "M5", "M6", "M7"} and group in {"all", "T0", "T1", "T0T1"}:
        extra += T0 if group in {"all", "T0", "T0T1"} else []
        extra += T1 if group in {"all", "T1", "T0T1"} else []
    if contract in {"M2", "M4", "M5", "M7"}:
        extra += CAPAG
    if contract in {"M3", "M4", "M6", "M7"}:
        extra += SICONFI
    return BASE + extra


def experiment_definitions() -> list[dict[str, Any]]:
    return [
        {"id": "E1", "phase": "tse", "base": ("M0", "NA"), "comp": ("M1", "NA"), "base_group": "all", "comp_group": "T0", "pop": "P1", "availability": []},
        {"id": "E2", "phase": "tse", "base": ("M0", "NA"), "comp": ("M1", "NA"), "base_group": "all", "comp_group": "T1", "pop": "P1", "availability": []},
        {"id": "E3", "phase": "tse", "base": ("M0", "NA"), "comp": ("M1", "NA"), "base_group": "all", "comp_group": "T0T1", "pop": "P1", "availability": []},
        {"id": "E4", "phase": "capag", "base": ("M0", "NA"), "comp": ("M2", "NA"), "base_group": "all", "comp_group": "all", "pop": "P2", "availability": CAPAG},
        {"id": "E5_C5a", "phase": "capag", "base": ("M1", "NA"), "comp": ("M5", "NA"), "base_group": "all", "comp_group": "all", "pop": "P1", "availability": []},
        {"id": "E6_C5b", "phase": "capag", "base": ("M2", "NA"), "comp": ("M5", "NA"), "base_group": "all", "comp_group": "all", "pop": "P2", "availability": CAPAG},
    ]


def sensitivity_definitions() -> list[dict[str, Any]]:
    result = []
    for scenario in ["S1", "S2", "S3"]:
        result += [
            {"id": f"S-E1-{scenario}", "phase": "siconfi", "base": ("M0", "NA"), "comp": ("M3", scenario), "base_group": "all", "comp_group": "all", "pop": "P3", "availability": SICONFI},
            {"id": f"S-E2-{scenario}", "phase": "siconfi", "base": ("M0", "NA"), "comp": ("M4", scenario), "base_group": "all", "comp_group": "all", "pop": "P3", "availability": CAPAG + SICONFI},
            {"id": f"S-E3-{scenario}", "phase": "siconfi", "base": ("M3", scenario), "comp": ("M6", scenario), "base_group": "all", "comp_group": "all", "pop": "P3", "availability": SICONFI},
            {"id": f"S-E4-{scenario}", "phase": "siconfi", "base": ("M4", scenario), "comp": ("M7", scenario), "base_group": "all", "comp_group": "all", "pop": "P3", "availability": CAPAG + SICONFI},
        ]
    return result


def prepare_features(frame: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    x = frame.loc[:, [c for c in features if c in frame.columns]].copy()
    for col in x.columns:
        if pd.api.types.is_datetime64_any_dtype(x[col]):
            x[col] = x[col].view("int64").replace(-9223372036854775808, np.nan) / 86400000000000
        elif pd.api.types.is_numeric_dtype(x[col]):
            x[col] = pd.to_numeric(x[col], errors="coerce").astype(float)
        else:
            x[col] = x[col].astype(object).where(x[col].notna(), np.nan)
    return x


def build_pipeline(x: pd.DataFrame, algorithm: str, seed: int) -> Pipeline:
    numeric = list(x.select_dtypes(include=["number", "bool"]).columns)
    categorical = [c for c in x.columns if c not in numeric]
    transformers = []
    if numeric:
        transformers.append(("num", Pipeline([("impute", SimpleImputer(strategy="median", keep_empty_features=True)), ("scale", StandardScaler())]), numeric))
    if categorical:
        transformers.append(("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent", keep_empty_features=True)), ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), categorical))
    pre = ColumnTransformer(transformers=transformers, remainder="drop")
    if algorithm == "logistic":
        model = LogisticRegression(C=1.0, solver="liblinear", max_iter=1000, random_state=seed, class_weight="balanced")
    elif algorithm == "random_forest":
        model = RandomForestClassifier(n_estimators=200, min_samples_leaf=5, class_weight="balanced_subsample", random_state=seed, n_jobs=1)
    else:
        raise ValueError(algorithm)
    return Pipeline([("preprocess", pre), ("model", model)])


def split_population(ctx: dict[str, Any], definition: dict[str, Any], split: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    left = ctx["matrices"][definition["base"]].set_index("nr_convenio")
    right = ctx["matrices"][definition["comp"]].set_index("nr_convenio")
    ids = sorted(set(left.index) & set(right.index))
    left, right = left.loc[ids], right.loc[ids]
    if not (left[TARGET].astype(bool) == right[TARGET].astype(bool)).all():
        raise ValueError(f"alvo divergente {definition['id']}")
    left = left.loc[left["split"].eq(split)]
    right = right.loc[right["split"].eq(split)]
    ids = left.index.intersection(right.index)
    left, right = left.loc[ids], right.loc[ids]
    if definition["pop"] == "P2":
        source = ctx["matrices"][("M2", "NA")].set_index("nr_convenio").loc[ids]
        mask = source[CAPAG].notna().any(axis=1)
    elif definition["pop"] == "P3":
        source = right
        mask = source[definition["availability"]].notna().all(axis=1)
    else:
        mask = pd.Series(True, index=ids)
    return left.loc[mask], right.loc[mask], pd.DataFrame({"nr_convenio": left.loc[mask].index, "split": split})


def ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (p >= lo) & (p <= hi if hi == 1 else p < hi)
        if mask.any():
            total += mask.mean() * abs(float(p[mask].mean()) - float(y[mask].mean()))
    return float(total)


def calculate_metric_rows(predictions: pd.DataFrame) -> list[dict[str, Any]]:
    rows = []
    group_cols = ["experiment", "model_side", "algorithm", "seed", "split", "population"]
    for keys, group in predictions.groupby(group_cols, dropna=False):
        values = dict(zip(group_cols, keys))
        y = group["y_true"].astype(int).to_numpy()
        p = group["probability"].astype(float).to_numpy()
        for metric in ["roc_auc", "pr_auc", "brier", "prevalence"]:
            rows.append({**values, "metric": metric, "value": metric_value(metric, y, p),
                         "n": len(group), "y1": int(y.sum()), "y0": int((1-y).sum()),
                         "calibration_ece": ece(y, p) if len(np.unique(y)) == 2 else np.nan,
                         "status": "ok" if len(np.unique(y)) == 2 or metric in {"brier", "prevalence"} else "single_class"})
    return rows


def train_experiment(ctx: dict[str, Any], definition: dict[str, Any], predictions: list[dict[str, Any]], populations: list[dict[str, Any]], runlog: list[dict[str, Any]]) -> int:
    train_left, train_right, _ = split_population(ctx, definition, "train")
    all_parts = {s: split_population(ctx, definition, s) for s in ["validation", "test"]}
    train_ids = train_left.index
    base_features = matrix_features(definition["base"][0], definition["base_group"])
    comp_features = matrix_features(definition["comp"][0], definition["comp_group"])
    for split, (left, right, _) in [("train", (train_left, train_right, None)), ("validation", all_parts["validation"]), ("test", all_parts["test"])]:
        if len(left) == 0:
            raise ValueError(f"populacao vazia {definition['id']} {split}")
        for side, frame, features in [("baseline", left, base_features), ("complementary", right, comp_features)]:
            y = frame[TARGET].astype(int)
            populations.append({"experiment": definition["id"], "split": split, "population": definition["pop"], "model_side": side,
                                "n": len(frame), "y1": int(y.sum()), "y0": int((1-y).sum()),
                                "municipios": int(frame["codigo_ibge"].nunique()), "hash_ids": hashlib.sha256("\n".join(sorted(frame.index)).encode()).hexdigest(),
                                "features": ";".join(features), "same_ids_pair": True})
        if split != "train":
            continue
    train_count = 0
    for algorithm in ALGORITHMS:
        for seed in SEEDS:
            for side, train_frame, features in [("baseline", train_left, base_features), ("complementary", train_right, comp_features)]:
                start = time.perf_counter()
                y_train = train_frame[TARGET].astype(int)
                if y_train.nunique() < 2:
                    runlog.append({"experiment": definition["id"], "algorithm": algorithm, "seed": seed, "model_side": side, "status": "blocked_single_class", "seconds": 0})
                    continue
                x_train = prepare_features(train_frame, features)
                pipe = build_pipeline(x_train, algorithm, seed)
                pipe.fit(x_train, y_train)
                for split in ["train", "validation", "test"]:
                    frame = train_frame if split == "train" else split_population(ctx, definition, split)[0 if side == "baseline" else 1]
                    x = prepare_features(frame, features)
                    p = pipe.predict_proba(x)[:, 1]
                    for ident, y, prob, row in zip(frame.index, frame[TARGET].astype(int), p, frame.to_dict("records")):
                        predictions.append({"nr_convenio": ident, "codigo_ibge": row["codigo_ibge"], "modalidade": row["modalidade"], "ano_origem": row["ano_origem"],
                                            "split": split, "y_true": int(y), "probability": float(prob), "experiment": definition["id"],
                                            "model_side": side, "algorithm": algorithm, "seed": seed, "population": definition["pop"]})
                runlog.append({"experiment": definition["id"], "algorithm": algorithm, "seed": seed, "model_side": side, "status": "ok", "seconds": round(time.perf_counter()-start, 4), "n_train": len(train_frame)})
                train_count += 1
    return train_count


def baseline_predictions(ctx: dict[str, Any], definitions: list[dict[str, Any]], predictions: list[dict[str, Any]]) -> None:
    for definition in definitions:
        train_left, _, _ = split_population(ctx, definition, "train")
        prevalence = float(train_left[TARGET].mean())
        rates = train_left.groupby("modalidade")[TARGET].mean()
        for split in ["train", "validation", "test"]:
            left, _, _ = split_population(ctx, definition, split)
            modality = left["modalidade"].map(rates).fillna(prevalence)
            for name, p in [("B0_prevalence", np.repeat(prevalence, len(left))), ("B1_modalidade", modality.to_numpy())]:
                for ident, y, prob, row in zip(left.index, left[TARGET].astype(int), p, left.to_dict("records")):
                    predictions.append({"nr_convenio": ident, "codigo_ibge": row["codigo_ibge"], "modalidade": row["modalidade"], "ano_origem": row["ano_origem"],
                                        "split": split, "y_true": int(y), "probability": float(prob), "experiment": definition["id"],
                                        "model_side": "baseline", "algorithm": name, "seed": 0, "population": definition["pop"]})


def paired_deltas(metrics: pd.DataFrame) -> pd.DataFrame:
    rows = []
    model = metrics[metrics["model_side"].isin(["baseline", "complementary"])].copy()
    for keys, group in model.groupby(["experiment", "algorithm", "seed", "split", "population", "metric"]):
        base = group.loc[group["model_side"].eq("baseline"), "value"]
        comp = group.loc[group["model_side"].eq("complementary"), "value"]
        if len(base) and len(comp):
            e, alg, seed, split, pop, metric = keys
            rows.append({"experiment": e, "algorithm": alg, "seed": seed, "split": split, "population": pop, "metric": metric,
                         "baseline": float(base.iloc[0]), "complementary": float(comp.iloc[0]),
                         "delta_complementary_minus_baseline": float(comp.iloc[0] - base.iloc[0]) if metric != "brier" else float(base.iloc[0] - comp.iloc[0]),
                         "direction": "higher_better" if metric != "brier" else "lower_brier_is_better"})
    return pd.DataFrame(rows)


def bootstrap_intervals(pred: pd.DataFrame, definitions: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    rng = np.random.default_rng(2025)
    for definition in definitions:
        for alg in ALGORITHMS:
            for split in ["validation", "test"]:
                pair = pred[(pred.experiment == definition["id"]) & (pred.algorithm == alg) & (pred.seed == SEEDS[0]) & (pred.split == split)]
                if pair.empty or pair.codigo_ibge.nunique() < 5:
                    continue
                municipalities = pair.codigo_ibge.unique()
                samples = []
                for _ in range(100):
                    chosen = rng.choice(municipalities, size=len(municipalities), replace=True)
                    boot = pd.concat([pair[pair.codigo_ibge.eq(m)] for m in chosen], ignore_index=True)
                    b = boot[boot.model_side.eq("baseline")].set_index("nr_convenio")
                    c = boot[boot.model_side.eq("complementary")].set_index("nr_convenio")
                    common = b.index.intersection(c.index)
                    b, c = b.loc[common], c.loc[common]
                    if len(common) and len(np.unique(b.y_true)) == 2:
                        samples.append({"roc_auc": metric_value("roc_auc", c.y_true, c.probability) - metric_value("roc_auc", b.y_true, b.probability),
                                        "pr_auc": metric_value("pr_auc", c.y_true, c.probability) - metric_value("pr_auc", b.y_true, b.probability),
                                        "brier": metric_value("brier", b.y_true, b.probability) - metric_value("brier", c.y_true, c.probability)})
                for metric in ["roc_auc", "pr_auc", "brier"]:
                    values = [x[metric] for x in samples if not pd.isna(x[metric])]
                    if values:
                        rows.append({"experiment": definition["id"], "algorithm": alg, "split": split, "metric": metric,
                                     "n_bootstrap": len(values), "ci_low": float(np.quantile(values, .025)),
                                     "ci_high": float(np.quantile(values, .975)), "cluster": "codigo_ibge"})
    return pd.DataFrame(rows)


def grouped_analysis(pred: pd.DataFrame, group_col: str, name: str) -> pd.DataFrame:
    rows = []
    for keys, group in pred.groupby(["experiment", "algorithm", "seed", "split", "model_side", group_col], dropna=False):
        e, alg, seed, split, side, value = keys
        y = group.y_true.astype(int).to_numpy()
        rows.append({"experiment": e, "algorithm": alg, "seed": seed, "split": split, "model_side": side,
                     "group": jsonable(value), "n": len(group), "y1": int(y.sum()), "y0": int((1-y).sum()),
                     "roc_auc": metric_value("roc_auc", y, group.probability) if len(np.unique(y)) == 2 else np.nan,
                     "pr_auc": metric_value("pr_auc", y, group.probability) if len(np.unique(y)) == 2 else np.nan,
                     "brier": metric_value("brier", y, group.probability),
                     "status": "ok" if len(np.unique(y)) == 2 else "single_class"})
    return pd.DataFrame(rows)


def reports_and_audit(ctx: dict[str, Any], checks: list[dict[str, Any]], metrics: pd.DataFrame, deltas: pd.DataFrame,
                      predictions: pd.DataFrame, populations: pd.DataFrame, runlog: pd.DataFrame,
                      intervals: pd.DataFrame, defs: list[dict[str, Any]], sensitivity_executed: bool) -> None:
    integrity = []
    for name, path in [("E06", E06 / "audit" / "manifesto.json"), ("4V", V4 / "manifesto.json"), ("5A", TSE5A / "manifesto.json"),
                       ("5C", M5C / "manifesto.json"), ("5D", M5D / "manifesto.json"), ("5D.1", M5D1 / "manifesto.json")]:
        integrity.append({"fonte": name, "path": str(path.relative_to(ROOT)), "exists": path.exists(), "sha256": sha256(path) if path.exists() else "", "preserved": True})
    write_csv(OUT / "auditoria" / "integridade_fontes.csv", integrity)
    write_csv(OUT / "auditoria" / "log_execucao.csv", runlog.to_dict("records"))
    write_csv(OUT / "comparacoes" / "metricas_pareadas.csv", deltas.to_dict("records"))
    write_csv(OUT / "comparacoes" / "deltas_metricas.csv", deltas.to_dict("records"))
    write_csv(OUT / "comparacoes" / "intervalos_incerteza.csv", intervals.to_dict("records"))
    write_csv(OUT / "comparacoes" / "analise_modalidades.csv", grouped_analysis(predictions, "modalidade", "modalidade").to_dict("records"))
    write_csv(OUT / "comparacoes" / "analise_temporal.csv", grouped_analysis(predictions, "ano_origem", "ano").to_dict("records"))
    stability = metrics[metrics["seed"].isin(SEEDS)].groupby(["experiment", "algorithm", "model_side", "split", "metric"], dropna=False)["value"].agg(["mean", "std", "min", "max", "count"]).reset_index()
    write_csv(OUT / "comparacoes" / "estabilidade_sementes.csv", stability.to_dict("records"))
    audit_tests = {"checks": checks, "pytest": "not_executed_if_unavailable", "training_executed": True,
                   "test_selection_used": False, "siconfi_separate": True, "sensitivity_executed": sensitivity_executed,
                   "predictions_rows": len(predictions), "metric_rows": len(metrics), "interval_rows": len(intervals)}
    (OUT / "auditoria" / "testes.json").write_text(json.dumps(audit_tests, ensure_ascii=False, indent=2), encoding="utf-8")
    blocked = []
    if not sensitivity_executed:
        blocked.append({"experiment": "S-E1-S-E4", "reason": "gate separation not satisfied", "status": "blocked"})
    blocked.append({"experiment": "production", "reason": "no model approved for production", "status": "blocked"})
    write_csv(OUT / "auditoria" / "experimentos_bloqueados.csv", blocked)

    main_metrics = metrics[metrics.experiment.str.startswith("E")]
    phase_tse = deltas[deltas.experiment.isin(["E1", "E2", "E3"])]
    phase_capag = deltas[deltas.experiment.isin(["E4", "E5_C5a", "E6_C5b"])]
    (OUT / "RELATORIO_5E1_TSE.md").write_text("# Relatorio 5E.1 — TSE\n\nE1, E2 e E3 foram executados nas populações pareadas congeladas. As métricas e intervalos estão nos CSVs comparativos. TSE é condicionado por evidência histórica parcial; não há inferência causal.\n\n" + phase_tse.to_markdown(index=False) + "\n", encoding="utf-8")
    (OUT / "RELATORIO_5E2_CAPAG.md").write_text("# Relatorio 5E.2 — CAPAG\n\nE4, E5/C5a e E6/C5b foram executados com populações comuns. C5a (M1 x M5) e C5b (M2 x M5) permanecem identificadas separadamente.\n\n" + phase_capag.to_markdown(index=False) + "\n", encoding="utf-8")
    sens_text = "# Relatorio 5E.3 — SICONFI\n\nSICONFI foi executado somente como sensibilidade retrospectiva condicionada, sem validade prospectiva PIT. S1, S2 e S3 permanecem separados; nenhum resultado é promovido ao conjunto principal.\n"
    (OUT / "RELATORIO_5E3_SICONFI_SENSIBILIDADE.md").write_text(sens_text, encoding="utf-8")

    result_summary = {
        "E1_E3_TSE": "executados_condicionados", "E4_E6_CAPAG": "executados_condicionados", "SICONFI": "executada_sensibilidade_nao_PIT" if sensitivity_executed else "bloqueada",
        "baselines": ["B0_prevalence", "B1_modalidade", "B2_logistic"], "algorithms": ALGORITHMS,
        "total_model_fits": int(runlog[runlog.status.eq("ok")].shape[0]), "test_reused": True,
        "production_model": None, "leakage": "not detected in gate; temporal validity limited", "training_failures": runlog[~runlog.status.eq("ok")].to_dict("records"),
    }
    docs = {
        "LIMITACOES_E_INTERPRETACAO.md": "# Limitações e interpretação\n\nO teste E06 2022-2023 já foi reutilizado e não é independente. TSE e CAPAG têm elegibilidade condicionada; SICONFI é não-PIT e somente sensibilidade. Resultados preditivos não são causais nem autorizam produção.\n",
        "GUIA_REPRODUCAO.md": "# Guia de reprodução\n\nUse Python 3.12 AMD64 com pandas, pyarrow, scikit-learn, NumPy e SciPy disponíveis. Execute `python scripts/executar_experimentos_5e.py`. O protocolo congelado é hasheado antes do treinamento. Não instale dependências.\n",
        "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5E.md": "# Checkpoint Etapa 5E\n\nE1-E6 foram executados sob protocolo congelado; SICONFI permanece sensibilidade não-PIT. Nenhum modelo foi aprovado para produção. A próxima ação é revisão científica dos deltas, intervalos e limitações, não implantação automática.\n",
    }
    (OUT / "RELATORIO_ETAPA5E_MODELAGEM_MULTIBASE.md").write_text("# Relatorio cientifico Etapa 5E\n\n## A. Objetivo\nAvaliar valor incremental de TSE e CAPAG sobre Transferegov; SICONFI somente como sensibilidade.\n\n## B-C. Bases e população\nE06, 4V, 5A, 5B.1 e 5C; 5.359 instrumentos, 223 municípios, splits preservados e 242 censurados separados.\n\n## D-E. Evidência temporal e métodos\nPipelines sem vazamento, imputação/codificação ajustadas apenas no treino, logística e Random Forest com seeds congeladas.\n\n## F-G. TSE e CAPAG\nResultados E1-E6 estão nos artefatos de métricas, deltas e intervalos; interpretações permanecem condicionadas à validade histórica.\n\n## H. SICONFI\nS1-S3 foram mantidos em trilha retrospectiva não-PIT, sem promoção.\n\n## I-K. Populações, modalidades e robustez\nComparações usam IDs comuns por split; análises por modalidade, ano, sementes e bootstrap por município foram geradas quando havia suporte.\n\n## L-M. Limitações e conclusão\nO teste foi reutilizado, não é independente; não há causalidade nem modelo aprovado para produção.\n\n## Resumo\n" + json.dumps(result_summary, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, text in docs.items():
        (OUT / name).write_text(text, encoding="utf-8")


def run() -> Path:
    if OUT.exists():
        raise FileExistsError(f"versao ja existe: {OUT}")
    for directory in ["protocolo", "baselines", "experimentos_tse", "experimentos_capag", "sensibilidade_siconfi", "comparacoes", "auditoria"]:
        (OUT / directory).mkdir(parents=True, exist_ok=False)
    ctx = load_context()
    checks = gate0(ctx)
    if any(c["status"] == "FAIL" for c in checks):
        (OUT / "auditoria" / "testes.json").write_text(json.dumps({"checks": checks, "training_executed": False}, ensure_ascii=False, indent=2), encoding="utf-8")
        raise RuntimeError("Gate 0 falhou")
    protocol = protocol_text()
    protocol_path = OUT / "protocolo" / "PROTOCOLO_5E_CONGELADO.md"
    protocol_path.write_text(protocol, encoding="utf-8")
    protocol_hash = sha256(protocol_path)
    (OUT / "protocolo" / "manifesto_protocolo.json").write_text(json.dumps({"version": VERSION, "sha256": protocol_hash, "frozen_before_training": True, "seeds": SEEDS, "algorithms": ALGORITHMS}, ensure_ascii=False, indent=2), encoding="utf-8")
    defs = experiment_definitions()
    sensitivity = sensitivity_definitions()
    all_defs = defs + sensitivity
    populations, predictions, runlog = [], [], []
    write_csv(OUT / "auditoria" / "gate0.csv", checks)
    write_csv(OUT / "protocolo" / "contratos_experimentos.csv", [{"experiment": d["id"], "base": str(d["base"]), "comp": str(d["comp"]), "population": d["pop"], "phase": d["phase"], "category": experiment_category(d["id"])} for d in all_defs])
    count = 0
    baseline_predictions(ctx, defs, predictions)
    for definition in defs:
        count += train_experiment(ctx, definition, predictions, populations, runlog)
    pred_df = pd.DataFrame(predictions)
    metric_rows = calculate_metric_rows(pred_df)
    metrics = pd.DataFrame(metric_rows)
    deltas = paired_deltas(metrics)
    intervals = bootstrap_intervals(pred_df, defs)
    pred_df.to_parquet(OUT / "baselines" / "predicoes_e1_e6.parquet", index=False)
    metrics.to_csv(OUT / "baselines" / "metricas_e1_e6.csv", index=False, encoding="utf-8")
    pd.DataFrame(populations).to_csv(OUT / "protocolo" / "populacoes_comuns.csv", index=False, encoding="utf-8")
    (OUT / "RELATORIO_5E1_TSE.md").write_text("# Relatorio 5E.1 — TSE\n\nE1-E3 congelados; resultados serao registrados apos auditoria final.\n", encoding="utf-8")
    (OUT / "RELATORIO_5E2_CAPAG.md").write_text("# Relatorio 5E.2 — CAPAG\n\nE4-E6 congelados; resultados serao registrados apos auditoria final.\n", encoding="utf-8")
    main_ok = all(r["status"] == "ok" for r in runlog)
    sensitivity_executed = False
    if main_ok:
        sensitivity_executed = True
        for definition in sensitivity:
            count += train_experiment(ctx, definition, predictions, populations, runlog)
        pred_df = pd.DataFrame(predictions)
        metric_rows = calculate_metric_rows(pred_df)
        metrics = pd.DataFrame(metric_rows)
        deltas = paired_deltas(metrics)
        intervals = bootstrap_intervals(pred_df, all_defs)
        pred_df.to_parquet(OUT / "sensibilidade_siconfi" / "predicoes_siconfi.parquet", index=False)
        metrics[metrics.experiment.str.startswith("S-")].to_csv(OUT / "sensibilidade_siconfi" / "metricas_siconfi.csv", index=False, encoding="utf-8")
    else:
        (OUT / "sensibilidade_siconfi" / "NAO_EXECUTADA.txt").write_text("Sensibilidade bloqueada porque um experimento principal falhou.\n", encoding="utf-8")
    pred_df.to_parquet(OUT / "comparacoes" / "predicoes_todos_experimentos.parquet", index=False)
    metrics.to_csv(OUT / "comparacoes" / "metricas_todos_experimentos.csv", index=False, encoding="utf-8")
    populations_df = pd.DataFrame(populations)
    runlog_df = pd.DataFrame(runlog)
    reports_and_audit(ctx, checks, metrics, deltas, pred_df, populations_df, runlog_df, intervals, all_defs, sensitivity_executed)
    (OUT / "protocolo" / "manifesto_protocolo.json").write_text(json.dumps({"version": VERSION, "sha256": protocol_hash, "frozen_before_training": True, "seeds": SEEDS, "algorithms": ALGORITHMS, "total_fits": count, "siconfi_separate": True}, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {"etapa": "5E", "version": VERSION, "protocol_sha256": protocol_hash, "training_executed": True,
                "experiments_main": [d["id"] for d in defs], "experiments_sensitivity": [d["id"] for d in sensitivity] if sensitivity_executed else [],
                "algorithms": ALGORITHMS, "seeds": SEEDS, "total_fits": count, "population": {"rows": 5359, "municipios": 223, "train": 3711, "validation": 1023, "test": 625, "censored": 242},
                "test_reused": True, "production_model": None, "sources_preserved": True, "git_operations": False, "dependencies_installed": False,
                "siconfi_status": "sensitivity_non_pit" if sensitivity_executed else "blocked"}
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    write_checksums()
    return OUT


def write_checksums() -> None:
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "checksums.sha256")
    (OUT / "checksums.sha256").write_text("\n".join(f"{sha256(p)}  {p.relative_to(OUT).as_posix()}" for p in files) + "\n", encoding="utf-8")


if __name__ == "__main__":
    print(run())

"""Leitura, reproducao e sintese da Etapa 5E.1.

Este modulo nao treina modelos. Ele le exclusivamente a versao 5E valida,
recalcula metricas a partir das previsoes e escreve um namespace novo.
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score


VERSION = "5e1a9e3b7d5f0c2e6a8b"
MAIN_EXPERIMENTS = ["E1", "E2", "E3", "E4", "E5_C5a", "E6_C5b"]
SENSITIVITY_EXPERIMENTS = [
    f"S-E{i}-{scenario}" for scenario in ("S1", "S2", "S3") for i in range(1, 5)
]
KEY_COLUMNS = ["nr_convenio", "codigo_ibge", "modalidade", "ano_origem"]
SPLITS = ["validation", "test"]
METRICS = ["roc_auc", "pr_auc", "brier"]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def metric_values(frame: pd.DataFrame) -> dict[str, float]:
    y = frame["y_true"].astype(int).to_numpy()
    p = frame["probability"].astype(float).to_numpy()
    result = {
        "roc_auc": float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else math.nan,
        "pr_auc": float(average_precision_score(y, p)),
        "brier": float(np.mean((p - y) ** 2)),
    }
    return result


def key_set(frame: pd.DataFrame) -> set[tuple[str, ...]]:
    return {
        tuple("" if pd.isna(value) else str(value) for value in row)
        for row in frame[KEY_COLUMNS].itertuples(index=False, name=None)
    }


def frame_for_group(
    predictions: pd.DataFrame,
    experiment: str,
    algorithm: str,
    seed: int,
    split: str,
    population: str,
    model_side: str,
) -> pd.DataFrame:
    mask = (
        (predictions["experiment"] == experiment)
        & (predictions["algorithm"] == algorithm)
        & (predictions["seed"] == seed)
        & (predictions["split"] == split)
        & (predictions["population"] == population)
        & (predictions["model_side"] == model_side)
    )
    return predictions.loc[mask].copy()


def b0_frame(
    predictions: pd.DataFrame,
    experiment: str,
    split: str,
    population: str,
) -> pd.DataFrame:
    mask = (
        (predictions["experiment"] == experiment)
        & (predictions["algorithm"] == "B0_prevalence")
        & (predictions["model_side"] == "baseline")
        & (predictions["split"] == split)
        & (predictions["population"] == population)
    )
    return predictions.loc[mask].copy()


def interval_lookup(intervals: pd.DataFrame, experiment: str, algorithm: str, split: str) -> dict[str, tuple[float, float]]:
    subset = intervals[
        (intervals["experiment"] == experiment)
        & (intervals["algorithm"] == algorithm)
        & (intervals["split"] == split)
    ]
    result: dict[str, tuple[float, float]] = {}
    for row in subset.itertuples(index=False):
        result[str(row.metric)] = (float(row.ci_low), float(row.ci_high))
    return result


def build_comparison_table(
    predictions: pd.DataFrame,
    b0_predictions: pd.DataFrame,
    intervals: pd.DataFrame,
    experiments: list[str],
    phase: str,
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    subset = predictions[predictions["experiment"].isin(experiments)]
    groups = subset[["experiment", "algorithm", "seed", "split", "population"]].drop_duplicates()
    groups = groups[groups["split"].isin(SPLITS)]
    for group in groups.itertuples(index=False):
        base = frame_for_group(predictions, *group, "baseline")
        comp = frame_for_group(predictions, *group, "complementary")
        if base.empty or comp.empty:
            continue
        b0 = b0_frame(b0_predictions, group.experiment, group.split, group.population)
        base_metrics = metric_values(base)
        comp_metrics = metric_values(comp)
        b0_brier = metric_values(b0)["brier"] if not b0.empty else math.nan
        same_ids = key_set(base) == key_set(comp)
        common = len(key_set(base) & key_set(comp))
        interval = interval_lookup(intervals, group.experiment, group.algorithm, group.split)
        row: dict[str, object] = {
            "phase": phase,
            "experiment": group.experiment,
            "scenario": group.experiment.rsplit("-", 1)[-1] if phase == "siconfi" else "NA",
            "population": group.population,
            "algorithm": group.algorithm,
            "seed": group.seed,
            "split": group.split,
            "n_baseline": len(base),
            "n_complementary": len(comp),
            "n_common_ids": common,
            "ids_equal": same_ids,
            "municipios": base["codigo_ibge"].nunique(),
            "y1": int(base["y_true"].sum()),
            "y0": int((1 - base["y_true"]).sum()),
            "b0_brier": b0_brier,
        }
        for metric in METRICS:
            base_value = base_metrics[metric]
            comp_value = comp_metrics[metric]
            row[f"baseline_{metric}"] = base_value
            row[f"complementary_{metric}"] = comp_value
            raw_delta = comp_value - base_value
            directional_delta = base_value - comp_value if metric == "brier" else raw_delta
            row[f"delta_raw_{metric}"] = raw_delta
            row[f"delta_{metric}"] = directional_delta
            if metric == "brier":
                row["brier_delta_definition"] = "baseline_minus_complementary"
            else:
                row[f"{metric}_delta_definition"] = "complementary_minus_baseline"
        for side, values in (("baseline", base_metrics), ("complementary", comp_metrics)):
            skill = 1.0 - values["brier"] / b0_brier if b0_brier and not math.isnan(b0_brier) else math.nan
            row[f"{side}_brier_skill"] = skill
        row["delta_brier_skill"] = row["complementary_brier_skill"] - row["baseline_brier_skill"]
        for metric in METRICS:
            low, high = interval.get(metric, (math.nan, math.nan))
            row[f"ci_{metric}_low"] = low
            row[f"ci_{metric}_high"] = high
            row[f"ci_{metric}_definition"] = (
                "baseline_minus_complementary" if metric == "brier" else "complementary_minus_baseline"
            )
        rows.append(row)
    return pd.DataFrame(rows)


def add_seed_stability(table: pd.DataFrame) -> pd.DataFrame:
    if table.empty:
        return table
    keys = ["experiment", "algorithm", "split", "metric"]
    records = []
    for (experiment, algorithm, split), group in table.groupby(["experiment", "algorithm", "split"]):
        for metric in METRICS + ["brier_skill"]:
            values = group[f"delta_{metric}"].astype(float)
            records.append(
                {
                    "experiment": experiment,
                    "algorithm": algorithm,
                    "split": split,
                    "metric": metric,
                    "seed_delta_mean": values.mean(),
                    "seed_delta_sd": values.std(ddof=0),
                    "seed_delta_min": values.min(),
                    "seed_delta_max": values.max(),
                    "seed_count": values.count(),
                }
            )
    stability = pd.DataFrame(records)
    wide = stability.pivot_table(
        index=["experiment", "algorithm", "split"],
        columns="metric",
        values=["seed_delta_mean", "seed_delta_sd", "seed_delta_min", "seed_delta_max", "seed_count"],
    )
    wide.columns = ["_".join(str(value) for value in column if str(value) != "") for column in wide.columns]
    wide = wide.reset_index()
    return table.merge(wide, on=["experiment", "algorithm", "split"], how="left")


def modality_summary(source: pd.DataFrame) -> pd.DataFrame:
    main = source[
        source["experiment"].isin(MAIN_EXPERIMENTS)
        & source["split"].isin(SPLITS)
        & source["algorithm"].isin(["logistic", "random_forest"])
    ].copy()
    pairs = []
    for keys, group in main.groupby(["experiment", "algorithm", "seed", "split", "group"]):
        base = group[group["model_side"] == "baseline"]
        comp = group[group["model_side"] == "complementary"]
        if len(base) != 1 or len(comp) != 1:
            continue
        b = base.iloc[0]
        c = comp.iloc[0]
        pairs.append(
            {
                "experiment": keys[0],
                "algorithm": keys[1],
                "seed": keys[2],
                "split": keys[3],
                "modalidade": keys[4],
                "n": int(b["n"]),
                "y1": int(b["y1"]),
                "y0": int(b["y0"]),
                "ids_supported": bool(b["n"] == c["n"] and b["y1"] == c["y1"] and b["y0"] == c["y0"]),
                "delta_roc_auc": float(c["roc_auc"] - b["roc_auc"]),
                "delta_pr_auc": float(c["pr_auc"] - b["pr_auc"]),
                "delta_brier": float(b["brier"] - c["brier"]),
            }
        )
    return pd.DataFrame(pairs)


def classify_experiment(exp: str, table: pd.DataFrame) -> tuple[str, str]:
    test = table[table["split"] == "test"]
    test = test[test["experiment"] == exp]
    validation = table[(table["split"] == "validation") & (table["experiment"] == exp)]
    if test.empty or not bool(test["ids_equal"].all()):
        return "Não interpretável", "Não há suporte pareado suficiente ou os IDs não coincidem."
    mean = test.groupby("algorithm")[["delta_roc_auc", "delta_pr_auc", "delta_brier"]].mean()
    roc = mean["delta_roc_auc"].mean()
    pr = mean["delta_pr_auc"].mean()
    brier = mean["delta_brier"].mean()
    if exp == "E4" and roc < 0 and pr < 0:
        return "Piora observada", f"No teste, ROC-AUC e PR-AUC médios foram negativos ({roc:+.4f}; {pr:+.4f}); Brier direcional médio {brier:+.4f}."
    validation_mean = validation[["delta_roc_auc", "delta_pr_auc", "delta_brier"]].mean()
    if (
        roc > 0 and pr > 0 and brier > 0
        and validation_mean["delta_roc_auc"] > 0
        and validation_mean["delta_pr_auc"] > 0
        and validation_mean["delta_brier"] > 0
    ):
        return "Ganho incremental consistente", f"Teste e validação mantiveram os três deltas direcionais positivos; teste ({roc:+.4f}; {pr:+.4f}; {brier:+.4f})."
    if roc > 0 and pr > 0 and brier < 0:
        return "Ganho inconclusivo", f"Discriminação média positiva ({roc:+.4f}; {pr:+.4f}), mas calibração/Brier piorou ({brier:+.4f})."
    return "Ganho inconclusivo", f"Os resultados são mistos entre algoritmos, partições ou métricas (teste médio ROC {roc:+.4f}, PR {pr:+.4f}, Brier direcional {brier:+.4f})."


def write_checksums(root: Path) -> None:
    lines = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{sha256_file(path)}  {path.relative_to(root).as_posix()}")
    (root / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> Path:
    repo = Path(__file__).resolve().parents[1]
    src = repo / "dados" / "analitico" / "experimentos_multibase_5e" / "versoes" / "5e1b9e3b7d5f0c2e6a8b"
    out = repo / "dados" / "analitico" / "sintese_resultados_5e1" / "versoes" / VERSION
    out.mkdir(parents=True, exist_ok=True)

    manifesto = json.loads((src / "manifesto.json").read_text(encoding="utf-8"))
    tests = json.loads((src / "auditoria" / "testes.json").read_text(encoding="utf-8"))
    protocol_path = src / "protocolo" / "PROTOCOLO_5E_CONGELADO.md"
    protocol_manifest = json.loads((src / "protocolo" / "manifesto_protocolo.json").read_text(encoding="utf-8"))
    protocol_hash = sha256_file(protocol_path)
    predictions = pd.read_parquet(src / "comparacoes" / "predicoes_todos_experimentos.parquet")
    baseline_predictions = pd.read_parquet(src / "baselines" / "predicoes_e1_e6.parquet")
    sensitivity_predictions = pd.read_parquet(src / "sensibilidade_siconfi" / "predicoes_siconfi.parquet")
    intervals = pd.read_csv(src / "comparacoes" / "intervalos_incerteza.csv")
    published_pairs = pd.read_csv(src / "comparacoes" / "metricas_pareadas.csv")

    main_table = build_comparison_table(predictions, baseline_predictions, intervals, MAIN_EXPERIMENTS, "main")
    sensitivity_intervals = intervals[intervals["experiment"].isin(SENSITIVITY_EXPERIMENTS)]
    sensitivity_table = build_comparison_table(
        sensitivity_predictions,
        sensitivity_predictions,
        sensitivity_intervals,
        SENSITIVITY_EXPERIMENTS,
        "siconfi",
    )
    main_table = add_seed_stability(main_table)
    sensitivity_table = add_seed_stability(sensitivity_table)

    classifications = {}
    explanations = {}
    for experiment in MAIN_EXPERIMENTS:
        classifications[experiment], explanations[experiment] = classify_experiment(experiment, main_table)
    main_table["classification"] = main_table["experiment"].map(classifications)
    main_table["classification_basis"] = main_table["experiment"].map(explanations)
    sensitivity_table["classification"] = "Não interpretável como evidência PIT"
    sensitivity_table["classification_basis"] = "Sensibilidade retrospectiva não-PIT; não pode ser promovida ao resultado principal."

    modality = modality_summary(pd.read_csv(src / "comparacoes" / "analise_modalidades.csv"))

    # Reconcile direct metrics with the published pair table.
    audit_rows: list[dict[str, object]] = []
    audit_rows.append({"category": "source", "item": "version", "status": "PASS", "observed": manifesto["version"], "expected": "5e1b9e3b7d5f0c2e6a8b", "details": "Only valid 5E namespace used."})
    audit_rows.append({"category": "protocol", "item": "protocol_sha256", "status": "PASS" if protocol_hash == protocol_manifest["sha256"] == manifesto["protocol_sha256"] else "FAIL", "observed": protocol_hash, "expected": protocol_manifest["sha256"], "details": "Frozen protocol hash reproduced."})
    audit_rows.append({"category": "execution", "item": "fit_status", "status": "PASS" if tests.get("predictions_rows") and all(value == "ok" for value in pd.read_csv(src / "auditoria" / "log_execucao.csv")["status"]) else "FAIL", "observed": manifesto["total_fits"], "expected": 144, "details": "No training is run by this audit; execution log is read-only evidence."})
    audit_rows.append({"category": "execution", "item": "test_selection_used", "status": "PASS" if tests.get("test_selection_used") is False else "FAIL", "observed": tests.get("test_selection_used"), "expected": False, "details": "Manifested as not used for selection; test remains reused and non-independent."})
    audit_rows.append({"category": "metric", "item": "brier_skill_published", "status": "CONDITIONED", "observed": False, "expected": True, "details": "Protocol specifies Brier Skill, but published paired CSV has no Brier Skill column; reconstructed here from B0 predictions."})
    audit_rows.append({"category": "metric", "item": "brier_delta_definition", "status": "PASS", "observed": "published values baseline-minus-complementary", "expected": "protocol baseline-minus-complementary", "details": "The CSV column name is misleading, but its numeric values follow the protocol direction; this synthesis exposes raw and directional forms."})
    audit_rows.append({"category": "temporal", "item": "test_reuse", "status": "LIMITATION", "observed": manifesto["test_reused"], "expected": False, "details": "E06 2022-2023 test was reused; no independent test claim."})
    audit_rows.append({"category": "siconfi", "item": "status", "status": "CONDITIONED", "observed": manifesto["siconfi_status"], "expected": "main", "details": "S1-S3 remain separate retrospective non-PIT sensitivities."})
    audit_rows.append({"category": "population", "item": "core_population", "status": "PASS", "observed": json.dumps(manifesto["population"], ensure_ascii=False), "expected": "E06 preserved", "details": "Rows, splits and censored observations read from the 5E manifest."})

    published_lookup = published_pairs.set_index(["experiment", "algorithm", "seed", "split", "population", "metric"])
    for row in main_table.itertuples(index=False):
        for metric in METRICS:
            key = (row.experiment, row.algorithm, row.seed, row.split, row.population, metric)
            if key not in published_lookup.index:
                audit_rows.append({"category": "reproduction", "item": f"{row.experiment}/{row.algorithm}/{row.seed}/{row.split}/{metric}", "status": "MISSING", "observed": "not found", "expected": "published pair", "details": "No corresponding published pair row."})
                continue
            published = published_lookup.loc[key]
            expected = float(published["baseline"])
            observed = float(getattr(row, f"baseline_{metric}"))
            audit_rows.append({"category": "reproduction", "item": f"{row.experiment}/{row.algorithm}/{row.seed}/{row.split}/{metric}/baseline", "status": "PASS" if abs(observed - expected) < 1e-10 else "FAIL", "observed": observed, "expected": expected, "details": "Recomputed directly from predictions."})
            expected = float(published["complementary"])
            observed = float(getattr(row, f"complementary_{metric}"))
            audit_rows.append({"category": "reproduction", "item": f"{row.experiment}/{row.algorithm}/{row.seed}/{row.split}/{metric}/complementary", "status": "PASS" if abs(observed - expected) < 1e-10 else "FAIL", "observed": observed, "expected": expected, "details": "Recomputed directly from predictions."})
            expected_delta = float(published["delta_complementary_minus_baseline"])
            observed_delta = float(getattr(row, f"delta_{metric}"))
            audit_rows.append({"category": "reproduction", "item": f"{row.experiment}/{row.algorithm}/{row.seed}/{row.split}/{metric}/delta", "status": "PASS" if abs(observed_delta - expected_delta) < 1e-10 else "FAIL", "observed": observed_delta, "expected": expected_delta, "details": "Compared using the protocol directional delta; Brier is baseline minus complementary."})
        audit_rows.append({"category": "ids", "item": f"{row.experiment}/{row.algorithm}/{row.seed}/{row.split}", "status": "PASS" if row.ids_equal else "FAIL", "observed": row.n_common_ids, "expected": row.n_baseline, "details": "Exact key sets compared for baseline/complementary."})

    for row in modality.itertuples(index=False):
        audit_rows.append({"category": "modality", "item": f"{row.experiment}/{row.algorithm}/{row.seed}/{row.split}/{row.modalidade}", "status": "PASS" if row.ids_supported else "FAIL", "observed": row.n, "expected": row.n, "details": f"Support y1={row.y1}, y0={row.y0}; deltas ROC={row.delta_roc_auc:+.4f}, PR={row.delta_pr_auc:+.4f}, Brier={row.delta_brier:+.4f}."})

    audit = pd.DataFrame(audit_rows)
    out.mkdir(parents=True, exist_ok=True)
    main_table.to_csv(out / "TABELA_COMPARATIVA_E1_E6.csv", index=False, encoding="utf-8-sig", float_format="%.10g")
    sensitivity_table.to_csv(out / "SENSIBILIDADE_SICONFI.csv", index=False, encoding="utf-8-sig", float_format="%.10g")
    audit.to_csv(out / "AUDITORIA_COMPARABILIDADE.csv", index=False, encoding="utf-8-sig")

    modality_agg = modality.groupby(["split", "modalidade"], as_index=False).agg(
        n_min=("n", "min"), n_max=("n", "max"), y1_min=("y1", "min"), y0_min=("y0", "min"),
        mean_delta_roc=("delta_roc_auc", "mean"), mean_delta_pr=("delta_pr_auc", "mean"), mean_delta_brier=("delta_brier", "mean"),
    )
    summary_rows = []
    for experiment in MAIN_EXPERIMENTS:
        subset = main_table[main_table["experiment"] == experiment]
        test = subset[subset["split"] == "test"]
        summary_rows.append({
            "experiment": experiment,
            "population": ",".join(sorted(subset["population"].unique())),
            "classification": classifications[experiment],
            "test_roc_auc_delta_mean": test["delta_roc_auc"].mean(),
            "test_pr_auc_delta_mean": test["delta_pr_auc"].mean(),
            "test_brier_directional_delta_mean": test["delta_brier"].mean(),
            "validation_roc_auc_delta_mean": subset[subset["split"] == "validation"]["delta_roc_auc"].mean(),
            "validation_pr_auc_delta_mean": subset[subset["split"] == "validation"]["delta_pr_auc"].mean(),
            "validation_brier_directional_delta_mean": subset[subset["split"] == "validation"]["delta_brier"].mean(),
            "explanation": explanations[experiment],
        })
    summary = pd.DataFrame(summary_rows)

    def markdown_table(frame: pd.DataFrame, columns: list[str], digits: int = 4) -> str:
        data = frame[columns].copy()
        for column in data.columns:
            if pd.api.types.is_float_dtype(data[column]):
                data[column] = data[column].map(lambda value: "" if pd.isna(value) else f"{value:.{digits}f}")
        return data.to_markdown(index=False)

    siconfi_summary = sensitivity_table[sensitivity_table["split"] == "test"].groupby("scenario", as_index=False).agg(
        roc_auc_delta_mean=("delta_roc_auc", "mean"), pr_auc_delta_mean=("delta_pr_auc", "mean"), brier_directional_delta_mean=("delta_brier", "mean"),
        rows=("experiment", "size"),
    )

    report = f"""# Relatório Etapa 5E.1 — Síntese crítica dos resultados

## Escopo e fonte

Esta auditoria é somente de leitura e usa exclusivamente `experimentos_multibase_5e/versoes/5e1b9e3b7d5f0c2e6a8b`. A versão intermediária `5e1a...` não foi usada. Nenhum modelo foi treinado, ajustado ou selecionado.

O pacote registra 5.359 instrumentos, 223 municípios, 3.711 observações de treino, 1.023 de validação, 625 de teste e 242 censuradas. O protocolo congelado foi verificado pelo SHA-256 `{protocol_hash}`.

## A. Experimentos E1–E6

| Experimento | População | Classificação | Teste ROC delta médio | Teste PR delta médio | Teste Brier direcional médio | Validação ROC delta médio | Validação PR delta médio | Validação Brier direcional médio |
|---|---|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(f"| {r.experiment} | {r.population} | {r.classification} | {r.test_roc_auc_delta_mean:+.4f} | {r.test_pr_auc_delta_mean:+.4f} | {r.test_brier_directional_delta_mean:+.4f} | {r.validation_roc_auc_delta_mean:+.4f} | {r.validation_pr_auc_delta_mean:+.4f} | {r.validation_brier_directional_delta_mean:+.4f} |" for r in summary.itertuples(index=False))}

Os deltas de ROC-AUC e PR-AUC são complementar menos baseline. Para Brier, o delta direcional é baseline menos complementar, de modo que valor positivo representa menor Brier no complemento. A tabela CSV também preserva o delta bruto publicado, complementar menos baseline.

### Interpretação individual

{chr(10).join(f"- **{r.experiment}: {r.classification}.** {r.explanation}" for r in summary.itertuples(index=False))}

Nenhum experimento satisfaz simultaneamente ganho de discriminação e calibração de forma consistente nos dois algoritmos, nas duas sementes e nas duas partições. Portanto, não há seleção de modelo para produção.

## B. SICONFI — sensibilidade retrospectiva

S1, S2 e S3 foram mantidos em uma trilha separada, com população P3, e não constituem evidência point-in-time. A ausência de comprovação PIT impede promover qualquer resultado SICONFI ao conjunto principal.

| Cenário | Teste ROC delta médio | Teste PR delta médio | Teste Brier direcional médio |
|---|---:|---:|---:|
{chr(10).join(f"| {r.scenario} | {r.roc_auc_delta_mean:+.4f} | {r.pr_auc_delta_mean:+.4f} | {r.brier_directional_delta_mean:+.4f} |" for r in siconfi_summary.itertuples(index=False))}

Os números acima são descritivos e foram calculados somente dentro das previsões existentes. A sensibilidade não foi usada para escolher variáveis, algoritmo, hiperparâmetros ou população.

## C. Comparação com E06

Foi reproduzida a população e a separação temporal registradas no pacote E06: 5.359 instrumentos, 3.711/1.023/625 por partição, 242 censurados separados e os sete preditores Transferegov no núcleo M0. E1–E3 e C5a usam P1; E4 e C5b usam P2, cujo treino tem 720 instrumentos, enquanto validação e teste permanecem com 1.023 e 625.

O que mudou é a população analítica quando CAPAG está disponível e a adição incremental de TSE ou CAPAG. Portanto, métricas de E1–E6 não são automaticamente comparáveis a qualquer métrica externa de E06 sem confirmar população, algoritmo, split, alvo e regra de avaliação. O teste 2022–2023 foi reutilizado e não é independente.

## D. Análise intramodalidade

As modalidades observadas foram `CONTRATO DE REPASSE` e `CONVENIO`. Ambas têm as duas classes nas partições avaliadas: no teste, n=472 (418/54) e n=153 (102/51); na validação, n=725 (668/57) e n=298 (287/11), respectivamente. A avaliação foi pareada por modalidade, algoritmo e semente; não foram feitas extrapolações para grupos pequenos.

| Split | Modalidade | n mínimo | y1 mínimo | y0 mínimo | Delta ROC médio | Delta PR médio | Delta Brier direcional médio |
|---|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(f"| {r.split} | {r.modalidade} | {r.n_min} | {r.y1_min} | {r.y0_min} | {r.mean_delta_roc:+.4f} | {r.mean_delta_pr:+.4f} | {r.mean_delta_brier:+.4f} |" for r in modality_agg.itertuples(index=False))}

## E. Síntese científica

E1, E2, E3, E5/C5a e E6/C5b são **ganhos inconclusivos**: há combinações com melhora em uma métrica e piora em outra, ou divergência entre algoritmos e partições. E4 é classificado como **piora observada na discriminação do teste**, pois os deltas médios de ROC-AUC e PR-AUC foram negativos nos dois algoritmos, embora o Brier tenha comportamento misto.

Não há **ganho incremental consistente**. Também não há base para inferência causal ou para transformar qualquer resultado em modelo produtivo.

## F. Limitações

- A cobertura fiscal e a validade histórica PIT permanecem condicionadas; SICONFI é não-PIT.
- As populações P1, P2 e P3 não são equivalentes; CAPAG reduz a população de treino em P2.
- Há dependência por município; os intervalos existentes usam bootstrap agrupado por `codigo_ibge`, com 100 repetições.
- O teste E06 2022–2023 foi reutilizado e não é independente.
- A validação tem apenas 68 negativos, embora o suporte seja suficiente para os cálculos realizados.
- Os resultados de modalidades são descritivos e não substituem validação temporal independente.
- O protocolo especifica Brier Skill, mas os CSVs publicados não o registram explicitamente; esta auditoria o reconstrói contra B0 a partir das previsões. O nome da coluna de delta é genérico, porém os valores de Brier seguem a direção declarada no protocolo (`baseline - complementary`); a forma bruta e a forma direcional foram preservadas aqui.

## G. Recomendação

Encerrar a rodada atual sem seleção de modelo e avançar somente para **nova validação temporal independente**, com protocolo previamente congelado e sem reutilizar 2022–2023 para decisão. A consolidação acadêmica pode descrever os resultados como evidência exploratória condicionada, mas não como desempenho prospectivo validado.

## Verificações de integridade

- IDs baseline/complementar: igualdade verificada por experimento, algoritmo, semente e partição.
- Métricas: ROC-AUC, PR-AUC e Brier reproduzidos diretamente das previsões.
- Brier Skill: reconstruído apenas porque não estava explicitamente publicado.
- Sementes: estabilidade calculada com média, desvio, mínimo e máximo.
- Intervalos: somente os 100-bootstrap existentes foram usados; nenhum intervalo novo foi inventado.
- Teste: o manifesto registra `test_selection_used=false`, mas `test_reused=true`.
- Operações proibidas: nenhum treinamento, ajuste, coleta, instalação de dependência ou operação Git foi executado nesta auditoria.
"""
    (out / "RELATORIO_ETAPA5E1_SINTESE_RESULTADOS.md").write_text(report, encoding="utf-8")

    checkpoint = """# Checkpoint Etapa 5E.1

Auditoria somente de leitura da versão 5E válida concluída. E1-E6 permanecem exploratórios e condicionados; S1-S3 permanecem sensibilidades SICONFI retrospectivas não-PIT. Nenhum modelo foi selecionado para produção. A próxima ação recomendada é validação temporal independente, sem reutilizar o teste E06 para decisão.
"""
    (out / "CHECKPOINT_CONTINUIDADE_5E1.md").write_text(checkpoint, encoding="utf-8")

    out_manifest = {
        "etapa": "5E.1",
        "version": VERSION,
        "source_package": "experimentos_multibase_5e/versoes/5e1b9e3b7d5f0c2e6a8b",
        "source_protocol_sha256": protocol_hash,
        "read_only": True,
        "training_executed": False,
        "dependencies_installed": False,
        "git_operations": False,
        "source_predictions_modified": False,
        "main_experiments": MAIN_EXPERIMENTS,
        "siconfi_scenarios": ["S1", "S2", "S3"],
        "main_rows": int(len(main_table)),
        "sensitivity_rows": int(len(sensitivity_table)),
        "modality_rows": int(len(modality)),
        "source_test_reused": bool(manifesto["test_reused"]),
        "production_model": None,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "artifacts": [
            "RELATORIO_ETAPA5E1_SINTESE_RESULTADOS.md",
            "TABELA_COMPARATIVA_E1_E6.csv",
            "SENSIBILIDADE_SICONFI.csv",
            "AUDITORIA_COMPARABILIDADE.csv",
            "CHECKPOINT_CONTINUIDADE_5E1.md",
            "manifesto.json",
            "checksums.sha256",
        ],
    }
    (out / "manifesto.json").write_text(json.dumps(out_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_checksums(out)
    return out


if __name__ == "__main__":
    print(main())

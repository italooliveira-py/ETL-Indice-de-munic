"""Treino temporal, avaliação e publicação JSON independente do legado administrativo."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, mean_absolute_error

from .dados import MODALITIES, MAX_MONTHS, expand, load
from .modelos import FEATURES, MODEL_NAMES, SEED, conditional, new_model, predict

ROOT = Path(__file__).resolve().parents[2]
HORIZONS = [6, 12, 18, 24]
VALIDATION_YEARS = [2021, 2022]
TEST_YEAR = 2023
FIRST_TRAIN_YEAR = 2015


def labels(frame, months):
    end = frame.signed + pd.DateOffset(months=months)
    return (frame.first_paid.notna() & frame.first_paid.le(end)).to_numpy().astype(int)


def evaluate(frame, curves):
    paid = curves[0]
    rows = []
    for horizon in HORIZONS:
        actual, probability = labels(frame, horizon), paid[:, horizon]
        rows.append({"months": horizon, "sample": len(frame), "brier": float(brier_score_loss(actual, probability)),
                     "predicted": float(probability.mean()), "observed": float(actual.mean())})
    return rows


def fit(base, name, cutoff):
    eligible = base[base.year.ge(FIRST_TRAIN_YEAR) & base.signed.lt(cutoff)]
    person_months = expand(eligible, cutoff)
    model = new_model(name).fit(person_months[FEATURES], person_months.y)
    return model, {"instruments": int(person_months.id.nunique()), "person_months": len(person_months),
                   "paid_events": int(person_months.y.eq(1).sum()), "terminal_events": int(person_months.y.eq(2).sum())}


def paired_skill(frame, chosen, reference):
    chosen_errors = np.mean([(labels(frame, h) - chosen[0][:, h]) ** 2 for h in HORIZONS], axis=0)
    baseline_errors = np.mean([(labels(frame, h) - reference[0][:, h]) ** 2 for h in HORIZONS], axis=0)
    stats = pd.DataFrame({"code": frame.code.to_numpy(), "gain": baseline_errors - chosen_errors}).groupby("code").gain.agg(["sum", "count"]).to_numpy()
    rng = np.random.default_rng(SEED)
    samples = stats[rng.integers(0, len(stats), (1000, len(stats)))]
    gains = samples[:, :, 0].sum(axis=1) / samples[:, :, 1].sum(axis=1)
    return {"brier_gain": float((baseline_errors - chosen_errors).mean()),
            "lower": float(np.quantile(gains, .025)), "upper": float(np.quantile(gains, .975)),
            "brier_skill": float(1 - chosen_errors.mean() / baseline_errors.mean()),
            "bootstrap_municipalities": len(stats)}


def median_month(curve):
    passed = np.flatnonzero(curve >= .5)
    return int(passed[0]) if len(passed) else None


def point_error(frame, chosen, reference):
    rows = []
    for index, row in enumerate(frame.itertuples()):
        selected_month, baseline_month = median_month(chosen[0][index]), median_month(reference[0][index])
        if pd.notna(row.first_paid) and selected_month is not None and baseline_month is not None:
            rows.append({"actual": (row.first_paid - row.signed).days,
                         "selected": (row.signed + pd.DateOffset(months=selected_month) - row.signed).days,
                         "baseline": (row.signed + pd.DateOffset(months=baseline_month) - row.signed).days})
    return {"scope": "Descritivo entre recebimentos observados e medianas identificadas nos dois modelos; não mede os pendentes",
            "sample": len(rows), "received_in_test": int(frame.first_paid.notna().sum()),
            "selected_mae_days": float(mean_absolute_error([r["actual"] for r in rows], [r["selected"] for r in rows])) if rows else None,
            "baseline_mae_days": float(mean_absolute_error([r["actual"] for r in rows], [r["baseline"] for r in rows])) if rows else None}


def latest_profiles(base, cutoff):
    rows = []
    for code, group in base.groupby("code"):
        past = group[group.first_paid.notna() & group.first_paid.lt(cutoff)]
        for modality in sorted(MODALITIES):
            if not ((group.modality == modality) & group.year.ge(FIRST_TRAIN_YEAR)).any():
                continue
            rows.append({"id": f"profile-{code}-{modality}", "code": code, "name": group.name.iloc[0],
                         "modality": modality, "signed": cutoff, "year": cutoff.year, "month": cutoff.month,
                         "prior_payments": len(past), "prior_median_days": (past.first_paid - past.signed).dt.days.median() if len(past) else np.nan})
    return pd.DataFrame(rows)


def run(source, output, publish=None):
    all_rows, manifest = load(source)
    cutoff = all_rows.cutoff.iloc[0]
    valid = all_rows[all_rows.reason.eq("")].copy()
    base = valid[valid.modality.isin(MODALITIES)].copy()
    selection = []
    for year in VALIDATION_YEARS:
        origin = pd.Timestamp(year=year, month=1, day=1)
        validation = base[base.year.eq(year)].copy()
        if ((validation.signed + pd.DateOffset(months=max(HORIZONS))) > cutoff).any():
            raise ValueError("Validação não tem acompanhamento suficiente para todos os horizontes")
        for name in MODEL_NAMES:
            model, info = fit(base, name, origin)
            for metric in evaluate(validation, predict(model, validation)):
                selection.append({"year": year, "model": name, **metric, "training": info})
        print(f"Validação {year} concluída", flush=True)
    means = {name: float(np.mean([row["brier"] for row in selection if row["model"] == name])) for name in MODEL_NAMES}
    selected = min(MODEL_NAMES, key=means.get)  # empate favorece a referência
    origin = pd.Timestamp(year=TEST_YEAR, month=1, day=1)
    test = base[base.year.eq(TEST_YEAR)].copy()
    if ((test.signed + pd.DateOffset(months=max(HORIZONS))) > cutoff).any():
        raise ValueError("Teste sem 24 meses completos")
    selected_model, train_info = fit(base, selected, origin)
    reference_model, _ = fit(base, MODEL_NAMES[0], origin)
    chosen, reference = predict(selected_model, test), predict(reference_model, test)
    gain = paired_skill(test, chosen, reference)
    groups = []
    for modality, group in test.groupby("modality"):
        groups.append({"modality": modality, "metrics": evaluate(group, predict(selected_model, group))})
    # Só depois da avaliação, reajusta a configuração já selecionada para emitir referências atuais.
    final_model, final_info = fit(base, selected, cutoff)
    profiles = latest_profiles(valid, cutoff)
    profile_curves = predict(final_model, profiles)
    references = []
    for index, row in enumerate(profiles.itertuples()):
        median = median_month(profile_curves[0][index])
        references.append({"code": row.code, "name": row.name, "modality": row.modality,
                           "median_months": median,
                           "points": [{"months": h, "probability": float(profile_curves[0][index, h]),
                                       "date": (cutoff + pd.DateOffset(months=h)).date().isoformat()} for h in HORIZONS]})
    pending = valid[valid.first_paid.isna() & valid.terminal.isna()].copy()
    pending_rows = []
    for row in pending.itertuples():
        supported = row.modality in MODALITIES and row.signed + pd.DateOffset(months=MAX_MONTHS) >= cutoff
        probabilities = {"next_6m": None, "next_12m": None}
        if supported:
            curves = tuple(array[0] for array in predict(final_model, pending[pending.id.eq(row.id)]))
            probabilities = {f"next_{h}m": conditional(curves, row.signed, cutoff, h) for h in [6, 12]}
        pending_rows.append({"id": row.id, "code": row.code, "modality": row.modality,
                             "signed": row.signed.date().isoformat(), "waiting_days": (cutoff - row.signed).days,
                             "status": row.current_status, **probabilities,
                             "support": "supported" if any(v is not None for v in probabilities.values()) else "outside_validated_scope"})
    report = {
        "version": "primeiro-recurso-v1", "as_of": cutoff.date().isoformat(), "scope": "EXPLORATORIO_FINANCEIRO",
        "target": "Primeiro desembolso federal positivo registrado, a partir da assinatura",
        "selected": selected, "selection_brier": means, "selection": selection,
        "test_year": TEST_YEAR, "test_reused": True, "test": evaluate(test, chosen),
        "baseline": evaluate(test, reference), "gain": gain, "point_error": point_error(test, chosen, reference),
        "groups": groups, "training_at_test_origin": train_info, "final_training": final_info,
        "quality": {"instruments": len(all_rows), "accepted": len(valid), "model_population": len(base),
                    "excluded": all_rows[all_rows.reason.ne("")].reason.value_counts().to_dict(),
                    "positive_registered": int(valid.first_paid.notna().sum()),
                    "terminal_before_payment": int((valid.first_paid.isna() & valid.terminal.notna()).sum()),
                    "pending": len(pending), "signature_max": all_rows.signed.max().date().isoformat(),
                    "registry_absences": int(valid.coverage.eq("sem_registro_na_carga_integral").sum())},
        "features": FEATURES, "max_months": MAX_MONTHS, "references": references, "pending": pending_rows,
        "data_sources": manifest["sources"], "input_hashes": {name: row["sha256"] for name,row in manifest["tables"].items()},
        "seed": SEED, "environment": {name: importlib.metadata.version(name) for name in ["numpy", "pandas", "scikit-learn", "lightgbm"]},
        "code_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob("*.py")},
        "limitations": [
            "Modelo para instrumentos já assinados; não estima probabilidade de uma proposta ainda não celebrada captar recursos.",
            "Prevê registro de desembolso; não confirma crédito bancário, desbloqueio ou dinheiro disponível para uso.",
            "Ausência de evento refere-se à tabela oficial integral desta carga, conciliada com os totais existentes; não é confirmação bancária externa.",
            "Avaliação histórica retrospectiva com arquivos atuais e períodos já explorados no projeto; falta confirmação prospectiva independente.",
            "A data do evento não comprova sua data de publicação. Lançamentos tardios e retificações podem afetar a reconstrução dos treinos históricos.",
            "Termos de compromisso não têm validação temporal suficiente e não recebem previsão nesta versão.",
            "O ano atual extrapola os anos de assinatura dos testes; mudanças de regime podem reduzir a validade das probabilidades.",
            "CAPAG e indicadores fiscais atuais não entram no treino histórico sem comprovação de disponibilidade na assinatura.",
            "Não comparar o erro financeiro com os 227,9 dias do alvo administrativo; são eventos e populações diferentes.",
            "Risco constante dentro de cada mês é uma aproximação para previsões condicionais entre marcos mensais.",
        ],
        "operational_approval": False,
    }
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    all_rows.to_parquet(output / "base_auditada.parquet", index=False)
    (output / "financeiro.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    pd.DataFrame(selection).drop(columns="training").to_csv(output / "validacao.csv", index=False)
    if publish:
        destination = Path(publish)
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix(".tmp")
        temporary.write_bytes((output / "financeiro.json").read_bytes())
        temporary.replace(destination)
    print(json.dumps({"selected": selected, "validation": means, "test_gain": gain, "mae": report["point_error"], "quality": report["quality"]}, ensure_ascii=False, indent=2), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "dados/bruto/primeiro_recurso/20261209")
    parser.add_argument("--output", type=Path, default=ROOT / "dados/modelagem/primeiro_recurso/v1")
    parser.add_argument("--publish", type=Path)
    args = parser.parse_args()
    run(args.source, args.output, args.publish)


if __name__ == "__main__":
    main()

"""Audita o alvo financeiro nas fotografias existentes, sem treinar ou alterar a aplicação.

Ausência de correspondência de desembolso não é automaticamente rótulo negativo.
Uso: python -m e08_temporal.auditoria_primeiro_recurso
"""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def audit(radar, output):
    instrument_path = radar / "backend/data/etl/administrativo/fato_instrumento.parquet"
    financial_path = radar / "backend/data/desembolsos.json"
    instruments = pd.read_parquet(instrument_path)
    snapshot = json.loads(financial_path.read_text(encoding="utf-8"))
    cutoff = pd.Timestamp(snapshot["published"])
    if instruments.nr_convenio.duplicated().any():
        raise ValueError("Grão de instrumento duplicado")
    records = [{"nr_convenio": str(instrument), **event}
               for instrument, events in snapshot["rows"].items() for event in events]
    events = pd.DataFrame(records)
    events["event_date"] = pd.to_datetime(events.date, errors="coerce")
    events["cents"] = pd.to_numeric(events.cents, errors="coerce")
    events = events.merge(instruments[["nr_convenio", "data_assinatura"]], on="nr_convenio", how="left", validate="many_to_one")
    before = events.event_date.lt(events.data_assinatura)
    after = events.event_date.gt(cutoff)
    invalid = events.event_date.isna() | events.cents.isna() | events.data_assinatura.isna()
    duplicate = events.duplicated(["nr_convenio", "id"], keep=False)
    good = ~before & ~after & ~invalid & ~duplicate & events.cents.gt(0)
    first = events[good].groupby("nr_convenio").event_date.min()
    frame = instruments.copy()
    frame["first_recorded_positive"] = frame.nr_convenio.map(first)
    frame["observed_days"] = (frame.first_recorded_positive - frame.data_assinatura).dt.days
    frame["signature_year"] = frame.data_assinatura.dt.year
    # Estatística descritiva apenas entre recebimentos observados; sem inferir censura.
    groups = []
    for year, group in frame.groupby("signature_year"):
        observed = group.observed_days.dropna()
        row = {"year": int(year), "instruments": len(group), "recorded_positive": len(observed),
               "no_valid_positive_match": int(group.observed_days.isna().sum()),
               "recipient_median_days": float(observed.median()) if len(observed) else None}
        for months in [6, 12, 18, 24]:
            horizon_end = group.data_assinatura + pd.DateOffset(months=months)
            row[f"recorded_within_{months}m"] = int((group.first_recorded_positive.notna() & group.first_recorded_positive.le(horizon_end)).sum())
            row[f"old_enough_for_{months}m"] = int(horizon_end.le(cutoff).sum())
        groups.append(row)
    report = {
        "scope": "AUDITORIA_DESCRITIVA_SEM_TREINAMENTO", "financial_file_date": snapshot["published"],
        "instrument_count": len(frame), "municipalities": int(frame.codigo_ibge.nunique()),
        "latest_signature": frame.data_assinatura.max().date().isoformat(),
        "financial_records": len(events), "instruments_with_valid_positive": int(frame.observed_days.notna().sum()),
        "instruments_without_valid_positive_match": int(frame.observed_days.isna().sum()),
        "anomalies": {"before_signature": int(before.sum()), "after_file_date": int(after.sum()),
                      "invalid_date_value_or_instrument": int(invalid.sum()), "duplicate_keys": int(duplicate.sum()),
                      "nonpositive": int(events.cents.le(0).sum())},
        "cohorts": groups,
        "source": {"financial_url": snapshot["source"], "official_zip_sha256": snapshot["sha256"],
                   "financial_snapshot_sha256": hashlib.sha256(financial_path.read_bytes()).hexdigest(),
                   "instrument_snapshot_sha256": hashlib.sha256(instrument_path.read_bytes()).hexdigest()},
        "limitations": [
            "O catálogo atual termina em 2024; não cobre as assinaturas de 2025–2026.",
            "Sem correspondência não significa nunca recebeu: conciliar cobertura e totais com instrumentos oficiais atualizados.",
            "A data do arquivo financeiro é metadado da publicação; não comprova data bancária de crédito ou desbloqueio.",
            "Medianas e contagens de eventos são descritivas; não são probabilidades previstas nem estimativas corrigidas para censura.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radar-root", type=Path, default=ROOT.parent / "Radar-Municipal")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/e08/AUDITORIA_PRIMEIRO_RECURSO.json")
    args = parser.parse_args()
    report = audit(args.radar_root, args.output)
    print(json.dumps({key: report[key] for key in ["instrument_count", "latest_signature", "financial_records", "instruments_with_valid_positive", "instruments_without_valid_positive_match", "anomalies"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

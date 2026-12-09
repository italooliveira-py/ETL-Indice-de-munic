"""Congela consultas oficiais reutilizando o adaptador Siconfi do Radar.

Uso: python -m e08_temporal.coleta --codes 2507507 --publish
Nenhuma fotografia atual é retropropagada ao treino histórico do modelo de prazo.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from math import isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    content = encoded(value)
    path.write_bytes(content)
    return hashlib.sha256(content).hexdigest()


def adapter(radar):
    path = radar / "backend/app/siconfi.py"
    spec = importlib.util.spec_from_file_location("radar_siconfi_snapshot", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_records(records, api):
    candidates = {metric: set() for metric in api.ACCOUNTS.values()}
    for record in records:
        metric = api.ACCOUNTS.get((record.get("cod_conta"), record.get("coluna")))
        value = record.get("valor")
        if record.get("rotulo") == "Padrão" and metric and type(value) in (int, float) and isfinite(value):
            candidates[metric].add(value)
    values = api.unique_values(candidates)
    status = "available" if all(v is not None for v in values.values()) else (
        "partial" if any(v is not None for v in values.values()) else "missing")
    return {"status": status, **values}


def collect(code, radar, output, publish=False, replay=False):
    if len(code) != 7 or not code.isdigit() or not code.startswith("25"):
        raise ValueError("Código IBGE fora do recorte PB")
    api, adapter_hash = adapter(radar)
    previous = json.loads((output / f"{code}.json").read_text(encoding="utf-8")) if replay else None
    if previous and previous["adapter_sha256"] != adapter_hash:
        raise ValueError("Adaptador mudou desde a coleta; revisar contrato antes de reproduzir")
    consulted_at = previous["consulted_at"] if replay else datetime.now(timezone.utc).isoformat()
    history = []
    evidence = []
    for year in api.YEARS:
        path = output / code / f"rreo_{year}.json"
        if replay:
            raw = path.read_bytes()
            expected = next(item["sha256"] for item in previous["evidence"] if item["year"] == year)
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError(f"Hash do registro oficial alterado: {path}")
            records = json.loads(raw)
            checksum = expected
        else:
            records = list(api.report_rows(code, year, "01"))
            checksum = save(path, records)
        evidence.append({"year": year, "sha256": checksum, "rows": len(records),
                         "file": f"{code}/rreo_{year}.json"})
        history.append({"year": year, **normalize_records(records, api)})
    data = {"code": code, "source": api.SOURCE, "rows": history}
    snapshot = {"history": data, "consulted_at": consulted_at,
                "history_sha256": hashlib.sha256(encoded(data)).hexdigest(),
                "adapter_sha256": adapter_hash, "evidence": evidence}
    if replay and snapshot["history_sha256"] != previous["history_sha256"]:
        raise ValueError("Transformação não reconcilia a fotografia original")
    save(output / f"{code}.json", snapshot)
    if publish:
        save(radar / "backend/data/modelo/siconfi" / f"{code}.json", snapshot)
    return {"code": code, "years": len(history), "published": publish,
            "complete_years": sum(row["status"] == "available" for row in history)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codes", nargs="+", default=["2507507"])
    parser.add_argument("--radar-root", type=Path, default=ROOT.parent / "Radar-Municipal")
    parser.add_argument("--output", type=Path, default=ROOT / "dados/bruto/e08")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--replay", action="store_true", help="Reprocessa registros congelados, verifica hashes e dispensa rede")
    args = parser.parse_args()
    for code in args.codes:
        print(json.dumps(collect(code, args.radar_root, args.output, args.publish, args.replay), ensure_ascii=False))


if __name__ == "__main__":
    main()

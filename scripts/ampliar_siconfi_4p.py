"""Coleta incremental e materialização da Etapa 4P; sem treinamento e sem Git."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from etl_municipal.analitico.ampliacao_historica_siconfi import (
    INDICATOR_COLUMNS, build_experimental_matrix, diagnose_coverage,
    normalize_dca_items, select_asof_observations,
)

VERSION = "4p1a7c9e3b5d0f2e6a8c"
API = "https://apidatalake.tesouro.gov.br/ords/cdwhprd/siconfi/tt/dca"
S1 = 120
SCENARIOS = {"S1": 120, "S2": 123, "S3": 150}


def _root() -> Path:
    return Path("dados/analitico/ampliacao_historica_siconfi/versoes") / VERSION


def _codes() -> list[str]:
    e06 = pd.read_parquet("dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c/matriz_experimental_S1.parquet")
    codes = e06.loc[(e06["split"].eq("train")) & e06["proxy_capag_classificacao"].notna(), "codigo_ibge"]
    return sorted(codes.astype(str).unique())


def fetch(codes: list[str], years: list[int], raw_dir: Path, manifest_path: Path) -> pd.DataFrame:
    raw_dir.mkdir(parents=True, exist_ok=True)
    records = []
    old = pd.read_csv(manifest_path) if manifest_path.exists() else pd.DataFrame()
    for code in codes:
        for year in years:
            name = f"dca_{code}_{year}.json"
            path = raw_dir / name
            if path.exists() and path.stat().st_size and old[(old.get("arquivo", pd.Series(dtype=str)) == name) & (old.get("sha256", pd.Series(dtype=str)) == hashlib.sha256(path.read_bytes()).hexdigest())].any(axis=None):
                records.append(old[old["arquivo"].eq(name)].iloc[-1].to_dict())
                continue
            url = f"{API}?id_ente={code}&an_exercicio={year}"
            consulted = datetime.now(timezone.utc).isoformat()
            row = {"codigo_ibge": code, "ano": year, "url": url, "consultado_em": consulted, "arquivo": name}
            try:
                with urllib.request.urlopen(url, timeout=90) as response:
                    data = response.read()
                    row["status_http"] = response.status
                path.write_bytes(data)
                payload = json.loads(data.decode("utf-8"))
                row["itens"] = len(payload.get("items", [])); row["sha256"] = hashlib.sha256(data).hexdigest(); row["erro"] = ""
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                row["status_http"] = getattr(getattr(exc, "reason", None), "status", None) or 0; row["itens"] = 0; row["sha256"] = ""; row["erro"] = type(exc).__name__
            records.append(row)
            time.sleep(1.05)
    result = pd.DataFrame(records).drop_duplicates(["codigo_ibge", "ano"], keep="last")
    result.to_csv(manifest_path, index=False)
    return result


def materialize(root: Path, manifest: pd.DataFrame) -> dict[str, object]:
    raw_dir = root / "siconfi" / "respostas_brutas"
    normalized, traces = [], []
    for path in sorted(raw_dir.glob("dca_*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        hash_value = hashlib.sha256(path.read_bytes()).hexdigest()
        frame, trace = normalize_dca_items(payload, source_file=path.name, source_hash=hash_value)
        normalized.append(frame); traces.append(trace.assign(arquivo=path.name, hash_sha256=hash_value))
    fiscal = pd.concat(normalized, ignore_index=True) if normalized else pd.DataFrame(columns=["codigo_ibge", "ano_consulta", *INDICATOR_COLUMNS])
    fiscal = fiscal.drop_duplicates(["codigo_ibge", "ano_consulta"], keep="last")
    fiscal.to_parquet(root / "siconfi" / "valores_fiscais_normalizados.parquet", index=False)
    pd.concat(traces, ignore_index=True).to_csv(root / "siconfi" / "dicionario_rubricas.csv", index=False)
    e06 = pd.read_parquet("dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c/matriz_experimental_S1.parquet")
    capag = pd.read_parquet("dados/analitico/consolidacao_fiscal_multibase/versoes/4of1a7c9e3b5d0f2e6a8c/capag/componentes_recuperados.parquet")
    selected = {}
    for scenario, days in SCENARIOS.items():
        selected[scenario] = select_asof_observations(fiscal, e06, scenario_days=days)
        matrix = build_experimental_matrix(e06, selected[scenario], scenario=scenario)
        matrix.to_parquet(root / f"matriz_experimental_{scenario}.parquet", index=False)
        diagnose_coverage(matrix).to_csv(root / f"cobertura_{scenario}.csv", index=False)
    fiscal.to_csv(root / "siconfi" / "valores_fiscais_normalizados.csv", index=False)
    capag.to_csv(root / "capag_referencia_4of.csv", index=False)
    manifest = {"etapa": "4P", "version": VERSION, "municipios_prioritarios": len(_codes()), "exercicios": sorted(manifest["ano"].unique().tolist()), "consultas": int(len(manifest)), "http_200": int((manifest["status_http"] == 200).sum()), "itens_brutos": int(manifest["itens"].sum()), "valores_normalizados": int(len(fiscal)), "training_executed": False, "e06_modified": False, "source": API}
    (root / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(); parser.add_argument("--collect", action="store_true"); parser.add_argument("--years", nargs="+", type=int, default=[2017, 2018]); args = parser.parse_args()
    root = _root(); (root / "siconfi").mkdir(parents=True, exist_ok=True)
    if args.collect:
        manifest = fetch(_codes(), args.years, root / "siconfi" / "respostas_brutas", root / "siconfi" / "manifesto_consultas.csv")
    else:
        manifest = pd.read_csv(root / "siconfi" / "manifesto_consultas.csv")
    print(json.dumps(materialize(root, manifest), ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()

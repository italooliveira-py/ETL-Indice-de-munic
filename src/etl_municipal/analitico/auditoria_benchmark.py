"""Auditoria do benchmark 4A e viabilidade de coortes, sem treinamento."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


def audit_snapshot_cohorts(raw: pd.DataFrame) -> pd.DataFrame:
    frame = raw.copy()
    frame["data_corte"] = pd.to_datetime(frame["data_corte"], errors="coerce")
    frame["data_assinatura"] = pd.to_datetime(frame["data_assinatura"], errors="coerce")
    frame["ano_origem"] = frame["data_assinatura"].dt.year
    first = frame.sort_values(["nr_convenio", "data_corte"], kind="mergesort").drop_duplicates("nr_convenio", keep="first")
    last = frame.sort_values(["nr_convenio", "data_corte"], kind="mergesort").drop_duplicates("nr_convenio", keep="last")
    rows = []
    for year, group in last.groupby("ano_origem"):
        f = first[first["ano_origem"] == year]; l = group
        rows.append({"ano_origem": int(year), "instrumentos_unicos": len(l), "maduros_benchmark_4a": int(f["desfecho_365"].notna().sum()), "censurados_benchmark_4a": int(f["desfecho_365"].isna().sum()), "maduros_ultimo_snapshot": int(l["desfecho_365"].notna().sum()), "censurados_ultimo_snapshot": int(l["desfecho_365"].isna().sum()), "y1_ultimo_snapshot": int(l["desfecho_365"].eq(True).sum()), "y0_ultimo_snapshot": int(l["desfecho_365"].eq(False).sum()), "municipios": int(l["codigo_ibge"].nunique()) if "codigo_ibge" in l else 0, "expansao_maduros": int(l["desfecho_365"].notna().sum() - f["desfecho_365"].notna().sum())})
    return pd.DataFrame(rows).sort_values("ano_origem").reset_index(drop=True)


def build_temporal_scenarios(frame: pd.DataFrame, scenarios: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for scenario in scenarios:
        values = {"cenario": scenario["nome"]}
        for split in ["train", "validation", "test"]:
            part = frame[frame["ano_origem"].isin(scenario.get(split, []))]
            values[f"n_{split}"] = len(part); values[f"municipios_{split}"] = int(part["codigo_ibge"].nunique()) if "codigo_ibge" in part else 0
            values[f"y1_{split}"] = int(part["y_1_sem_desembolso_365"].eq(True).sum()); values[f"y0_{split}"] = int(part["y_1_sem_desembolso_365"].eq(False).sum()); values[f"censurados_{split}"] = int(part["y_1_sem_desembolso_365"].isna().sum())
        values["anos_treino"] = ";".join(map(str, scenario.get("train", []))); values["anos_validation"] = ";".join(map(str, scenario.get("validation", []))); values["anos_test"] = ";".join(map(str, scenario.get("test", [])))
        rows.append(values)
    return pd.DataFrame(rows)


def write_audit_package(package: dict[str, Any], destination: str | Path) -> dict[str, Any]:
    root = Path(destination); root.mkdir(parents=True, exist_ok=True)
    for name, frame in package.items():
        if isinstance(frame, pd.DataFrame): frame.to_csv(root / f"{name}.csv", index=False)
    (root / "viabilidade_modelos.json").write_text(json.dumps(package["viabilidade"], ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (root / "recomendacao_app_descritivo.json").write_text(json.dumps(package["app"], ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}
    manifest = {"schema": "auditoria_benchmark.v1", "hashes": hashes, "sem_treinamento": True}
    (root / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return manifest

"""Auditoria temporal SICONFI e preparação de matrizes sem treinamento."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


def load_extrato_evidence(path: str | Path) -> pd.DataFrame:
    frame = pd.read_csv(path, encoding="latin1")
    frame = frame.rename(columns={"cod_ibge": "codigo_ibge", "exercicio": "ano"})
    required = {"codigo_ibge", "ano", "entregavel", "periodo", "periodicidade", "status_relatorio", "data_status"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"extrato sem campos: {sorted(missing)}")
    frame["codigo_ibge"] = frame["codigo_ibge"].astype("string")
    frame["ano"] = pd.to_numeric(frame["ano"], errors="raise").astype(int)
    frame["data_status"] = pd.to_datetime(frame["data_status"], errors="coerce", utc=True).dt.tz_convert(None)
    frame["tipo_demonstrativo"] = frame["entregavel"].map(lambda x: "DCA" if "Balan" in str(x) else ("RGF" if "Gest" in str(x) else "outro"))
    frame["status_valido"] = frame["status_relatorio"].isin(["HO", "RE"])
    return frame


def classify_siconfi_evidence(extrato: pd.DataFrame, instruments: pd.DataFrame) -> pd.DataFrame:
    """Classifica disponibilidade da declaração, sem afirmar disponibilidade do valor."""
    source = extrato.copy()
    source = source.rename(columns={"cod_ibge": "codigo_ibge", "exercicio": "ano"})
    source["codigo_ibge"] = source["codigo_ibge"].astype("string")
    source["tipo_demonstrativo"] = source["entregavel"].map(lambda x: "DCA" if "Balan" in str(x) else ("RGF" if "Gest" in str(x) else "outro"))
    source["data_status"] = pd.to_datetime(source["data_status"], errors="coerce")
    source = source[source["status_valido"] if "status_valido" in source else source["status_relatorio"].isin(["HO", "RE"])]
    rows = []
    for _, instrument in instruments.iterrows():
        code = str(instrument["codigo_ibge"]); cutoff = pd.to_datetime(instrument["data_previsao"], errors="coerce")
        candidates = source[(source["codigo_ibge"] == code) & source["data_status"].notna() & (source["data_status"] <= cutoff)] if pd.notna(cutoff) else source.iloc[0:0]
        dca = candidates[candidates["tipo_demonstrativo"].eq("DCA")]
        rgf = candidates[candidates["tipo_demonstrativo"].eq("RGF")]
        latest_dca = dca.sort_values("data_status").iloc[-1] if not dca.empty else None
        latest_rgf = rgf.sort_values("data_status").iloc[-1] if not rgf.empty else None
        rows.append({
            "nr_convenio": instrument["nr_convenio"], "codigo_ibge": code, "data_previsao": cutoff,
            "nivel_siconfi": "B" if latest_dca is not None or latest_rgf is not None else "C",
            "valor_historico_comprovado": False,
            "nivel_dca": "B" if latest_dca is not None else "C", "nivel_rgf": "B" if latest_rgf is not None else "C",
            "dca_data_status": latest_dca["data_status"] if latest_dca is not None else pd.NaT,
            "dca_status_relatorio": latest_dca["status_relatorio"] if latest_dca is not None else pd.NA,
            "dca_ano": latest_dca["ano"] if latest_dca is not None else pd.NA,
            "rgf_data_status": latest_rgf["data_status"] if latest_rgf is not None else pd.NaT,
            "rgf_status_relatorio": latest_rgf["status_relatorio"] if latest_rgf is not None else pd.NA,
            "rgf_ano": latest_rgf["ano"] if latest_rgf is not None else pd.NA,
            "motivo": "declaracao_disponivel_valor_nao_versionado" if latest_dca is not None or latest_rgf is not None else "sem_declaracao_disponivel_ate_corte",
        })
    return pd.DataFrame(rows)


def make_benchmark_matrices(base: pd.DataFrame) -> dict[str, pd.DataFrame]:
    mature = base[base.get("elegivel_m0_m1", base.get("instrumento_maduro", False)).fillna(False)].copy()
    capag = mature[mature.get("elegivel_capag_point_in_time", False).fillna(False)].copy()
    siconfi_a = mature[mature.get("nivel_siconfi", "C").eq("A")].copy()
    indice_a = mature[mature.get("nivel_indice_fiscal", mature.get("nivel_siconfi", "C")).eq("A")].copy()
    return {"M0": mature, "M1": mature.copy(), "M2": capag, "M3": siconfi_a, "M4": indice_a, "M5": siconfi_a.copy()}


def matrix_diagnostics(matrices: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, frame in matrices.items():
        y = frame.get("y_1_sem_desembolso_365", pd.Series(dtype="boolean"))
        rows.append({"matriz": name, "instrumentos_maduros": len(frame), "municipios": int(frame["codigo_ibge"].nunique()) if "codigo_ibge" in frame else 0, "classe_y1": int(y.eq(True).sum()), "classe_y0": int(y.eq(False).sum()), "nulos_desfecho": int(y.isna().sum()), "cobertura_total": len(frame)})
    return pd.DataFrame(rows)


def write_package(package: dict[str, Any], destination: str | Path) -> dict[str, Any]:
    root = Path(destination); root.mkdir(parents=True, exist_ok=True)
    for name, frame in package["matrices"].items():
        frame.to_parquet(root / f"benchmark_{name}.parquet", index=False)
    package["auditoria"].to_parquet(root / "instrumentos_siconfi_auditoria.parquet", index=False)
    package["extrato"].to_csv(root / "extrato_entregas_evidencia.csv", index=False)
    package["diagnosticos"].to_csv(root / "diagnostico_matrizes.csv", index=False)
    package["poc"].to_csv(root / "poc_declaracoes.csv", index=False)
    (root / "proveniencia_fontes.json").write_text(json.dumps(package["proveniencia"], ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}
    manifest = {"schema": "siconfi_temporal_auditoria.v1", "hashes": hashes, "matrizes": {k: len(v) for k, v in package["matrices"].items()}, "sem_treinamento": True}
    (root / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return manifest

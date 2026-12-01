"""Contratos isolados para a série histórica oficial da CAPAG.

O módulo não transforma classificações em números. Ele preserva a publicação,
o ano-base e a disponibilidade, permitindo construir visões históricas sem
usar informação publicada depois do corte.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


CAPAG_COLUMNS = [
    "codigo_ibge", "nome_municipio", "ano_base", "ano_publicacao",
    "data_publicacao", "data_disponibilidade", "recurso_url",
    "sha256_original", "metodologia", "tipo_publicacao",
    "capag_classificacao", "endividamento_classificacao",
    "poupanca_corrente_classificacao", "liquidez_classificacao",
    "divida_consolidada_bruta", "receita_corrente_liquida",
    "disponibilidades", "insuficiencia_caixa", "obrigacoes_financeiras",
]


def _first_column(frame: pd.DataFrame, names: tuple[str, ...]) -> str | None:
    normalized = {str(c).strip().casefold(): c for c in frame.columns}
    for name in names:
        if name.casefold() in normalized:
            return normalized[name.casefold()]
    for col in frame.columns:
        key = str(col).strip().casefold()
        if any(name.casefold() in key for name in names):
            return col
    return None


def normalize_capag_municipios(frame: pd.DataFrame, *, metadata: dict[str, Any]) -> pd.DataFrame:
    """Normaliza uma planilha CAPAG sem pontuar categorias oficiais."""
    out = pd.DataFrame(index=frame.index)
    mappings = {
        "codigo_ibge": ("codigo_ibge", "código ibge", "cod_ibge", "ibge", "código do município"),
        "nome_municipio": ("nome_municipio", "município", "municipio", "nome"),
        "ano_base": ("ano_base", "ano base", "ano-base", "exercício base"),
        "capag_classificacao": ("capag", "nota capag", "classificação capag", "classificacao capag"),
        "endividamento_classificacao": ("nota_1", "nota 1", "endividamento", "indicador i"),
        "poupanca_corrente_classificacao": ("nota_2", "nota 2", "poupança corrente", "poupanca corrente", "indicador ii"),
        "liquidez_classificacao": ("nota_3", "nota 3", "liquidez", "indicador iii"),
        "divida_consolidada_bruta": ("dívida consolidada", "divida consolidada"),
        "receita_corrente_liquida": ("receita corrente líquida", "receita corrente liquida"),
        "disponibilidades": ("caixa bruto", "disponibilidade de caixa bruta"),
        "insuficiencia_caixa": ("insuficiência de caixa", "insuficiencia de caixa"),
        "obrigacoes_financeiras": ("obrigações financeiras", "obrigacoes financeiras"),
    }
    for target, names in mappings.items():
        source = _first_column(frame, names)
        if source is None and target == "codigo_ibge" and len(frame.columns):
            source = frame.columns[0]
        out[target] = frame[source] if source else pd.NA
    out["codigo_ibge"] = out["codigo_ibge"].astype("string").str.extract(r"(\d{6,7})", expand=False)
    out["nome_municipio"] = out["nome_municipio"].astype("string").str.strip()
    out["ano_base"] = pd.to_numeric(out["ano_base"], errors="coerce").astype("Int64")
    if out["ano_base"].isna().all() and metadata.get("ano_base") is not None:
        out["ano_base"] = metadata.get("ano_base")
    for col in ("capag_classificacao", "endividamento_classificacao", "poupanca_corrente_classificacao", "liquidez_classificacao"):
        out[col] = out[col].astype("string").str.strip()
    for col in ("divida_consolidada_bruta", "receita_corrente_liquida", "disponibilidades", "insuficiencia_caixa", "obrigacoes_financeiras"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
    for key in ("ano_publicacao", "data_publicacao", "data_disponibilidade", "recurso_url", "sha256_original", "metodologia", "tipo_publicacao"):
        out[key] = metadata.get(key, pd.NA)
    out = out[CAPAG_COLUMNS]
    out.attrs["category_policy"] = "categorias_preservadas_como_texto"
    return out


def read_capag_workbook(path: str | Path, *, metadata: dict[str, Any]) -> pd.DataFrame:
    """Lê layouts antigos e o layout multi-cabeçalho das planilhas oficiais."""
    path = Path(path)
    sheets = pd.ExcelFile(path).sheet_names
    target_sheets = [s for s in sheets if str(s).casefold().startswith("capag ano base")]
    target_sheets = target_sheets or sheets[:1]
    frames = []
    for sheet in target_sheets:
        modern = str(sheet).casefold().startswith("capag ano base")
        raw = pd.read_excel(path, sheet_name=sheet, header=3 if modern else 0)
        if raw.empty:
            continue
        data = normalize_capag_municipios(raw, metadata={**metadata, "ano_base": metadata.get("ano_base")})
        if modern:
            match = __import__("re").search(r"20\d{2}", str(sheet))
            if match:
                data["ano_base"] = int(match.group())
        data["sheet_name"] = sheet
        frames.append(data)
    if not frames:
        return pd.DataFrame(columns=[*CAPAG_COLUMNS, "sheet_name"])
    return pd.concat(frames, ignore_index=True)


def select_historical_publication(frame: pd.DataFrame, *, data_corte: str | pd.Timestamp) -> pd.DataFrame:
    """Mantém a publicação mais recente disponível até o corte por município/ano-base."""
    out = frame.copy()
    available = pd.to_datetime(out["data_disponibilidade"], errors="coerce", utc=True)
    cutoff = pd.Timestamp(data_corte, tz="UTC")
    out = out.loc[available.notna() & (available <= cutoff)].copy()
    if out.empty:
        return out.reset_index(drop=True)
    out["_available"] = available.loc[out.index]
    keys = [c for c in ("codigo_ibge", "ano_base") if c in out.columns]
    if keys:
        out = out.sort_values(keys + ["_available", "data_publicacao"], kind="mergesort")
        out = out.drop_duplicates(keys, keep="last")
    return out.drop(columns=["_available"]).reset_index(drop=True)


def catalog_resources(package: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for resource in package.get("result", {}).get("resources", []):
        description = resource.get("description") or ""
        text = f"{resource.get('name', '')} {description}"
        years = [int(x) for x in __import__("re").findall(r"20\d{2}", text)]
        availability = next((x for x in __import__("re").findall(r"\d{2}/\d{2}/20\d{4}", description)), None)
        rows.append({
            "resource_id": resource.get("id"), "nome_recurso": resource.get("name"),
            "descricao": description, "formato": resource.get("format"),
            "recurso_url": resource.get("url"), "ano_publicacao": max(years) if years else pd.NA,
            "ano_base": min(years) if years else pd.NA,
            "data_disponibilidade": pd.to_datetime(availability, dayfirst=True, errors="coerce") if availability else pd.NaT,
        })
    return pd.DataFrame(rows)


def export_versioned(frame: pd.DataFrame, output_dir: str | Path, *, provenance: dict[str, Any]) -> dict[str, str]:
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    csv_path = root / "capag_municipios_pb.csv"
    manifest_path = root / "manifesto.json"
    frame.sort_values([c for c in ("codigo_ibge", "ano_base") if c in frame], kind="mergesort").to_csv(csv_path, index=False, encoding="utf-8")
    manifest = {**provenance, "rows": len(frame), "municipios": int(frame["codigo_ibge"].nunique()) if "codigo_ibge" in frame else 0,
                "hashes": {"capag_municipios_pb.csv": hashlib.sha256(csv_path.read_bytes()).hexdigest()}}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in ((csv_path.name, csv_path), (manifest_path.name, manifest_path))}

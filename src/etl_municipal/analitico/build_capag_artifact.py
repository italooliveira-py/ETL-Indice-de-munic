from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd

from .capag_historica import export_versioned, read_capag_workbook


def build(root: str | Path = ".") -> dict:
    root = Path(root)
    raw = root / "dados" / "bruto" / "capag_historica" / "originais"
    manifest = json.loads((raw / "manifesto_coleta.json").read_text(encoding="utf-8-sig"))
    frames = []
    for item in manifest["recursos"]:
        text = str(item.get("nome_recurso", "")) + " " + str(item.get("descricao", ""))
        years = [int(x) for x in re.findall(r"20\d{2}", text)]
        bases = re.findall(r"Ano Base\s*(20\d{2})", text, flags=re.I)
        dates = re.findall(r"\d{2}/\d{2}/20\d{2}", str(item.get("descricao") or ""))
        date = dates[0] if dates else (item.get("criado_no_ckan") or item.get("atualizado_no_ckan"))
        stamp = pd.to_datetime(date, dayfirst=True, errors="coerce")
        metadata = {
            "ano_publicacao": max(years) if years else pd.NA,
            "ano_base": int(bases[0]) if bases else (min(years) if years else pd.NA),
            "data_publicacao": stamp,
            "data_disponibilidade": stamp,
            "recurso_url": item["url"],
            "sha256_original": item["sha256_original"],
            "metodologia": "CAPAG oficial; metadado CKAN preservado",
            "tipo_publicacao": "revisao" if "revis" in text.casefold() else "oficial",
        }
        data = read_capag_workbook(raw / item["arquivo_original"], metadata=metadata)
        data = data[data["codigo_ibge"].astype("string").str.startswith("25", na=False)].copy()
        data["resource_id"] = item["resource_id"]
        frames.append(data)
    output_frame = pd.concat(frames, ignore_index=True)
    output_frame = output_frame.drop_duplicates(
        ["resource_id", "sheet_name", "codigo_ibge", "ano_base"], keep="last"
    ).reset_index(drop=True)
    version = hashlib.sha256(
        (json.dumps(sorted(x["sha256_original"] for x in manifest["recursos"])) + "|schema-v3").encode()
    ).hexdigest()[:20]
    output = root / "dados" / "analitico" / "fiscal_capag" / "versoes" / version
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"versão já existente, não sobrescrever: {output}")
    provenance = {
        "versao": "entrega-1-capag-fiscal-v0",
        "version_id": version,
        "catalogo": "https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id=capag-municipios",
        "recursos_coletados": len(manifest["recursos"]),
        "recursos_xlsx": len([x for x in manifest["recursos"] if x["formato"] == "XLSX"]),
        "politica": "categorias textuais; sem pontuacao; ausencias preservadas",
    }
    hashes = export_versioned(output_frame, output, provenance=provenance)
    parquet = output / "capag_municipios_pb.parquet"
    output_frame.to_parquet(parquet, index=False)
    hashes[parquet.name] = hashlib.sha256(parquet.read_bytes()).hexdigest()
    return {
        "version": version,
        "rows": len(output_frame),
        "municipios": int(output_frame["codigo_ibge"].nunique()),
        "anos": sorted(int(x) for x in output_frame["ano_base"].dropna().unique()),
        "hashes": hashes,
    }


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False))

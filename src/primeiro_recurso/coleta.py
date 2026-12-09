"""Coleta oficial em lote; os ZIPs nacionais ficam no cache ignorado pelo Git."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://api-publica.transferegov.gestao.gov.br/downloads/dadosgov/"
FILES = ["data_carga_siconv", "siconv_proposta", "siconv_convenio", "siconv_desembolso", "siconv_historico_situacao"]
PROPOSAL_COLUMNS = ["ID_PROPOSTA", "UF_PROPONENTE", "MUNIC_PROPONENTE", "COD_MUNIC_IBGE", "COD_ORGAO_SUP",
                    "DESC_ORGAO_SUP", "NATUREZA_JURIDICA", "DIA_PROPOSTA", "MODALIDADE", "NOME_SUBTIPO_PROPOSTA"]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download(name, cache):
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / f"{name}.zip"
    if not path.exists():
        temporary = path.with_suffix(".part")
        for attempt in range(3):
            try:
                with urlopen(Request(BASE + path.name, headers={"User-Agent": "RadarMunicipal/1.0"}), timeout=90) as response, temporary.open("wb") as stream:
                    expected = int(response.headers.get("Content-Length", 0))
                    size = 0
                    while chunk := response.read(1024 * 1024):
                        size += len(chunk)
                        if size > 400 * 1024 * 1024:
                            raise ValueError("Arquivo excede limite de 400 MiB")
                        stream.write(chunk)
                    if expected and size != expected:
                        raise ValueError("Download incompleto")
                with ZipFile(temporary) as archive:
                    if len(archive.infolist()) != 1:
                        raise ValueError("ZIP com leiaute inesperado")
                temporary.replace(path)
                break
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    with ZipFile(path) as archive:
        member = archive.infolist()[0]
        result = {"name": name, "url": BASE + path.name, "sha256": digest(path),
                  "bytes": path.stat().st_size, "file_date": datetime(*member.date_time).isoformat(),
                  "member": member.filename}
    print(json.dumps({"downloaded": name, "bytes": result["bytes"]}), flush=True)
    return result


def filtered(path, predicate, columns=None):
    frames = []
    count = 0
    with ZipFile(path) as archive, archive.open(archive.infolist()[0]) as stream:
        for chunk in pd.read_csv(stream, sep=";", encoding="utf-8-sig", dtype=str,
                                 keep_default_na=False, chunksize=100000, usecols=columns):
            count += len(chunk)
            selected = chunk[predicate(chunk)]
            if len(selected):
                frames.append(selected)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(), count


def collect(cache, output):
    with ThreadPoolExecutor(max_workers=4) as pool:
        sources = list(pool.map(lambda name: download(name, cache), FILES))
    output.mkdir(parents=True, exist_ok=True)
    proposals, proposal_count = filtered(cache / "siconv_proposta.zip", lambda d: (d.UF_PROPONENTE == "PB") & (d.NATUREZA_JURIDICA == "Administração Pública Municipal"), PROPOSAL_COLUMNS)
    if proposals.empty:
        raise ValueError("Recorte municipal PB vazio; revisar NATUREZA_JURIDICA")
    ids = set(proposals.ID_PROPOSTA)
    instruments, instrument_count = filtered(cache / "siconv_convenio.zip", lambda d: d.ID_PROPOSTA.isin(ids) & d.IND_ASSINADO.eq("SIM"))
    agreements = set(instruments.NR_CONVENIO)
    disbursements, payment_count = filtered(cache / "siconv_desembolso.zip", lambda d: d.NR_CONVENIO.isin(agreements))
    # Histórico usa ID_PROPOSTA nas cargas conhecidas; examina o cabeçalho oficial.
    with ZipFile(cache / "siconv_historico_situacao.zip") as archive, archive.open(archive.infolist()[0]) as stream:
        history_columns = pd.read_csv(stream, sep=";", encoding="utf-8-sig", nrows=0).columns.tolist()
    if "ID_PROPOSTA" in history_columns:
        key, accepted = "ID_PROPOSTA", ids
    elif "NR_CONVENIO" in history_columns:
        key, accepted = "NR_CONVENIO", agreements
    else:
        raise ValueError(f"Histórico sem chave reconhecida: {history_columns}")
    history, history_count = filtered(cache / "siconv_historico_situacao.zip", lambda d: d[key].isin(accepted))
    counts = {}
    for name, frame, total in [("propostas", proposals, proposal_count), ("instrumentos", instruments, instrument_count),
                                ("desembolsos", disbursements, payment_count), ("historico", history, history_count)]:
        path = output / f"{name}.parquet"
        frame.to_parquet(path, index=False)
        counts[name] = {"national_rows": total, "municipal_pb_rows": len(frame), "sha256": digest(path), "columns": frame.columns.tolist()}
    with ZipFile(cache / "data_carga_siconv.zip") as archive:
        load_text = archive.read(archive.infolist()[0]).decode("utf-8-sig").strip()
    dates = {source["file_date"][:10] for source in sources}
    manifest = {"collected_at": datetime.now(timezone.utc).isoformat(), "sources": sources,
                "load_text": load_text, "same_file_day": len(dates) == 1, "file_days": sorted(dates),
                "tables": counts, "scope": "Administração Pública Municipal; UF_PROPONENTE=PB; instrumentos assinados"}
    (output / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"counts": {k: v["municipal_pb_rows"] for k,v in counts.items()}, "file_days": sorted(dates)}, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "data/cache/primeiro_recurso/20261209")
    parser.add_argument("--output", type=Path, default=ROOT / "dados/bruto/primeiro_recurso/20261209")
    args = parser.parse_args()
    collect(args.cache, args.output)


if __name__ == "__main__":
    main()

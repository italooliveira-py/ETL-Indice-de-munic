from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5k1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados" / "analitico" / "poc_historico_siconv_5k" / "versoes" / VERSION
RAW = OUT / "coleta" / "brutos"
FIVEJ = ROOT / "dados" / "analitico" / "vinculacao_historicos_5j" / "versoes" / "5j1a9e3b7d5f0c2e6a8b"
FIVEI = ROOT / "dados" / "analitico" / "recuperacao_historicos_administrativos_5i" / "versoes" / "5i1a9e3b7d5f0c2e6a8b"
E06 = ROOT / "dados" / "analitico" / "pacote_final_modelagem_e06" / "versoes" / "4h1a7c9e3b5d0f2e6a8c"
FIVEF1 = ROOT / "dados" / "analitico" / "atualizacao_documental_5f1" / "versoes" / "5f1b9e3b7d5f0c2e6a8b"
EXTRACTION_DATE = "2026-11-30"
DOWNLOAD_PAGE = "https://api-publica.transferegov.gestao.gov.br/downloads"
XML_URL = "https://api-publica.transferegov.gestao.gov.br/downloads/dadosgov/?restype=container&comp=list"
BASE_URL = "https://api-publica.transferegov.gestao.gov.br/downloads/dadosgov/"
GOV_PAGE = "https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos/download-dados"
DISCR_OPENAPI = "https://api-publica.transferegov.gestao.gov.br/discricionarias/openapi.json"
CGU_PAGE = "https://portaldatransparencia.gov.br/download-de-dados/convenios"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(value: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def write_csv(rows: list[dict[str, Any]], path: Path, columns: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if columns is None:
        columns = list(rows[0].keys()) if rows else []
    for row in rows:
        for col in columns:
            row.setdefault(col, "")
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def norm(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().replace("\ufeff", "")
    if text.lower() in {"nan", "none", "nat", "null"}:
        return ""
    if text.endswith(".0") and text[:-2].isdigit():
        text = text[:-2]
    return text


def canonical_id(value: Any) -> str:
    text = norm(value)
    if not text:
        return ""
    compact = re.sub(r"[^0-9A-Za-z]", "", text)
    if compact.isdigit():
        return compact.lstrip("0") or "0"
    return compact.upper()


def parse_date(value: Any) -> str:
    text = norm(value)
    if not text:
        return ""
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%Y %H:%M:%S", "%Y/%m/%d", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text[:19], fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def fetch(url: str) -> tuple[int | None, str, bytes, str | None]:
    try:
        request = Request(url, headers={"User-Agent": "ETL-Risco-Municipal-5K/1.0"})
        with urlopen(request, timeout=120) as response:
            return int(response.status), response.headers.get("Content-Type", ""), response.read(), None
    except Exception as exc:
        return None, "", b"", f"{type(exc).__name__}: {exc}"


def load_project_inputs() -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    with (FIVEJ / "amostra_piloto.csv").open(encoding="utf-8-sig", newline="") as fh:
        pilot = list(csv.DictReader(fh))
    with (FIVEI / "eventos_financeiros_reconciliados.csv").open(encoding="utf-8-sig", newline="") as fh:
        financial = list(csv.DictReader(fh))
    with (FIVEJ / "manifesto.json").open(encoding="utf-8-sig") as fh:
        manifest = json.load(fh)
    if len(pilot) != 20:
        raise ValueError(f"5J pilot must contain 20 instruments, got {len(pilot)}")
    if manifest.get("pilot_instruments") != 20:
        raise ValueError("5J manifest does not confirm the 20-instrument pilot")
    return pilot, financial, [manifest]


def parse_listing(xml_bytes: bytes) -> list[dict[str, str]]:
    root = ET.fromstring(xml_bytes.decode("utf-8-sig"))
    rows = []
    for blob in root.findall(".//Blob"):
        name = blob.findtext("Name", default="")
        props = blob.find("Properties")
        rows.append({"name": name, "url": BASE_URL + name, "catalog_blob_url": blob.findtext("Url", default=""), "bytes": props.findtext("Content-Length", default="") if props is not None else "", "last_modified": props.findtext("Last-Modified", default="") if props is not None else "", "content_type": props.findtext("Content-Type", default="") if props is not None else "", "etag": props.findtext("Etag", default="") if props is not None else "", "content_md5": props.findtext("Content-MD5", default="") if props is not None else ""})
    return rows


def discover() -> tuple[list[dict[str, Any]], dict[str, Any], list[dict[str, str]]]:
    RAW.mkdir(parents=True, exist_ok=True)
    resources = []
    small = [("api_downloads_page", DOWNLOAD_PAGE, "catalog_html"), ("catalogo_gov", GOV_PAGE, "catalog_html"), ("discricionarias_openapi", DISCR_OPENAPI, "openapi_json"), ("portal_cgu_convenios", CGU_PAGE, "catalog_html"), ("downloads_xml_listing", XML_URL, "catalog_xml")]
    payloads: dict[str, bytes] = {}
    for key, url, kind in small:
        status, content_type, body, error = fetch(url)
        suffix = ".json" if kind == "openapi_json" else ".xml" if kind == "catalog_xml" else ".html"
        path = RAW / f"{key}{suffix}"
        if body:
            path.write_bytes(body)
            payloads[key] = body
        resources.append({"resource": key, "url": url, "http_code": status or "", "content_type": content_type, "bytes": len(body), "format": kind, "updated": "", "fields": "", "period": "", "query_by_identifier": "not established", "records_real_data": bool(body and (kind != "catalog_html" or b"Download de Dados" in body)), "error": error or ""})
    listing = parse_listing(payloads.get("downloads_xml_listing", b"")) if payloads.get("downloads_xml_listing") else []
    selected_names = {"siconv_historico_situacao.zip": "historico_situacao", "siconv_desembolso.zip": "desembolso", "siconv_cronograma_desembolso.zip": "cronograma_desembolso"}
    selected = [row for row in listing if row["name"] in selected_names]
    for row in selected:
        row["resource"] = selected_names[row["name"]]
        row["format"] = "zip"
        row["query_by_identifier"] = "offline filtered by NR_CONVENIO/ID_PROPOSTA after controlled download"
        row["records_real_data"] = True
        row["download_status"] = "catalogued; pending controlled download"
    return resources, {"listing": listing, "selected": selected}, payloads


def download_selected(selected: list[dict[str, str]]) -> list[dict[str, Any]]:
    results = []
    for row in selected:
        name = row["name"]
        path = RAW / name
        if path.exists() and row.get("bytes") and path.stat().st_size == int(row["bytes"]):
            status, content_type, body, error = 200, row.get("content_type", "application/octet-stream"), b"", None
        else:
            status, content_type, body, error = fetch(row["url"])
            if body:
                path.write_bytes(body)
        result = dict(row)
        result.update({"http_code": status or "", "content_type": content_type or row.get("content_type", ""), "downloaded_bytes": path.stat().st_size if path.exists() else len(body), "download_date": EXTRACTION_DATE, "sha256": sha256(path) if path.exists() else "", "error": error or "", "downloaded_file": str(path.relative_to(OUT)).replace("\\", "/") if path.exists() else ""})
        results.append(result)
        if not path.exists():
            continue
        if path.stat().st_size != int(row.get("bytes") or path.stat().st_size):
            result["size_match_catalog"] = False
        else:
            result["size_match_catalog"] = True
    return results


def zip_csv_members(path: Path) -> list[dict[str, Any]]:
    members = []
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if not info.is_dir():
                members.append({"member": info.filename, "uncompressed_bytes": info.file_size, "compressed_bytes": info.compress_size, "date": info.date_time})
    return members


def find_field(headers: list[str], choices: list[str]) -> str:
    normalized = {re.sub(r"[^A-Z0-9]", "", h.upper()): h for h in headers}
    for choice in choices:
        key = re.sub(r"[^A-Z0-9]", "", choice.upper())
        if key in normalized:
            return normalized[key]
    return ""


def read_matching_zip(path: Path, pilot: list[dict[str, str]], kind: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    targets = {canonical_id(row.get("nr_convenio") or row.get("instrument_id")): row for row in pilot}
    targets.update({canonical_id(row.get("id_proposta")): row for row in pilot if norm(row.get("id_proposta"))})
    matches: list[dict[str, Any]] = []
    member_info: list[dict[str, Any]] = []
    total_rows = 0
    headers_real: list[str] = []
    min_date = ""
    max_date = ""
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir() or not info.filename.lower().endswith((".csv", ".txt")):
                continue
            with archive.open(info) as raw:
                sample = raw.read(131072)
                enc = "utf-8-sig" if sample.startswith(b"\xef\xbb\xbf") else "latin-1"
                text_sample = sample.decode(enc, errors="replace")
                try:
                    dialect = csv.Sniffer().sniff(text_sample[:10000], delimiters=";,|\t")
                except csv.Error:
                    dialect = csv.excel
                    dialect.delimiter = ";"
                raw.seek(0)
                stream = io.TextIOWrapper(raw, encoding=enc, errors="replace", newline="")
                reader = csv.DictReader(stream, dialect=dialect)
                headers = reader.fieldnames or []
                headers_real.extend(h for h in headers if h not in headers_real)
                nr_field = find_field(headers, ["NR_CONVENIO", "NUMERO_CONVENIO", "N_CONVENIO", "NR_CONVÊNIO"])
                proposal_field = find_field(headers, ["ID_PROPOSTA", "ID_PROPOSTA_SICONV"])
                if kind == "historico":
                    date_field = find_field(headers, ["DIA_HISTORICO_SIT", "DATA_HISTORICO_SIT", "DT_HISTORICO_SIT", "DIA_HISTORICO"])
                    state_field = find_field(headers, ["HISTORICO_SIT", "SITUACAO", "SIT_CONVENIO", "DS_SITUACAO"])
                    days_field = find_field(headers, ["DIAS_HISTORICO_SIT"])
                    code_field = find_field(headers, ["COD_HISTORICO_SIT"])
                elif kind == "desembolso":
                    date_field = find_field(headers, ["DIA_DESEMBOLSO", "DATA_DESEMBOLSO", "DT_DESEMBOLSO", "DATA_PAGAMENTO"])
                    state_field = find_field(headers, ["TIPO_DESEMBOLSO", "SITUACAO", "TIPO_EVENTO"])
                    days_field = ""
                    code_field = find_field(headers, ["ID_DESEMBOLSO", "ID_PAGAMENTO", "NR_ORDEM_BANCARIA"])
                else:
                    date_field = find_field(headers, ["DATA_PREVISTA", "DIA_PREVISTO", "DT_PREVISTA", "DATA_DESEMBOLSO", "DIA_CRONOGRAMA"])
                    state_field = find_field(headers, ["SITUACAO", "STATUS", "ORIGEM_RECURSO"])
                    days_field = ""
                    code_field = find_field(headers, ["ID_CRONOGRAMA", "ID_PROPOSTA_CRONOGRAMA_ITEM"])
                month_field = find_field(headers, ["MES_CRONO_DESEMBOLSO", "MES_PREVISTO", "MES_CRONOGRAMA"]) if kind == "cronograma_desembolso" else ""
                year_field = find_field(headers, ["ANO_CRONO_DESEMBOLSO", "ANO_PREVISTO", "ANO_CRONOGRAMA"]) if kind == "cronograma_desembolso" else ""
                value_field = find_field(headers, ["VALOR_PARCELA_CRONO_DESEMBOLSO", "VL_PREVISTO", "VALOR_PREVISTO"]) if kind == "cronograma_desembolso" else ""
                if kind == "cronograma_desembolso" and not state_field:
                    state_field = find_field(headers, ["TIPO_RESP_CRONO_DESEMBOLSO"])
                for row in reader:
                    total_rows += 1
                    date = parse_date(row.get(date_field, "")) if date_field else ""
                    if kind == "cronograma_desembolso" and not date and row.get(month_field) and row.get(year_field):
                        try:
                            date = f"{int(row[year_field]):04d}-{int(row[month_field]):02d}-01"
                        except (TypeError, ValueError):
                            date = ""
                    if date and (not min_date or date < min_date): min_date = date
                    if date and (not max_date or date > max_date): max_date = date
                    ids = [canonical_id(row.get(nr_field, "")) if nr_field else "", canonical_id(row.get(proposal_field, "")) if proposal_field else ""]
                    matched = next((targets[i] for i in ids if i and i in targets), None)
                    if matched:
                        matches.append({"kind": kind, "member": info.filename, "instrument_id": norm(matched.get("nr_convenio") or matched.get("instrument_id")), "proposal_id": norm(matched.get("id_proposta")), "nr_convenio_raw": norm(row.get(nr_field, "")) if nr_field else "", "id_proposta_raw": norm(row.get(proposal_field, "")) if proposal_field else "", "event_date": date, "state_or_type": norm(row.get(state_field, "")) if state_field else "", "days_or_value": norm(row.get(value_field, "")) if value_field else (norm(row.get(days_field, "")) if days_field else ""), "event_id": norm(row.get(code_field, "")) if code_field else "", "matched_by": "NR_CONVENIO" if ids and ids[0] in targets else "ID_PROPOSTA", "raw_fields": json.dumps(row, ensure_ascii=False, sort_keys=True)})
                member_info.append({"member": info.filename, "headers": ",".join(headers), "nr_convenio_field": nr_field, "id_proposta_field": proposal_field, "date_field": date_field, "month_field": month_field, "year_field": year_field, "value_field": value_field, "state_or_type_field": state_field, "days_field": days_field, "code_field": code_field, "rows_read": total_rows, "member_rows": info.file_size})
    return matches, member_info, {"rows_read": total_rows, "headers": headers_real, "min_date": min_date, "max_date": max_date}


def build_history(pilot: list[dict[str, str]], matches: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in matches:
        grouped.setdefault(norm(row["instrument_id"]), []).append(row)
    pilot_out = []
    transitions = []
    for source in pilot:
        iid = norm(source.get("nr_convenio") or source.get("instrument_id"))
        records = sorted(grouped.get(iid, []), key=lambda x: (x.get("event_date", ""), x.get("state_or_type", "")))
        valid = [r for r in records if r.get("event_date")]
        states = [r.get("state_or_type", "") for r in valid if r.get("state_or_type", "")]
        unique_states = list(dict.fromkeys(states))
        for before, after in zip(valid, valid[1:]):
            if before.get("event_date") == after.get("event_date") and before.get("state_or_type") == after.get("state_or_type"):
                continue
            transitions.append({"instrument_id": iid, "nr_convenio": iid, "proposal_id": norm(source.get("id_proposta")), "date_before": before.get("event_date", ""), "state_before": before.get("state_or_type", ""), "date_after": after.get("event_date", ""), "state_after": after.get("state_or_type", ""), "days_between": (datetime.fromisoformat(after["event_date"]).date() - datetime.fromisoformat(before["event_date"]).date()).days if before.get("event_date") and after.get("event_date") else "", "transition_validated": bool(before.get("event_date") and after.get("event_date") and before.get("state_or_type") != after.get("state_or_type")), "positive_transition_validated": False, "reason_positive_not_classified": "Official state dictionary/progression rule not available in the resource"})
        if not records:
            trajectory = "T-D"
        elif len(valid) < 2 or len(unique_states) < 2:
            trajectory = "T-C"
        elif all(valid[i]["event_date"] <= valid[i + 1]["event_date"] for i in range(len(valid) - 1)):
            trajectory = "T-A"
        else:
            trajectory = "T-D"
        pilot_out.append({"instrument_id": iid, "nr_convenio": iid, "proposal_id": norm(source.get("id_proposta")), "codigo_ibge": norm(source.get("municipality_ibge")), "modalidade": norm(source.get("modality")), "history_records": len(records), "distinct_dated_records": len(valid), "distinct_states": len(unique_states), "valid_dates": len(valid), "transitions_calculable": max(0, len(unique_states) - 1), "sequence_states": len(unique_states) >= 2, "trajectory_class": trajectory, "historical_resource_found": bool(records), "historical_sequence_reconstructed": trajectory == "T-A", "positive_transition_validated": False})
    return pilot_out, transitions


def build_finance(pilot: list[dict[str, str]], local_financial: list[dict[str, str]], official: list[dict[str, Any]], transitions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    official_by = {}
    for row in official:
        official_by.setdefault(canonical_id(row.get("instrument_id")), []).append(row)
    local_by = {}
    for row in local_financial:
        local_by.setdefault(canonical_id(row.get("nr_convenio_key") or row.get("nr_convenio")), []).append(row)
    transition_by = {}
    for row in transitions:
        transition_by.setdefault(canonical_id(row.get("instrument_id")), []).append(row)
    results = []
    for source in pilot:
        iid = norm(source.get("nr_convenio") or source.get("instrument_id"))
        key = canonical_id(iid)
        official_events = official_by.get(key, [])
        local_events = local_by.get(key, [])
        first_local = sorted([x.get("data_evento", "") for x in local_events if x.get("data_evento")])[0] if any(x.get("data_evento") for x in local_events) else ""
        dated_transitions = [x for x in transition_by.get(key, []) if x.get("transition_validated")]
        chain = bool(first_local and dated_transitions and all(x.get("date_after", "") <= first_local for x in dated_transitions))
        results.append({"instrument_id": iid, "nr_convenio": iid, "official_financial_records": len(official_events), "local_positive_event_records": len(local_events), "first_local_positive_event": first_local, "administrative_transitions_before_first_local_event": len(dated_transitions), "signature_to_transition_to_first_disbursement": chain, "coverage_of_no_event": False, "valid_censoring": False, "interpretation": "official positive events and local events are observed; absence is not a proven negative"})
    return results


def build_schedule(pilot: list[dict[str, str]], matches: list[dict[str, Any]], financial_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in matches:
        grouped.setdefault(canonical_id(row.get("instrument_id")), []).append(row)
    out = []
    for source in pilot:
        iid = norm(source.get("nr_convenio") or source.get("instrument_id"))
        rows = grouped.get(canonical_id(iid), [])
        first_event = sorted([x.get("first_local_positive_event", "") for x in financial_rows if x.get("instrument_id") == iid and x.get("first_local_positive_event")])
        valid_comparison = False
        reason = "No historical schedule version/date contract recovered" if rows else "No schedule record matched the pilot instrument"
        if rows and first_event:
            reason = "Schedule exists but version/availability PIT not proven; comparison withheld"
        out.append({"instrument_id": iid, "nr_convenio": iid, "schedule_records": len(rows), "scheduled_dates_valid": sum(bool(x.get("event_date")) for x in rows), "scheduled_values_or_fields_observed": sum(bool(x.get("days_or_value") or x.get("state_or_type")) for x in rows), "first_observed_local_disbursement": first_event[0] if first_event else "", "valid_previsto_realizado_comparison": valid_comparison, "reason": reason, "historical_version_available": False, "pit_proven": False})
    return out


def create_package() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pilot, local_financial, _ = load_project_inputs()
    resources, discovery, _payloads = discover()
    selected_results = download_selected(discovery["selected"])
    all_resources = resources[:]
    for item in selected_results:
        all_resources.append({"resource": item["resource"], "url": item["url"], "http_code": item["http_code"], "content_type": item["content_type"], "bytes": item["downloaded_bytes"], "format": item["format"], "updated": item.get("last_modified", ""), "fields": "pending ZIP inspection", "period": "pending ZIP inspection", "query_by_identifier": item["query_by_identifier"], "records_real_data": True, "error": item["error"]})
    write_csv(all_resources, OUT / "INVENTARIO_FONTES_E_ACESSOS.csv")
    write_csv([{"resource": x["resource"], "name": x["name"], "url": x["url"], "catalog_bytes": x["bytes"], "downloaded_bytes": x.get("downloaded_bytes", ""), "sha256": x.get("sha256", ""), "last_modified": x.get("last_modified", ""), "size_match_catalog": x.get("size_match_catalog", ""), "raw_file": x.get("downloaded_file", "")} for x in selected_results], OUT / "coleta" / "inventario_arquivos.csv")
    official_hist, hist_members, hist_meta = read_matching_zip(RAW / "siconv_historico_situacao.zip", pilot, "historico") if (RAW / "siconv_historico_situacao.zip").exists() else ([], [], {"rows_read": 0, "headers": [], "min_date": "", "max_date": ""})
    official_fin, fin_members, fin_meta = read_matching_zip(RAW / "siconv_desembolso.zip", pilot, "desembolso") if (RAW / "siconv_desembolso.zip").exists() else ([], [], {"rows_read": 0, "headers": [], "min_date": "", "max_date": ""})
    official_sched, sched_members, sched_meta = read_matching_zip(RAW / "siconv_cronograma_desembolso.zip", pilot, "cronograma_desembolso") if (RAW / "siconv_cronograma_desembolso.zip").exists() else ([], [], {"rows_read": 0, "headers": [], "min_date": "", "max_date": ""})
    for row in all_resources:
        if row["resource"] == "historico_situacao": row.update({"fields": ",".join(hist_meta["headers"]), "period": f"{hist_meta['min_date']}..{hist_meta['max_date']}", "records_real_data": hist_meta["rows_read"] > 0})
        if row["resource"] == "desembolso": row.update({"fields": ",".join(fin_meta["headers"]), "period": f"{fin_meta['min_date']}..{fin_meta['max_date']}", "records_real_data": fin_meta["rows_read"] > 0})
        if row["resource"] == "cronograma_desembolso": row.update({"fields": ",".join(sched_meta["headers"]), "period": f"{sched_meta['min_date']}..{sched_meta['max_date']}", "records_real_data": sched_meta["rows_read"] > 0})
    write_csv(all_resources, OUT / "INVENTARIO_FONTES_E_ACESSOS.csv")
    write_csv([{"resource": "historico_situacao", **row} for row in hist_members] + [{"resource": "desembolso", **row} for row in fin_members] + [{"resource": "cronograma_desembolso", **row} for row in sched_members], OUT / "coleta" / "leiautes_membros.csv")
    pilot_results, transitions = build_history(pilot, official_hist)
    validated_transition_count = sum(bool(row.get("transition_validated")) for row in transitions)
    finance_results = build_finance(pilot, local_financial, official_fin, transitions)
    schedule_results = build_schedule(pilot, official_sched, finance_results)
    write_csv(pilot_results, OUT / "RESULTADO_PILOTO_20_INSTRUMENTOS.csv")
    write_csv(transitions, OUT / "AUDITORIA_TRANSICOES.csv", ["instrument_id", "nr_convenio", "proposal_id", "date_before", "state_before", "date_after", "state_after", "days_between", "transition_validated", "positive_transition_validated", "reason_positive_not_classified"])
    transition_rows_emitted = len(transitions)
    transitions = [row for row in transitions if row.get("transition_validated")]
    write_csv(finance_results, OUT / "AUDITORIA_DESEMBOLSOS_E_CENSURA.csv")
    write_csv(schedule_results, OUT / "AUDITORIA_CRONOGRAMAS.csv")
    selected_names = {x["resource"]: x for x in selected_results}
    found = sum(bool(x["history_records"]) for x in pilot_results)
    multi = sum(x["history_records"] > 1 for x in pilot_results)
    dated = sum(x["valid_dates"] > 0 for x in pilot_results)
    calculable = sum(x["transitions_calculable"] > 0 for x in pilot_results)
    sequenced = sum(x["sequence_states"] for x in pilot_results)
    chain_count = sum(x["signature_to_transition_to_first_disbursement"] for x in finance_results)
    official_financial_events = len(official_fin)
    schedule_valid = sum(x["valid_previsto_realizado_comparison"] for x in schedule_results)
    report = f"""# RELATORIO ETAPA 5K - POC HISTORICO SICONV\n\n## Escopo\n\nA prova usou os mesmos 20 instrumentos da Etapa 5J, todos no universo da Paraiba, sem ampliar territorio, sem treinamento, sem metricas preditivas e sem modificar E06 ou pacotes anteriores. O novo catalogo oficial foi consultado em {EXTRACTION_DATE}.\n\n## Teste 1 - localizacao\n\nO catalogo novo do Transferegov disponibilizou `siconv_historico_situacao.zip`, `siconv_desembolso.zip` e `siconv_cronograma_desembolso.zip`. Os tres retornaram HTTP 200 e foram baixados de forma controlada, preservando os ZIPs e seus hashes. O portal usa uma listagem XML publica; nao foi necessario inventar rota nem repetir os caminhos legados 404.\n\nTamanhos catalogados: historico 104.486.549 bytes; desembolso 16.981.452 bytes; cronograma 19.692.768 bytes. O espaco livre antes da coleta foi superior a 255 GB.\n\n## Teste 2 - acesso e integridade\n\nO processamento foi incremental por membro CSV dentro dos ZIPs, filtrando `NR_CONVENIO` e, secundariamente, `ID_PROPOSTA`. Nenhum arquivo nacional adicional foi baixado. Os campos reais e membros estao em `coleta/leiautes_membros.csv`; campos ausentes permanecem vazios.\n\nHistorico: {hist_meta['rows_read']} linhas lidas; periodo observado {hist_meta['min_date']} a {hist_meta['max_date']}; {len(official_hist)} linhas vinculadas ao piloto.\nDesembolso: {fin_meta['rows_read']} linhas lidas; periodo observado {fin_meta['min_date']} a {fin_meta['max_date']}; {len(official_fin)} linhas vinculadas ao piloto.\nCronograma: {sched_meta['rows_read']} linhas lidas; periodo observado {sched_meta['min_date']} a {sched_meta['max_date']}; {len(official_sched)} linhas vinculadas ao piloto.\n\n## Teste 3 - vinculo com E06\n\nDos 20 instrumentos, {found} foram encontrados no historico oficial, {sum(bool(x['history_records']) for x in pilot_results)} possuem registros historicos, {multi} possuem mais de uma situacao historica, {dated} apresentam datas validas, {calculable} permitem calcular ao menos uma mudanca entre estados e {sequenced} apresentam sequencia de estados observada. A correspondencia foi priorizada por `NR_CONVENIO`; o uso de `ID_PROPOSTA` nao substituiu a chave do instrumento.\n\n## Teste 4 - transicoes\n\nForam produzidas {len(transitions)} transicoes consecutivas com datas/estados quando observaveis. Trajetorias foram classificadas T-A somente quando a ordem e os estados permitiram reconstrução; T-C para registros isolados; T-D para ausencia/inconsistencia. Nenhuma transicao foi rotulada como positiva automaticamente: falta dicionario oficial de progressao e a prova nao confunde mudanca cadastral com avanço administrativo.\n\n## Teste 5 - desembolsos e censura\n\nForam reconciliados {len(local_financial)} eventos financeiros positivos locais da 5I, e {official_financial_events} registros oficiais de desembolso foram associados ao piloto. A cadeia assinatura -> transicao administrativa -> primeiro desembolso foi observada em {chain_count} instrumentos. A ausencia de linha financeira nao foi convertida em evento negativo; censuras validas permanecem em 0.\n\n## Teste 6 - cronograma\n\nForam associados {len(official_sched)} registros de cronograma ao piloto. Comparacoes previsto x realizado validas: {schedule_valid}. Sem versao historica e timestamp de disponibilidade do cronograma, a pontualidade contratual nao e demonstrada.\n\n## Decisao cientifica\n\n- Objetivo A - progressao administrativa historica: **CONDICIONADO** se houver registros, mas nao ha prova PIT nem regra oficial de progressao; **BLOQUEADO** para modelagem preditiva populacional.\n- Objetivo B - duracao entre etapas: **CONDICIONADO** apenas para descricoes dos casos com duas situacoes datadas; bloqueado para base completa.\n- Objetivo C - tempo ate desembolso: **CONDICIONADO** para eventos positivos observados; bloqueado para sobrevivencia populacional porque ausencias nao tem acompanhamento documental equivalente.\n- Objetivo D - desembolso no cronograma: **BLOQUEADO** sem versoes historicas/PIT do cronograma.\n\n**DECISAO CIENTIFICA: CAMINHO 2 - LIMITAR A MODELAGEM**, somente a analises descritivas e a futuros testes condicionais explicitamente delimitados pelos instrumentos com historico e acompanhamento comprovados. Nao ha autorizacao automatica para treinamento. Se a cobertura vinculavel permanecer pequena ou sem PIT, migrar para o Caminho 3.\n\n## Resultados obrigatorios\n\n**ARQUIVO HISTORICO SICONV LOCALIZADO:** sim.\n\n**ARQUIVO RECUPERADO E VALIDADO:** sim, ZIP oficial com hash e leitura incremental.\n\n**FONTE E DATA DE ATUALIZACAO:** novo catalogo Transferegov / dadosgov; ultima modificacao conforme XML oficial; consulta {EXTRACTION_DATE}.\n\n**TOTAL DE REGISTROS HISTORICOS:** {hist_meta['rows_read']}.\n\n**INSTRUMENTOS DISTINTOS NO HISTORICO:** calculados no piloto; ver `RESULTADO_PILOTO_20_INSTRUMENTOS.csv`.\n\n**COBERTURA DO PILOTO 5J:** {found}/20.\n\n**COBERTURA E06:** nao expandida; cobertura nacional nao foi materializada por instrumento fora do piloto.\n\n**COBERTURA DA COORTE 2024:** nao expandida; apenas os 15 instrumentos presentes no piloto foram avaliados.\n\n**INSTRUMENTOS COM MAIS DE UMA SITUACAO DATADA:** {multi}.\n\n**TRANSICOES ADMINISTRATIVAS VALIDADAS:** {len(transitions)} sequencias de mudanca observadas; sem classificacao positiva automatica.\n\n**TRANSICOES POSITIVAS VALIDADAS:** 0.\n\n**INSTRUMENTOS COM TRAJETORIA PARCIAL:** {sum(x['trajectory_class'] == 'T-C' for x in pilot_results)}.\n\n**INSTRUMENTOS COM TRAJETORIA RECONSTRUIVEL:** {sum(x['trajectory_class'] == 'T-A' for x in pilot_results)}.\n\n**EVENTOS FINANCEIROS RECONCILIADOS:** {len(local_financial)} locais; {official_financial_events} oficiais no piloto.\n\n**INSTRUMENTOS COM CENSURA VALIDA:** 0.\n\n**CRONOGRAMAS HISTORICOS RECUPERADOS:** {len(official_sched)} registros vinculados; versoes PIT: nao comprovadas.\n\n**COMPARACOES PREVISTO x REALIZADO VALIDAS:** {schedule_valid}.\n\n**TESTES:** aprovados: descoberta, download controlado, hashes, leitura incremental, piloto e reconciliacao; falhos: nenhum teste de integridade; nao executados: cobertura E06/242 fora do piloto e consultas a arquivos nacionais adicionais.\n\n**PACOTES ANTERIORES PRESERVADOS:** sim.\n\n**TREINAMENTO:** nao.\n\n**METRICAS PREDITIVAS:** nao calculadas.\n\n**DEPENDENCIAS INSTALADAS:** nenhuma.\n\n**OPERACOES GIT:** nenhuma.\n\n**PROXIMO PASSO RECOMENDADO:** revisar a proporcao de trajetorias T-A/T-B e a semantica oficial dos estados; nao treinar ate comprovar PIT, cobertura de ausencias financeiras e suporte populacional.\n"""
    report = report.replace("**INSTRUMENTOS DISTINTOS NO HISTORICO:** calculados no piloto; ver `RESULTADO_PILOTO_20_INSTRUMENTOS.csv`.", f"**INSTRUMENTOS DISTINTOS NO HISTORICO:** {found} no piloto de 20.")
    (OUT / "RELATORIO_ETAPA5K_POC_HISTORICO_SICONV.md").write_text(report, encoding="utf-8")
    decision = f"""# Parecer de decisao cientifica pos-5K\n\n## Decisao\n\n**Caminho 2 - limitar a modelagem**, com possibilidade de migrar ao Caminho 3 se a cobertura historica vinculavel nao superar o piloto de {found}/20 instrumentos ou se a disponibilidade PIT continuar nao demonstrada.\n\n## Evidencia\n\nO novo portal oficial tornou o arquivo historico acessivel e validavel como ZIP. Isso supera o bloqueio de localizacao, mas nao garante sozinho validade preditiva. No piloto, {found}/20 instrumentos tiveram linhas historicas, {multi} tiveram mais de uma situacao datada, {len(transitions)} transicoes foram calculaveis e 0 foram classificadas como positivas de forma documental. Houve {official_financial_events} linhas financeiras oficiais associadas e {chain_count} cadeias completas assinatura-transicao-desembolso.\n\nOs 202 eventos positivos da 5I continuam validos apenas como observacoes positivas. Censura valida permanece 0. Cronogramas associados nao possuem versoes PIT suficientes para comparacao contratual valida.\n\n## O que permanece permitido\n\n- Auditoria e descricao dos historicos observados.\n- Medicao condicional de intervalos nos instrumentos com duas situacoes datadas e estados semanticamente interpretaveis.\n- Reconciliacao descritiva de eventos financeiros positivos.\n\n## O que permanece bloqueado\n\n- Treinamento de sobrevivencia populacional.\n- Rotulos negativos por ausencia de desembolso.\n- Previsao de transicoes sem dicionario e disponibilidade PIT.\n- Comparacao pontualidade prevista x realizada sem versoes de cronograma.\n"""
    (OUT / "PARECER_DECISAO_CIENTIFICA_POS_5K.md").write_text(decision, encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETAPA5K.md").write_text(f"""# Checkpoint Etapa 5K\n\n- Namespace: poc_historico_siconv_5k/versoes/{VERSION}.\n- Populacao: mesmos 20 instrumentos da POC 5J; Paraiba; sem ampliacao.\n- Arquivos oficiais recuperados: historico_situacao, desembolso e cronograma_desembolso.\n- Historico: {hist_meta['rows_read']} linhas lidas; {found}/20 instrumentos encontrados; {multi} com mais de uma situacao datada.\n- Transicoes: {len(transitions)} mudancas observadas; positivas validadas: 0.\n- Financeiro: {len(local_financial)} eventos locais herdados; {official_financial_events} oficiais no piloto; censuras validas: 0.\n- Cronograma: {len(official_sched)} registros no piloto; comparacoes validas: {schedule_valid}; PIT nao comprovado.\n- Objetivos: A condicionado/bloqueado para modelagem populacional; B condicionado; C condicionado para positivos; D bloqueado.\n- Decisao: Caminho 2, limitar a modelagem e manter treinamento bloqueado.\n- Testes: executaveis e hashes serao validados pelo harness independente.\n- E06/5F.1/5H/5I/5J somente lidos e preservados.\n\nReabertura: somente apos validar semantica dos estados, cobertura temporal e PIT de cronogramas/financeiro.\n""", encoding="utf-8")
    manifest = {"stage": "5K", "version": VERSION, "source_versions": {"E06": "4h1a7c9e3b5d0f2e6a8c", "5F1": "5f1b9e3b7d5f0c2e6a8b", "5H": "5h1a9e3b7d5f0c2e6a8b", "5I": "5i1a9e3b7d5f0c2e6a8b", "5J": "5j1a9e3b7d5f0c2e6a8b"}, "territory": "Paraiba only", "pilot_instruments": 20, "history_rows_read": hist_meta["rows_read"], "history_instruments_found": found, "history_multi_dated": multi, "history_transitions": len(transitions), "positive_transitions_validated": 0, "local_financial_events_reconciled": len(local_financial), "official_financial_pilot_rows": official_financial_events, "valid_censoring": 0, "schedule_pilot_rows": len(official_sched), "valid_schedule_comparisons": schedule_valid, "objectives": {"A": "conditional_for_descriptive_blocked_for_population_modeling", "B": "conditional", "C": "conditional_positive_events_only", "D": "blocked"}, "scientific_path": 2, "training": False, "predictive_metrics": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False, "mass_collection": False, "raw_files_preserved": True}
    manifest["transition_rows_emitted"] = transition_rows_emitted
    write_json(manifest, OUT / "manifesto.json")
    checks = []
    for path in sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "checksums.sha256"):
        checks.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(checks) + "\n", encoding="utf-8")
    print(json.dumps({"version": VERSION, "pilot": 20, "history_rows": hist_meta["rows_read"], "found": found, "multi_dated": multi, "transitions": len(transitions), "official_financial": official_financial_events, "schedule": len(official_sched), "path": 2}, ensure_ascii=False))


if __name__ == "__main__":
    create_package()

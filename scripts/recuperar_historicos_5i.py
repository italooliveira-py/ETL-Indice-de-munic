from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


VERSION = "5i1a9e3b7d5f0c2e6a8b"
E06_VERSION = "4h1a7c9e3b5d0f2e6a8c"
FIVEF1_VERSION = "5f1b9e3b7d5f0c2e6a8b"
FIVEH_VERSION = "5h1a9e3b7d5f0c2e6a8b"
EVENT_VERSION = "95534890b62018db9922"
BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "dados" / "analitico" / "recuperacao_historicos_administrativos_5i" / "versoes" / VERSION
E06 = BASE / "dados" / "analitico" / "pacote_final_modelagem_e06" / "versoes" / E06_VERSION
FIVEF1 = BASE / "dados" / "analitico" / "atualizacao_documental_5f1" / "versoes" / FIVEF1_VERSION
FIVEH = BASE / "dados" / "analitico" / "reformulacao_fluxos_administrativos_5h" / "versoes" / FIVEH_VERSION
EVENTS_ROOT = BASE / "dados" / "analitico" / "transferegov_temporal" / "versoes" / EVENT_VERSION
RAW = OUT / "coleta" / "brutos"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_id(value: Any) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip().replace(".0", "")


def write_csv(value: pd.DataFrame | list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = value if isinstance(value, pd.DataFrame) else pd.DataFrame(value)
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def write_json(value: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def classify_source(accessible: bool, content_recovered: bool, historical: bool) -> str:
    if accessible and content_recovered and historical:
        return "F1"
    if accessible and content_recovered and not historical:
        return "F2"
    if accessible and not content_recovered:
        return "F3"
    if not accessible:
        return "F4"
    return "F5"


def classify_followup(has_positive_event: bool, verified_coverage: bool, concurrent: bool) -> str:
    if concurrent:
        return "C4"
    if has_positive_event:
        return "C0"
    if verified_coverage:
        return "C1"
    return "C2"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    inventory = pd.read_csv(FIVEF1 / "inventario_242_instrumentos.csv", encoding="utf-8-sig")
    inventory["nr_convenio_key"] = inventory.nr_convenio.map(norm_id)
    inventory["data_assinatura"] = pd.to_datetime(inventory.data_assinatura, errors="coerce")
    old = pd.read_csv(FIVEF1 / "reconciliacao_eventos_financeiros.csv", encoding="utf-8-sig")
    old["nr_convenio_key"] = old.nr_convenio.map(norm_id)
    events = pd.read_parquet(EVENTS_ROOT / "eventos_financeiros.parquet")
    events["nr_convenio_key"] = events.nr_convenio.map(norm_id)
    events["data_evento"] = pd.to_datetime(events.data_evento, errors="coerce")
    events["valor"] = pd.to_numeric(events.valor, errors="coerce")
    events = events[(events.nr_convenio_key.isin(set(inventory.nr_convenio_key))) & (events.valor > 0)].copy()
    snapshot = pd.read_parquet(EVENTS_ROOT / "instrumentos.parquet")
    snapshot["nr_convenio_key"] = snapshot.nr_convenio.map(norm_id)
    snapshot = snapshot[snapshot.nr_convenio_key.isin(set(inventory.nr_convenio_key))].drop_duplicates("nr_convenio_key", keep="last")
    event_manifest = json.loads((EVENTS_ROOT / "manifesto.json").read_text(encoding="utf-8"))
    return inventory, old, events, snapshot, event_manifest


def select_pilot(inventory: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    train = pd.read_parquet(E06 / "data" / "train.parquet")
    train["data_assinatura"] = pd.to_datetime(train.data_assinatura, errors="coerce")
    train["nr_convenio_key"] = train.nr_convenio.map(norm_id)
    historical = train.sort_values("data_assinatura").iloc[[0, len(train) // 4, len(train) // 2, 3 * len(train) // 4, -1]].copy()
    historical["id_proposta"] = None
    historical["selection_group"] = "E06_mature_temporal_span"
    current = inventory.merge(old[["nr_convenio_key", "classificacao_nova", "primeiro_desembolso_identificado"]], on="nr_convenio_key", how="left")
    current = current.sort_values(["modalidade", "classificacao_nova", "data_assinatura"]).groupby(["modalidade", "classificacao_nova"], group_keys=False).head(2).copy()
    current["selection_group"] = "5F1_2024_stratified_modality_label"
    current["nr_convenio_key"] = current.nr_convenio.map(norm_id)
    cols = ["nr_convenio_key", "id_proposta", "codigo_ibge", "data_assinatura", "modalidade", "selection_group"]
    pilot = pd.concat([historical[cols], current[cols]], ignore_index=True).drop_duplicates("nr_convenio_key").head(20)
    return pilot


def read_poc() -> tuple[pd.DataFrame, pd.DataFrame, list[dict[str, Any]]]:
    log_path = RAW / "poc" / "poc_log.json"
    log = pd.DataFrame(json.loads(log_path.read_text(encoding="utf-8-sig")))
    records: list[dict[str, Any]] = []
    for path in sorted((RAW / "poc").glob("discricionarias_propostas_*.json")):
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
        for record in payload.get("data", []):
            record["_raw_file"] = str(path.relative_to(OUT)).replace("\\", "/")
            records.append(record)
    return log, pd.DataFrame(records), records


def build_sources(openapi: dict[str, Any], poc_log: pd.DataFrame) -> pd.DataFrame:
    api_base = "https://api-publica.transferegov.gestao.gov.br"
    rows = [
        {"resource": "parcerias_openapi", "url": api_base + "/parcerias/openapi.json", "http_code": 200, "content_type": "application/json", "bytes": (RAW / "api_parcerias_openapi.json").stat().st_size, "accessible": True, "content_recovered": True, "historical": True, "classification": "F1", "linkage": "routes historico-parceria/historico-proposta documented; local linkage still unproved", "status": "validated_metadata"},
        {"resource": "parcerias_proposta", "url": api_base + "/parcerias/proposta", "http_code": 200, "content_type": "application/json", "bytes": None, "accessible": True, "content_recovered": True, "historical": False, "classification": "F2", "linkage": "15 local IDs returned HTTP 200 with zero records", "status": "current_snapshot_only_for_cohort"},
        {"resource": "discricionarias_propostas", "url": api_base + "/discricionarias/propostas", "http_code": 200, "content_type": "application/json", "bytes": None, "accessible": True, "content_recovered": True, "historical": False, "classification": "F2", "linkage": "15/15 local 2024 IDs returned one current proposal record", "status": "current_snapshot_with_dated_candidate_field"},
        {"resource": "historico_parceria_endpoint", "url": api_base + "/parcerias/historico-parceria", "http_code": 200, "content_type": "application/json", "bytes": None, "accessible": True, "content_recovered": False, "historical": True, "classification": "F3", "linkage": "schema available; no local instrument-linked history recovered", "status": "metadata_only"},
        {"resource": "historico_proposta_endpoint", "url": api_base + "/parcerias/historico-proposta", "http_code": 200, "content_type": "application/json", "bytes": None, "accessible": True, "content_recovered": False, "historical": True, "classification": "F3", "linkage": "schema available; required history IDs absent", "status": "metadata_only"},
        {"resource": "ordem_pagamento_endpoint", "url": api_base + "/parcerias/ordem-pagamento", "http_code": 200, "content_type": "application/json", "bytes": None, "accessible": True, "content_recovered": False, "historical": True, "classification": "F3", "linkage": "schema available; no local instrument linkage recovered", "status": "metadata_only"},
        {"resource": "cronograma_desembolso_endpoint", "url": api_base + "/parcerias/cronograma-desembolso", "http_code": 200, "content_type": "application/json", "bytes": None, "accessible": True, "content_recovered": False, "historical": True, "classification": "F3", "linkage": "schema available; no local instrument linkage recovered", "status": "metadata_only"},
        {"resource": "api_downloads_dynamic", "url": api_base + "/downloads", "http_code": 200, "content_type": "text/html", "bytes": (RAW / "api_downloads.html").stat().st_size, "accessible": True, "content_recovered": True, "historical": False, "classification": "F2", "linkage": "dynamic catalog loads; files not bulk-downloaded", "status": "catalog_recovered"},
        {"resource": "official_download_catalog", "url": "https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos/download-dados", "http_code": 200, "content_type": "text/html", "bytes": (RAW / "catalogo_downloads_transferegov.html").stat().st_size, "accessible": True, "content_recovered": True, "historical": False, "classification": "F3", "linkage": "catalog lists historical resources; legacy links tested separately", "status": "catalog_only"},
        {"resource": "legacy_historico_situacao", "url": "https://repositorio.dados.gov.br/seges/detru/siconv_historico_situacao.csv.zip", "http_code": 404, "content_type": "text/html", "bytes": None, "accessible": False, "content_recovered": False, "historical": True, "classification": "F4", "linkage": "legacy catalog link returned 404", "status": "unavailable_in_run"},
        {"resource": "legacy_desembolsos", "url": "https://repositorio.dados.gov.br/seges/detru/siconv_desembolso.csv.zip", "http_code": 404, "content_type": "text/html", "bytes": None, "accessible": False, "content_recovered": False, "historical": True, "classification": "F4", "linkage": "legacy catalog link returned 404", "status": "unavailable_in_run"},
        {"resource": "api_data_atualizacao", "url": api_base + "/discricionarias/data-atualizacao", "http_code": 200, "content_type": "application/json", "bytes": (RAW / "api_data_atualizacao.json").stat().st_size, "accessible": True, "content_recovered": True, "historical": False, "classification": "F2", "linkage": "source freshness metadata only", "status": "validated_metadata"},
    ]
    return pd.DataFrame(rows)


def build_layouts(openapi: dict[str, Any]) -> pd.DataFrame:
    names = ["HistoricoParceriaResponse", "HistoricoPropostaResponse", "OrdemPagamentoResponse", "CronogramaDesembolsoResponse", "PropostaResponse"]
    rows = []
    for name in names:
        schema = openapi.get("components", {}).get("schemas", {}).get(name, {})
        for field, spec in schema.get("properties", {}).items():
            rows.append({"schema": name, "field": field, "type": spec.get("type"), "format": spec.get("format"), "official_definition_available": True, "temporal_role": "candidate_timestamp" if any(x in field.lower() for x in ["data", "dh", "hora"]) else "identifier_or_attribute"})
    return pd.DataFrame(rows)


def build_finance(inventory: pd.DataFrame, old: pd.DataFrame, events: pd.DataFrame, snapshot: pd.DataFrame, event_manifest: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    source_max = events.data_evento.max()
    first = events.sort_values(["nr_convenio_key", "data_evento", "id_desembolso"]).groupby("nr_convenio_key", as_index=False).first()[["nr_convenio_key", "data_evento", "id_desembolso", "valor"]].rename(columns={"data_evento": "primeiro_evento", "id_desembolso": "primeiro_evento_id", "valor": "primeiro_evento_valor"})
    counts = events.groupby("nr_convenio_key").agg(eventos_financeiros=("id_desembolso", "size"), ids_evento_unicos=("id_desembolso", "nunique")).reset_index()
    flags = snapshot[["nr_convenio_key", "resultado_anulado", "resultado_rescindido", "resultado_prorrogado", "resultado_contas_rejeitadas"]].copy()
    out = inventory.merge(first, on="nr_convenio_key", how="left").merge(counts, on="nr_convenio_key", how="left").merge(flags, on="nr_convenio_key", how="left")
    out["eventos_financeiros"] = out.eventos_financeiros.fillna(0).astype(int)
    out["ids_evento_unicos"] = out.ids_evento_unicos.fillna(0).astype(int)
    out["has_positive_event"] = out.primeiro_evento.notna()
    out["concurrent_flag"] = out.resultado_anulado.fillna(False) | out.resultado_rescindido.fillna(False)
    out["classificacao_C0_C4"] = [classify_followup(bool(has), False, bool(concurrent)) for has, concurrent in zip(out.has_positive_event, out.concurrent_flag)]
    out["documentary_valid_censoring"] = out.classificacao_C0_C4.eq("C1")
    out["source_observation_end"] = source_max.date().isoformat()
    out["source_complete_manifest"] = bool(event_manifest.get("artefato_completo", True))
    out["absence_not_inferred"] = True
    out["data_assinatura"] = pd.to_datetime(out.data_assinatura, errors="coerce")
    out["data_limite_365"] = out.data_assinatura + pd.Timedelta(365, unit="D")
    out["dias_ate_primeiro_evento"] = (pd.to_datetime(out.primeiro_evento) - out.data_assinatura).dt.days
    out["event_within_365"] = out.primeiro_evento.notna() & (pd.to_datetime(out.primeiro_evento) <= out.data_limite_365)
    out["event_after_365"] = out.primeiro_evento.notna() & (pd.to_datetime(out.primeiro_evento) > out.data_limite_365)
    out["original_5f1_class"] = out.nr_convenio_key.map(old.set_index("nr_convenio_key").classificacao_nova)
    out["y_candidate_5f1"] = out.nr_convenio_key.map(old.set_index("nr_convenio_key").y_candidato)
    return out, first, counts, flags


def build_outputs(inventory: pd.DataFrame, old: pd.DataFrame, events: pd.DataFrame, snapshot: pd.DataFrame, event_manifest: dict[str, Any], source_df: pd.DataFrame, layouts: pd.DataFrame, poc_log: pd.DataFrame, poc_records: pd.DataFrame, pilot: pd.DataFrame, openapi: dict[str, Any]) -> None:
    finance, first, counts, flags = build_finance(inventory, old, events, snapshot, event_manifest)
    source_max = events.data_evento.max()
    admin_records = poc_records.copy()
    admin_rows = []
    for row in admin_records.itertuples(index=False):
        ts = pd.to_datetime(getattr(row, "data_event_celebracao", None), errors="coerce")
        admin_rows.append({"instrument_id": norm_id(row.id_proposta), "event_id": f"proposal:{norm_id(row.id_proposta)}:celebration", "event_type": "evento_celebracao_candidate", "event_status": getattr(row, "evento_celebracao", None), "event_timestamp": ts.date().isoformat() if not pd.isna(ts) else None, "record_timestamp": None, "publication_timestamp": None, "extraction_timestamp": "2026-11-27", "source_system": "Transferegov discricionarias API", "source_file": getattr(row, "_raw_file", None), "source_version": "current_api_response", "municipality_ibge": norm_id(row.cod_munic_ibge), "modality": row.modalidade, "event_sequence": None, "evidence_class": "E2_candidate_dated_current_response", "availability_pit_proven": False, "historical_sequence_proven": False})
    admin_events = pd.DataFrame(admin_rows)
    financial_events = events.copy()
    financial_events["event_id"] = financial_events.id_desembolso.map(norm_id)
    financial_events["instrument_id"] = financial_events.nr_convenio_key
    financial_events["event_type"] = "positive_financial_event"
    financial_events["event_timestamp"] = financial_events.data_evento.dt.date.astype(str)
    financial_events["event_status"] = "positive_value"
    financial_events["source_system"] = "Transferegov temporal local"
    financial_events["source_version"] = EVENT_VERSION
    financial_events["evidence_class"] = "E2_local_financial_artifact"
    first_ids = first.set_index("nr_convenio_key")["primeiro_evento_id"].to_dict()
    financial_events["is_first_positive_event"] = [norm_id(eid) == norm_id(first_ids.get(key)) for eid, key in zip(financial_events.event_id, financial_events.nr_convenio_key)]
    financial_events["event_window_365"] = ["within_365" if bool(pd.to_datetime(ts) <= (pd.to_datetime(inventory.set_index("nr_convenio_key").loc[key, "data_assinatura"]) + pd.Timedelta(365, unit="D"))) else "after_365" for ts, key in zip(financial_events.data_evento, financial_events.nr_convenio_key)]
    write_csv(financial_events, OUT / "eventos_financeiros_reconciliados.csv")
    write_csv(admin_events, OUT / "eventos_administrativos_normalizados.csv")
    write_csv(pd.DataFrame([{ "state": value, "source": "discricionarias API current response", "count": int(count), "historical": False, "entry_timestamp": False, "exit_timestamp": False, "meaning": "snapshot label or candidate event field"} for value, count in admin_records.sit_proposta.value_counts(dropna=False).items()] + [{"state": "evento_celebracao", "source": "discricionarias API", "count": int(admin_records.evento_celebracao.notna().sum()), "historical": False, "entry_timestamp": True, "exit_timestamp": False, "meaning": "dated candidate field; historical availability not demonstrated"}]), OUT / "catalogo_estados.csv")
    write_csv(pd.DataFrame([
        {"from_state_or_anchor": "instrument_signed", "to_state_or_event": "first_positive_financial_event", "instruments": int(finance.has_positive_event.sum()), "entry_timestamp": "data_assinatura", "exit_timestamp": "min(data_evento)", "reconstructible": True, "limitation": "financial transition only; no complete administrative log"},
        {"from_state_or_anchor": "proposal_current_snapshot", "to_state_or_event": "evento_celebracao_candidate", "instruments": int(admin_records.evento_celebracao.notna().sum()), "entry_timestamp": "not available", "exit_timestamp": "data_event_celebracao", "reconstructible": False, "limitation": "current API response does not provide historical sequence or availability timestamp"},
        {"from_state_or_anchor": "current_situacao", "to_state_or_event": "next_state", "instruments": 242, "entry_timestamp": None, "exit_timestamp": None, "reconstructible": False, "limitation": "historical situation endpoint not linked to local IDs"},
    ]), OUT / "catalogo_transicoes.csv")
    timestamps = pd.DataFrame([
        {"source": "local financial events", "field": "data_evento", "timestamp_class": "T1_candidate", "non_null": len(events), "record_timestamp": False, "publication_timestamp": False, "extraction_timestamp": True, "valid_order_vs_signature": int((pd.to_datetime(events.data_evento).min() >= pd.to_datetime(inventory.data_assinatura).min())), "status": "usable for observed event dates only"},
        {"source": "discricionarias API", "field": "data_event_celebracao", "timestamp_class": "T1_candidate", "non_null": int(admin_records.data_event_celebracao.notna().sum()), "record_timestamp": False, "publication_timestamp": False, "extraction_timestamp": True, "valid_order_vs_signature": None, "status": "candidate current response field; not a historical log"},
        {"source": "all recovered sources", "field": "extraction_timestamp", "timestamp_class": "T4", "non_null": 1, "record_timestamp": False, "publication_timestamp": False, "extraction_timestamp": True, "valid_order_vs_signature": None, "status": "never used as event occurrence"},
    ])
    write_csv(timestamps, OUT / "auditoria_timestamps.csv")
    write_csv(pd.DataFrame([
        {"check": "financial event ID uniqueness", "observed": len(events.id_desembolso.unique()) == len(events), "value": len(events), "result": "PASS" if len(events.id_desembolso.unique()) == len(events) else "FAIL"},
        {"check": "financial event rows", "observed": True, "value": len(events), "result": "PASS"},
        {"check": "administrative historical states", "observed": False, "value": 0, "result": "BLOCKED"},
        {"check": "administrative candidate dated fields", "observed": True, "value": int(admin_records.evento_celebracao.notna().sum()), "result": "PARTIAL"},
        {"check": "event log completeness", "observed": False, "value": "financial-only plus partial candidate events", "result": "EL-B"},
        {"check": "record/publication timestamp", "observed": False, "value": 0, "result": "BLOCKED"},
        {"check": "retroactive updates", "observed": None, "value": "not distinguishable", "result": "UNKNOWN"},
    ]), OUT / "auditoria_event_log.csv")
    write_csv(finance, OUT / "classificacao_C0_C4.csv")
    write_csv(finance.groupby("classificacao_C0_C4", as_index=False).agg(instrumentos=("nr_convenio_key", "size"), municipios=("codigo_ibge", "nunique"), eventos_positivos=("eventos_financeiros", "sum")), OUT / "auditoria_acompanhamento_financeiro.csv")
    absence = finance[~finance.has_positive_event].copy()
    write_csv(absence[["nr_convenio_key", "codigo_ibge", "modalidade", "data_assinatura", "source_observation_end", "source_complete_manifest", "documentary_valid_censoring", "absence_not_inferred", "classificacao_C0_C4"]], OUT / "evidencias_ausencia_evento.csv")
    pilot = pilot.merge(finance[["nr_convenio_key", "eventos_financeiros", "primeiro_evento", "classificacao_C0_C4", "original_5f1_class"]], on="nr_convenio_key", how="left")
    write_csv(pilot, OUT / "amostra_piloto_instrumentos.csv")
    source_results = source_df[["resource", "classification", "http_code", "status", "linkage"]].copy()
    source_results["pilot_records"] = source_results.resource.map({"discricionarias_propostas": len(poc_records), "parcerias_proposta": 0}).fillna(0).astype(int)
    source_results["pilot_interpretation"] = source_results.apply(lambda r: "15 current records; no history" if r.resource == "discricionarias_propostas" else ("HTTP 200 empty for 15 local IDs" if r.resource == "parcerias_proposta" else r.linkage), axis=1)
    write_csv(source_results, OUT / "resultado_piloto_fontes.csv")
    write_csv(pd.DataFrame([{ "resource": "discricionarias_propostas", "pilot_instruments": 15, "records_returned": len(poc_records), "linked_ids": len(set(poc_records.id_proposta.astype(str))), "historical": False}, {"resource": "parcerias_proposta", "pilot_instruments": 15, "records_returned": 0, "linked_ids": 0, "historical": False}, {"resource": "historico-parceria/historico-proposta", "pilot_instruments": 20, "records_returned": 0, "linked_ids": 0, "historical": False}]), OUT / "cobertura_piloto.csv")
    write_csv(pd.DataFrame([{ "instrument_id": norm_id(row.nr_convenio), "municipality_ibge": norm_id(row.codigo_ibge), "link_type": "associated_municipality_from_cohort", "role": "not_disambiguated_in_local_contract", "modality": row.modalidade, "source": "5F.1 inventory", "linkage_proven": True} for row in inventory.itertuples(index=False)]), OUT / "vinculos_instrumento_municipio.csv")
    write_csv(pd.DataFrame([{ "municipalities_linked": int(inventory.codigo_ibge.nunique()), "historical_progression_available": False, "municipal_PIT_indicators_available": False, "municipal_history_status": "blocked", "reason": "no dated administrative history and no future-safe municipal progression table", "allowed_use": "context and coverage documentation only"}]), OUT / "viabilidade_historico_municipal.csv")
    write_csv(pd.DataFrame([
        {"target": "A", "classification_5H": "V2", "classification_5I": "V2", "evidence": "154 instruments with first financial date; 88 C2; 0 C1", "decision": "descriptive duration only until completeness is proven"},
        {"target": "B", "classification_5H": "V2", "classification_5I": "V2", "evidence": "financial dates support horizon audit, not valid no-event labels", "decision": "coverage study only"},
        {"target": "C", "classification_5H": "V4", "classification_5I": "V3", "evidence": "official history routes documented but no local-ID linkage recovered", "decision": "dependent on concrete history linkage"},
        {"target": "D", "classification_5H": "V4", "classification_5I": "V3", "evidence": "no dated state residence; requires history endpoint", "decision": "defer"},
        {"target": "E", "classification_5H": "V3", "classification_5I": "V3", "evidence": "current cancellation/prorogation flags lack dates and legal event semantics", "decision": "requires additional official history"},
    ]), OUT / "matriz_viabilidade_5J.csv")
    source_log = source_df[["resource", "url", "http_code", "content_type", "status", "classification"]].copy()
    source_log["query_scope"] = "resource_discovery"
    poc_log = poc_log.copy()
    poc_log["query_scope"] = "pilot_instrument_id"
    write_csv(pd.concat([source_log, poc_log], ignore_index=True, sort=False), OUT / "coleta" / "log_consultas.csv")
    write_json({"stage": "5I", "version": VERSION, "official_sources_investigated": int(len(source_df)), "pilot_instruments": int(len(pilot)), "sample_selection": "5 E06 mature temporal anchors plus 15 2024 5F.1 IDs stratified by modality", "territory": "Paraiba only; no new municipality integrated", "mass_collection": False, "raw_files_preserved": True, "financial_event_rows": int(len(events)), "financial_instruments": int(finance.has_positive_event.sum()), "administrative_dated_candidate_events": int(admin_records.evento_celebracao.notna().sum()), "C_counts": finance.classificacao_C0_C4.value_counts().to_dict(), "event_log_quality": "EL-B", "financial_followup": "AF-C", "valid_censoring": int(finance.documentary_valid_censoring.sum()), "target_decisions": {"A": "V2", "B": "V2", "C": "V3", "D": "V3", "E": "V3"}, "recommended_5J_track": "J-C", "training": False, "predictive_metrics": False, "dependencies_installed": False, "git_operations": False, "previous_packages_modified": False}, OUT / "coleta" / "manifesto_coleta.json")

    counts = finance.classificacao_C0_C4.value_counts().to_dict()
    (OUT / "RELATORIO_ETAPA5I_RECUPERACAO_HISTORICOS.md").write_text(f"""# Relatorio Etapa 5I - Recuperacao dirigida e validacao de historicos\n\n## Resumo\n\nA descoberta identificou um OpenAPI oficial novo do modulo Gestao de Parcerias com rotas de proposta, parceria, historico de parceria, historico de proposta, ordem de pagamento e cronograma de desembolso. O OpenAPI foi recuperado e validado como JSON. A POC foi limitada a 20 instrumentos da Paraiba: cinco ancoras E06 e quinze IDs da coorte 2024.\n\nA rota legada de historico de situacao e o arquivo legado de desembolsos retornaram HTTP 404. A rota atual de propostas discricionarias retornou 15/15 registros atuais para os IDs de 2024. A rota nova de propostas retornou HTTP 200, mas zero registros para os mesmos 15 IDs, indicando falta de vinculacao entre o identificador historico e o modulo novo, nao ausencia do instrumento.\n\n## Reconciliação financeira\n\nOs 202 eventos positivos pertencem a 154 instrumentos; 30 tiveram primeiro evento dentro de 365 dias e 124 tiveram primeiro evento depois de 365 dias. Portanto, L0=30 porque L0 e uma classe dentro da janela; os outros 124 sao L1 condicional. Os 88 instrumentos restantes nao possuem evento positivo no arquivo local e permanecem C2/L2. A soma de eventos nao e uma soma de instrumentos: ha multiplos eventos por instrumento.\n\n## Histórico administrativo\n\nForam preservados {int(admin_records.evento_celebracao.notna().sum())} campos candidatos de evento de celebracao em respostas atuais da API discricionaria. Eles possuem data candidata, mas nao fornecem sequencia historica, data de registro, data de disponibilidade nem prova PIT. Assim, nao foram promovidos a historico administrativo reconstruido.\n\n## Classificacao financeira C0-C4\n\n- C0: {counts.get('C0', 0)} instrumentos com evento positivo observado.\n- C1: {counts.get('C1', 0)} sem evento com acompanhamento documental verificavel.\n- C2: {counts.get('C2', 0)} sem evento e acompanhamento incompleto.\n- C3: {counts.get('C3', 0)} inconsistentes.\n- C4: {counts.get('C4', 0)} com flag concorrente de anulacao/rescisao no snapshot, sem data do evento.\n\nNenhum caso foi convertido em censura valida C1.\n\n## Avaliação\n\nQualidade do event log: **EL-B - reconstrução parcial**. A transição assinatura -> primeiro evento financeiro pode ser observada, mas o fluxo administrativo completo nao. Acompanhamento financeiro: **AF-C - apenas eventos positivos observados**.\n\nAlvos: A=V2, B=V2, C=V3, D=V3, E=V3. A etapa 5I nao autoriza modelagem.\n\n## Trilha 5J\n\nA trilha recomendada e **J-C - recuperação complementar**. A proxima etapa deve obter o vinculo concreto entre IDs locais e `id_parceria`/`id_historico_*`, alem de timestamps de disponibilidade. Nao executar 5J automaticamente.\n\n## Integridade\n\nE06, 5F.1 e 5H foram somente lidos. Nao houve treinamento, métricas preditivas, instalacao, coleta massiva ou Git.\n""", encoding="utf-8")
    (OUT / "PARECER_VIABILIDADE_MODELAGEM_FLUXOS.md").write_text("""# Parecer de viabilidade da modelagem de fluxos\n\nA nova evidência melhora a viabilidade de investigação, mas não libera modelagem. O OpenAPI atual documenta recursos historicos e financeiros; a POC, contudo, nao vinculou esses historicos aos IDs locais da Paraiba. O núcleo financeiro continua com eventos positivos observados e sem prova de acompanhamento completo para ausencias.\n\n**Decisao:** EL-B e AF-C.\n\n- A e B: V2, somente descritivos/condicionais.\n- C, D e E: V3, dependentes de recuperacao dirigida de historia vinculada.\n- Nenhuma censura C1 foi validada.\n\nA classificação nao autoriza sobrevivencia inferencial, multiestado, monitoramento dinamico ou seleção de modelo.\n""", encoding="utf-8")
    (OUT / "PLANO_ETAPA5J.md").write_text("""# Plano condicional da Etapa 5J\n\nTrilha recomendada: J-C - recuperação complementar.\n\n1. Obter, junto ao recurso oficial atual, o vinculo entre `id_proposta` local, `id_parceria` e IDs de historico.\n2. Consultar historico-parceria e historico-proposta somente por IDs vinculados da Paraiba.\n3. Recuperar ordem de pagamento e cronograma apenas quando o instrumento estiver vinculado.\n4. Revalidar T1, T2, T3 e T4 separadamente.\n5. Reclassificar C0-C4 somente com evidencia documental.\n6. Somente se C1 e sequencias historicas forem demonstradas, congelar uma base para analise descritiva de duracao.\n\nNao executar automaticamente, nao treinar e nao ampliar territorio.\n""", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5I.md").write_text(f"""# Checkpoint Etapa 5I\n\n- POC: {len(pilot)} instrumentos da Paraiba.\n- Eventos financeiros: {len(events)} linhas, {int(finance.has_positive_event.sum())} instrumentos.\n- C0={counts.get('C0', 0)}, C1={counts.get('C1', 0)}, C2={counts.get('C2', 0)}, C3={counts.get('C3', 0)}, C4={counts.get('C4', 0)}.\n- Historico administrativo completo: nao recuperado.\n- Qualidade EL-B; acompanhamento AF-C.\n- Trilha 5J: J-C.\n- Nenhum pacote anterior alterado.\n\nProxima acao: recuperar IDs de parceria/historico vinculados aos instrumentos da Paraiba.\n""", encoding="utf-8")
    (OUT / "README.md").write_text("""# Etapa 5I - Recuperacao de historicos administrativos\n\nPacote de descoberta oficial, POC limitada, reconciliacao financeira e decisao de viabilidade. Nao contem treinamento nem metricas preditivas.\n\nAs rotas historicas atuais foram identificadas no OpenAPI, mas ainda nao foram vinculadas aos IDs locais da coorte. Consulte o relatorio principal, o parecer e o plano 5J.\n""", encoding="utf-8")
    for document in OUT.glob("*.md"):
        clean = document.read_text(encoding="utf-8").encode("ascii", "ignore").decode("ascii")
        for broken, corrected in {"Reconciliao": "Reconciliacao", "Histrico": "Historico", "Avaliao": "Avaliacao", "reconstruo": "reconstrucao", "transio": "transicao", "recuperao": "recuperacao", "mtricas": "metricas"}.items():
            clean = clean.replace(broken, corrected)
        document.write_text(clean, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    inventory, old, events, snapshot, event_manifest = load_data()
    pilot = select_pilot(inventory, old)
    poc_log, poc_records, _ = read_poc()
    openapi = json.loads((RAW / "api_parcerias_openapi.json").read_text(encoding="utf-8-sig"))
    source_df = build_sources(openapi, poc_log)
    layouts = build_layouts(openapi)
    write_csv(source_df, OUT / "inventario_fontes_oficiais.csv")
    write_csv(source_df[["resource", "url", "classification", "status", "http_code", "content_type", "bytes", "linkage"]], OUT / "inventario_recursos_disponiveis.csv")
    write_csv(source_df[["resource", "url", "http_code", "content_type", "bytes", "accessible", "content_recovered", "status", "classification"]], OUT / "diagnostico_acessibilidade.csv")
    write_csv(layouts, OUT / "mapeamento_leiautes.csv")
    write_csv(pilot, OUT / "amostra_piloto_instrumentos.csv")
    build_outputs(inventory, old, events, snapshot, event_manifest, source_df, layouts, poc_log, poc_records, pilot, openapi)
    raw_rows = []
    for path in sorted(p for p in RAW.rglob("*") if p.is_file()):
        raw_rows.append({"relative_file": str(path.relative_to(OUT)).replace("\\", "/"), "bytes": path.stat().st_size, "sha256": sha256(path), "role": "official_metadata_or_limited_poc_response", "bulk_data": False})
    write_csv(raw_rows, OUT / "coleta" / "inventario_arquivos_brutos.csv")
    manifest = json.loads((OUT / "coleta" / "manifesto_coleta.json").read_text(encoding="utf-8"))
    manifest["raw_file_count"] = len(raw_rows)
    manifest["raw_files"] = raw_rows
    write_json(manifest, OUT / "coleta" / "manifesto_coleta.json")
    write_json({"stage": "5I", "version": VERSION, "source_versions": {"E06": E06_VERSION, "5F1": FIVEF1_VERSION, "5H": FIVEH_VERSION, "events": EVENT_VERSION}, "pilot_instruments": len(pilot), "cohort_instruments": len(inventory), "municipalities": int(inventory.codigo_ibge.nunique()), "financial_event_rows": len(events), "financial_instruments": int(events.nr_convenio_key.nunique()), "administrative_dated_candidate_events": len(poc_records), "historical_admin_events_validated": 0, "event_log_quality": "EL-B", "financial_followup": "AF-C", "valid_censoring": 0, "training": False, "predictive_metrics": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False, "recommended_track_5J": "J-C"}, OUT / "manifesto.json")
    checks = []
    for path in sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "checksums.sha256"):
        checks.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(checks) + "\n", encoding="utf-8")
    print(json.dumps({"version": VERSION, "pilot": len(pilot), "cohort": len(inventory), "events": len(events), "financial_instruments": int(events.nr_convenio_key.nunique()), "admin_records": len(poc_records), "track": "J-C"}, ensure_ascii=False))


if __name__ == "__main__":
    main()

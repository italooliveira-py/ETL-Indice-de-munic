from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


VERSION = "5h1a9e3b7d5f0c2e6a8b"
E06_VERSION = "4h1a7c9e3b5d0f2e6a8c"
FIVEF1_VERSION = "5f1b9e3b7d5f0c2e6a8b"
EVENT_VERSION = "95534890b62018db9922"
BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "dados" / "analitico" / "reformulacao_fluxos_administrativos_5h" / "versoes" / VERSION
E06 = BASE / "dados" / "analitico" / "pacote_final_modelagem_e06" / "versoes" / E06_VERSION
FIVEF1 = BASE / "dados" / "analitico" / "atualizacao_documental_5f1" / "versoes" / FIVEF1_VERSION
EVENTS_ROOT = BASE / "dados" / "analitico" / "transferegov_temporal" / "versoes" / EVENT_VERSION


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_id(value: Any) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return re.sub(r"\.0$", "", text)


def transition_reconstructible(entry_timestamp: Any, exit_timestamp: Any) -> bool:
    return entry_timestamp is not None and exit_timestamp is not None and not pd.isna(entry_timestamp) and not pd.isna(exit_timestamp)


def classify_documentary_status(first_event: str | None, has_complete_followup: bool, source_complete: bool) -> str:
    if first_event == "within_365":
        return "OBS_L0"
    if first_event == "after_365" and has_complete_followup and source_complete:
        return "L1_CONDICIONAL"
    return "PENDENTE_L2"


def write_csv(rows: list[dict[str, Any]] | pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def write_json(value: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8-sig")


def source_inventory() -> list[dict[str, Any]]:
    sources = [
        ("E06_train", E06 / "data" / "train.parquet", "mature benchmark train", "historical partition; target preserved"),
        ("E06_validation", E06 / "data" / "validation.parquet", "mature benchmark validation", "historical partition; target preserved"),
        ("E06_test", E06 / "data" / "test.parquet", "mature benchmark test", "historical partition; target preserved"),
        ("E06_censored", E06 / "data" / "censored.parquet", "2024 cohort", "censored source; no new target"),
        ("E06_contract", E06 / "docs" / "CONTRATO_DESFECHO.md", "outcome definition", "defines first positive disbursement and 365-day horizon"),
        ("5F1_inventory", FIVEF1 / "inventario_242_instrumentos.csv", "2024 cohort inventory", "read-only cohort"),
        ("5F1_reconciliation", FIVEF1 / "reconciliacao_eventos_financeiros.csv", "finance reconciliation", "derived 5F.1; not rewritten"),
        ("5F1_observability", FIVEF1 / "auditoria_observabilidade.csv", "observability audit", "records no automatic inference from empty response"),
        ("5F1_manifest", FIVEF1 / "manifesto.json", "5F.1 provenance", "package provenance"),
        ("temporal_instruments", EVENTS_ROOT / "instrumentos.parquet", "current instrument snapshot", "current fields; not historical state log"),
        ("temporal_events", EVENTS_ROOT / "eventos_financeiros.parquet", "financial event artifact", "positive financial event dates; no event type/cancel fields"),
        ("temporal_manifest", EVENTS_ROOT / "manifesto.json", "event source provenance", "local source manifest"),
        ("4V_manifest", BASE / "dados" / "analitico" / "pacote_fiscal_experimental" / "versoes" / "4v1a7c9e3b5d0f2e6a8c" / "manifesto.json", "CAPAG/SICONFI provenance", "experimental and temporal limitations"),
        ("5A_manifest", BASE / "dados" / "analitico" / "tse_historico_municipal" / "versoes" / "5a1c9e3b7d5f0a2e6c8b" / "manifesto.json", "TSE provenance", "municipal election context"),
        ("official_download_catalog", Path("https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos/download-dados"), "official resource catalog", "catalog reference only; no mass download"),
    ]
    rows: list[dict[str, Any]] = []
    for name, path, role, note in sources:
        is_local = isinstance(path, Path) and path.exists()
        rows.append({
            "source_name": name,
            "location": str(path),
            "role": role,
            "local_available": is_local,
            "file_type": path.suffix.lower() if isinstance(path, Path) else "url",
            "size_bytes": path.stat().st_size if is_local else None,
            "sha256": sha256(path) if is_local and path.is_file() else None,
            "historical_timestamp_evidence": "limited_or_not_applicable" if name in {"temporal_instruments", "temporal_events"} else "see_source_documentation",
            "status": "available_local" if is_local else "catalog_reference_only",
            "limitation": note,
        })
    return rows


def load_core() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    inventory = read_csv(FIVEF1 / "inventario_242_instrumentos.csv")
    inventory["nr_convenio_key"] = inventory["nr_convenio"].map(norm_id)
    inventory["id_proposta_key"] = inventory["id_proposta"].map(norm_id)
    inventory["data_assinatura"] = pd.to_datetime(inventory["data_assinatura"], errors="coerce")
    events = pd.read_parquet(EVENTS_ROOT / "eventos_financeiros.parquet")
    events["nr_convenio_key"] = events["nr_convenio"].map(norm_id)
    events["data_evento"] = pd.to_datetime(events["data_evento"], errors="coerce")
    events["valor"] = pd.to_numeric(events["valor"], errors="coerce")
    events = events[events["nr_convenio_key"].isin(set(inventory["nr_convenio_key"]))].copy()
    events["evento_positivo"] = events["valor"] > 0
    events = events[events["evento_positivo"]].copy()
    snapshot = pd.read_parquet(EVENTS_ROOT / "instrumentos.parquet")
    snapshot["nr_convenio_key"] = snapshot["nr_convenio"].map(norm_id)
    snapshot = snapshot[snapshot["nr_convenio_key"].isin(set(inventory["nr_convenio_key"]))].copy()
    snapshot = snapshot.drop_duplicates("nr_convenio_key", keep="last")
    manifest = json.loads((EVENTS_ROOT / "manifesto.json").read_text(encoding="utf-8"))
    return inventory, events, snapshot, manifest


def build_reconciliation(inventory: pd.DataFrame, events: pd.DataFrame, snapshot: pd.DataFrame, manifest: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    source_max = events["data_evento"].max()
    source_complete = bool(manifest.get("artefato_completo", True))
    base = inventory.merge(snapshot, on="nr_convenio_key", how="left", suffixes=("", "_snapshot"))
    rows: list[dict[str, Any]] = []
    event_log: list[dict[str, Any]] = []
    for row in base.itertuples(index=False):
        key = row.nr_convenio_key
        signature = row.data_assinatura
        inst_events = events[events.nr_convenio_key == key].sort_values(["data_evento", "id_desembolso"])
        first = inst_events.iloc[0] if len(inst_events) else None
        limit = signature + pd.Timedelta(365, unit="D") if not pd.isna(signature) else pd.NaT
        first_date = first.data_evento if first is not None else pd.NaT
        first_kind = None
        if first is not None and not pd.isna(limit):
            first_kind = "within_365" if first_date <= limit else "after_365"
        derived = classify_documentary_status(first_kind, first_kind == "after_365", source_complete)
        status = {"OBS_L0": "L0_EVENTO_OBSERVADO", "L1_CONDICIONAL": "L1_CONDICIONAL_REVISAR", "PENDENTE_L2": "L2_PENDENTE"}[derived]
        for event_row in inst_events.itertuples(index=False):
            event_date = event_row.data_evento
            event_log.append({
                "case_id": key,
                "event_id": norm_id(event_row.id_desembolso),
                "event_type": "first_positive_disbursement" if first is not None and norm_id(event_row.id_desembolso) == norm_id(first.id_desembolso) else "positive_financial_event",
                "event_timestamp": event_date.date().isoformat() if not pd.isna(event_date) else None,
                "record_timestamp": None,
                "publication_timestamp": None,
                "source": "Transferegov temporal local",
                "source_version": EVENT_VERSION,
                "instrument_id": key,
                "municipality_ibge": norm_id(row.codigo_ibge),
                "modality": row.modalidade,
                "event_value": event_row.valor,
                "event_status": "positive_value",
                "evidence_level": "E2_local_financial_artifact_no_event_type",
                "source_hash": sha256(EVENTS_ROOT / "eventos_financeiros.parquet"),
            })
        rows.append({
            "nr_convenio_key": key,
            "nr_convenio": key,
            "id_proposta": norm_id(row.id_proposta),
            "codigo_ibge": norm_id(row.codigo_ibge),
            "data_assinatura": signature.date().isoformat() if not pd.isna(signature) else None,
            "data_limite_365": limit.date().isoformat() if not pd.isna(limit) else None,
            "modalidade": row.modalidade,
            "situacao_atual": row.situacao,
            "primeiro_evento_financeiro": first_date.date().isoformat() if not pd.isna(first_date) else None,
            "dias_ate_primeiro_evento": int((first_date - signature).days) if first is not None and not pd.isna(signature) else None,
            "eventos_financeiros_positivos": int(len(inst_events)),
            "eventos_dentro_365": int(((inst_events.data_evento <= limit).sum()) if len(inst_events) and not pd.isna(limit) else 0),
            "eventos_apos_365": int(((inst_events.data_evento > limit).sum()) if len(inst_events) and not pd.isna(limit) else 0),
            "data_fim_observacao_fonte": source_max.date().isoformat() if not pd.isna(source_max) else None,
            "duracao_observada_ate_fonte_dias": int((source_max - signature).days) if not pd.isna(source_max) and not pd.isna(signature) else None,
            "classificacao_5h": status,
            "censura_documentalmente_valida": False,
            "motivo": "evento observado dentro da janela" if derived == "OBS_L0" else ("primeiro evento somente apos 365; fonte local nao demonstra completude independente" if derived == "L1_CONDICIONAL" else "ausencia de evento nao convertida em censura"),
        })
    recon = pd.DataFrame(rows)
    # Preserve original 5F.1 classification from its reconciliation file.
    old = read_csv(FIVEF1 / "reconciliacao_eventos_financeiros.csv")
    old["nr_convenio_key"] = old["nr_convenio"].map(norm_id)
    recon = recon.merge(old[["nr_convenio_key", "classificacao_nova", "y_candidato"]], on="nr_convenio_key", how="left")
    recon = recon.rename(columns={"classificacao_nova": "classificacao_5f1_preservada", "y_candidato": "y_candidato_5f1_preservado"})
    events_frame = pd.DataFrame(event_log)
    duplicates = events_frame[events_frame.duplicated(["event_id"], keep=False)].copy() if not events_frame.empty else pd.DataFrame()
    return recon, events_frame, duplicates, snapshot


def build_timestamp_audits(inventory: pd.DataFrame, events: pd.DataFrame, snapshot: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    source_max = events.data_evento.max()
    rows = []
    def add(source: str, field: str, semantic: str, observed: int, valid: int, before: int, after_cutoff: int, historical: str, note: str) -> None:
        rows.append({"source": source, "field": field, "semantic": semantic, "rows": len(inventory), "non_null": observed, "valid": valid, "before_signature": before, "after_source_cutoff": after_cutoff, "historical_status": historical, "note": note})
    sig = pd.to_datetime(inventory.data_assinatura, errors="coerce")
    add("5F.1 inventory", "data_assinatura", "event start/signature", int(sig.notna().sum()), int(sig.notna().sum()), 0, 0, "usable_start", "signature date is available for cohort")
    pub = pd.to_datetime(inventory.data_publicacao, errors="coerce")
    add("5F.1 inventory", "data_publicacao", "publication/availability candidate", int(pub.notna().sum()), int(pub.notna().sum()), int((pub < sig).sum()), 0, "not_equivalent_to_event_time", "publication date does not prove state transition")
    evt = pd.to_datetime(events.data_evento, errors="coerce")
    add("local financial events", "data_evento", "financial event occurrence", int(evt.notna().sum()), int(evt.notna().sum()), 0, int((evt > source_max).sum()), "partially_observed", "record/publication timestamps absent")
    add("current instrument snapshot", "situacao", "current state label", int(snapshot.situacao.notna().sum()), 0, 0, 0, "snapshot_only", "no entry or exit timestamp")
    add("current instrument snapshot", "data_fim_vigencia", "contract date, not state transition", int(snapshot.data_fim_vigencia.notna().sum()), int(snapshot.data_fim_vigencia.notna().sum()), 0, 0, "contract_date_only", "not an administrative status history")
    return pd.DataFrame(rows), pd.DataFrame([
        {"resource": "eventos_financeiros.parquet", "available_local": True, "historical": True, "timestamp_quality": "event date only", "coverage": "242-ID slice: 202 financial rows; max date " + str(source_max.date()), "result": "usable for observed financial dates; not sufficient to prove absence"},
        {"resource": "instrumentos.parquet", "available_local": True, "historical": False, "timestamp_quality": "current snapshot and contract dates", "coverage": "242 IDs matched", "result": "not a historical situation log"},
        {"resource": "historico_situacao_propostas_convenios", "available_local": False, "historical": "unknown", "timestamp_quality": "not inspected as file", "coverage": "official catalog lists resource; not downloaded", "result": "source additional concrete required"},
        {"resource": "empenhos_pagamentos_aditivos_prorrogacoes", "available_local": False, "historical": "unknown", "timestamp_quality": "not present in 5F.1 namespace", "coverage": "official catalog lists related resources", "result": "source additional concrete required"},
    ])


def build_horizon_table(recon: pd.DataFrame, source_max: pd.Timestamp) -> pd.DataFrame:
    rows = []
    for horizon in [90, 180, 365, 730]:
        work = recon.copy()
        start = pd.to_datetime(work.data_assinatura)
        first = pd.to_datetime(work.primeiro_evento_financeiro)
        end = start + pd.to_timedelta(horizon, unit="D")
        documentable = end <= source_max
        within = first.notna() & (first <= end)
        after = first.notna() & (first > end)
        no_event = first.isna()
        for modality, group in work.groupby("modalidade", dropna=False):
            idx = group.index
            rows.append({"horizon_days": horizon, "year_signature": 2024, "modality": modality, "instruments": len(idx), "window_documentable_by_source_date": int(documentable.loc[idx].sum()), "first_event_within_horizon": int(within.loc[idx].sum()), "first_event_after_horizon": int(after.loc[idx].sum()), "no_event_in_local_artifact": int(no_event.loc[idx].sum()), "incomplete_followup_not_censor": int(no_event.loc[idx].sum()), "municipalities": int(group.codigo_ibge.nunique())})
    return pd.DataFrame(rows)


def build_admin_catalog(recon: pd.DataFrame, snapshot: pd.DataFrame, events: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    state_rows = []
    for state, count in recon.situacao_atual.value_counts(dropna=False).items():
        state_rows.append({"state_code_or_label": state, "state_type": "current_situacao_snapshot", "source": "instrumentos.parquet/5F.1", "count": int(count), "entry_timestamp_available": False, "exit_timestamp_available": False, "historical": False, "interpretation": "current label only; cannot reconstruct entry or exit"})
    state_rows.append({"state_code_or_label": "estado_base=disponivel", "state_type": "derived_snapshot_status", "source": "instrumentos.parquet", "count": int(len(snapshot)), "entry_timestamp_available": False, "exit_timestamp_available": False, "historical": False, "interpretation": "pipeline availability flag, not administrative transition"})
    catalog_states = pd.DataFrame(state_rows)
    catalog_events = pd.DataFrame([
        {"event_type": "positive_financial_event", "source": "eventos_financeiros.parquet", "rows": len(events), "instruments": int(events.nr_convenio_key.nunique()), "timestamp_field": "data_evento", "semantic_status": "usable local financial event; exact event subtype absent", "evidence_level": "E2"},
        {"event_type": "first_positive_disbursement", "source": "derived from events", "rows": int(recon.primeiro_evento_financeiro.notna().sum()), "instruments": int(recon.primeiro_evento_financeiro.notna().sum()), "timestamp_field": "min(data_evento) by instrument", "semantic_status": "candidate equivalent to E06 definition", "evidence_level": "E2 conditional"},
        {"event_type": "current_situation_snapshot", "source": "instrumentos.parquet", "rows": len(snapshot), "instruments": len(snapshot), "timestamp_field": None, "semantic_status": "not historical event", "evidence_level": "E1 snapshot"},
        {"event_type": "cancelled_flag_snapshot", "source": "instrumentos.parquet", "rows": int(snapshot.resultado_anulado.fillna(False).sum()), "instruments": int(snapshot.loc[snapshot.resultado_anulado.fillna(False), "nr_convenio_key"].nunique()), "timestamp_field": None, "semantic_status": "current flag without occurrence date", "evidence_level": "E1 snapshot"},
        {"event_type": "extended_flag_snapshot", "source": "instrumentos.parquet", "rows": int(snapshot.resultado_prorrogado.fillna(False).sum()), "instruments": int(snapshot.loc[snapshot.resultado_prorrogado.fillna(False), "nr_convenio_key"].nunique()), "timestamp_field": None, "semantic_status": "current flag without transition date", "evidence_level": "E1 snapshot"},
    ])
    transitions = pd.DataFrame([
        {"from_state_or_anchor": "instrument_signed", "to_state_or_event": "first_positive_disbursement", "instruments": int(recon.primeiro_evento_financeiro.notna().sum()), "entry_timestamp": "data_assinatura", "exit_timestamp": "min(data_evento)", "reconstructible": True, "modalities": ";".join(sorted(recon[recon.primeiro_evento_financeiro.notna()].modalidade.unique())), "limitation": "financial transition only; no administrative state history"},
        {"from_state_or_anchor": "instrument_signed", "to_state_or_event": "current_situacao_snapshot", "instruments": len(recon), "entry_timestamp": "data_assinatura", "exit_timestamp": None, "reconstructible": False, "modalities": ";".join(sorted(recon.modalidade.unique())), "limitation": "current snapshot cannot be dated retrospectively"},
        {"from_state_or_anchor": "current_situacao_snapshot", "to_state_or_event": "cancelled_or_rescinded", "instruments": int(snapshot.resultado_anulado.fillna(False).sum() + snapshot.resultado_rescindido.fillna(False).sum()), "entry_timestamp": None, "exit_timestamp": None, "reconstructible": False, "modalities": "all", "limitation": "flags have no event timestamp"},
    ])
    concurrent = pd.DataFrame([
        {"candidate_competing_event": "cancelamento/anulacao", "count": int(snapshot.resultado_anulado.fillna(False).sum()), "timestamp_available": False, "status": "identified_as_snapshot_only"},
        {"candidate_competing_event": "rescisao", "count": int(snapshot.resultado_rescindido.fillna(False).sum()), "timestamp_available": False, "status": "not_observed_as_dated_event"},
        {"candidate_competing_event": "prorrogacao", "count": int(snapshot.resultado_prorrogado.fillna(False).sum()), "timestamp_available": False, "status": "identified_as_snapshot_only"},
        {"candidate_competing_event": "contas_rejeitadas", "count": int(snapshot.resultado_contas_rejeitadas.fillna(False).sum()), "timestamp_available": False, "status": "not_observed_as_dated_event"},
        {"candidate_competing_event": "no_financial_event_in_local_source", "count": int(recon.primeiro_evento_financeiro.isna().sum()), "timestamp_available": False, "status": "not_a_competing_event; pending observability"},
    ])
    return catalog_events, catalog_states, transitions, concurrent


def build_viability(recon: pd.DataFrame, horizons: pd.DataFrame, transitions: pd.DataFrame, concurrent: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = [
        {"target": "A", "name": "tempo_ate_primeiro_desembolso", "classification": "V2", "scientific_meaning": "time-to-event is meaningful when positive financial event is semantically equivalent", "current_support": "30 within 365; 154 first dates in local artifact; 88 without event", "timestamp_quality": "event date available; record/publication date absent", "censoring": "no documentary valid censoring counted", "independent_validation": "not available", "decision": "descriptive duration first; conditional future modeling"},
        {"target": "B", "name": "nao_desembolso_90_180_365_730", "classification": "V2", "scientific_meaning": "administrative horizons can be compared without optimizing class balance", "current_support": "90/180/365 broadly calendar-covered; 730 partially beyond source maximum", "timestamp_quality": "same financial event limitation", "censoring": "incomplete no-event cases remain pending", "independent_validation": "not available", "decision": "viable as coverage audit, not model target yet"},
        {"target": "C", "name": "transicoes_administrativas", "classification": "V4", "scientific_meaning": "requires dated state-entry and state-exit history", "current_support": "only current situation snapshots; one signed-to-financial-event transition", "timestamp_quality": "state timestamps absent", "censoring": "not applicable for state transitions", "independent_validation": "blocked by missing history", "decision": "do not build transition model"},
        {"target": "D", "name": "estagnacao_administrativa", "classification": "V4", "scientific_meaning": "requires dated residence in a defined state", "current_support": "no dated administrative states", "timestamp_quality": "absent", "censoring": "absence is not stagnation", "independent_validation": "blocked", "decision": "do not define arbitrary threshold"},
        {"target": "E", "name": "evento_administrativo_adverso", "classification": "V3", "scientific_meaning": "adverse outcomes must be separated by legal/administrative meaning", "current_support": "anulacao/prorrogacao flags exist as snapshots; dated adverse events absent", "timestamp_quality": "dates absent", "censoring": "selective detection risk", "independent_validation": "requires official historical resource and definitions", "decision": "source-dependent; do not aggregate into failure"},
    ]
    matrix = pd.DataFrame(rows)
    candidates = pd.DataFrame([
        {"target": "A", "priority": "primary_candidate", "rationale": "only target with a directly observed event date for 154 instruments; preserves E06 semantics", "condition": "resolve completeness and semantic equivalence before survival inference"},
        {"target": "B", "priority": "complementary_descriptive", "rationale": "helps compare operational horizons", "condition": "report coverage and no-event incompleteness per horizon"},
        {"target": "C", "priority": "deferred", "rationale": "no dated state history", "condition": "requires concrete official history resource"},
        {"target": "D", "priority": "deferred", "rationale": "no defensible state permanence measure", "condition": "requires entry/exit evidence and substantive threshold"},
        {"target": "E", "priority": "deferred", "rationale": "snapshot flags are heterogeneous and undated", "condition": "requires event definitions, dates and coverage"},
    ])
    return matrix, candidates


def build_contracts(recon: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    contracts = pd.DataFrame([
        {"contract": "H0", "unit": "instrument", "variables_available": "modalidade; valor_global_assinatura; orgao quando presente; data_assinatura; data_publicacao", "variables_absent_or_conditioned": "process_history; PIT municipal indicators", "knowledge_date": "signature/publication dates", "coverage": len(recon), "viability": "V1 descriptive / V2 future duration", "restriction": "no causal interpretation"},
        {"contract": "H1", "unit": "instrument-municipality", "variables_available": "H0 + codigo_ibge + CAPAG classification where linked", "variables_absent_or_conditioned": "TSE 2024 direct coverage; SICONFI PIT; fiscal availability date", "knowledge_date": "must be established per source", "coverage": len(recon), "viability": "V2", "restriction": "municipal indicators contextual only"},
        {"contract": "H2", "unit": "instrument-event_landmark", "variables_available": "H1 + first financial event date for 154; current status snapshot for 242", "variables_absent_or_conditioned": "dated administrative state sequence; historical availability; dated adverse events", "knowledge_date": "event date only for financial event", "coverage": 154, "viability": "V2 for observed financial duration; V4 for process transitions", "restriction": "no dynamic prediction without PIT event log"},
    ])
    municipal = pd.DataFrame([
        {"group": "M", "variable": "CAPAG", "role": "municipal context", "coverage": 242, "pit": False, "allowed_now": "descriptive contextual", "not_allowed": "cause of delay or production predictor"},
        {"group": "M", "variable": "SICONFI components", "role": "municipal fiscal context", "coverage": 0, "pit": False, "allowed_now": "document limitation only", "not_allowed": "new target/predictor in 5H"},
        {"group": "M", "variable": "TSE cycles", "role": "institutional context", "coverage": 0, "pit": False, "allowed_now": "preserve prior data", "not_allowed": "2024 dynamic predictor"},
        {"group": "I", "variable": "modalidade/valor/datas/orgao", "role": "instrument characteristics", "coverage": 242, "pit": "conditional by field", "allowed_now": "H0", "not_allowed": "post-signature information at time zero"},
        {"group": "P", "variable": "financial event date", "role": "process history", "coverage": 154, "pit": "event date only", "allowed_now": "descriptive duration", "not_allowed": "dynamic prediction without availability timestamp"},
        {"group": "P", "variable": "current situacao", "role": "snapshot", "coverage": 242, "pit": False, "allowed_now": "quality audit", "not_allowed": "historical transition or stagnation"},
    ])
    return contracts, municipal


def literature_rows() -> list[dict[str, Any]]:
    return [
        {"reference_id": "L1", "citation": "Gori, Giuseppe F.; Lattarulo, Patrizia; Mariani, Marco (2017). Understanding the procurement performance of local governments: A duration analysis of public works. Environment and Planning C: Politics and Space, 35(5).", "doi": "10.1177/0263774X16680109", "verified_source": "https://journals.sagepub.com/doi/10.1177/0263774X16680109", "supports": "duration analysis can separate delay occurrence and duration in public works", "does_not_support": "not evidence about Brazilian federal transfers or this dataset", "project_decision": "consider duration as a conceptual framework, conditional on observability"},
        {"reference_id": "L2", "citation": "Verenich, Ilya; Dumas, Marlon; La Rosa, Marcello; Maggi, Fabrizio Maria; Teinemaa, Irene (2019). Survey and cross-benchmark comparison of remaining time prediction methods in business process monitoring. ACM Transactions on Intelligent Systems and Technology, 10(4).", "doi": "10.1145/3331449", "verified_source": "https://dl.acm.org/doi/10.1145/3331449", "supports": "event logs can support remaining-time and next-event monitoring when cases, events and timestamps exist", "does_not_support": "does not validate methods on this project data", "project_decision": "requires normalized event log before dynamic monitoring"},
        {"reference_id": "L3", "citation": "van Houwelingen, Hans C. (2007). Dynamic Prediction by Landmarking in Event History Analysis. Scandinavian Journal of Statistics, 34(1), 70-85.", "doi": "10.1111/j.1467-9469.2006.00529.x", "verified_source": "https://onlinelibrary.wiley.com/doi/10.1111/j.1467-9469.2006.00529.x", "supports": "landmarking updates event-history predictions among cases still under follow-up", "does_not_support": "does not make current snapshots historical or solve missing availability dates", "project_decision": "H2 only after dated process history is recovered"},
        {"reference_id": "L4", "citation": "van der Aalst, Wil M. P. (2016). Process Mining: Data Science in Action. 2nd ed. Springer.", "doi": "10.1007/978-3-662-49851-4", "verified_source": "https://link.springer.com/book/10.1007/978-3-662-49851-4", "supports": "process mining requires event logs with case, activity/event and timestamp structure", "does_not_support": "a current-state table is not a complete event log", "project_decision": "catalog current snapshots separately from event log evidence"},
        {"reference_id": "L5", "citation": "TCU, Acordao 539/2016-Plenario, TC 010.247/2015-7; experience with predictive risk of failure in voluntary transfers.", "doi": None, "verified_source": "https://portal.tcu.gov.br/imprensa/noticias/tcu-elabora-modelo-preditivo-de-analise-de-riscos-relacionados-a-transferencias-voluntarias", "supports": "risk of failure/irregularity is a distinct administrative outcome and may use Siconv plus other bases", "does_not_support": "not equivalent to first non-disbursement, delay or survival target", "project_decision": "keep adverse-risk concepts separated from financial duration"},
        {"reference_id": "L6", "citation": "Portaria Conjunta MGI/CGU no 41, de 31 de outubro de 2023.", "doi": None, "verified_source": "https://www.gov.br/transferegov/pt-br/sobre/analise-informatizada-dos-instrumentos-do-transferegov.br/portaria-conjunta-mgi-cgu-no-41-de-31-de-outubro-de-2023", "supports": "official definition of predictive risk for computerized accountability analysis", "does_not_support": "not a validation of the project target or a causal municipal-risk claim", "project_decision": "use only to distinguish accountability risk from non-disbursement"},
    ]


def write_documents(recon: pd.DataFrame, horizons: pd.DataFrame, matrix: pd.DataFrame, candidates: pd.DataFrame, contracts: pd.DataFrame, municipal: pd.DataFrame, transitions: pd.DataFrame, concurrent: pd.DataFrame, sources: list[dict[str, Any]], events: pd.DataFrame, snapshot: pd.DataFrame) -> None:
    refs = literature_rows()
    write_csv(sources, OUT / "inventario_fontes_administrativas.csv")
    catalog_events, catalog_states, _, _ = build_admin_catalog(recon, snapshot, events)
    write_csv(catalog_events, OUT / "catalogo_eventos.csv")
    write_csv(catalog_states, OUT / "catalogo_estados.csv")
    write_csv(transitions, OUT / "matriz_transicoes_observaveis.csv")
    timestamps, availability = build_timestamp_audits(read_csv(FIVEF1 / "inventario_242_instrumentos.csv"), events, snapshot)
    write_csv(timestamps, OUT / "auditoria_timestamps.csv")
    write_csv(availability, OUT / "auditoria_disponibilidade_historica.csv")
    write_csv(recon, OUT / "viabilidade_tempo_primeiro_desembolso.csv")
    write_csv(horizons, OUT / "viabilidade_horizontes.csv")
    write_csv(transitions.assign(viability="financial anchor only"), OUT / "viabilidade_transicoes_administrativas.csv")
    write_csv(pd.DataFrame([{"criterion": "dated_state_entry", "observed": False, "result": "not viable", "reason": "current situation snapshots lack entry dates"}, {"criterion": "dated_state_exit", "observed": False, "result": "not viable", "reason": "current situation snapshots lack exit dates"}, {"criterion": "substantive threshold", "observed": False, "result": "not defined", "reason": "no arbitrary threshold created"}]), OUT / "viabilidade_estagnacao.csv")
    write_csv(pd.DataFrame([{"event": "cancelamento/anulacao", "count": int(concurrent.loc[concurrent.candidate_competing_event == "cancelamento/anulacao", "count"].iloc[0]), "dated": False, "definition": "snapshot flag only", "recommendation": "do not aggregate as adverse target"}, {"event": "rescisao", "count": int(concurrent.loc[concurrent.candidate_competing_event == "rescisao", "count"].iloc[0]), "dated": False, "definition": "not observed", "recommendation": "source required"}, {"event": "contas_rejeitadas", "count": int(concurrent.loc[concurrent.candidate_competing_event == "contas_rejeitadas", "count"].iloc[0]), "dated": False, "definition": "not observed", "recommendation": "source required"}, {"event": "prorrogacao", "count": int(concurrent.loc[concurrent.candidate_competing_event == "prorrogacao", "count"].iloc[0]), "dated": False, "definition": "snapshot flag only", "recommendation": "not adverse by itself"}]), OUT / "viabilidade_eventos_adversos.csv")
    write_csv(concurrent, OUT / "auditoria_censura_eventos_concorrentes.csv")
    write_csv(matrix, OUT / "matriz_decisao_novos_alvos.csv")
    write_csv(contracts, OUT / "contratos_conceituais_H0_H2.csv")
    write_csv(municipal, OUT / "papel_indicadores_municipais.csv")
    write_csv(refs, OUT / "MATRIZ_LITERATURA_DECISOES.csv")

    source_count = int(recon.primeiro_evento_financeiro.notna().sum())
    l0 = int((recon.classificacao_5h == "L0_EVENTO_OBSERVADO").sum())
    l1 = int((recon.classificacao_5h == "L1_CONDICIONAL_REVISAR").sum())
    l2 = int((recon.classificacao_5h == "L2_PENDENTE").sum())
    tc = int((recon.modalidade == "TERMO DE COMPROMISSO").sum())
    modalities = "; ".join(f"{k}: {v}" for k, v in recon.modalidade.value_counts().to_dict().items())
    refs_md = "\n".join(f"- {r['reference_id']}: {r['citation']} DOI/fonte: {r['doi'] or r['verified_source']}" for r in refs)
    (OUT / "REFERENCIAL_TEORICO_E_METODOLOGICO.md").write_text(f"""# Referencial teorico e metodologico\n\n## Referencias verificadas\n\n{refs_md}\n\n## Leitura metodologica\n\nA literatura sustenta a utilidade conceitual de analise de duracao, landmarking e logs de eventos quando ha casos, eventos e timestamps observaveis. Ela nao demonstra que esses metodos sejam validos no conjunto do projeto. A experiencia do TCU mostra que risco de fracasso, irregularidade e prestacao de contas sao desfechos administrativos distintos de nao desembolso.\n\n## Distincoes mantidas\n\n- Conclusao da literatura: duracao e monitoramento de processos exigem observabilidade temporal e definicao clara do evento.\n- Hipotese do projeto: o tempo ate o primeiro desembolso pode ser mais aderente ao processo financeiro do que um rótulo binario de 365 dias.\n- Resultado dos dados: apenas {source_count} dos 242 instrumentos tem primeira data positiva no artefato local; situacoes administrativas historicas nao foram reconstruidas.\n\n## Risco de inferencia\n\nNenhum indicador municipal foi tratado como causa de atraso. Nenhuma situacao atual foi retroprojetada como transicao passada.\n""", encoding="utf-8")
    (OUT / "SINTese_RESULTADOS_E06_5E.md").write_text("""# Sintese dos resultados E06 e 5E\n\nA hipotese original foi preservada. E06 continha 5.359 instrumentos maduros, 223 municipios, treino 3.711, validacao 1.023 e teste 625. A sintese 5E.1 classificou E1, E2, E3, E5/C5a e E6/C5b como ganhos inconclusivos e E4 como piora observada na discriminacao do teste. Nenhum experimento demonstrou ganho incremental consistente simultaneamente em discriminacao e calibracao. O teste foi reutilizado e nao e uma validacao independente.\n\nA insuficiencia e multidimensional: contribuicao incremental baixa ou instavel; cobertura fiscal historica limitada; disponibilidade PIT nao comprovada; mudanca de modalidades; possivel desalinhamento entre alvo de nao desembolso e processo administrativo; ausencia de historico de estados; e validacao temporal independente indisponivel. Nenhuma dessas limitacoes e declarada como causa unica do desempenho.\n""", encoding="utf-8")
    (OUT / "LIMITACOES_HIPOTESE_ORIGINAL.md").write_text("""# Limitacoes da hipotese original\n\n1. O alvo binario em 365 dias comprime tempos diferentes em uma classe.\n2. A ausencia de desembolso depende de observacao completa, que nao foi demonstrada para a coorte 2024.\n3. CAPAG e SICONFI nao tem disponibilidade PIT comprovada para o conjunto principal.\n4. As modalidades e populacoes dos experimentos nao sao sempre equivalentes.\n5. O teste 2022-2023 foi reutilizado.\n6. O historico de situacao administrativa nao esta preservado com timestamps de entrada e saida.\n7. Eventos adversos e risco de prestacao de contas nao equivalem a atraso financeiro.\n\nA reformulacao e uma proposta de adequacao conceitual e de engenharia de observacao; nao e declaracao de superioridade preditiva.\n""", encoding="utf-8")
    (OUT / "MEMORANDO_REFORMULACAO_CIENTIFICA.md").write_text(f"""# Memorando de reformulacao cientifica\n\n## 1. Titulos\n\n- Anterior: Indice de Risco Municipal de Execucao.\n- Proposto: Predicao de Riscos e Tempos de Transicao na Execucao de Transferencias Federais: uma abordagem baseada em eventos administrativos e indicadores contextuais municipais.\n\n## 2. Mudanca de pergunta\n\nO objetivo anterior era prever ausencia de primeiro desembolso positivo ate 365 dias. O objetivo reformulado e investigar tempos ate eventos financeiros, duracoes administrativas observaveis e transicoes documentadas, sem substituir o alvo E06.\n\n## 3. Evidencia anterior\n\nE06 e 5E foram preservados. Os experimentos nao mostraram ganho incremental consistente. Isso recomenda investigar a adequacao do objeto e a qualidade temporal dos registros, nao declarar fracasso cientifico.\n\n## 4. Justificativa\n\nA literatura de duracao, landmarking e process mining fornece uma moldura para processos com eventos e tempos. O Transferegov local, entretanto, oferece nesta etapa principalmente datas financeiras e snapshots atuais. A reformulacao e portanto uma agenda de auditoria e planejamento, nao um modelo ja demonstrado.\n\n## 5. Papel municipal\n\nCAPAG, SICONFI e TSE permanecem contextuais. Nao sao causas comprovadas de atraso nem substituem informacoes do instrumento ou do concedente.\n\n## 6. Desfechos candidatos\n\nA: tempo ate primeiro desembolso; B: horizontes 90/180/365/730; C: transicoes; D: estagnacao; E: eventos adversos. A foi priorizado como candidato descritivo e condicional; B e complementar; C-D foram adiados; E depende de fonte adicional.\n\n## 7. Produto\n\nA Camada 1 (observatorio) e a Camada 2 (monitor descritivo) sao tecnicamente possiveis com qualificacoes. A Camada 3 (motor preditivo) depende de engenharia temporal, protocolo e validacao independente.\n\n## 8. Preservacao e lacunas\n\nPreservados E06, 5E, 5E.1, 5F e 5F.1. Permanecem lacunas: historico de situacoes, timestamps de disponibilidade, recursos oficiais de eventos administrativos e validacao independente.\n\n## 9. Proxima etapa\n\nRecuperacao dirigida de um recurso oficial concreto de historico de situacao e metadados de disponibilidade; somente depois decidir se A pode ser submetido a estudo de sobrevivencia descritivo.\n""", encoding="utf-8")
    (OUT / "PROPOSTA_PRODUTO_INNOVATIS.md").write_text("""# Proposta de produto para a Innovatis\n\n## Camada 1 - Observatorio municipal\n\nPossivel agora: perfil de instrumentos, modalidade, valores, datas, eventos financeiros observados, cobertura, qualidade e indicadores municipais com rótulo de disponibilidade.\n\n## Camada 2 - Monitor de fluxo administrativo\n\nPossivel parcialmente: linha do tempo financeira observada, situacao atual como snapshot, lacunas e alertas descritivos. Tempo em estado e transicoes exigem historico datado adicional.\n\n## Camada 3 - Motor preditivo\n\nNao demonstrada. Exigiria event log historico, contratos PIT, horizonte congelado, validacao temporal independente e avaliacao de incerteza.\n\nO produto nao deve classificar municipio como incapaz, irregular ou inadequado com base em indicadores nao validados.\n""", encoding="utf-8")
    (OUT / "PLANO_PROXIMA_ETAPA.md").write_text("""# Plano da proxima etapa\n\n1. Recuperar, sem coleta em massa, o recurso oficial de historico de situacao, seu leiaute e timestamps de disponibilidade.\n2. Reconciliar instrumento, proposta, evento, modalidade e identificador.\n3. Documentar primeira data positiva e o suporte para ausencia durante cada horizonte.\n4. Resolver a comparabilidade de TERMO DE COMPROMISSO.\n5. Congelar um protocolo descritivo para A e B.\n6. Somente se os gates forem aprovados, planejar Kaplan-Meier descritivo e validacao temporal independente.\n\nNao treinar modelo nesta etapa.\n""", encoding="utf-8")
    (OUT / "README.md").write_text("""# Etapa 5H - Reformulacao de fluxos administrativos\n\nPacote de auditoria local e fundamentacao cientifica. Nao contem treinamento, previsoes ou metricas preditivas.\n\nA classificacao 5H e derivada e nao altera 5F.1. Eventos financeiros locais sao observacoes condicionais; snapshots de situacao nao sao historico. Consulte `RELATORIO_ETAPA5H_REFORMULACAO_E_VIABILIDADE.md` e `CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5H.md`.\n""", encoding="utf-8")
    (OUT / "RELATORIO_ETAPA5H_REFORMULACAO_E_VIABILIDADE.md").write_text(f"""# Relatorio Etapa 5H - Reformulacao e viabilidade\n\n## Resultado executivo\n\nO projeto deve ser reformulado como estudo de tempos e eventos de execucao de transferencias, preservando E06 como resultado historico. A reformulacao e cientificamente defensavel como agenda de observabilidade e analise descritiva, mas nao como novo modelo preditivo nesta etapa.\n\n## Coorte e evidencias\n\nA coorte 2024 tem 242 instrumentos e 122 municipios. As modalidades sao {modalities}. O artefato financeiro local tem 202 linhas positivas e 154 instrumentos com primeira data positiva. Ha {l0} primeiros eventos dentro de 365 dias, {l1} primeiros eventos apos 365 e {l2} instrumentos sem evento no arquivo local. Os 124 casos derivados de L1 nao sao promovidos a censura valida: a fonte preservada nao fornece timestamps de registro/publicacao nem prova independente de acompanhamento completo.\n\nOs {tc} TERMO DE COMPROMISSO permanecem separados como modalidade nao comprovadamente comparavel. O snapshot atual contem situacoes, prorrogacoes e flags de anulacao, mas nao um historico datado de transicoes.\n\n## Diagnostico da hipotese anterior\n\nA 5E nao demonstrou ganho incremental consistente. As limitacoes combinam baixa contribuicao incremental, cobertura fiscal e PIT incompletos, mudancas de modalidade, possivel desalinhamento do alvo e ausencia de historico administrativo. A evidencia nao permite escolher uma causa unica.\n\n## Decisoes V1-V4\n\n- A - tempo ate primeiro desembolso: V2.\n- B - horizontes: V2.\n- C - transicoes administrativas: V4.\n- D - estagnacao: V4.\n- E - eventos adversos: V3.\n\n## Contratos\n\nH0 e viavel descritivamente; H1 e condicional por indicadores municipais nao-PIT; H2 e viavel apenas para duracao financeira observada e bloqueado para transicoes administrativas.\n\n## Recomendacao\n\nPriorizar A como alvo descritivo, acompanhado de B como analise de cobertura. Nao iniciar modelo de sobrevivencia inferencial, monitoramento dinamico ou motor preditivo ate recuperar evidencia temporal oficial e validar a completude.\n\n## Integridade\n\nNenhum alvo E06 foi alterado. Nenhum modelo foi treinado. Nenhuma metrica preditiva foi calculada. Nenhuma coleta massiva ou operacao Git foi executada.\n""", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5H.md").write_text(f"""# Checkpoint Etapa 5H\n\nNamespace: `reformulacao_fluxos_administrativos_5h/{VERSION}`\n\n- 242 instrumentos e 122 municipios auditados.\n- Eventos financeiros: 202 linhas; 154 instrumentos com primeira data.\n- L0 derivado: {l0}; L1 condicional: {l1}; L2 pendente: {l2}.\n- Censura documentalmente valida: 0 contada nesta etapa.\n- Historico de situacao datado: nao localizado nos arquivos locais.\n- Alvo recomendado: A, apenas descritivo/condicional.\n- B complementar; C-D adiados; E dependente de fonte adicional.\n- Treinamento e metricas: nao realizados.\n\nProxima etapa: recuperacao dirigida de evidencia oficial de historico de situacao e disponibilidade temporal.\n""", encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    inventory, events, snapshot, event_manifest = load_core()
    recon, event_log, duplicates, _ = build_reconciliation(inventory, events, snapshot, event_manifest)
    source_max = events.data_evento.max()
    horizons = build_horizon_table(recon, source_max)
    catalog_events, catalog_states, transitions, concurrent = build_admin_catalog(recon, snapshot, events)
    matrix, candidates = build_viability(recon, horizons, transitions, concurrent)
    contracts, municipal = build_contracts(recon)
    sources = source_inventory()
    write_documents(recon, horizons, matrix, candidates, contracts, municipal, transitions, concurrent, sources, events, snapshot)
    write_csv(event_log, OUT / "event_log_normalizado.csv")
    write_csv(duplicates, OUT / "eventos_duplicados.csv")
    write_json({"stage": "5H", "version": VERSION, "source_versions": {"E06": E06_VERSION, "5F1": FIVEF1_VERSION, "events": EVENT_VERSION}, "instrument_count": int(len(recon)), "municipalities": int(recon.codigo_ibge.nunique()), "financial_event_rows": int(len(events)), "instruments_with_first_financial_event": int(recon.primeiro_evento_financeiro.notna().sum()), "derived_classes": recon.classificacao_5h.value_counts().to_dict(), "documentary_valid_censoring": 0, "historical_situation_events_with_reliable_date": 0, "training_executed": False, "predictions_produced": False, "predictive_metrics_calculated": False, "new_mass_collection": False, "git_operations": False, "previous_versions_modified": False, "decision": "reformulation_supported_as_scientific_planning; target_A_V2; target_B_V2; target_C_V4; target_D_V4; target_E_V3", "tc_d_count": int((recon.modalidade == "TERMO DE COMPROMISSO").sum()), "artifacts_are_derived": True}, OUT / "manifesto.json")
    checksum_lines = []
    for path in sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "checksums.sha256"):
        checksum_lines.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    print(json.dumps({"version": VERSION, "out": str(OUT), "instruments": len(recon), "events": len(events), "classes": recon.classificacao_5h.value_counts().to_dict(), "training": False, "metrics": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()

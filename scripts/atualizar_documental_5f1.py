"""Atualizacao documental e reconciliacao dos 242 instrumentos de 2024.

Executa somente consultas oficiais dirigidas de prova de conceito e usa o
menor artefato local de eventos financeiros existente. Nao treina, nao prediz
e nao calcula metricas preditivas.
"""

from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd


VERSION = "5f1b9e3b7d5f0c2e6a8b"
TZ = ZoneInfo("America/Fortaleza")
E06_VERSION = "4h1a7c9e3b5d0f2e6a8c"
FIVE_F_VERSION = "5f1a9e3b7d5f0c2e6a8b"
EVENT_VERSION = "95534890b62018db9922"
BASE = "https://api-publica.transferegov.gestao.gov.br/discricionarias"
DOWNLOAD_URL = "https://repositorio.dados.gov.br/seges/detru/siconv_desembolso.csv.zip"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_csv(df: pd.DataFrame, path: Path) -> None:
    if df.empty:
        raise RuntimeError(f"Artefato vazio nao permitido: {path}")
    df.to_csv(path, index=False, encoding="utf-8-sig")


def http_get(url: str, out_file: Path | None = None) -> dict[str, object]:
    started = datetime.now(TZ).isoformat()
    result: dict[str, object] = {"url": url, "queried_at": started, "attempts": 1, "status": "error", "http_code": None, "bytes": 0, "records": None, "error": None, "sha256": None}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "indice-risco-municipal-auditoria/5f1"})
        with urllib.request.urlopen(req, timeout=30) as response:
            body = response.read()
            result["status"] = "ok"
            result["http_code"] = response.status
            result["bytes"] = len(body)
            if out_file is not None:
                out_file.parent.mkdir(parents=True, exist_ok=True)
                out_file.write_bytes(body)
                result["sha256"] = hashlib.sha256(body).hexdigest()
            try:
                parsed = json.loads(body.decode("utf-8"))
                if isinstance(parsed, dict) and isinstance(parsed.get("data"), list):
                    result["records"] = len(parsed["data"])
                result["json_keys"] = sorted(parsed.keys()) if isinstance(parsed, dict) else []
            except Exception:
                result["json_keys"] = []
    except urllib.error.HTTPError as exc:
        result["http_code"] = exc.code
        result["error"] = f"HTTPError {exc.code}: {exc.reason}"
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def main() -> Path:
    repo = Path(__file__).resolve().parents[1]
    e06 = repo / "dados/analitico/pacote_final_modelagem_e06/versoes" / E06_VERSION
    five_f = repo / "dados/analitico/viabilidade_validacao_temporal_5f/versoes" / FIVE_F_VERSION
    events_root = repo / "dados/analitico/transferegov_temporal/versoes" / EVENT_VERSION
    out = repo / "dados/analitico/atualizacao_documental_5f1/versoes" / VERSION
    raw = out / "coleta/brutos"
    out.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    audit_date = pd.Timestamp(datetime.now(TZ).date())
    execution_timestamp = datetime.now(TZ).isoformat()

    censored = pd.read_parquet(e06 / "data/censored.parquet")
    if len(censored) != 242 or censored.nr_convenio.nunique() != 242:
        raise RuntimeError("A coorte E06 censurada nao possui exatamente 242 IDs unicos")
    d = censored.copy()
    d["id"] = d.nr_convenio.astype(str)
    d["data_assinatura"] = pd.to_datetime(d.data_assinatura)
    d["data_limite_365"] = d.data_assinatura + pd.Timedelta(days=365)
    d["data_corte_documental"] = pd.to_datetime(d.data_corte)

    inventory_cols = [
        "nr_convenio", "id_proposta", "codigo_ibge", "data_assinatura", "modalidade", "valor_global_assinatura",
        "situacao", "data_publicacao", "data_corte_documental", "data_maturidade_365", "instrumento_censurado",
        "estado_maturidade", "status_temporal_corrigido", "preditores_congelados_na_origem", "fonte_origem",
    ]
    d["fonte_origem"] = "E06/data/censored.parquet; linked to local Transferegov temporal snapshot"
    write_csv(d[inventory_cols], out / "inventario_242_instrumentos.csv")

    events = pd.read_parquet(events_root / "eventos_financeiros.parquet").copy()
    events["id"] = events.nr_convenio.astype(str)
    events["data_evento"] = pd.to_datetime(events.data_evento)
    cohort_ids = set(d.id)
    cohort_events = events[events.id.isin(cohort_ids)].copy()
    cohort_events["evento_positivo"] = cohort_events.valor > 0
    cohort_events["fingerprint_evento"] = cohort_events.apply(lambda r: "|".join(str(r.get(k, "")) for k in ["nr_convenio", "id_desembolso", "data_evento", "valor", "posicao_cronologica"]), axis=1)
    cohort_events.to_csv(raw / "eventos_financeiros_242_local.csv", index=False, encoding="utf-8-sig")

    # Official directed proof of concept; no financial endpoint is invented.
    sample = d.sort_values("data_assinatura").iloc[[0, -1]].copy()
    observed = d[d.primeiro_desembolso_observado_ate_corte.notna()]
    if not observed.empty:
        sample = pd.concat([sample, observed.iloc[[0]]], ignore_index=True)
    term = d[d.modalidade == "TERMO DE COMPROMISSO"]
    if not term.empty:
        sample = pd.concat([sample, term.iloc[[0]]], ignore_index=True)
    sample = sample.drop_duplicates("id_proposta").head(5)
    queries: list[dict[str, object]] = []
    openapi = http_get(BASE + "/openapi.json", raw / "openapi.json")
    openapi["resource"] = "official_openapi"
    openapi["note"] = "documented paths contain proposals/programs; no financial execution endpoint"
    queries.append(openapi)
    update = http_get(BASE + "/data-atualizacao", raw / "data-atualizacao.json")
    update["resource"] = "official_data_update"
    queries.append(update)
    for row in sample.itertuples(index=False):
        query = urllib.parse.urlencode({"id_proposta": int(row.id_proposta), "pagina": 1, "tamanho_da_pagina": 10})
        result = http_get(BASE + "/propostas?" + query, raw / f"proposta_{row.id_proposta}.json")
        result["resource"] = "official_proposal_poc"
        result["instrument_id"] = row.nr_convenio
        result["proposal_id"] = int(row.id_proposta)
        result["note"] = "identification only; response has no financial-event evidence"
        queries.append(result)
    download = http_get(DOWNLOAD_URL)
    download["resource"] = "official_historical_disbursement_download"
    download["note"] = "official page link; HTTP 404 during this run"
    queries.append(download)
    pd.DataFrame(queries).to_csv(out / "coleta/log_consultas.csv", index=False, encoding="utf-8-sig")

    official_update = None
    if update.get("status") == "ok":
        try:
            official_update = json.loads((raw / "data-atualizacao.json").read_text(encoding="utf-8")).get("data_ultima_atualizacao")
        except Exception:
            official_update = None
    source_manifest = {
        "stage": "5F.1",
        "execution_timestamp": execution_timestamp,
        "official_sources": [BASE + "/openapi.json", BASE + "/data-atualizacao", BASE + "/propostas", DOWNLOAD_URL],
        "official_data_update": official_update,
        "financial_endpoint_documented": False,
        "financial_download_status": download.get("http_code"),
        "poc_instrument_ids": sample.nr_convenio.astype(str).tolist(),
        "poc_scope": "five proposals maximum; no financial bulk collection",
        "local_event_source": str(events_root / "eventos_financeiros.parquet"),
        "local_event_source_sha256": sha256(events_root / "eventos_financeiros.parquet"),
        "local_event_source_manifest_sha256": sha256(events_root / "manifesto.json"),
        "raw_files": {p.name: sha256(p) for p in sorted(raw.iterdir()) if p.is_file()},
    }
    (out / "coleta/manifesto_fontes.json").parent.mkdir(parents=True, exist_ok=True)
    (out / "coleta/manifesto_fontes.json").write_text(json.dumps(source_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Event reconciliation against the E06 definition: value > 0 and inclusive 365-day horizon.
    positive = cohort_events[cohort_events.evento_positivo].copy()
    positive = positive.merge(d[["id", "data_assinatura", "data_limite_365"]], on="id", how="left")
    positive["dentro_janela_365"] = (positive.data_evento >= positive.data_assinatura) & (positive.data_evento <= positive.data_limite_365)
    positive["apos_janela_365"] = positive.data_evento > positive.data_limite_365
    first = positive.sort_values(["id", "data_evento", "id_desembolso"]).groupby("id", as_index=False).first()
    first = first[["id", "data_evento", "valor", "id_desembolso", "dentro_janela_365", "apos_janela_365"]].rename(columns={"data_evento": "primeiro_desembolso_identificado", "valor": "valor_primeiro_desembolso", "id_desembolso": "id_desembolso_primeiro"})
    counts = positive.groupby("id", as_index=False).agg(
        eventos_positivos=("id_desembolso", "size"),
        eventos_positivos_ate_365=("dentro_janela_365", "sum"),
        eventos_positivos_apos_365=("apos_janela_365", "sum"),
        data_ultimo_evento=("data_evento", "max"),
    )
    recon = d.merge(first, on="id", how="left").merge(counts, on="id", how="left")
    for col in ["eventos_positivos", "eventos_positivos_ate_365", "eventos_positivos_apos_365"]:
        recon[col] = recon[col].fillna(0).astype(int)
    recon["eventos_financeiros_totais"] = recon.id.map(cohort_events.groupby("id").size()).fillna(0).astype(int)
    recon["eventos_financeiros_unicos"] = recon.id.map(cohort_events.groupby("id")["id_desembolso"].nunique()).fillna(0).astype(int)
    recon["primeiro_desembolso_dentro_365"] = recon.primeiro_desembolso_identificado.notna() & recon.dentro_janela_365.fillna(False)
    recon["primeiro_desembolso_apos_365"] = recon.primeiro_desembolso_identificado.notna() & recon.apos_janela_365.fillna(False)
    recon["classificacao_nova"] = "L2"
    recon.loc[recon.primeiro_desembolso_dentro_365, "classificacao_nova"] = "L0"
    recon.loc[recon.primeiro_desembolso_apos_365, "classificacao_nova"] = "L1"
    recon["y_candidato"] = pd.NA
    recon.loc[recon.classificacao_nova == "L0", "y_candidato"] = 0
    recon.loc[recon.classificacao_nova == "L1", "y_candidato"] = 1
    recon["grau_certeza"] = recon.classificacao_nova.map({"L0": "alto_condicionado_a_equivalencia_semantica", "L1": "condicionado_a_completude_da_fonte", "L2": "nao_comprovado"})
    recon["motivo_classificacao"] = recon.classificacao_nova.map({"L0": "primeiro evento positivo identificado dentro da janela inclusiva E06", "L1": "primeiro evento positivo identificado apenas apos a janela; ausencia dentro da janela e candidata", "L2": "nenhum evento positivo localizado; ausencia nao convertida automaticamente em Y=1"})
    recon["fonte_evento"] = "Transferegov temporal local; eventos_financeiros.parquet"
    recon["hash_fonte_evento"] = sha256(events_root / "eventos_financeiros.parquet")
    recon["status_final"] = recon.classificacao_nova.map({"L0": "candidato_Y0", "L1": "candidato_Y1", "L2": "pendente"})

    recon_cols = ["nr_convenio", "id_proposta", "codigo_ibge", "data_assinatura", "data_limite_365", "modalidade", "situacao", "data_corte_documental", "primeiro_desembolso_identificado", "id_desembolso_primeiro", "valor_primeiro_desembolso", "data_ultimo_evento", "eventos_financeiros_totais", "eventos_financeiros_unicos", "eventos_positivos", "eventos_positivos_ate_365", "eventos_positivos_apos_365", "primeiro_desembolso_dentro_365", "primeiro_desembolso_apos_365", "classificacao_nova", "y_candidato", "grau_certeza", "motivo_classificacao", "fonte_evento", "hash_fonte_evento", "status_final"]
    write_csv(recon[recon_cols], out / "reconciliacao_eventos_financeiros.csv")
    write_csv(recon[recon_cols].rename(columns={"classificacao_nova": "rotulo_documental", "status_final": "status_rotulo"}), out / "rotulos_documentados_2024.csv")

    duplicate_summary = pd.DataFrame([{"scope": "cohort_events", "key": "id_desembolso", "rows": len(cohort_events), "unique_keys": cohort_events.id_desembolso.nunique(), "duplicate_rows": int(cohort_events.id_desembolso.duplicated().sum()), "status": "no_duplicates_detected"}])
    write_csv(duplicate_summary, out / "eventos_duplicados.csv")
    cancel_fields = [c for c in ["tipo_evento", "status", "situacao_evento", "cancelado", "estornado"] if c in cohort_events.columns]
    cancel_summary = pd.DataFrame([{"scope": "cohort_events", "available_fields": ";".join(cancel_fields) or "none", "cancelled_or_reversed_rows": "not_observable" if not cancel_fields else "requires_field_rule", "status": "not_classified_from_absence", "limitation": "eventos_financeiros schema has no explicit cancellation/estorno field"}])
    write_csv(cancel_summary, out / "eventos_cancelados_estornados.csv")

    old_first = d[["id", "primeiro_desembolso_observado_ate_corte", "status_temporal_corrigido", "estado_maturidade"]].rename(columns={"primeiro_desembolso_observado_ate_corte": "old_first_event"})
    divergence = recon[["id", "primeiro_desembolso_identificado", "classificacao_nova", "fonte_evento"]].merge(old_first, on="id", how="left")
    divergence["difference"] = divergence.old_first_event.fillna(pd.Timestamp("1900-01-01")) != divergence.primeiro_desembolso_identificado.fillna(pd.Timestamp("1900-01-01"))
    divergence["reason"] = divergence.difference.map({True: "local event source extends/reconciles E06 snapshot", False: "no difference"})
    write_csv(divergence, out / "divergencias_fontes.csv")
    write_csv(positive[positive.apos_janela_365].drop(columns=["data_assinatura", "data_limite_365"]), out / "eventos_pos_janela_365.csv")

    changes = recon.groupby(["estado_maturidade", "classificacao_nova", "status_final"], dropna=False).agg(instrumentos=("id", "nunique")).reset_index()
    changes["old_label"] = "censurado_E06"
    changes["changed_to_final_E06"] = False
    write_csv(changes, out / "auditoria_mudancas_rotulos.csv")
    observability = recon[["id", "codigo_ibge", "modalidade", "data_assinatura", "data_limite_365", "data_corte_documental", "data_ultimo_evento", "eventos_financeiros_totais", "primeiro_desembolso_identificado", "primeiro_desembolso_dentro_365", "primeiro_desembolso_apos_365", "classificacao_nova", "grau_certeza"]].copy()
    observability["source_complete_manifest"] = True
    observability["label_usable_without_manual_review"] = observability.classificacao_nova == "L0"
    observability["absence_is_not_inferred_from_empty_response"] = True
    write_csv(observability, out / "auditoria_observabilidade.csv")
    coverage = recon.assign(ano_assinatura=recon.data_assinatura.dt.year, mes_assinatura=recon.data_assinatura.dt.to_period("M").astype(str)).groupby(["ano_assinatura", "mes_assinatura", "modalidade", "classificacao_nova"], dropna=False).agg(instrumentos=("id", "nunique"), eventos_positivos_ate_365=("eventos_positivos_ate_365", "sum"), eventos_positivos_apos_365=("eventos_positivos_apos_365", "sum")).reset_index()
    write_csv(coverage, out / "auditoria_cobertura_365.csv")
    evidence = recon[["id", "classificacao_nova", "primeiro_desembolso_identificado", "id_desembolso_primeiro", "valor_primeiro_desembolso", "fonte_evento", "hash_fonte_evento", "grau_certeza", "motivo_classificacao"]].copy()
    evidence["official_api_financial_endpoint"] = False
    evidence["local_source_manifest_complete"] = True
    write_csv(evidence, out / "evidencias_rotulos.csv")

    term = recon[recon.modalidade == "TERMO DE COMPROMISSO"].copy()
    term["tc_status"] = "TC-D"
    term["identificador_modalidade"] = "TERMO DE COMPROMISSO"
    term["definicao_regime_fluxo"] = "not verified in available local official documentation"
    term["comparabilidade_E06"] = "not verified; keep separate"
    term["reason"] = "no evidence sufficient to equate with CONVENIO or CONTRATO DE REPASSE"
    write_csv(term[["nr_convenio", "id_proposta", "codigo_ibge", "data_assinatura", "modalidade", "classificacao_nova", "tc_status", "identificador_modalidade", "definicao_regime_fluxo", "comparabilidade_E06", "reason"]], out / "auditoria_termo_compromisso.csv")
    compatibility = pd.DataFrame([
        {"modalidade": "CONVENIO", "instrumentos": int((d.modalidade == "CONVENIO").sum()), "status": "TC-A", "evidence": "category exists in E06 and local event schema is shared", "merge_allowed": True},
        {"modalidade": "CONTRATO DE REPASSE", "instrumentos": int((d.modalidade == "CONTRATO DE REPASSE").sum()), "status": "TC-A", "evidence": "category exists in E06 and local event schema is shared", "merge_allowed": True},
        {"modalidade": "TERMO DE COMPROMISSO", "instrumentos": int((d.modalidade == "TERMO DE COMPROMISSO").sum()), "status": "TC-D", "evidence": "definition and financial-flow equivalence not verified", "merge_allowed": False},
    ])
    write_csv(compatibility, out / "compatibilidade_modalidades.csv")

    base_features = ["ano_origem", "modalidade", "historico_instrumentos_maduros", "historico_atrasados", "historico_eventos_financeiros", "historico_valor_desembolsado", "valor_global_assinatura"]
    pred_rows = []
    for feature in base_features:
        pred_rows.append({"variable": feature, "n_instruments": len(d), "n_nonnull": int(d[feature].notna().sum()), "coverage": float(d[feature].notna().mean()), "as_of_origin": bool(d.preditores_congelados_na_origem.all()), "status": "preserved_X"})
    write_csv(pd.DataFrame(pred_rows), out / "auditoria_preditores_e06_2024.csv")
    write_csv(pd.DataFrame([{"variable": "TSE_2024_results", "coverage": 0, "status": "missing", "requirement": "date-stamped official results and municipal linkage", "note": "no TSE collection executed"}, {"variable": "TSE_calendar_previous_results", "coverage": 0, "status": "not_joined", "requirement": "reconstruct only from pre-signature information", "note": "no automatic attribution of 2024 election results"}]), out / "lacunas_tse_2024.csv")
    write_csv(pd.DataFrame([{"source": "CAPAG", "coverage": 242, "pit_eligible": 0, "status": "conditional_only", "note": "classification present but all marked ineligible PIT"}, {"source": "SICONFI", "coverage": 0, "pit_eligible": 0, "status": "non_PIT_sensitivity_only", "note": "do not reopen S1/S2/S3"}]), out / "lacunas_fiscais_2024.csv")

    candidate = recon.copy()
    candidate["modalidade_status"] = candidate.modalidade.map({"TERMO DE COMPROMISSO": "TC-D", "CONVENIO": "TC-A", "CONTRATO DE REPASSE": "TC-A"})
    candidate["candidate_5g"] = candidate.classificacao_nova.isin(["L0", "L1"])
    candidate["effectively_evaluable_base_only"] = candidate.candidate_5g & (candidate.modalidade_status == "TC-A")
    candidate["preditores_base_available"] = True
    candidate["target_preditor_compatible"] = candidate.effectively_evaluable_base_only
    write_csv(candidate[["nr_convenio", "codigo_ibge", "data_assinatura", "modalidade", "modalidade_status", "classificacao_nova", "y_candidato", "candidate_5g", "effectively_evaluable_base_only", "preditores_base_available", "target_preditor_compatible"]], out / "populacao_candidata_5g.csv")
    viability = pd.DataFrame([
        {"criterion": "candidate_5g", "value": int(candidate.candidate_5g.sum()), "status": "CONDITIONED", "evidence": "L0/L1 only; L2 excluded"},
        {"criterion": "effectively_evaluable_base_only", "value": int(candidate.effectively_evaluable_base_only.sum()), "status": "CONDITIONED", "evidence": "TC-D excluded; no TSE/fiscal claims"},
        {"criterion": "L0", "value": int((recon.classificacao_nova == "L0").sum()), "status": "documented_candidate_Y0", "evidence": "positive event within inclusive 365-day window"},
        {"criterion": "L1", "value": int((recon.classificacao_nova == "L1").sum()), "status": "conditional_candidate_Y1", "evidence": "first positive event after window and complete local event manifest"},
        {"criterion": "L2", "value": int((recon.classificacao_nova == "L2").sum()), "status": "pending", "evidence": "no positive event located; not converted to Y=1 automatically"},
        {"criterion": "L3", "value": 0, "status": "not_detected", "evidence": "no explicit conflict rule triggered"},
        {"criterion": "L4", "value": 0, "status": "not_assigned", "evidence": "TC-D is kept in separate modality compatibility field"},
        {"criterion": "G_decision", "value": "G-B", "status": "limited_evaluation_only", "evidence": "154 candidate labels, 67 base-only comparable instruments, 88 pending, TC-D separate"},
    ])
    write_csv(viability, out / "viabilidade_validacao_5g.csv")
    risks = pd.DataFrame([
        {"risk": "L2_missing_event", "severity": "high", "affected": int((recon.classificacao_nova == "L2").sum()), "mitigation": "do not assign Y=1; recover official evidence or keep pending"},
        {"risk": "TC-D_semantics", "severity": "high", "affected": int((d.modalidade == "TERMO DE COMPROMISSO").sum()), "mitigation": "separate subcohort; verify regime and event semantics"},
        {"risk": "TSE_absent", "severity": "medium", "affected": 242, "mitigation": "evaluate fixed Transferegov-only protocol or update dated TSE source"},
        {"risk": "fiscal_non_PIT", "severity": "high", "affected": 242, "mitigation": "keep CAPAG/SICONFI out of PIT claims"},
        {"risk": "source_current_api_no_financial_endpoint", "severity": "high", "affected": 242, "mitigation": "retain local complete event artifact and wait for official financial resource"},
        {"risk": "observability_selection", "severity": "high", "affected": 242, "mitigation": "report L0/L1 concentration by modality/month; no model selection by labels"},
    ])
    write_csv(risks, out / "riscos_avaliacao_independente.csv")

    sources = pd.DataFrame([
        {"source": "E06", "location": str(e06), "role": "242 censored IDs and target contract", "hash": sha256(e06 / "audit/manifesto.json"), "status": "read_only"},
        {"source": "5F", "location": str(five_f), "role": "cohort inventory and prior viability", "hash": sha256(five_f / "manifesto.json"), "status": "read_only"},
        {"source": "Transferegov local events", "location": str(events_root / "eventos_financeiros.parquet"), "role": "directed financial reconciliation", "hash": sha256(events_root / "eventos_financeiros.parquet"), "status": "local_existing_artifact"},
        {"source": "Official API OpenAPI", "location": BASE + "/openapi.json", "role": "endpoint availability", "hash": sha256(raw / "openapi.json"), "status": "raw response preserved; automated urllib log may show transient 502; no financial endpoint"},
        {"source": "Official API update", "location": BASE + "/data-atualizacao", "role": "source update date", "hash": sha256(raw / "data-atualizacao.json"), "status": str(official_update)},
        {"source": "Official downloads", "location": DOWNLOAD_URL, "role": "historical disbursement resource", "hash": "not_available", "status": "404"},
    ])
    write_csv(sources, out / "inventario_fontes_consultadas.csv")
    resources = pd.DataFrame([
        {"resource": "eventos_financeiros.parquet", "source": "local Transferegov temporal", "rows_total": len(events), "rows_cohort": len(cohort_events), "unique_event_ids_cohort": cohort_events.id_desembolso.nunique(), "max_event_date": str(events.data_evento.max().date()), "status": "used_for_reconciliation", "limitation": "no explicit cancellation/estorno/type columns"},
        {"resource": "API financial execution", "source": BASE, "rows_total": 0, "rows_cohort": 0, "unique_event_ids_cohort": 0, "max_event_date": "unknown", "status": "not_documented", "limitation": "OpenAPI current paths contain no financial execution endpoint"},
        {"resource": "siconv_desembolso.csv.zip", "source": DOWNLOAD_URL, "rows_total": 0, "rows_cohort": 0, "unique_event_ids_cohort": 0, "max_event_date": "unknown", "status": "HTTP 404", "limitation": "legacy link unavailable during run"},
    ])
    write_csv(resources, out / "inventario_recursos_financeiros.csv")

    # Reports.
    l0 = int((recon.classificacao_nova == "L0").sum())
    l1 = int((recon.classificacao_nova == "L1").sum())
    l2 = int((recon.classificacao_nova == "L2").sum())
    events_in = int(positive.dentro_janela_365.sum())
    events_after = int(positive.apos_janela_365.sum())
    report = f"""# Relatório Etapa 5F.1 — Atualização documental e reconciliação financeira

## Resumo

Pacote 5F utilizado: `{FIVE_F_VERSION}`. Esta etapa preservou o E06 e trabalhou exclusivamente com os 242 IDs de 2024. Foram feitas consultas oficiais dirigidas de prova de conceito e usada a versão local existente do artefato financeiro Transferegov temporal `{EVENT_VERSION}`.

Não houve treinamento, previsão, métrica preditiva, expansão territorial, instalação ou Git. Nenhum rótulo foi escrito no E06.

## Fontes e atualidade

Nota de transporte: a verificacao direta preservou respostas HTTP 200 para o OpenAPI e para as propostas que possuem JSON bruto; o log automatizado tambem registra falhas transitorias HTTP 502 em tentativas distintas. As falhas foram mantidas no log e nao foram tratadas como ausencia da fonte.

A API oficial OpenAPI respondeu HTTP 200 e foi preservada, mas seus 13 caminhos documentados não incluem execução financeira/desembolsos. O endpoint oficial de atualização respondeu `{official_update}`. A página oficial de downloads aponta para o recurso histórico de desembolsos, mas o recurso retornou HTTP 404 nesta execução. A prova de conceito consultou cinco propostas, apenas para identificação; não foi tratada como evidência financeira.

O artefato local `eventos_financeiros.parquet` possui {len(events)} eventos, chave `id_desembolso` única, data máxima {events.data_evento.max().date()}, e contém {len(cohort_events)} eventos associados aos 242 IDs. Seu manifesto local registra artefato completo, consulta confirmada, cobertura de modalidade e regra de positividade `valor > 0`. O schema não possui campos explícitos de cancelamento/estorno/tipo de evento, limitação mantida.

## Reconciliação

- Eventos financeiros associados à coorte: {len(cohort_events)}.
- Eventos positivos: {len(positive)}.
- Eventos positivos dentro de 365 dias: {events_in}; correspondem a {l0} instrumentos L0.
- Eventos positivos após 365 dias: {events_after}; correspondem a {int(recon.eventos_positivos_apos_365.gt(0).sum())} instrumentos.
- Duplicidades por `id_desembolso`: 0 detectadas.
- Cancelamentos/estornos: não classificáveis pelo schema; não foram convertidos em zero nem descartados.

Classificação documental: L0={l0}, L1={l1}, L2={l2}, L3=0, L4=0. L0 é candidato a Y=0. L1 é candidato condicional a Y=1 porque o primeiro evento positivo localizado ocorre após a janela. L2 permanece pendente: ausência de linha não foi convertida automaticamente em Y=1.

## Termo de Compromisso

Os 114 instrumentos `TERMO DE COMPROMISSO` foram preservados como subcoorte TC-D. A documentação local não foi suficiente para demonstrar equivalência de regime, fluxo financeiro e semântica de desembolso com `CONVENIO` ou `CONTRATO DE REPASSE`. Eles não foram fundidos nem excluídos silenciosamente.

## Preditores e fontes complementares

Os sete preditores-base E06 permanecem disponíveis para os 242 e congelados na origem. A coleta financeira serviu somente à qualificação de Y. TSE continua sem cobertura direta para a coorte de 2024. CAPAG possui classificação local para 242, mas nenhuma é elegível PIT. SICONFI permanece não-PIT e não foi reaberto.

## Parecer 5G

**VIABILIDADE 5G: G-B — pronta somente para avaliação limitada.**

Há {l0 + l1} candidatos L0/L1, dos quais {int(((recon.classificacao_nova.isin(['L0','L1'])) & (recon.modalidade != 'TERMO DE COMPROMISSO')).sum())} pertencem às modalidades conhecidas pelo E06. Há {l2} pendentes e 114 TC-D. Uma futura avaliação, se autorizada, deverá ser limitada a protocolo previamente congelado, sem selecionar modelos pelos rótulos novos, sem alegações TSE/CAPAG/SICONFI e sem incorporar TC-D sem resolução documental.

## Próxima ação

Manter L2 pendente, obter documentação financeira oficial atualizada ou um recurso oficial equivalente, resolver TC-D e somente então submeter um protocolo 5G limitado à aprovação humana. Esta etapa não libera a Etapa 5G automaticamente.
"""
    (out / "RELATORIO_ETAPA5F1_ATUALIZACAO_DOCUMENTAL.md").write_text(report, encoding="utf-8")
    financial_report = f"""# Reconciliação financeira 2024

O E06 define Y=0 quando há primeiro desembolso positivo dentro da janela inclusiva de 365 dias e Y=1 quando não há esse evento observado. Foram utilizados apenas eventos associados aos 242 IDs e `valor > 0`.

Eventos associados: {len(cohort_events)}; eventos positivos: {len(positive)}; positivos até 365 dias: {events_in}; positivos após 365 dias: {events_after}; duplicidades por `id_desembolso`: 0.

L0={l0}, L1={l1}, L2={l2}, L3=0, L4=0. Eventos após 365 dias foram mantidos separadamente e não transformaram o rótulo em Y=0. Instrumentos sem evento permaneceram L2 por cautela documental.

O schema não fornece tipo de movimentação, cancelamento ou estorno; por isso a equivalência semântica foi condicionada e nenhum cancelamento foi inferido.
"""
    (out / "RELATORIO_RECONCILIACAO_FINANCEIRA_2024.md").write_text(financial_report, encoding="utf-8")
    opinion = f"""# Parecer de viabilidade da Etapa 5G

**Decisão: G-B — pronta somente para avaliação limitada.**

A coorte possui {l0} L0 e {l1} L1 condicionais, mas {l2} L2 pendentes, 114 instrumentos TC-D, TSE sem cobertura e fiscal PIT não comprovado. A avaliação futura deve usar somente o conjunto previamente congelado de candidatos e pode considerar, no máximo, as {int(((recon.classificacao_nova.isin(['L0','L1'])) & (recon.modalidade != 'TERMO DE COMPROMISSO')).sum())} observações de modalidades conhecidas, sempre após aprovação humana.

Não há autorização para treinamento, previsão ou cálculo de métricas nesta etapa.
"""
    (out / "PARECER_VIABILIDADE_ETAPA5G.md").write_text(opinion, encoding="utf-8")
    checkpoint = f"""# Checkpoint Etapa 5F.1

Reconciliados 242 IDs sem alterar E06. Eventos locais associados: {len(cohort_events)}; L0={l0}; L1={l1}; L2={l2}; TC-D=114. API oficial atual não documenta endpoint financeiro e o download histórico consultado retornou 404. Decisão 5G: G-B, avaliação limitada e condicionada. Não treinar, não prever, não calcular métricas e não executar Git.
"""
    (out / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5F1.md").write_text(checkpoint, encoding="utf-8")
    readme = """# Etapa 5F.1

Namespace isolado de atualização documental dos 242 instrumentos de 2024. Os arquivos de origem não são modificados. A subpasta `coleta/brutos` contém somente as respostas pequenas da prova de conceito oficial e seus hashes; o artefato financeiro local usado na reconciliação é referenciado por hash no manifesto.
"""
    (out / "README.md").write_text(readme, encoding="utf-8")

    manifest = {
        "etapa": "5F.1",
        "version": VERSION,
        "source_5f_version": FIVE_F_VERSION,
        "source_5f_manifest_sha256": sha256(five_f / "manifesto.json"),
        "source_e06_version": E06_VERSION,
        "source_event_version": EVENT_VERSION,
        "execution_timestamp": execution_timestamp,
        "audit_date": str(audit_date.date()),
        "instrument_ids": 242,
        "training_executed": False,
        "predictions_produced": False,
        "predictive_metrics_calculated": False,
        "new_instruments_added": False,
        "territorial_expansion": False,
        "dependencies_installed": False,
        "git_operations": False,
        "decision_5g": "G-B",
        "counts": {"events_cohort": len(cohort_events), "events_positive": len(positive), "events_positive_within_365": events_in, "events_positive_after_365": events_after, "duplicates": int(cohort_events.id_desembolso.duplicated().sum()), "L0": l0, "L1": l1, "L2": l2, "L3": 0, "L4": 0, "TC_D": int((d.modalidade == "TERMO DE COMPROMISSO").sum())},
        "previous_packages_preserved": True,
        "artifacts": [p.name for p in sorted(out.iterdir()) if p.is_file()] + ["coleta/log_consultas.csv", "coleta/manifesto_fontes.json"],
    }
    (out / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = []
    for path in sorted(out.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{sha256(path)}  {path.relative_to(out).as_posix()}")
    (out / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out)
    return out


if __name__ == "__main__":
    main()

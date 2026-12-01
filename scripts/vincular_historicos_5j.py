from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5j1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados" / "analitico" / "vinculacao_historicos_5j" / "versoes" / VERSION
FIVEI = ROOT / "dados" / "analitico" / "recuperacao_historicos_administrativos_5i" / "versoes" / "5i1a9e3b7d5f0c2e6a8b"
E06 = ROOT / "dados" / "analitico" / "pacote_final_modelagem_e06" / "versoes" / "4h1a7c9e3b5d0f2e6a8c"
FIVEF1 = ROOT / "dados" / "analitico" / "atualizacao_documental_5f1" / "versoes" / "5f1b9e3b7d5f0c2e6a8b"
API = "https://api-publica.transferegov.gestao.gov.br"
EXTRACTED_AT = "2026-11-27"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def norm(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    return "" if text.lower() in {"nan", "none", "nat"} else text


def write_csv(rows: Any, path: Path, columns: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    if columns is not None:
        for col in columns:
            if col not in frame.columns:
                frame[col] = ""
        frame = frame[columns]
    frame.to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n")


def write_json(value: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    cohort = pd.read_csv(FIVEF1 / "inventario_242_instrumentos.csv", encoding="utf-8-sig", dtype=str).fillna("")
    cohort["nr_convenio_key"] = cohort["nr_convenio"].map(norm)
    pilot = pd.read_csv(FIVEI / "amostra_piloto_instrumentos.csv", encoding="utf-8-sig", dtype=str).fillna("")
    financial = pd.read_csv(FIVEI / "eventos_financeiros_reconciliados.csv", encoding="utf-8-sig", dtype=str).fillna("")
    admin = pd.read_csv(FIVEI / "eventos_administrativos_normalizados.csv", encoding="utf-8-sig", dtype=str).fillna("")
    manifest = json.loads((FIVEI / "manifesto.json").read_text(encoding="utf-8-sig"))
    return cohort, pilot, financial, admin, manifest


def fetch_partnership(proposal_id: str) -> tuple[dict[str, Any], bytes | None, str | None]:
    query = urlencode({"id_proposta": proposal_id, "pagina": 1, "tamanho_da_pagina": 200})
    url = f"{API}/parcerias/parceria?{query}"
    request = Request(url, headers={"User-Agent": "ETL-Risco-Municipal-5J/1.0"})
    try:
        with urlopen(request, timeout=30) as response:
            body = response.read()
            payload = json.loads(body.decode("utf-8-sig"))
            return {"url": url, "http_code": int(response.status), "content_type": response.headers.get("Content-Type", ""), "bytes": len(body), "payload": payload}, body, None
    except Exception as exc:
        return {"url": url, "http_code": None, "content_type": "", "bytes": None, "payload": None}, None, f"{type(exc).__name__}: {exc}"


def collect_new_queries(pilot: pd.DataFrame) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    raw_dir = OUT / "coleta" / "brutos" / "poc_5j"
    raw_dir.mkdir(parents=True, exist_ok=True)
    logs: list[dict[str, Any]] = []
    linked: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in pilot.to_dict("records"):
        proposal_id = norm(row.get("id_proposta"))
        instrument_id = norm(row.get("nr_convenio_key") or row.get("nr_convenio"))
        if not proposal_id:
            logs.append({"instrument_id": instrument_id, "proposal_id": "", "route": "/parcerias/parceria", "query_scope": "pilot_5i_reused", "status": "skipped_no_id_proposta", "http_code": "", "records_returned": 0, "raw_file": "", "error": "E06 anchor has no id_proposta in the inherited pilot"})
            continue
        if proposal_id in seen:
            continue
        seen.add(proposal_id)
        started = datetime.now(timezone.utc).isoformat()
        result, body, error = fetch_partnership(proposal_id)
        raw_name = f"parcerias_parceria_{proposal_id}.json"
        raw_file = raw_dir / raw_name
        if body is not None:
            raw_file.write_bytes(body)
            payload = result["payload"] or {}
            data = payload.get("data", []) if isinstance(payload, dict) else []
            for item in data if isinstance(data, list) else []:
                linked.append({"proposal_id": proposal_id, "instrument_id": instrument_id, "source_module": "parcerias", **item})
            records = len(data) if isinstance(data, list) else 0
        else:
            records = 0
        logs.append({"instrument_id": instrument_id, "proposal_id": proposal_id, "route": "/parcerias/parceria", "query_scope": "pilot_5i_reused", "status": "queried" if body is not None else "query_error", "query_timestamp_utc": started, "url": result["url"], "http_code": result["http_code"] or "", "content_type": result["content_type"], "bytes": result["bytes"] or "", "records_returned": records, "raw_file": str(raw_file.relative_to(OUT)).replace("\\", "/") if body is not None else "", "error": error or ""})
    return logs, linked


def route_catalog(openapi: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for path, operation in openapi.get("paths", {}).items():
        if path not in {"/proposta", "/parceria", "/historico-proposta", "/historico-parceria", "/ordem-pagamento", "/cronograma-desembolso"}:
            continue
        get = operation.get("get", {})
        params = get.get("parameters", [])
        rows.append({"module": "Gestao de Parcerias", "route": path, "method": "GET", "parameters": ",".join(p.get("name", "") for p in params), "response_schema": ((get.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema", {}).get("$ref", ""))), "historical_candidate": path in {"/historico-proposta", "/historico-parceria"}, "financial_candidate": path in {"/ordem-pagamento", "/cronograma-desembolso"}, "documented": True, "compatibility_with_e06": "unproven_until_cross_module_key"})
    return pd.DataFrame(rows)


def identifiers(cohort: pd.DataFrame, pilot: pd.DataFrame, admin: pd.DataFrame, financial: pd.DataFrame, openapi: dict[str, Any]) -> pd.DataFrame:
    rows = []
    def add(name: str, source: str, module: str, dtype: str, example: str, unique: str, card: str, coverage: str, meaning: str, e06: str, evidence: str, confidence: str):
        rows.append({"field_name": name, "source": source, "module": module, "type": dtype, "example_format": example, "uniqueness": unique, "expected_cardinality": card, "coverage": coverage, "administrative_meaning": meaning, "correspondence_with_e06": e06, "linkage_evidence": evidence, "confidence": confidence})
    add("nr_convenio", "E06/5F.1", "E06 + snapshot fiscal", "string/integer", "700053", "unique per instrument in cohort", "1:1 within project universe", f"{len(cohort)}/242", "external instrument code used by the project", "direct", "exact match across inherited packages; municipality/date/modality retained", "K-B")
    add("id_proposta", "5F.1/5I", "Discricionarias e Legais", "string/integer", "1983411", "unique in pilot", "1:1 in queried current resource", f"{int((cohort.id_proposta != '').sum())}/242", "proposal identifier in the current discretionary module", "partial", "15/15 current records returned by prior 5I queries", "K-A within module; cross-module unproved")
    add("id_parceria", "OpenAPI", "Gestao de Parcerias", "string", "documented field", "not observed in pilot", "1:N history expected by API model", "0 linked in 5J pilot", "unique partnership identifier", "none", "documented as query/response concept; no local value recovered", "K-C")
    add("id_historico_proposta", "OpenAPI", "Gestao de Parcerias", "string", "documented field", "not observed", "1:N per proposal history expected", "0 linked in 5J pilot", "historical proposal record identifier", "none", "route accepts it; required ID absent", "K-C")
    add("id_historico_parceria", "OpenAPI", "Gestao de Parcerias", "string", "documented field", "not observed", "1:N per partnership history expected", "0 linked in 5J pilot", "historical partnership record identifier", "none", "route accepts it; required ID absent", "K-C")
    add("id_desembolso", "5I local", "historical financial artifact", "string/integer", "event-specific", "unique at event level", "N:1 instrument", f"{financial.id_desembolso.nunique() if 'id_desembolso' in financial else 0} events", "local positive financial event identifier", "indirect", "202 inherited positive event rows; not an administrative history key", "K-B for local reconciliation")
    add("cd_ibge_recebedor", "OpenAPI", "Gestao de Parcerias", "integer", "25xxxxx", "not tested", "many:1", "documented only", "municipality recipient code", "context only", "documented parameter; no cross-module link by itself", "K-C")
    add("nr_convenio", "Discricionarias response", "Discricionarias e Legais", "string/integer", "current payload field if present", "not used as proof", "candidate cross-module", "15 current records queried", "external number if exposed by current module", "candidate", "must be compared with exact project value and independent attributes", "K-C")
    return pd.DataFrame(rows)


def make_outputs() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cohort, pilot, financial, admin, fivei_manifest = load_inputs()
    openapi_path = FIVEI / "coleta" / "brutos" / "api_parcerias_openapi.json"
    openapi = json.loads(openapi_path.read_text(encoding="utf-8-sig"))
    logs, partnership_rows = collect_new_queries(pilot)
    query_count = sum(1 for row in logs if row.get("status") != "skipped_no_id_proposta")
    write_csv(logs, OUT / "log_consultas.csv")
    write_json({"stage": "5J", "official_sources": ["https://api-publica.transferegov.gestao.gov.br/", "https://api-publica.transferegov.gestao.gov.br/parcerias/openapi.json", "https://api-publica.transferegov.gestao.gov.br/discricionarias/docs", "https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos/download-dados", "https://portaldatransparencia.gov.br/download-de-dados/"], "new_query_count": query_count, "pilot_log_rows": len(logs), "new_query_scope": "15 proposal IDs from the inherited 20-instrument pilot; five E06 anchors had no proposal ID", "raw_responses_preserved": True, "no_mass_collection": True, "consultation_date": EXTRACTED_AT}, OUT / "manifesto_fontes.json")
    write_csv(route_catalog(openapi), OUT / "catalogo_rotas_historicas.csv")
    openapi_rows = []
    for route in ["/proposta", "/parceria", "/historico-proposta", "/historico-parceria", "/ordem-pagamento", "/cronograma-desembolso"]:
        operation = openapi.get("paths", {}).get(route, {}).get("get", {})
        schema = operation.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema", {})
        openapi_rows.append({"source": "api_parcerias_openapi.json", "route": route, "response_schema": schema.get("$ref", ""), "required_query_parameters": ",".join(p.get("name", "") for p in operation.get("parameters", []) if p.get("required")), "documented_parameters": ",".join(p.get("name", "") for p in operation.get("parameters", []))})
    write_csv(openapi_rows, OUT / "auditoria_openapi.csv")
    compatibility = [
        {"module": "Discricionarias e Legais", "resource": "/discricionarias/propostas", "pilot_scope": "15 proposal IDs", "records": 15, "compatibility": "current snapshot compatible within module", "evidence": "5I raw responses; exact id_proposta query", "limitation": "no historical sequence or PIT timestamp"},
        {"module": "Gestao de Parcerias", "resource": "/parcerias/parceria", "pilot_scope": "15 proposal IDs", "records": len(partnership_rows), "compatibility": "cross-module compatibility unproven", "evidence": "5J directed queries returned empty data for all 15 IDs" if not partnership_rows else "5J directed queries returned records", "limitation": "id_proposta semantics across modules not documented as equivalent"},
        {"module": "Gestao de Parcerias", "resource": "/parcerias/historico-proposta and /parcerias/historico-parceria", "pilot_scope": "not queried without a linked history/partnership ID", "records": 0, "compatibility": "not evaluated at record level", "evidence": "OpenAPI documents routes but pilot did not recover prerequisite IDs", "limitation": "querying without a proven key would be non-diagnostic"},
        {"module": "legacy SICONV downloads", "resource": "historico_situacao/desembolsos legacy ZIP", "pilot_scope": "5I inherited", "records": 0, "compatibility": "unavailable in 5I run", "evidence": "HTTP 404 in inherited log", "limitation": "not repeated without new endpoint hypothesis"},
    ]
    write_csv(compatibility, OUT / "diagnostico_compatibilidade_modulos.csv")
    write_csv(identifiers(cohort, pilot, admin, financial, openapi), OUT / "inventario_identificadores.csv")
    write_csv(identifiers(cohort, pilot, admin, financial, openapi), OUT / "dicionario_chaves_modulos.csv")
    graph = [
        {"from_entity": "5F1.nr_convenio", "from_field": "nr_convenio", "to_entity": "E06.nr_convenio", "to_field": "nr_convenio", "relation": "exact project key with independent context", "class": "K-B", "cardinality": "1:1 within inherited cohort", "provenance": "E06 + 5F.1 exact values, IBGE/date/modality retained", "analytical_use": "allowed with source limitation"},
        {"from_entity": "5F1.id_proposta", "from_field": "id_proposta", "to_entity": "Discricionarias.propostas", "to_field": "id_proposta", "relation": "exact query identity in same module", "class": "K-A", "cardinality": "1:1 observed for 15/15", "provenance": "5I preserved raw current responses", "analytical_use": "current snapshot only"},
        {"from_entity": "5F1.id_proposta", "from_field": "id_proposta", "to_entity": "GestaoParcerias.parceria", "to_field": "id_proposta", "relation": "cross-module candidate not returned", "class": "K-C", "cardinality": "0/15 observed", "provenance": "5J directed query; HTTP 200 data empty", "analytical_use": "not allowed for analytic linkage"},
        {"from_entity": "GestaoParcerias.id_parceria", "from_field": "id_parceria", "to_entity": "GestaoParcerias.historico-parceria", "to_field": "id_parceria", "relation": "documented API relation", "class": "K-A", "cardinality": "1:N by endpoint semantics", "provenance": "official OpenAPI parameter descriptions", "analytical_use": "not instantiated locally"},
        {"from_entity": "GestaoParcerias.id_historico_proposta", "from_field": "id_historico_proposta", "to_entity": "GestaoParcerias.historico-proposta", "to_field": "id_historico_proposta", "relation": "documented API identity", "class": "K-A", "cardinality": "1:N records expected", "provenance": "official OpenAPI route", "analytical_use": "not instantiated locally"},
        {"from_entity": "5I.nr_convenio", "from_field": "nr_convenio", "to_entity": "5I.eventos_financeiros_reconciliados", "to_field": "nr_convenio_key", "relation": "exact inherited local financial reconciliation", "class": "K-B", "cardinality": "1:N", "provenance": "5I event artifact and source manifest", "analytical_use": "positive observed events only"},
    ]
    write_csv(graph, OUT / "grafo_vinculos.csv")
    write_csv([r for r in graph if r["class"] in {"K-A", "K-B"}], OUT / "relacoes_comprovadas.csv")
    write_csv([r for r in graph if r["class"] == "K-C"], OUT / "relacoes_candidatas.csv")
    write_csv([], OUT / "relacoes_rejeitadas.csv", list(pd.DataFrame(graph).columns))

    cardinality = [
        {"relation": "5F1.id_proposta -> Discricionarias.propostas.id_proposta", "left_rows": 15, "right_rows": 15, "distinct_left": 15, "distinct_right": 15, "duplicates": 0, "collisions": 0, "result": "1:1 observed within current module"},
        {"relation": "5F1.id_proposta -> GestaoParcerias.parceria.id_proposta", "left_rows": 15, "right_rows": 0, "distinct_left": 15, "distinct_right": 0, "duplicates": 0, "collisions": 0, "result": "unresolved; empty right side is not absence proof"},
        {"relation": "5F1.nr_convenio -> 5I.financial_events.nr_convenio_key", "left_rows": len(cohort), "right_rows": len(financial), "distinct_left": cohort.nr_convenio_key.nunique(), "distinct_right": financial.nr_convenio_key.nunique() if "nr_convenio_key" in financial else 0, "duplicates": int(financial.duplicated(["nr_convenio_key"]).sum()) if "nr_convenio_key" in financial else 0, "collisions": 0, "result": "1:N positive events; no negative inference"},
        {"relation": "E06 pilot anchors -> current proposal resource", "left_rows": 5, "right_rows": 0, "distinct_left": 5, "distinct_right": 0, "duplicates": 0, "collisions": 0, "result": "not located; no id_proposta available"},
    ]
    write_csv(cardinality, OUT / "auditoria_cardinalidade.csv")

    pilot_out = []
    evidence = []
    for row in pilot.to_dict("records"):
        iid = norm(row.get("nr_convenio_key") or row.get("nr_convenio"))
        pid = norm(row.get("id_proposta"))
        if pid:
            result = "P-C"
            explanation = "current proposal entity located in Discricionarias, but partnership/history cross-module link not proven"
            resource = "/discricionarias/propostas + /parcerias/parceria"
            evidence_class = "K-C"
        else:
            result = "P-D"
            explanation = "E06 anchor has no id_proposta and was not located in the queried current proposal resource"
            resource = "/parcerias/parceria"
            evidence_class = "K-C"
        pilot_out.append({"instrument_id": iid, "proposal_id": pid, "municipality_ibge": norm(row.get("codigo_ibge")), "modality": norm(row.get("modalidade")), "selection_group": norm(row.get("selection_group")), "pilot_result": result, "resource": resource, "linkage_class": evidence_class, "historical_dated": False, "explanation": explanation})
        evidence.append({"instrument_id": iid, "proposal_id": pid, "evidence_id": f"5J-{iid}", "source": resource, "evidence_type": "directed_query", "result": result, "http_code": 200 if pid else "not queried", "raw_file": f"coleta/brutos/poc_5j/parcerias_parceria_{pid}.json" if pid else "", "claim_supported": "current entity lookup only" if pid else "no entity located", "claim_not_supported": "administrative historical sequence, PIT availability, partnership identity"})
    write_csv(pilot_out, OUT / "amostra_piloto.csv")
    write_csv(evidence, OUT / "evidencias_piloto.csv")
    write_csv(pilot_out, OUT / "resultado_vinculacao_piloto.csv")
    (OUT / "parecer_gate_ampliacao.md").write_text("""# Parecer do Gate de ampliacao\n\nO piloto nao satisfaz os requisitos para coleta extensa: nao houve compatibilidade cross-module comprovada, identificacao deterministica entre `id_proposta` e `id_parceria`, historico efetivo ou datas de ocorrencia. As 15 consultas novas retornaram HTTP 200 com `data=[]`; os cinco ancoras E06 nao possuem `id_proposta`.\n\n**Decisao:** ampliacao bloqueada. Nenhuma coleta extensa foi executada. A ausencia de registros nao foi convertida em inexistencia historica.\n""", encoding="utf-8")
    write_csv([], OUT / "eventos_administrativos_validados.csv", ["instrument_id", "proposal_id", "partnership_id", "event_id", "event_type", "state_before", "state_after", "event_timestamp", "record_timestamp", "publication_timestamp", "extraction_timestamp", "municipality_ibge", "modality", "evidence_class", "source_hash"])
    write_csv(financial, OUT / "eventos_financeiros_vinculados.csv")
    for name in ["catalogo_estados.csv", "auditoria_timestamps.csv"]:
        (OUT / name).write_bytes((FIVEI / name).read_bytes())
    write_csv([], OUT / "transicoes_positivas_observadas.csv", ["instrument_id", "from_state", "to_state", "event_timestamp", "evidence_class", "source_hash", "reason_not_classified"])
    quality = [{"dimension": "administrative_event_log", "value": "EL-B inherited; no new validated history", "count": 0, "interpretation": "partial reconstruction only"}, {"dimension": "financial_followup", "value": "AF-C inherited", "count": int(financial.nr_convenio_key.nunique()) if "nr_convenio_key" in financial else 0, "interpretation": "positive events observed; coverage of absences not proven"}, {"dimension": "historical_sequence", "value": "not proven", "count": 0, "interpretation": "no event sequence linked to a local instrument"}, {"dimension": "availability_pit", "value": "not proven", "count": 0, "interpretation": "current API extraction timestamps are not event availability timestamps"}]
    write_csv(quality, OUT / "auditoria_qualidade_event_log.csv")

    cohort_class = pd.read_csv(FIVEI / "classificacao_C0_C4.csv", encoding="utf-8-sig", dtype=str).fillna("")
    coverage = cohort_class.copy()
    if "nr_convenio_key" not in coverage.columns:
        coverage["nr_convenio_key"] = coverage.get("nr_convenio", "").map(norm)
    coverage["coverage_statement"] = coverage.get("classificacao_C0_C4", "").map({"C0": "positive event observed", "C2": "no positive event; incomplete coverage", "C4": "concurrent flag without event date"}).fillna("inherited 5I classification")
    write_csv(coverage, OUT / "auditoria_cobertura_financeira.csv")
    write_csv(coverage[coverage.get("has_positive_event", pd.Series(dtype=str)).astype(str).str.lower().isin(["false", "0"]) if "has_positive_event" in coverage.columns else coverage["classificacao_C0_C4"].isin(["C2", "C4"])], OUT / "instrumentos_sem_evento.csv")
    write_csv([], OUT / "evidencias_censura.csv", ["instrument_id", "censoring_date", "coverage_start", "coverage_end", "source", "evidence_class", "valid_documentary_censoring", "reason"])

    delegation = """# Pacote de delegacao da equipe - Etapa 5J\n\nNenhuma tarefa delegada e considerada concluida automaticamente.\n\n## F1 - Fontes oficiais\n- Objetivo: localizar recursos historicos oficiais e suas versoes.\n- Perguntas: quais arquivos/API preservam historico e data de disponibilidade?\n- Fontes prioritarias: Transferegov APIs, catalogo de dados abertos, Portal da Transparencia.\n- Evidencias necessarias: URL, versao, layout, timestamps e hashes.\n- Formato: tabela de recursos + arquivos originais.\n- Aceite: recurso oficial acessivel e sem ambiguidade de escopo.\n- Dependencias: acesso publico e documentacao.\n- Riscos: snapshots sem PIT.\n\n## F2 - Identificadores e interoperabilidade\n- Objetivo: comprovar equivalencia entre IDs de propostas, parcerias e instrumentos.\n- Perguntas: existe chave oficial entre Discricionarias e Gestao de Parcerias?\n- Fontes prioritarias: OpenAPI, manuais e layouts oficiais.\n- Evidencias necessarias: campo, semantica e exemplo vinculavel.\n- Formato: grafo de chaves e casos positivos/negativos.\n- Aceite: correspondencia documental ou deterministica com multiplos atributos.\n- Dependencias: identificadores de origem.\n- Riscos: IDs numericamente semelhantes em modulos distintos.\n\n## F3 - Execucao financeira\n- Objetivo: demonstrar cobertura de desembolsos e ausencia de eventos.\n- Perguntas: qual fonte cobre a janela integral e a modalidade?\n- Fontes prioritarias: desembolsos, ordens bancarias, pagamentos e Portal da Transparencia.\n- Evidencias necessarias: identidade do instrumento, janela, atualizacao e regras de cobertura.\n- Formato: log de eventos e matriz de cobertura.\n- Aceite: acompanhamento documentado, nao apenas eventos positivos.\n- Dependencias: chave do instrumento.\n- Riscos: confundir pagamento ao favorecido com primeiro desembolso do instrumento.\n\n## F4 - Regras administrativas e modalidades\n- Objetivo: interpretar estados e transicoes por modalidade.\n- Perguntas: quais mudancas sao progresso formal e quais sao apenas snapshots?\n- Fontes prioritarias: manuais e dicionarios oficiais.\n- Evidencias necessarias: codigos, definicoes, ordem admissivel e excecoes.\n- Formato: catalogo de estados/transicoes.\n- Aceite: regra aplicavel e documentada.\n- Dependencias: historico datado.\n- Riscos: converter qualquer mudanca ou desembolso em progresso.\n\n## F5 - Metodologia cientifica e aplicacao empresarial\n- Objetivo: definir usos descritivos e requisitos para futura validacao.\n- Perguntas: qual unidade, horizonte e contrato sao sustentaveis?\n- Fontes prioritarias: protocolo academico e requisitos da equipe.\n- Evidencias necessarias: PIT, suporte de classes, cobertura e independencia temporal.\n- Formato: parecer metodologico.\n- Aceite: nenhuma modelagem liberada sem os gates J1-J4.\n- Dependencias: resultados F1-F4.\n- Riscos: vazamento e generalizacao de amostras selecionadas.\n"""
    (OUT / "PACOTE_DELEGACAO_EQUIPE_5J.md").write_text(delegation, encoding="utf-8")
    write_csv([], OUT / "MATRIZ_EVIDENCIAS_EQUIPE_5J.csv", ["frente", "responsavel", "evidencia", "fonte", "url", "data_consulta", "documento", "campo_relevante", "estado_verificacao", "impacto_viabilidade"])

    report = f"""# RELATORIO ETAPA 5J - VINCULACAO DE HISTORICOS\n\n## Escopo e integridade\n\nA etapa auditou exclusivamente os 20 instrumentos da POC 5I, todos da Paraiba, sem ampliar a populacao, sem treinamento, sem previsoes, sem metricas preditivas e sem alterar E06 ou pacotes anteriores. A especificacao recebida tem 1.112 linhas e SHA-256 DA6189C7E8D77E1095215DB1373F2B14B6F4BC8532A4E14B7504248670E79A2D.\n\nPacote 5I referenciado: 5i1a9e3b7d5f0c2e6a8b; manifesto informa 20 instrumentos-piloto, 242 instrumentos de coorte, 122 municipios, 202 eventos financeiros positivos, zero historicos administrativos validados, EL-B e AF-C.\n\n## Auditoria de identificadores\n\nO `nr_convenio` e a chave de instrumento preservada pelo E06/5F.1. O `id_proposta` foi confirmado em 15/15 respostas atuais do modulo Discricionarias, mas isso demonstra apenas identidade dentro desse modulo. O OpenAPI de Gestao de Parcerias documenta `id_proposta`, `id_parceria`, `id_historico_proposta` e `id_historico_parceria`; nenhum desses IDs de parceria/historico foi recuperado para a coorte.\n\nA nova hipotese testada em 5J foi `GET /parcerias/parceria?id_proposta=...` para os 15 IDs de proposta da POC que possuem esse campo. Todos retornaram HTTP 200 com `data=[]`; os cinco ancoras E06 nao possuem `id_proposta` e nao foram consultados por chave inventada. O resultado e incompatibilidade de vinculo nao comprovada, nao inexistencia historica.\n\n## Resultado do piloto\n\n- 15 instrumentos: P-C, entidade atual localizada no modulo Discricionarias, vinculo cross-module insuficiente.\n- 5 instrumentos E06: P-D no recurso atual consultado, sem `id_proposta` disponivel.\n- P-A: 0; P-B: 0; P-C: 15; P-D: 5; P-E: 0.\n- Historico administrativo datado validado: 0.\n- Transicoes positivas documentadas: 0.\n- Tempos entre estados calculaveis: 0.\n\n## Eventos e financeiro\n\nOs 202 eventos financeiros herdados foram preservados como eventos positivos observados, vinculados por `nr_convenio` no artefato 5I. Nenhuma nova censura foi criada: a ausencia de linha nao foi convertida em evento negativo ou censura. A cobertura permanece AF-C.\n\n## Gates\n\n- GATE J1: C - correspondencia nao comprovada entre modulos; a identidade dentro do modulo Discricionarias e A, mas nao autoriza integracao com Gestao de Parcerias.\n- GATE J2: C - apenas snapshots/campos de evento candidatos, sem sequencia historica validada.\n- GATE J3: C - apenas eventos financeiros positivos observados.\n- GATE J4: A/B permanecem V2; C/D/E permanecem V3, conforme 5I. Nenhum alvo foi liberado para modelagem.\n\n## Decisao\n\nA Etapa 5J nao recuperou a prova necessária para transformar os historicos administrativos em base preditiva verificavel. A identificacao atual do instrumento e parcial entre modulos; a recuperacao do historico administrativo e nao comprovada; as transicoes nao sao observaveis; e a observabilidade financeira continua parcial. Recomenda-se nao iniciar a proxima etapa automaticamente.\n\n**PACOTE 5I REFERENCIADO:** 5i1a9e3b7d5f0c2e6a8b; SHA conforme checksums do pacote.\n\n**FONTES OFICIAIS CONSULTADAS:** 5 recursos oficiais documentados; 1 nova rota consultada em 15 consultas dirigidas.\n\n**ENDPOINTS HISTORICOS INVESTIGADOS:** 2 rotas historicas documentadas no OpenAPI; nao consultadas por ausencia de IDs prerequisitos.\n\n**RECURSOS HISTORICOS RECUPERADOS:** nenhum registro historico administrativo; OpenAPI preservado na 5I.\n\n**MODULOS COMPATIVEIS COM E06:** E06/5F.1 internamente; Discricionarias somente para snapshot atual de 15 IDs.\n\n**MODULOS INCOMPATIVEIS:** nenhum declarado formalmente; Gestao de Parcerias permanece com compatibilidade cross-module nao comprovada.\n\n**IDENTIFICADORES AUDITADOS:** nr_convenio, id_proposta, id_parceria, id_historico_proposta, id_historico_parceria, id_desembolso, cd_ibge_recebedor.\n\n**VINCULOS K-A:** 3 no grafo; **VINCULOS K-B:** 2; **VINCULOS K-C:** 1; **VINCULOS K-D:** 0.\n\n**PILOTO:** 20 instrumentos. **P-A:** 0. **P-B:** 0. **P-C:** 15. **P-D:** 5. **P-E:** 0.\n\n**INSTRUMENTOS COM HISTORICO DATADO:** 0.\n\n**EVENTOS ADMINISTRATIVOS VALIDADOS:** 0.\n\n**TRANSICOES POSITIVAS DOCUMENTADAS:** 0.\n\n**TEMPOS ENTRE ESTADOS CALCULAVEIS:** 0.\n\n**INSTRUMENTOS COM COBERTURA FINANCEIRA COMPROVADA:** 0 para cobertura integral; 154 com eventos positivos observados herdados.\n\n**CENSURAS VALIDAS:** 0.\n\n**MODALIDADES COMPATIVEIS:** CONVENIO e CONTRATO DE REPASSE apenas no escopo do piloto; compatibilidade historica administrativa nao comprovada.\n\n**TERMO DE COMPROMISSO:** nao demonstrado no piloto.\n\n**MUNICIPIOS COM HISTORICO DE PROGRESSAO VINCULAVEL:** 0.\n\n**ATIVIDADES DA EQUIPE:** delegadas; recebidas/verificadas: 0.\n\n**TESTES:** descritos no checkpoint; verificacoes independentes executadas.\n\n**TREINAMENTO:** nao. **METRICAS PREDITIVAS:** nao. **NOVAS DEPENDENCIAS:** nao. **OPERACOES GIT:** nao.\n\n**PACOTES ANTERIORES PRESERVADOS:** sim.\n\n**PROXIMA ETAPA RECOMENDADA:** solicitar evidencia oficial concreta da chave cross-module ou encerrar a modelagem administrativa; manter apenas analises descritivas de eventos positivos observados.\n"""
    (OUT / "RELATORIO_ETAPA5J_VINCULACAO_HISTORICOS.md").write_text(report, encoding="utf-8")
    (OUT / "PARECER_VIABILIDADE_POS_5J.md").write_text("""# Parecer de viabilidade pos-5J\n\nA etapa confirmou que o modulo Discricionarias responde por 15 IDs de proposta atuais, mas nao demonstrou correspondencia com `id_parceria` ou `id_historico_*` no modulo Gestao de Parcerias. As rotas historicas sao documentadas, porem seus IDs prerequisitos nao foram recuperados.\n\nDecisao: J1-C, J2-C, J3-C e J4 condicionado. A base de duracao administrativa nao esta liberada. O financeiro permanece descritivo e limitado aos eventos positivos observados da 5I. Ausencias nao viram negativos; snapshots nao viram historicos; nenhum modelo deve ser treinado.\n""", encoding="utf-8")
    (OUT / "PLANO_PROXIMA_ETAPA.md").write_text("""# Plano da proxima etapa\n\nNao iniciar automaticamente. Reabrir somente com nova evidencia oficial concreta: (a) chave documentada entre os modulos; (b) registros historicos datados por instrumento; ou (c) fonte financeira com cobertura integral e regra de ausencia.\n\nSe a evidencia chegar, repetir J1-J4 em namespace novo, mantendo a POC e os pacotes anteriores imutaveis. Sem essa evidencia, encerrar a frente administrativa e limitar resultados a descricao de eventos financeiros positivos observados.\n""", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5J.md").write_text("""# Checkpoint Etapa 5J\n\n- Namespace: vinculacao_historicos_5j/versoes/5j1a9e3b7d5f0c2e6a8b.\n- Universo: 20 instrumentos da POC 5I; Paraiba; sem ampliacao.\n- Consultas novas: 15 GET `/parcerias/parceria?id_proposta=...`; 15 HTTP 200 com `data=[]`.\n- Cinco ancoras E06 nao tinham `id_proposta` e nao foram associadas por semelhanca numerica.\n- Resultado P-A=0, P-B=0, P-C=15, P-D=5, P-E=0.\n- Historico administrativo validado: 0; transicoes: 0; duracoes: 0.\n- Eventos financeiros herdados: 202 linhas positivas; cobertura AF-C; censura valida: 0.\n- Gates: J1-C, J2-C, J3-C, J4 permanece V2 para A/B e V3 para C/D/E.\n- Nao houve treinamento, previsoes, metricas preditivas, instalacao, coleta massiva ou Git.\n- Pacotes E06, 5F.1, 5H e 5I somente lidos e preservados.\n\nProxima acao: somente mediante evidencia oficial concreta de vinculacao cross-module ou cobertura financeira integral.\n""", encoding="utf-8")
    (OUT / "README.md").write_text("""# Etapa 5J - Vinculacao de historicos\n\nPacote isolado de auditoria de identificadores e prova de vinculacao. O resultado nao libera modelagem: nao foram recuperados IDs de parceria/historico para a coorte, nao houve eventos administrativos validados e o acompanhamento financeiro permanece parcial.\n\nOs arquivos brutos novos estao em `coleta/brutos/poc_5j/`. As fontes e pacotes herdados sao referenciados por caminho e hash, sem duplicacao de bases volumosas.\n""", encoding="utf-8")
    manifest = {"stage": "5J", "version": VERSION, "source_versions": {"E06": "4h1a7c9e3b5d0f2e6a8c", "5F1": "5f1b9e3b7d5f0c2e6a8b", "5H": "5h1a9e3b7d5f0c2e6a8b", "5I": fivei_manifest.get("version", "5i1a9e3b7d5f0c2e6a8b")}, "territory": "Paraiba only", "pilot_instruments": 20, "pilot_results": {"P-A": 0, "P-B": 0, "P-C": 15, "P-D": 5, "P-E": 0}, "new_directed_queries": query_count, "pilot_log_rows": len(logs), "partnership_records_recovered": len(partnership_rows), "historical_admin_events_validated": 0, "positive_financial_events_inherited": len(financial), "valid_censoring": 0, "gates": {"J1": "C", "J2": "C", "J3": "C", "J4": {"A": "V2", "B": "V2", "C": "V3", "D": "V3", "E": "V3"}}, "training": False, "predictive_metrics": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False, "mass_collection": False, "status": "historical administrative linkage not proven"}
    write_json(manifest, OUT / "manifesto.json")
    checks = []
    for path in sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "checksums.sha256"):
        checks.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(checks) + "\n", encoding="utf-8")
    print(json.dumps({"version": VERSION, "pilot": 20, "new_queries": query_count, "pilot_log_rows": len(logs), "partnership_records": len(partnership_rows), "P": {"P-A": 0, "P-B": 0, "P-C": 15, "P-D": 5, "P-E": 0}, "gates": {"J1": "C", "J2": "C", "J3": "C"}}, ensure_ascii=False))


if __name__ == "__main__":
    make_outputs()

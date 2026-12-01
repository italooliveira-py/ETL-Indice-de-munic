from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
VERSION = "5l1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/auditoria_populacional_transicoes_5l/versoes" / VERSION
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c"
FIVEF1 = ROOT / "dados/analitico/atualizacao_documental_5f1/versoes/5f1b9e3b7d5f0c2e6a8b"
FIVEI = ROOT / "dados/analitico/recuperacao_historicos_administrativos_5i/versoes/5i1a9e3b7d5f0c2e6a8b"
FIVEK = ROOT / "dados/analitico/poc_historico_siconv_5k/versoes/5k1a9e3b7d5f0c2e6a8b"
RAW = FIVEK / "coleta/brutos"
EXTRACTION_DATE = "2026-11-30"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def norm(v: Any) -> str:
    s = "" if v is None else str(v).strip().replace("\ufeff", "")
    return "" if s.lower() in {"nan", "none", "nat", "null"} else s


def canon(v: Any) -> str:
    s = re.sub(r"[^0-9A-Za-z]", "", norm(v))
    return (s.lstrip("0") or "0") if s.isdigit() else s.upper()


def iso(v: Any) -> str:
    s = norm(v)
    if not s:
        return ""
    try:
        return pd.to_datetime(s, dayfirst=True, errors="raise").date().isoformat()
    except Exception:
        return ""


def num(v: Any) -> float | None:
    s = norm(v).replace("R$", "").replace(" ", "")
    if not s:
        return None
    try:
        if "," in s and "." in s and s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", ".")
        return float(s)
    except ValueError:
        return None


def write_csv(rows: list[dict[str, Any]], path: Path, columns: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = columns or (list(rows[0]) if rows else [])
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows({c: r.get(c, "") for c in columns} for r in rows)


def write_json(obj: Any, path: Path) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def load_reader():
    spec = importlib.util.spec_from_file_location("s5k", ROOT / "scripts/poc_historico_siconv_5k.py")
    if not spec or not spec.loader:
        raise RuntimeError("5K reader unavailable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_population() -> tuple[pd.DataFrame, dict[str, Any]]:
    frames = []
    for split in ("train", "validation", "test"):
        x = pd.read_parquet(E06 / "data" / (split + ".parquet"))
        x["particao_5l"] = split; x["e06_mature"] = True; x["cohort_2024"] = False
        for c in ("id_proposta", "orgao", "situacao", "data_corte"):
            if c not in x: x[c] = ""
        frames.append(x)
    c = pd.read_csv(FIVEF1 / "inventario_242_instrumentos.csv", dtype=str, encoding="utf-8-sig").fillna("")
    c["particao_5l"] = "coorte_2024_censurada"; c["e06_mature"] = False; c["cohort_2024"] = True
    for col in ("orgao", "id_proposta", "situacao", "data_corte"):
        if col not in c: c[col] = c["data_corte_documental"] if col == "data_corte" else ""
    frames.append(c)
    p = pd.concat(frames, ignore_index=True, sort=False).fillna("")
    p["nr_convenio"] = p["nr_convenio"].map(norm); p["id_proposta"] = p["id_proposta"].map(norm); p["codigo_ibge"] = p["codigo_ibge"].map(norm); p["modalidade"] = p["modalidade"].map(norm); p["data_assinatura"] = p["data_assinatura"].map(iso); p["data_previsao"] = p.get("data_previsao", "").map(iso)
    if len(p) != 5601 or p.nr_convenio.nunique() != 5601 or p.codigo_ibge.nunique() != 223:
        raise ValueError(f"invalid population: {len(p)} rows, {p.nr_convenio.nunique()} ids, {p.codigo_ibge.nunique()} municipalities")
    return p, {"population_total": 5601, "e06_mature": 5359, "cohort_2024": 242, "municipalities": 223, "partitions": p.particao_5l.value_counts().to_dict()}


def read_sources(pop: pd.DataFrame):
    reader = load_reader(); targets = pop.to_dict("records"); result = {"historico": [], "desembolso": [], "cronograma_desembolso": []}; metadata = {}
    for kind, filename in (("historico", "siconv_historico_situacao.zip"), ("desembolso", "siconv_desembolso.zip"), ("cronograma_desembolso", "siconv_cronograma_desembolso.zip")):
        path = RAW / filename; digest = sha256(path); matches, members, scan = reader.read_matching_zip(path, targets, kind); by_id = {canon(r["nr_convenio"]): r for r in targets}; by_prop = {canon(r["id_proposta"]): r for r in targets if r.get("id_proposta")}
        for ix, m in enumerate(matches, 1):
            p = by_id.get(canon(m.get("instrument_id"))) or by_prop.get(canon(m.get("proposal_id")))
            if not p: continue
            result[kind].append({"instrument_id": norm(p["nr_convenio"]), "nr_convenio": norm(p["nr_convenio"]), "id_proposta": norm(p.get("id_proposta")), "codigo_ibge": norm(p.get("codigo_ibge")), "modalidade": norm(p.get("modalidade")), "particao_5l": norm(p.get("particao_5l")), "e06_mature": bool(p.get("e06_mature")), "cohort_2024": bool(p.get("cohort_2024")), "event_date": norm(m.get("event_date")), "state_code": norm(m.get("event_id")) if kind == "historico" else "", "state_description": norm(m.get("state_or_type")), "days_or_value": norm(m.get("days_or_value")), "event_id": norm(m.get("event_id")), "kind": kind, "source_file": f"5K/coleta/brutos/{filename}", "source_hash": digest, "source_row": ix, "matched_by": norm(m.get("matched_by"))})
        metadata[kind] = {"file": str(path.relative_to(ROOT)).replace("\\", "/"), "sha256": digest, "rows_read": scan.get("rows_read", 0), "matches": len(result[kind]), "members": len(members), "min_date": scan.get("min_date", ""), "max_date": scan.get("max_date", "")}
    return result["historico"], result["desembolso"], result["cronograma_desembolso"], metadata


def history_products(pop: pd.DataFrame, rows: list[dict[str, Any]]):
    groups = defaultdict(list)
    for r in rows: groups[r["nr_convenio"]].append(r)
    transitions, durations, quality, stamps, states, pairs = [], [], [], [], {}, Counter(); sign = dict(zip(pop.nr_convenio, pop.data_assinatura))
    for r in rows:
        s = r["state_description"]; q = states.setdefault(s, {"state_description": s, "records": 0, "ids": set(), "first": "", "last": ""}); q["records"] += 1; q["ids"].add(r["nr_convenio"])
        if r["event_date"] and (not q["first"] or r["event_date"] < q["first"]): q["first"] = r["event_date"]
        if r["event_date"] and r["event_date"] > q["last"]: q["last"] = r["event_date"]
    for iid, original in groups.items():
        items = sorted(original, key=lambda x: (x["event_date"] or "9999-99-99", int(x["source_row"]))); valid = [x for x in items if x["event_date"]]; distinct = len({x["state_description"] for x in items if x["state_description"]}); same_day = any(a["event_date"] == b["event_date"] and a["state_description"] != b["state_description"] for a, b in zip(items, items[1:]))
        qclass, reason = (("H-C", "sequencia insuficiente ou estado unico") if len(valid) < 2 or distinct < 2 else (("H-B", "estados distintos no mesmo dia; ordem nao identificavel") if same_day else ("H-A", "sequencia temporal observada; sem semantica PIT")))
        quality.append({"nr_convenio": iid, "qualidade_trajetoria": qclass, "n_eventos": len(items), "n_estados_distintos": distinct, "anomalies": reason, "pit_demonstrado": False})
        for n, (a, b) in enumerate(zip(items, items[1:]), 1):
            nondecreasing = bool(a["event_date"] and b["event_date"] and a["event_date"] <= b["event_date"]); different = a["state_description"] != b["state_description"]; delta = ""
            if nondecreasing: delta = (date.fromisoformat(b["event_date"]) - date.fromisoformat(a["event_date"])).days
            transitions.append({"nr_convenio": iid, "transition_order": n, "date_before": a["event_date"], "state_before": a["state_description"], "date_after": b["event_date"], "state_after": b["state_description"], "days_between": delta, "transition_temporal_valid": nondecreasing, "transition_validated": nondecreasing and different, "semantic_class": "N", "semantic_confidence": "S-D", "positive_transition_validated": False, "same_day_ambiguous": bool(a["event_date"] == b["event_date"] and different), "reason": "semantica oficial nao localizada nos recursos preservados"})
            if different: pairs[(a["state_description"], b["state_description"])] += 1
            source_days = num(a.get("days_or_value"))
            if delta != "": durations.append({"nr_convenio": iid, "date_before": a["event_date"], "date_after": b["event_date"], "days_between": delta, "days_in_source_before": source_days if source_days is not None else "", "duration_comparison": "nao comparavel sem semantica documentada" if source_days is None else ("compativel" if abs(float(delta) - source_days) <= 1 else "inconsistente"), "same_day_ambiguous": bool(a["event_date"] == b["event_date"])})
        for r in items:
            d = r["event_date"]; stamps.append({"nr_convenio": iid, "event_date": d, "signature_date": sign.get(iid, ""), "invalid_date": not bool(d), "before_signature": bool(d and sign.get(iid) and d < sign[iid]), "future_relative_extraction": bool(d and d > EXTRACTION_DATE), "before_2000": bool(d and d < "2000-01-01"), "same_day_distinct_state": same_day, "pit_status": "nao demonstrado", "record_timestamp_available": False, "publication_timestamp_available": False, "availability_timestamp_available": False})
    state_rows = [{"state_description": k, "records": v["records"], "instruments": len(v["ids"]), "first_date": v["first"], "last_date": v["last"], "semantic_class": "N", "semantic_status": "nao documentado; S-D"} for k, v in sorted(states.items())]; pair_rows = [{"state_before": a, "state_after": b, "records": n, "instruments": len({x["nr_convenio"] for x in transitions if x["state_before"] == a and x["state_after"] == b}), "transition_temporal_valid": sum(x["transition_temporal_valid"] for x in transitions if x["state_before"] == a and x["state_after"] == b), "semantic_class": "N", "positive": False} for (a, b), n in sorted(pairs.items())]
    semantics = [{"state_description": x["state_description"], "semantic_class": "N", "positive_or_adverse": False, "meaning": "nao comprovado", "official_evidence": "Nenhum glossario/progressao oficial foi encontrado nos recursos preservados da 5K."} for x in state_rows]; evidence = [{"source": "5K", "location": "catalogos, XML de downloads e OpenAPI preservados", "result": "leiautes localizados; sem glossario semantico de HISTORICO_SIT", "usable_for_positive_classification": False}]; pit = [{"variable": "historical_state", "event_date": True, "record_timestamp": False, "publication_timestamp": False, "availability_pit": False, "status": "parcial; PIT nao demonstrado"}, {"variable": "semantic_state", "event_date": True, "record_timestamp": False, "publication_timestamp": False, "availability_pit": False, "status": "nao comprovado"}]
    return {"events": rows, "transitions": transitions, "durations": durations, "quality": quality, "timestamps": stamps, "states": state_rows, "pairs": pair_rows, "semantics": semantics, "evidence": evidence, "pit": pit}


def financial_products(pop: pd.DataFrame, rows: list[dict[str, Any]]):
    old = pd.read_csv(FIVEI / "eventos_financeiros_reconciliados.csv", dtype=str, encoding="utf-8-sig").fillna(""); old_count = old.groupby(old.nr_convenio.map(norm)).size().to_dict() if len(old) else {}; now = Counter(x["nr_convenio"] for x in rows); classes, audit, recon = [], [], []
    for x in pop.to_dict("records"):
        iid = x["nr_convenio"]; n = now.get(iid, 0); cls = "F-A" if n else "F-C"; ds = [r["event_date"] for r in rows if r["nr_convenio"] == iid and r["event_date"]]; classes.append({"nr_convenio": iid, "classificacao_acompanhamento": cls, "official_events": n, "valid_censoring": False, "followup_complete": False, "reason": "evento oficial encontrado" if n else "ausencia nao prova ausencia nem completude"}); audit.append({"nr_convenio": iid, "particao_5l": x["particao_5l"], "official_events": n, "first_event": min(ds) if ds else "", "last_event": max(ds) if ds else "", "classificacao": cls, "valid_censoring": False, "pit_demonstrado": False}); old_n = int(old_count.get(iid, 0)); recon.append({"nr_convenio": iid, "events_5l_official": n, "events_5i_reconciled": old_n, "delta_event_count": n - old_n, "status": "same" if n == old_n else "expanded_official_source" if n > old_n else "not_found_in_5l_source", "prior_5i_preserved": True})
    return {"classes": classes, "audit": audit, "reconciliation": recon}


def schedule_products(pop: pd.DataFrame, rows: list[dict[str, Any]]):
    by = Counter(x["nr_convenio"] for x in rows); classes = [{"nr_convenio": x["nr_convenio"], "schedule_rows": by.get(x["nr_convenio"], 0), "classificacao_cronograma": "CR-C" if by.get(x["nr_convenio"], 0) else "CR-D", "version_metadata_available": False, "pit_demonstrado": False, "valid_planned_realized_comparison": False} for x in pop.to_dict("records")]
    return {"rows": rows, "classes": classes}


def coverage(pop: pd.DataFrame, hist: dict[str, Any]):
    ev = Counter(x["nr_convenio"] for x in hist["events"]); tr = Counter(x["nr_convenio"] for x in hist["transitions"]); p = pop.copy(); p["records"] = p.nr_convenio.map(ev).fillna(0).astype(int); p["found"] = p.records > 0; p["transitions"] = p.nr_convenio.map(tr).fillna(0).astype(int)
    def grouped(col: str):
        return [{col: norm(k), "instruments": len(g), "history_found": int(g.found.sum()), "history_coverage_pct": round(100 * g.found.mean(), 4), "history_records": int(g.records.sum()), "valid_transition_rows": int(g.transitions.sum())} for k, g in p.groupby(col, dropna=False)]
    p["year"] = p.data_assinatura.map(lambda x: norm(x)[:4] if norm(x) else "unknown"); years = [{"year": y, "instruments": len(g), "history_found": int(g.found.sum()), "history_coverage_pct": round(100 * g.found.mean(), 4), "history_records": int(g.records.sum()), "valid_transition_rows": int(g.transitions.sum())} for y, g in p.groupby("year")]
    return {"year": years, "modalidade": grouped("modalidade"), "municipio": grouped("codigo_ibge"), "particao": grouped("particao_5l")}


def build(pop: pd.DataFrame, meta: dict[str, Any], hist_rows: list[dict[str, Any]], fin_rows: list[dict[str, Any]], sch_rows: list[dict[str, Any]], sources: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True); h = history_products(pop, hist_rows); f = financial_products(pop, fin_rows); s = schedule_products(pop, sch_rows); c = coverage(pop, h)
    for rows, name in ((h["events"], "event_log_populacional.parquet"), (h["transitions"], "transicoes_observadas.parquet"), (fin_rows, "eventos_financeiros_populacionais.parquet"), (sch_rows, "cronogramas_populacionais.parquet")): pd.DataFrame(rows or [{"nr_convenio": ""}]).to_parquet(OUT / name, index=False)
    for key, name in (("year", "cobertura_historico_por_ano.csv"), ("modalidade", "cobertura_historico_por_modalidade.csv"), ("municipio", "cobertura_historico_por_municipio.csv"), ("particao", "cobertura_historico_por_particao.csv")): write_csv(c[key], OUT / name)
    for rows, name in ((h["states"], "catalogo_estados_observados.csv"), (h["pairs"], "catalogo_pares_transicoes.csv"), (h["semantics"], "dicionario_semantico_estados.csv"), (h["evidence"], "evidencias_documentais_semantica.csv"), (h["durations"], "auditoria_duracoes.csv"), (h["quality"], "classificacao_qualidade_trajetorias.csv"), (h["timestamps"], "auditoria_timestamps.csv"), (h["pit"], "auditoria_pit.csv"), (f["reconciliation"], "reconciliacao_financeira.csv"), (f["audit"], "auditoria_cobertura_financeira.csv"), (f["classes"], "classificacao_acompanhamento.csv"), (s["classes"], "classificacao_cronogramas.csv")): write_csv(rows, OUT / name)
    write_csv([{"nr_convenio": x["nr_convenio"], "schedule_rows": x["schedule_rows"], "version_metadata_available": x["version_metadata_available"], "classification": x["classificacao_cronograma"], "valid_comparison": x["valid_planned_realized_comparison"]} for x in s["classes"]], OUT / "auditoria_versoes_cronograma.csv")
    ev = Counter(x["nr_convenio"] for x in hist_rows); fn = Counter(x["nr_convenio"] for x in fin_rows); sc = Counter(x["nr_convenio"] for x in sch_rows); qm = {x["nr_convenio"]: x for x in h["quality"]}; fm = {x["nr_convenio"]: x for x in f["classes"]}; sm = {x["nr_convenio"]: x for x in s["classes"]}; matrix = []
    for x in pop.to_dict("records"):
        iid = x["nr_convenio"]; matrix.append({"nr_convenio": iid, "codigo_ibge": x["codigo_ibge"], "data_assinatura": x["data_assinatura"], "modalidade": x["modalidade"], "particao_5l": x["particao_5l"], "e06_mature": x["e06_mature"], "cohort_2024": x["cohort_2024"], "history_records": ev.get(iid, 0), "history_found": bool(ev.get(iid, 0)), "trajectory_quality": qm.get(iid, {}).get("qualidade_trajetoria", "H-D"), "financial_events": fn.get(iid, 0), "followup_class": fm[iid]["classificacao_acompanhamento"], "schedule_rows": sc.get(iid, 0), "schedule_class": sm[iid]["classificacao_cronograma"], "pit_demonstrated": False, "positive_transition_validated": False})
    write_csv(matrix, OUT / "matriz_populacional_5l.csv")
    targets = [{"target": t, "version": v, "status": st, "basis": b} for t, v, st, b in (("A", "V3", "condicionado", "estados sem semantica oficial e sem PIT"), ("B", "V2", "condicionado", "transicoes temporais sem classificacao positiva"), ("C", "V3", "condicionado", "eventos financeiros sem acompanhamento completo"), ("D", "V3", "condicionado", "cronogramas sem versoes PIT"), ("E", "V3", "condicionado", "disponibilidade historica nao demonstrada"), ("F", "V4", "bloqueado", "composicao municipal historica nao comprovada"))]; write_csv(targets, OUT / "matriz_viabilidade_alvos.csv")
    state_class = Counter(x["semantic_class"] for x in h["transitions"]); qclass = Counter(x["qualidade_trajetoria"] for x in h["quality"]); manifest = {"stage": "5L", "version": VERSION, **meta, "history_instruments_found": len({x["nr_convenio"] for x in hist_rows}), "history_records": len(hist_rows), "state_count": len(h["states"]), "transition_rows": len(h["transitions"]), "transitions_by_class": {k: int(state_class.get(k, 0)) for k in ("P", "R", "T", "A", "N")}, "trajectory_quality": {k: int(qclass.get(k, 0)) for k in ("H-A", "H-B", "H-C", "H-D")}, "pit_coverage": "nao demonstrada", "financial_instruments_with_events": len({x["nr_convenio"] for x in fin_rows}), "financial_events": len(fin_rows), "valid_censoring": 0, "schedule_instruments": len({x["nr_convenio"] for x in sch_rows}), "schedule_rows": len(sch_rows), "valid_schedule_comparisons": 0, "source_references": sources, "scientific_path": 2, "training": False, "predictive_metrics": False, "new_downloads": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False, "e06_preserved": True}; write_json(manifest, OUT / "manifesto.json")
    n_hist = len({x["nr_convenio"] for x in hist_rows}); n_fin = len({x["nr_convenio"] for x in fin_rows}); n_sch = len({x["nr_convenio"] for x in sch_rows}); n_states = len(h["states"]); n_transitions = len(h["transitions"]); report = f"# RELATORIO ETAPA 5L\n\nPopulacao auditada: 5.601 IDs unicos, 223 municipios, 5.359 E06 maduros e 242 da coorte 2024. O E06 preserva 3.711 treino, 1.023 validacao e 625 teste.\n\nO leitor da 5K encontrou {n_hist} instrumentos com historico, {len(hist_rows)} registros, {n_states} estados e {n_transitions} pares. Sem glossario oficial, estados e transicoes permanecem N e nao viram alvo positivo. PIT nao demonstrado; ha data de evento, mas nao timestamps de registro, publicacao ou disponibilidade.\n\nForam encontrados {n_fin} instrumentos com eventos financeiros oficiais ({len(fin_rows)} linhas) e {n_sch} instrumentos com cronogramas ({len(sch_rows)} linhas); comparacoes planejado-realizado validas: 0. Censura valida nao foi inferida.\n\nDecisao: Caminho 2, investigacao descritiva/condicional. A-E condicionados; F bloqueado. Nao houve treinamento, metricas, nova coleta, nova dependencia ou operacao Git.\n"; (OUT / "RELATORIO_ETAPA5L_AUDITORIA_POPULACIONAL.md").write_text(report, encoding="utf-8")
    (OUT / "PARECER_DECISAO_CIENTIFICA_POS_5L.md").write_text("# PARECER POS-5L\n\nDecisao: Caminho 2 - investigacao descritiva e condicional, sem treinamento. A evidencia nao comprova semantica positiva, censura valida ou disponibilidade PIT. Nao selecionar modelo para producao.\n", encoding="utf-8")
    checkpoint = f"# CHECKPOINT CONTINUIDADE ETAPA 5L\n\n- Populacao: 5.601 IDs, 5.359 E06 maduros, 242 coorte 2024.\n- Municipios: 223.\n- Historico: {len(hist_rows)} registros; {n_states} estados; {n_transitions} pares.\n- Financeiro: {len(fin_rows)} eventos; censura valida 0.\n- Cronogramas: {len(sch_rows)} linhas; comparacoes validas 0.\n- PIT: nao demonstrado.\n- Treinamento, Git e alteracao de pacotes anteriores: nao executados.\n"; (OUT / "CHECKPOINT_CONTINUIDADE_ETAPA5L.md").write_text(checkpoint, encoding="utf-8")
    (OUT / "README.md").write_text("# Auditoria 5L\n\nOs ZIPs brutos permanecem na 5K e sao referenciados no manifesto por caminho e hash. Nao houve nova coleta nem treinamento.\n", encoding="utf-8")
    files = sorted(x for x in OUT.rglob("*") if x.is_file() and x.name != "checksums.sha256"); (OUT / "checksums.sha256").write_text("\n".join(f"{sha256(x)}  {x.relative_to(OUT).as_posix()}" for x in files) + "\n", encoding="utf-8")


def main() -> None:
    pop, meta = load_population(); print(json.dumps({"phase": "population", **meta}, ensure_ascii=False)); hist, fin, sch, sources = read_sources(pop); print(json.dumps({"phase": "sources", "history": len(hist), "finance": len(fin), "schedules": len(sch)}, ensure_ascii=False)); build(pop, meta, hist, fin, sch, sources); print(json.dumps({"phase": "complete", "output": str(OUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()

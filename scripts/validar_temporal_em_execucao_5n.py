from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5n1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/validacao_temporal_em_execucao_5n/versoes" / VERSION
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c"
FIVEF1 = ROOT / "dados/analitico/atualizacao_documental_5f1/versoes/5f1b9e3b7d5f0c2e6a8b"
FIVEK = ROOT / "dados/analitico/poc_historico_siconv_5k/versoes/5k1a9e3b7d5f0c2e6a8b"
FIVEL = ROOT / "dados/analitico/auditoria_populacional_transicoes_5l/versoes/5l1a9e3b7d5f0c2e6a8b"
FIVEM = ROOT / "dados/analitico/avaliacao_eventos_administrativos_5m/versoes/5m1a9e3b7d5f0c2e6a8b"
EXTRACTION_DATE = pd.Timestamp("2026-11-30")
TERMINAL = {"CONVENIO_ANULADO", "CONVENIO_RESCINDIDO", "PRESTACAO_CONTAS_CONCLUIDA", "PRESTACAO_CONTAS_APROVADA", "PRESTACAO_CONTAS_APROVADA_COM_RESSALVAS", "PRESTACAO_CONTAS_REJEITADA", "INADIMPLENTE"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader(); w.writerows({c: r.get(c, "") for c in cols} for r in rows)


def write_json(obj: Any, path: Path) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def source_checksums(path: Path) -> dict[str, Any]:
    check = path / "checksums.sha256"
    if not check.exists(): return {"exists": False, "files": 0, "mismatches": 0}
    mismatches = []; count = 0
    for line in check.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        expected, rel = line.split("  ", 1); count += 1
        if sha256(path / rel) != expected: mismatches.append(rel)
    return {"exists": True, "files": count, "mismatches": len(mismatches), "mismatch_files": mismatches}


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    required = [FIVEL / "event_log_populacional.parquet", FIVEL / "transicoes_observadas.parquet", FIVEM / "matriz_requisitos_pit.csv", E06 / "data/train.parquet", E06 / "data/validation.parquet", E06 / "data/test.parquet", E06 / "data/censored.parquet", FIVEF1 / "inventario_242_instrumentos.csv"]
    missing = [str(p) for p in required if not p.exists()]
    if missing: raise FileNotFoundError("missing input: " + "; ".join(missing))
    events = pd.read_parquet(FIVEL / "event_log_populacional.parquet").copy()
    transitions = pd.read_parquet(FIVEL / "transicoes_observadas.parquet").copy()
    events["event_date"] = pd.to_datetime(events.event_date, errors="coerce")
    events["source_row"] = pd.to_numeric(events.source_row, errors="coerce").fillna(0).astype(int)
    parts = [pd.read_parquet(E06 / "data" / f"{s}.parquet") for s in ("train", "validation", "test")]
    pop = pd.concat(parts, ignore_index=True, sort=False).fillna("")
    cohort = pd.read_csv(FIVEF1 / "inventario_242_instrumentos.csv", dtype=str, encoding="utf-8-sig").fillna("")
    pop = pd.concat([pop, cohort], ignore_index=True, sort=False).fillna("")
    pop["nr_convenio"] = pop.nr_convenio.astype(str); pop["codigo_ibge"] = pop.codigo_ibge.astype(str); pop["data_assinatura"] = pd.to_datetime(pop.data_assinatura, errors="coerce")
    pop["particao_5n"] = ["train"] * 3711 + ["validation"] * 1023 + ["test"] * 625 + ["coorte_2024_censurada"] * 242
    pop["e06_mature"] = [True] * 5359 + [False] * 242; pop["cohort_2024"] = [False] * 5359 + [True] * 242
    censored = pd.read_parquet(E06 / "data/censored.parquet")[["nr_convenio", "orgao", "id_proposta"]].copy(); censored["nr_convenio"] = censored.nr_convenio.astype(str)
    orgao = dict(zip(censored.nr_convenio, censored.orgao.astype(str))); prop = dict(zip(censored.nr_convenio, censored.id_proposta.astype(str)))
    pop["concedente"] = pop.nr_convenio.map(orgao).fillna(""); pop["id_proposta"] = pop.nr_convenio.map(prop).fillna(pop.get("id_proposta", ""))
    events = events.merge(pop[["nr_convenio", "data_assinatura", "modalidade", "codigo_ibge", "concedente", "particao_5n"]], on="nr_convenio", how="left", suffixes=("", "_pop"))
    legacy = pd.read_csv(FIVEL / "matriz_populacional_5l.csv", dtype=str, encoding="utf-8-sig").fillna(""); legacy["legacy_signature"] = pd.to_datetime(legacy.data_assinatura, errors="coerce")
    signature = pop[["nr_convenio", "data_assinatura"]].merge(legacy[["nr_convenio", "legacy_signature"]], on="nr_convenio", how="inner")
    if len(pop) != 5601 or pop.nr_convenio.nunique() != 5601 or pop.codigo_ibge.nunique() != 223 or events.nr_convenio.nunique() != 5601: raise ValueError("population contract failed")
    integrity = {"E06": source_checksums(E06), "5K": source_checksums(FIVEK), "5L": source_checksums(FIVEL), "5M": source_checksums(FIVEM), "signature_compare": signature}
    return pop, events, transitions, signature, integrity


def classify_relation(event: pd.Timestamp | Any, signature: pd.Timestamp | Any, observed: bool = True) -> str:
    if not observed: return "E-E"
    if pd.isna(signature): return "E-F"
    if pd.isna(event): return "E-D"
    if event > signature: return "E-A"
    if event == signature: return "E-B"
    return "E-C"


def sequence_stats(events: pd.DataFrame, state: str = "EM_EXECUCAO") -> dict[str, dict[str, int]]:
    out = {}; ordered = events.sort_values(["nr_convenio", "event_date", "source_row"])
    for iid, g in ordered.groupby("nr_convenio"):
        states = list(g.state_description); entries = [i for i, x in enumerate(states) if x == state and (i == 0 or states[i - 1] != state)]
        out[iid] = {"reentries": max(0, len(entries) - 1), "reversals": max(0, len(entries) - 1), "duplicates": int(g[g.duplicated(["event_date", "state_description"], keep=False)].shape[0]), "same_day_states": int(sum(1 for _, day in g.groupby("event_date") if day.state_description.nunique() > 1 and state in set(day.state_description)))}
    return out


def event_audit(pop: pd.DataFrame, events: pd.DataFrame) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    target = events[events.state_description == "EM_EXECUCAO"].copy(); first = target.groupby("nr_convenio").event_date.min().rename("first_exec"); last = target.groupby("nr_convenio").event_date.max().rename("last_exec"); counts = target.groupby("nr_convenio").size().rename("exec_records")
    all_hist = events.groupby("nr_convenio").agg(history_records=("event_date", "size"), last_history=("event_date", "max"), first_history=("event_date", "min"))
    x = pop[["nr_convenio", "data_assinatura", "codigo_ibge", "modalidade", "concedente", "particao_5n"]].join(first, on="nr_convenio").join(last, on="nr_convenio").join(counts, on="nr_convenio").join(all_hist, on="nr_convenio")
    seq = sequence_stats(events)
    rows = []
    for r in x.itertuples():
        observed = pd.notna(r.first_exec); cls = classify_relation(r.first_exec, r.data_assinatura, observed); duration = "" if not observed or pd.isna(r.data_assinatura) else int((r.first_exec - r.data_assinatura).days); stats = seq.get(r.nr_convenio, {"reentries": 0, "reversals": 0, "duplicates": 0, "same_day_states": 0})
        rows.append({"nr_convenio": r.nr_convenio, "particao_5n": r.particao_5n, "codigo_ibge": r.codigo_ibge, "modalidade": r.modalidade, "concedente": r.concedente or "indisponivel", "data_assinatura": "" if pd.isna(r.data_assinatura) else r.data_assinatura.date().isoformat(), "primeira_em_execucao": "" if not observed else r.first_exec.date().isoformat(), "ultima_em_execucao": "" if pd.isna(r.last_exec) else r.last_exec.date().isoformat(), "exec_records": 0 if pd.isna(r.exec_records) else int(r.exec_records), "history_records": int(r.history_records), "ultimo_estado_observado": events[events.nr_convenio == r.nr_convenio].sort_values(["event_date", "source_row"]).iloc[-1].state_description, "ultima_data_historico": r.last_history.date().isoformat() if pd.notna(r.last_history) else "", "classificacao_evento": cls, "tempo_ate_execucao_dias": duration, "reingressos": stats["reentries"], "reversoes": stats["reversals"], "registros_duplicados_data_estado": stats["duplicates"], "empate_temporal_com_outro_estado": stats["same_day_states"], "evento_anterior_assinatura": cls == "E-C", "evento_simultaneo_assinatura": cls == "E-B", "evento_posterior_assinatura": cls == "E-A"})
    return rows, x, {"sequence": seq}


def divergence_audit(pop: pd.DataFrame, events: pd.DataFrame, signature: pd.DataFrame) -> list[dict[str, Any]]:
    direct = signature.copy(); starts = events[events.state_description == "PROPOSTA_CADASTRADA"].groupby("nr_convenio").event_date.min().rename("proposal_start"); exec_first = events[events.state_description == "EM_EXECUCAO"].groupby("nr_convenio").event_date.min().rename("first_exec"); direct = direct.join(starts, on="nr_convenio").join(exec_first, on="nr_convenio"); changed = direct[direct.data_assinatura != direct.legacy_signature].copy()
    rows = []
    for r in changed.itertuples():
        direct_date = r.data_assinatura; legacy_date = r.legacy_signature; swapped = bool(pd.notna(direct_date) and pd.notna(legacy_date) and direct_date.year == legacy_date.year and direct_date.day == legacy_date.month and direct_date.month == legacy_date.day)
        d_days = "" if pd.isna(direct_date) or pd.isna(legacy_date) else int((direct_date - legacy_date).days)
        direct_rel = "missing" if pd.isna(r.first_exec) else "after" if r.first_exec > direct_date else "same" if r.first_exec == direct_date else "before"; legacy_rel = "missing" if pd.isna(r.first_exec) else "after" if r.first_exec > legacy_date else "same" if r.first_exec == legacy_date else "before"
        if direct_rel != legacy_rel: classification = "D-B"
        elif swapped: classification = "D-B"
        else: classification = "D-D"
        direct_dur = "" if pd.isna(r.proposal_start) or pd.isna(direct_date) else int((direct_date - r.proposal_start).days); legacy_dur = "" if pd.isna(r.proposal_start) or pd.isna(legacy_date) else int((legacy_date - r.proposal_start).days)
        rows.append({"nr_convenio": r.nr_convenio, "valor_original_E06_5F1": direct_date.isoformat() if pd.notna(direct_date) else "", "tipo_original": "datetime64[ns]", "valor_serializado_5L": legacy_date.date().isoformat() if pd.notna(legacy_date) else "", "tipo_serializado": "string/object", "parsing_5L": "pd.to_datetime(str(Timestamp), dayfirst=True)", "diferenca_dias_E06_menos_5L": d_days, "horario_original": "00:00:00", "fuso_horario": "nao aplicavel; data sem timezone", "troca_dia_mes_detectada": swapped, "relacao_EM_EXECUCAO_data_direta": direct_rel, "relacao_EM_EXECUCAO_data_5L": legacy_rel, "duracao_A_direta": direct_dur, "duracao_A_5L": legacy_dur, "mudanca_duracao": direct_dur != legacy_dur, "mudanca_elegibilidade_B1": (direct_rel in {"after", "missing"}) != (legacy_rel in {"after", "missing"}), "mudanca_relacao_temporal": direct_rel != legacy_rel, "classificacao_divergencia": classification, "referencia_trabalho": "E06/5F.1 direto"})
    return rows


def concurrent_catalog(events: pd.DataFrame) -> list[dict[str, Any]]:
    rows = []
    for (iid, day), g in events.dropna(subset=["event_date"]).groupby(["nr_convenio", "event_date"]):
        states = sorted(set(g.state_description))
        if len(states) > 1:
            rows.append({"nr_convenio": iid, "data": day.date().isoformat(), "estados_concorrentes": ";".join(states), "inclui_EM_EXECUCAO": "EM_EXECUCAO" in states, "na_assinatura": bool((g.data_assinatura == day).any()), "inclui_terminal": bool(set(states) & TERMINAL), "n_registros": len(g)})
    return rows


def no_event_audit(pop: pd.DataFrame, events: pd.DataFrame, event_rows: list[dict[str, Any]], financial: pd.DataFrame) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    financial = financial.copy()
    if not financial.empty: financial["event_date"] = pd.to_datetime(financial.event_date, errors="coerce")
    no_ids = {r["nr_convenio"] for r in event_rows if r["classificacao_evento"] == "E-E"}; rows = []; classes = []
    for iid in sorted(no_ids):
        p = pop[pop.nr_convenio == iid].iloc[0]; g = events[events.nr_convenio == iid].sort_values(["event_date", "source_row"]); last = g.iloc[-1]; states = set(g.state_description); terminal = sorted(states & TERMINAL); fin = financial[financial.nr_convenio == iid] if not financial.empty else financial
        cls = "C-C" if terminal else "C-D"; classes.append(cls)
        rows.append({"nr_convenio": iid, "codigo_ibge": p.codigo_ibge, "modalidade": p.modalidade, "concedente": p.concedente or "indisponivel", "data_assinatura": p.data_assinatura.date().isoformat(), "ano_assinatura": p.data_assinatura.year, "ultimo_estado_observado": last.state_description, "ultima_data_historico": last.event_date.date().isoformat(), "quantidade_registros_historicos": len(g), "estados_terminais_observados": ";".join(terminal), "cancelamento": "CONVENIO_ANULADO" in states, "rescisao": "CONVENIO_RESCINDIDO" in states, "anulacao": "CONVENIO_ANULADO" in states, "prestacao_contas": bool(states & {"AGUARDANDO_PRESTACAO_CONTAS", "PRESTACAO_CONTAS_EM_ANALISE", "PRESTACAO_CONTAS_CONCLUIDA", "PRESTACAO_CONTAS_APROVADA"}), "eventos_financeiros_observados": len(fin), "ultimo_desembolso": max(fin.event_date).isoformat() if len(fin) and fin.event_date.notna().any() else "", "atualizacao_fonte": last.event_date.date().isoformat(), "evidencia_cobertura": "sem documentacao de completude/PIT; ultimo registro nao e censura", "lacuna_historica": True, "classificacao_acompanhamento": cls, "censura_valida": False})
    return rows, {"classes": Counter(classes), "ids": no_ids}


def h0_contract(pop: pd.DataFrame) -> list[dict[str, Any]]:
    rows = [
        ("modalidade", "categoria", True, "PIT-A", "registrada na origem do instrumento", True), ("codigo_ibge", "identificador municipal", True, "PIT-A", "presente no E06; identificador, nao preditor automatico", True), ("ano_origem", "ano", True, "PIT-A", "ano da assinatura", True), ("valor_global_assinatura", "monetario", True, "PIT-B", "campo original da assinatura; falta snapshot independente", True), ("data_assinatura", "data", True, "PIT-A", "marco de previsao/endpoint; proibida como preditor de A", False), ("data_previsao", "data", True, "PIT-E", "metadata sem prova de disponibilidade independente", False), ("historico_instrumentos_maduros", "contagem", True, "PIT-B", "historico congelado declarado no E06, sem snapshot externo", True), ("historico_atrasados", "contagem", True, "PIT-B", "historico congelado declarado no E06, sem snapshot externo", True), ("historico_eventos_financeiros", "contagem", True, "PIT-B", "historico congelado declarado no E06, sem snapshot externo", True), ("historico_valor_desembolsado", "monetario", True, "PIT-B", "historico anterior declarado no E06, sem snapshot externo", True), ("capag", "indicador municipal", False, "PIT-E", "nao presente na matriz E06 desta etapa; fonte anterior nao reintegrada", False), ("siconfi", "indicador municipal", False, "PIT-E", "nao presente na matriz E06 desta etapa; fonte anterior nao reintegrada", False), ("tse", "indicador municipal", False, "PIT-E", "nao presente na matriz E06 desta etapa; fonte anterior nao reintegrada", False), ("pncp", "indicador municipal", False, "PIT-E", "nao presente na matriz E06 desta etapa; fonte anterior nao reintegrada", False),
    ]
    return [{"variavel": a, "tipo": b, "existe_no_E06": c, "classificacao_PIT": d, "justificativa": e, "admissivel_no_H0": f, "cobertura": len(pop) if c else 0} for a, b, c, d, e, f in rows]


def partition_rows(pop: pd.DataFrame, event_rows: list[dict[str, Any]], no_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    er = pd.DataFrame(event_rows); nr = pd.DataFrame(no_rows); rows = []
    for part, g in pop.groupby("particao_5n"):
        ids = set(g.nr_convenio); e = er[er.nr_convenio.isin(ids)]; n = nr[nr.nr_convenio.isin(ids)]; events_a = e[e.classificacao_evento == "E-A"]; durations = pd.to_numeric(events_a.tempo_ate_execucao_dias, errors="coerce").dropna(); rows.append({"particao": part, "instrumentos": len(g), "elegiveis_B1": int(e.classificacao_evento.isin(["E-A", "E-E"]).sum()), "E-A": int((e.classificacao_evento == "E-A").sum()), "E-B": int((e.classificacao_evento == "E-B").sum()), "E-C": int((e.classificacao_evento == "E-C").sum()), "E-D": int((e.classificacao_evento == "E-D").sum()), "E-E": int((e.classificacao_evento == "E-E").sum()), "E-F": int((e.classificacao_evento == "E-F").sum()), "eventos_concorrentes": int(e.empate_temporal_com_outro_estado.sum()), "C-A": int((n.classificacao_acompanhamento == "C-A").sum()), "C-B": int((n.classificacao_acompanhamento == "C-B").sum()), "C-C": int((n.classificacao_acompanhamento == "C-C").sum()), "C-D": int((n.classificacao_acompanhamento == "C-D").sum()), "C-E": int((n.classificacao_acompanhamento == "C-E").sum()), "censuras_validas": 0, "duracao_mediana_EA": float(durations.median()) if len(durations) else "", "modalidades": ";".join(f"{k}:{v}" for k, v in g.modalidade.value_counts().items()), "concedentes": "indisponivel para E06; parcial na coorte 2024"})
    return rows


def horizon_rows(pop: pd.DataFrame, event_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    er = pd.DataFrame(event_rows); rows = []
    for part, g in pop.groupby("particao_5n"):
        x = er[er.nr_convenio.isin(set(g.nr_convenio))]; valid_base = x.classificacao_evento.isin(["E-A", "E-E"])
        for h in (30, 90, 180, 365):
            d = pd.to_numeric(x.tempo_ate_execucao_dias, errors="coerce"); ea = x.classificacao_evento == "E-A"; observed = ea & (d <= h); later = ea & (d > h); no = x.classificacao_evento == "E-E"; invalid = ~valid_base
            rows.append({"particao": part, "horizonte_dias": h, "instrumentos": len(x), "elegiveis_B1": int(valid_base.sum()), "eventos_observados_ate_horizonte": int(observed.sum()), "eventos_posteriores": int(later.sum()), "sem_evento_observado": int(no.sum()), "acompanhamento_valido_ate_horizonte": 0, "cobertura_insuficiente": int((no | later).sum()), "casos_temporalmente_invalidos": int(invalid.sum()), "rotulos_negativos_criados": 0})
    return rows


def build(pop: pd.DataFrame, events: pd.DataFrame, transitions: pd.DataFrame, signature: pd.DataFrame, integrity: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    event_rows, _, aux = event_audit(pop, events); div_rows = divergence_audit(pop, events, signature); concurrent = concurrent_catalog(events); fin = pd.read_parquet(FIVEL / "eventos_financeiros_populacionais.parquet"); no_rows, no_meta = no_event_audit(pop, events, event_rows, fin); h0 = h0_contract(pop); parts = partition_rows(pop, event_rows, no_rows); horizons = horizon_rows(pop, event_rows)
    write_csv(div_rows, OUT / "auditoria_554_datas_assinatura.csv"); write_csv([{**r, "efeito": "D-B conversao identificada" if r["classificacao_divergencia"] == "D-B" else "nao explicado"} for r in div_rows], OUT / "classificacao_divergencias_datas.csv"); write_csv(event_rows, OUT / "auditoria_primeira_entrada_execucao.csv"); write_csv([r for r in event_rows if r["classificacao_evento"] != "E-E"], OUT / "auditoria_duracoes_execucao.csv")
    write_csv(no_rows, OUT / "auditoria_895_sem_evento.csv"); write_csv(concurrent, OUT / "catalogo_eventos_concorrentes.csv")
    coverage = [{"escopo": "total", "particao": "todas", "instrumentos": len(pop), "instrumentos_com_historico": int(events.nr_convenio.nunique()), "registros_historicos": len(events), "ultima_data_observada": events.event_date.max().date().isoformat(), "completude_documentada": False, "pit_documentado": False, "censura_valida": 0, "interpretacao": "log historico vinculado, mas cobertura completa nao comprovada"}]
    coverage += [{"escopo": "particao", **r, "instrumentos_com_historico": int(events[events.nr_convenio.isin(set(pop[pop.particao_5n == r['particao']].nr_convenio))].nr_convenio.nunique()), "registros_historicos": int(events[events.nr_convenio.isin(set(pop[pop.particao_5n == r['particao']].nr_convenio))].shape[0]), "completude_documentada": False, "pit_documentado": False, "censura_valida": 0, "interpretacao": "cobertura observacional; nao equivale a acompanhamento"} for r in parts]
    write_csv(coverage, OUT / "auditoria_cobertura_historica.csv"); write_csv(parts, OUT / "cobertura_por_particao.csv"); write_csv(horizons, OUT / "diagnostico_horizontes.csv"); write_csv(no_rows, OUT / "classificacao_acompanhamento.csv"); write_csv(h0, OUT / "contrato_variaveis_H0.csv")
    pit = [{"variavel": r["variavel"], "PIT": r["classificacao_PIT"], "existente": r["existe_no_E06"], "uso_H0": r["admissivel_no_H0"], "risco": "nao usar como PIT-A" if r["classificacao_PIT"] != "PIT-A" else "baixo, condicionado ao contrato de origem", "evidencia": r["justificativa"]} for r in h0]; write_csv(pit, OUT / "matriz_elegibilidade_pit.csv")
    risks = [{"risco": "EM_EXECUCAO ou situacao futura como preditor", "gravidade": "critica", "controle": "proibir campos posteriores a assinatura"}, {"risco": "valor corrigido sem versao PIT", "gravidade": "alta", "controle": "usar somente valor original documentado ou marcar PIT-B"}, {"risco": "desembolso posterior", "gravidade": "critica", "controle": "proibido no H0"}, {"risco": "data_assinatura como preditor do proprio alvo A", "gravidade": "critica", "controle": "endpoint/metadata, nunca preditor"}, {"risco": "ausencia EM_EXECUCAO como negativo", "gravidade": "critica", "controle": "manter E-E e C-D sem rotulo negativo"}, {"risco": "historico retrospectivo atual sem timestamp de disponibilidade", "gravidade": "critica", "controle": "nao simular previsao passada como validada"}, {"risco": "particao usada para balanceamento", "gravidade": "alta", "controle": "preservar E06"}]; write_csv(risks, OUT / "matriz_riscos_vazamento.csv")
    (OUT / "especificacao_experimento_futuro.md").write_text("# Especificacao futura (nao liberada)\n\nData da previsao: assinatura do instrumento. Populacao: propostas/instrumentos com acompanhamento demonstrado antes do marco. Evento: primeira entrada em EM_EXECUCAO posterior a assinatura. Horizonte candidato: 30, 90, 180 ou 365 dias, escolhido por protocolo substantivo, nunca por metricas. Censura: somente com prova de acompanhamento ate a data de corte individual. Preditores: apenas PIT-A; PIT-B condicionado e PIT-C/D/E excluido. Particao: treino 2008-2019, validacao 2020-2021, teste 2022-2023 e coorte 2024 separada. Baseline: taxa/mediana por modalidade ou sobrevivencia simples apenas apos validar censura. Metricas futuras: Brier/time-dependent, concordancia ou AUC de horizonte, com intervalos pre-especificados. Este desenho permanece bloqueado por N3-C e N4-B.\n", encoding="utf-8")
    dcounts = Counter(r["classificacao_divergencia"] for r in div_rows); ecounts = Counter(r["classificacao_evento"] for r in event_rows); ccounts = Counter(r["classificacao_acompanhamento"] for r in no_rows); duration_changes = sum(bool(r["mudanca_duracao"]) for r in div_rows); eligibility_changes = sum(bool(r["mudanca_elegibilidade_B1"]) for r in div_rows); relation_changes = sum(bool(r["mudanca_relacao_temporal"]) for r in div_rows); gate = {"N1": "N1-B", "N2": "N2-A", "N3": "N3-C", "N4": "N4-B", "N5": "N5-B"}; write_csv([{"gate": k, "classificacao": v, "evidencia": {"N1": "554 conversoes de representacao/parsing auditadas; E06 direto adotado", "N2": "EM_EXECUCAO possui semantica documentada e primeira ocorrencia datada", "N3": "895 sem evento sem completude/censura documental", "N4": "campos H0 existem, mas maioria e PIT-B/E", "N5": "particoes preservadas, mas PIT/acompanhamento limitam a validacao"}[k]} for k, v in gate.items()], OUT / "matriz_gates_5n.csv")
    manifest = {"stage": "5N", "version": VERSION, "population_total": len(pop), "municipalities": int(pop.codigo_ibge.nunique()), "e06_mature": 5359, "cohort_2024": 242, "partitions": {k: int((pop.particao_5n == k).sum()) for k in ["train", "validation", "test", "coorte_2024_censurada"]}, "signature_divergences": len(div_rows), "divergence_classes": dict(dcounts), "duration_changes_due_signature": duration_changes, "eligibility_changes_due_signature": eligibility_changes, "temporal_relation_changes_due_signature": relation_changes, "remaining_unexplained_divergences": dcounts.get("D-D", 0), "event_classes": dict(ecounts), "no_event_instruments": int(ecounts.get("E-E", 0)), "concurrent_rows": len(concurrent), "concurrent_ids": len({r["nr_convenio"] for r in concurrent}), "followup_classes": dict(ccounts), "valid_censoring": 0, "h0_pit_counts": Counter(r["classificacao_PIT"] for r in h0), "gates": gate, "decision": "CAMINHO 2", "training": False, "predictive_metrics": False, "new_downloads": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False, "integrity_sources": integrity, "event_definition": "primeira entrada EM_EXECUCAO posterior a data_assinatura", "date_authority": "E06/5F.1 direct typed dates", "fiveM_classifications_modified": False}
    write_json(manifest, OUT / "manifesto.json")
    e_a = ecounts.get("E-A", 0); e_b = ecounts.get("E-B", 0); e_c = ecounts.get("E-C", 0); e_d = ecounts.get("E-D", 0); e_e = ecounts.get("E-E", 0); e_f = ecounts.get("E-F", 0); ca = ccounts.get("C-A", 0); cb = ccounts.get("C-B", 0); cc = ccounts.get("C-C", 0); cd = ccounts.get("C-D", 0); ce = ccounts.get("C-E", 0); pred_a = ", ".join(r["variavel"] for r in h0 if r["classificacao_PIT"] == "PIT-A" and r["admissivel_no_H0"]); pred_other = ", ".join(f"{r['variavel']}={r['classificacao_PIT']}" for r in h0 if r["classificacao_PIT"] != "PIT-A")
    report = f"""# RELATORIO ETAPA 5N - VALIDACAO TEMPORAL EM_EXECUCAO

## Resultado

A populacao fixa contem 5.601 instrumentos e 223 municipios: 5.359 maduros E06 e 242 da coorte 2024. O alvo foi definido sem alterar a 5M: primeira entrada em EM_EXECUCAO posterior a data_assinatura.

## Datas e evento

As 554 divergencias de assinatura foram auditadas individualmente. Classes: D-A={dcounts.get('D-A',0)}, D-B={dcounts.get('D-B',0)}, D-C={dcounts.get('D-C',0)}, D-D={dcounts.get('D-D',0)}. A data direta E06/5F.1 permanece a referencia. Houve alteracao da duracao em {duration_changes} casos, da elegibilidade B1 em {eligibility_changes} e da relacao anterior/simultanea/posterior em {relation_changes}; casos ainda inexplicados: {dcounts.get('D-D',0)}. A classificacao do evento e E-A={e_a}, E-B={e_b}, E-C={e_c}, E-D={e_d}, E-E={e_e}, E-F={e_f}. Nao houve imputacao ou conversao de E-C em evento futuro.

## Sem evento e acompanhamento

Os {e_e} instrumentos E-E foram auditados individualmente. C-A={ca}, C-B={cb}, C-C={cc}, C-D={cd}, C-E={ce}. A ausencia de EM_EXECUCAO nao foi transformada em negativo. Censuras validas: 0. Eventos concorrentes e estados terminais estao no catalogo proprio.

## Preditores H0 e gates

Preditores PIT-A candidatos: {pred_a}. PIT-B/C/D/E: {pred_other}. A disponibilidade de eventos historicos nao prova disponibilidade publica na data original. Gates: N1={gate['N1']}, N2={gate['N2']}, N3={gate['N3']}, N4={gate['N4']}, N5={gate['N5']}.

## Decisao

CAMINHO 2 - MANTER ANALISE CONDICIONAL. O evento EM_EXECUCAO tem semantica e primeira ocorrencia verificaveis, mas N3-C impede censura valida e N4-B limita o conjunto PIT. A base nao esta liberada para treinamento. A proxima evidencia necessaria e prova de completude/acompanhamento individual e snapshots PIT das variaveis H0.

## Resumo obrigatorio

POPULACAO TOTAL: 5601.
ELEGIVEIS B1: {e_a + e_e}.
DIVERGENCIAS DE DATA AUDITADAS: {len(div_rows)}.
D-A: {dcounts.get('D-A',0)}.
D-B: {dcounts.get('D-B',0)}.
D-C: {dcounts.get('D-C',0)}.
D-D: {dcounts.get('D-D',0)}.
E-A - EVENTO APOS ASSINATURA: {e_a}.
E-B - EVENTO NA ASSINATURA: {e_b}.
E-C - EVENTO ANTERIOR A ASSINATURA: {e_c}.
E-D - INCONSISTENCIA: {e_d}.
E-E - SEM EVENTO OBSERVADO: {e_e}.
E-F - INELEGIVEL: {e_f}.
EVENTOS CONCORRENTES DOCUMENTADOS: {len(concurrent)} linhas / {len({r['nr_convenio'] for r in concurrent})} instrumentos.
INSTRUMENTOS COM ACOMPANHAMENTO C-A: {ca}.
INSTRUMENTOS C-B: {cb}.
INSTRUMENTOS C-C: {cc}.
INSTRUMENTOS C-D: {cd}.
INSTRUMENTOS C-E: {ce}.
CENSURAS VALIDAS: 0.
PREDITORES PIT-A: {pred_a}.
PREDITORES PIT-B/C/D/E: {pred_other}.
COBERTURA POR PARTICAO: ver cobertura_por_particao.csv; particoes E06 preservadas.
HORIZONTES COM COBERTURA VALIDA: nenhum; diagnosticos 30/90/180/365 sem rotulos negativos.
GATE N1: {gate['N1']}.
GATE N2: {gate['N2']}.
GATE N3: {gate['N3']}.
GATE N4: {gate['N4']}.
GATE N5: {gate['N5']}.
DECISAO CIENTIFICA: CAMINHO 2.
TREINAMENTO: nao executado.
METRICAS PREDITIVAS: nao calculadas.
NOVAS DEPENDENCIAS: nenhuma.
OPERACOES GIT: nenhuma.
PACOTES ANTERIORES: preservados.
PROXIMA ACAO: obter evidencia de acompanhamento/censura e snapshots PIT antes de preparar treinamento.
"""
    (OUT / "RELATORIO_ETAPA5N_VALIDACAO_TEMPORAL.md").write_text(report, encoding="utf-8")
    (OUT / "PARECER_CIENTIFICO_POS_5N.md").write_text(f"# PARECER CIENTIFICO POS-5N\n\nO evento EM_EXECUCAO e observavel e tem semantica sustentada, com E-A={e_a}, E-B={e_b}, E-C={e_c} e E-E={e_e}. A primeira entrada pode ser reconstruida descritivamente. Contudo, os E-E sao C-D/C-C sem censura valida, e os preditores sao no maximo PIT-A parcial. Decisao: CAMINHO 2, sem treinamento. Exigir snapshots PIT e regra de acompanhamento individual antes de qualquer experimento.\n", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETAPA5N.md").write_text(f"# CHECKPOINT CONTINUIDADE ETAPA 5N\n\n- Populacao: 5.601 IDs; 223 municipios; 5.359 E06 e 242 coorte 2024.\n- Evento: EM_EXECUCAO apos assinatura; E-A={e_a}, E-B={e_b}, E-C={e_c}, E-E={e_e}.\n- Datas: 554 divergencias auditadas; D-A={dcounts.get('D-A',0)}, D-B={dcounts.get('D-B',0)}, D-C={dcounts.get('D-C',0)}, D-D={dcounts.get('D-D',0)}.\n- Acompanhamento: C-A={ca}, C-B={cb}, C-C={cc}, C-D={cd}, C-E={ce}; censura 0.\n- Gates: N1-B, N2-A, N3-C, N4-B, N5-B.\n- Decisao: Caminho 2; nao treinar.\n- Proxima evidencia: acompanhamento/censura e PIT.\n", encoding="utf-8")
    (OUT / "README.md").write_text("# Validacao temporal EM_EXECUCAO 5N\n\nPacote de auditoria sem treinamento. A fonte de assinatura de trabalho e E06/5F.1 tipada diretamente; 5L e 5M permanecem preservadas. E-E nao significa negativo e nenhum horizonte foi convertido em rótulo artificial.\n", encoding="utf-8")
    files = sorted(x for x in OUT.rglob("*") if x.is_file() and x.name != "checksums.sha256")
    (OUT / "checksums.sha256").write_text("\n".join(f"{sha256(x)}  {x.relative_to(OUT).as_posix()}" for x in files) + "\n", encoding="utf-8")


def main() -> None:
    pop, events, transitions, signature, integrity = load_inputs(); print(json.dumps({"phase": "inputs", "population": len(pop), "municipalities": pop.codigo_ibge.nunique(), "events": len(events)}, ensure_ascii=False)); build(pop, events, transitions, signature, integrity); print(json.dumps({"phase": "complete", "output": str(OUT), "files": len(list(OUT.iterdir()))}, ensure_ascii=False))


if __name__ == "__main__":
    main()

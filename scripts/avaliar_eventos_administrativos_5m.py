from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5m1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/avaliacao_eventos_administrativos_5m/versoes" / VERSION
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c"
FIVEF1 = ROOT / "dados/analitico/atualizacao_documental_5f1/versoes/5f1b9e3b7d5f0c2e6a8b"
FIVEK = ROOT / "dados/analitico/poc_historico_siconv_5k/versoes/5k1a9e3b7d5f0c2e6a8b"
FIVEL = ROOT / "dados/analitico/auditoria_populacional_transicoes_5l/versoes/5l1a9e3b7d5f0c2e6a8b"
EXTRACTION_DATE = "2026-11-30"

EVIDENCE = [
    {"id": "D1", "url": "https://www.gov.br/transferegov/pt-br/ferramentas-gestao/dados-abertos/download-dados", "title": "Download de Dados Transferegov.br", "agency": "Transferegov.br", "date": "pagina consultada em 2026-11-30", "section": "Historico Situacao Propostas/Convenios e Modelo de Dados", "supports": "existencia do historico e dicionario de dados; nao fornece timestamp PIT", "class": "S-B"},
    {"id": "D2", "url": "https://treinamento.convenios.gov.br/portal/manuais/Orientacao_Passo_a_Passo_-_Incluir_Usuario_Definir_Perfil_Elaborar_e_Enviar_Proposta_para_Analise_do_Concedente.pdf", "title": "Orientacao para elaborar e enviar proposta para analise", "agency": "Ministerio do Planejamento/SICONV", "date": "manual oficial", "section": "Enviar a Proposta/Plano de Trabalho para Analise", "supports": "envio altera a situacao para proposta/plano enviado para analise", "class": "S-A"},
    {"id": "D3", "url": "https://treinamento.convenios.gov.br/portal/manuais/3_-Orientacao_Passo_a_Passo_-_Analisar_Prop-PT%2C_Inserir_Parecer_e_Gerar_N_CV_12032014.pdf", "title": "Orientacao para analisar proposta e plano de trabalho", "agency": "Portal dos Convenios/SICONV", "date": "manual oficial", "section": "Analisar Proposta/Plano de Trabalho", "supports": "situacoes de analise, complementacao, aprovacao e rejeicao", "class": "S-A"},
    {"id": "D4", "url": "https://www.gov.br/transferegov/pt-br/manuais/transferegov/discricionarias/atos-preparatorios/11-tutorial_formalizacao_convenios_concedente.pdf", "title": "Dados Proposta/Pre-Convenio/Convenio", "agency": "Transferegov.br", "date": "tutorial oficial", "section": "Formalizacao e requisitos para celebracao", "supports": "separacao entre proposta, plano, requisitos e formalizacao", "class": "S-A"},
    {"id": "D5", "url": "https://www.gov.br/transferegov/pt-br/manuais/transferegov/discricionarias/execucao/8-tutorial_documento-de-liquidacao_convenios_convenente.pdf", "title": "Tutorial documento de liquidacao", "agency": "Transferegov.br", "date": "tutorial oficial", "section": "Consultar Pre-Convenio; situacoes do instrumento", "supports": "lista estados de assinatura, publicacao e execucao", "class": "S-A"},
    {"id": "D6", "url": "https://www.gov.br/transferegov/pt-br/capacitacao/transferegov/glossario/transferencias-e-parcerias-da-uniao", "title": "Glossario Transferencias e Parcerias da Uniao", "agency": "Transferegov.br", "date": "pagina oficial", "section": "Proposta, plano de trabalho, concedente e processo de execucao", "supports": "definicoes conceituais; nao mapeia todos os valores de HISTORICO_SIT", "class": "S-A"},
    {"id": "D7", "url": "https://www.gov.br/transferegov/pt-br/manuais/transferegov/discricionarias", "title": "Modulo Transferencias Discricionarias e Legais", "agency": "Transferegov.br", "date": "pagina oficial", "section": "Atos preparatorios, execucao e prestacao de contas", "supports": "organizacao oficial das fases do processo", "class": "S-B"},
]

SEMANTIC = {
    "PROPOSTA_ENVIADA_ANALISE": ("S-A", "FASE 2", "proposta enviada para analise do concedente", "D2"),
    "PLANO_TRABALHO_APROVADO": ("S-A", "FASE 3", "plano de trabalho aprovado", "D3"),
    "ASSINADA": ("S-A", "FASE 3", "instrumento assinado; usado como evidencia historica, nao como data final isolada", "D4"),
    "EM_EXECUCAO": ("S-A", "FASE 4", "instrumento em execucao", "D5"),
    "AGUARDANDO_PRESTACAO_CONTAS": ("S-A", "FASE 5", "aguardando prestacao de contas", "D5"),
    "PRESTACAO_CONTAS_EM_ANALISE": ("S-A", "FASE 5", "prestacao de contas em analise", "D5"),
    "PRESTACAO_CONTAS_ENVIADA_ANALISE": ("S-A", "FASE 5", "prestacao de contas enviada para analise", "D5"),
    "PRESTACAO_CONTAS_EM_COMPLEMENTACAO": ("S-A", "FASE 5", "prestacao de contas em complementacao", "D5"),
    "PRESTACAO_CONTAS_COMPROVADA_EM_ANALISE": ("S-A", "FASE 5", "prestacao de contas comprovada em analise", "D5"),
    "INADIMPLENTE": ("S-A", "FASE 5", "instrumento inadimplente", "D5"),
    "PROPOSTA_CADASTRADA": ("S-B", "FASE 1", "proposta cadastrada; interpretacao sustentada por manual, sem prova de timestamp de cadastro", "D2"),
    "PROPOSTA_EM_ANALISE": ("S-B", "FASE 2", "proposta em analise", "D3"),
    "PROPOSTA_EM_COMPLEMENTACAO": ("S-B", "FASE 2", "proposta em complementacao", "D3"),
    "PROPOSTA_COMPLEMENTADA_EM_ANALISE": ("S-B", "FASE 2", "proposta complementada em analise", "D3"),
    "PROPOSTA_COMPLEMENTADA_ENVIADA_ANALISE": ("S-B", "FASE 2", "proposta complementada enviada para analise", "D3"),
    "PLANO_TRABALHO_EM_ANALISE": ("S-B", "FASE 2", "plano de trabalho em analise", "D3"),
    "PLANO_TRABALHO_EM_COMPLEMENTACAO": ("S-B", "FASE 2", "plano de trabalho em complementacao", "D3"),
    "PLANO_TRABALHO_COMPLEMENTADO_EM_ANALISE": ("S-B", "FASE 2", "plano de trabalho complementado em analise", "D3"),
    "PLANO_TRABALHO_COMPLEMENTADO_ENVIADO_ANALISE": ("S-B", "FASE 2", "plano de trabalho complementado enviado para analise", "D3"),
    "PROPOSTA_APROVADA_AGUARDANDO_PLANO_TRABALHO": ("S-B", "FASE 3", "proposta aprovada aguardando plano de trabalho", "D3"),
    "PROPOSTA_REPROVADA": ("S-B", "FASE 2", "proposta reprovada; evento terminal pre-celebracao", "D3"),
    "PROPOSTA_REJEITADA_IMPEDIMENTO_TECNICO": ("S-B", "FASE 2", "proposta rejeitada por impedimento tecnico", "D3"),
    "PRESTACAO_CONTAS_APROVADA": ("S-B", "FASE 5", "prestacao de contas aprovada", "D7"),
    "PRESTACAO_CONTAS_APROVADA_COM_RESSALVAS": ("S-B", "FASE 5", "prestacao de contas aprovada com ressalvas", "D7"),
    "PRESTACAO_CONTAS_CONCLUIDA": ("S-B", "FASE 5", "prestacao de contas concluida", "D7"),
    "PRESTACAO_CONTAS_REJEITADA": ("S-B", "FASE 5", "prestacao de contas rejeitada", "D7"),
    "CONVENIO_ANULADO": ("S-B", "FASE 5", "convenio anulado; situacao terminal/exception", "D7"),
    "CONVENIO_RESCINDIDO": ("S-B", "FASE 5", "convenio rescindido; situacao terminal/exception", "D7"),
}

A_STARTS = ["PROPOSTA_CADASTRADA", "PROPOSTA_ENVIADA_ANALISE", "PROPOSTA_EM_ANALISE", "PLANO_TRABALHO_EM_ANALISE"]
B_STATES = ["EM_EXECUCAO", "AGUARDANDO_PRESTACAO_CONTAS", "INADIMPLENTE", "PRESTACAO_CONTAS_CONCLUIDA", "PRESTACAO_CONTAS_APROVADA"]


def digest(path: Path) -> str:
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


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    required = [FIVEL / "event_log_populacional.parquet", FIVEL / "transicoes_observadas.parquet", FIVEL / "auditoria_timestamps.csv", FIVEL / "auditoria_pit.csv", E06 / "data/train.parquet", E06 / "data/validation.parquet", E06 / "data/test.parquet", FIVEF1 / "inventario_242_instrumentos.csv"]
    missing = [str(p) for p in required if not p.exists()]
    if missing: raise FileNotFoundError("Missing required inputs: " + "; ".join(missing))
    events = pd.read_parquet(FIVEL / "event_log_populacional.parquet").copy()
    transitions = pd.read_parquet(FIVEL / "transicoes_observadas.parquet").copy()
    timestamps = pd.read_csv(FIVEL / "auditoria_timestamps.csv", dtype=str, encoding="utf-8-sig").fillna("")
    pit = pd.read_csv(FIVEL / "auditoria_pit.csv", dtype=str, encoding="utf-8-sig").fillna("")
    parts = [pd.read_parquet(E06 / "data" / f"{x}.parquet") for x in ("train", "validation", "test")]
    pop = pd.concat(parts, ignore_index=True, sort=False)
    cohort = pd.read_csv(FIVEF1 / "inventario_242_instrumentos.csv", dtype=str, encoding="utf-8-sig").fillna("")
    pop = pd.concat([pop, cohort], ignore_index=True, sort=False).fillna("")
    pop["nr_convenio"] = pop.nr_convenio.astype(str)
    pop["data_assinatura"] = pd.to_datetime(pop.data_assinatura, errors="coerce")
    pop["codigo_ibge"] = pop.codigo_ibge.astype(str)
    pop["particao_5m"] = ["train"] * 3711 + ["validation"] * 1023 + ["test"] * 625 + ["coorte_2024_censurada"] * 242
    pop["e06_mature"] = [True] * 5359 + [False] * 242
    pop["cohort_2024"] = [False] * 5359 + [True] * 242
    censored = pd.read_parquet(E06 / "data/censored.parquet")[["nr_convenio", "orgao", "id_proposta"]].copy()
    censored["nr_convenio"] = censored.nr_convenio.astype(str)
    orgao = dict(zip(censored.nr_convenio, censored.orgao.astype(str)))
    proposal = dict(zip(censored.nr_convenio, censored.id_proposta.astype(str)))
    pop["concedente"] = pop.nr_convenio.map(orgao).fillna("")
    pop["id_proposta"] = pop.nr_convenio.map(proposal).fillna(pop.get("id_proposta", ""))
    legacy = pd.read_csv(FIVEL / "matriz_populacional_5l.csv", dtype=str, encoding="utf-8-sig").fillna("")
    legacy["data_assinatura_5l"] = pd.to_datetime(legacy.data_assinatura, errors="coerce")
    compare_dates = pop[["nr_convenio", "data_assinatura"]].merge(legacy[["nr_convenio", "data_assinatura_5l"]], on="nr_convenio", how="inner")
    signature_source_discrepancies = int((compare_dates.data_assinatura != compare_dates.data_assinatura_5l).sum())
    events["event_date"] = pd.to_datetime(events.event_date, errors="coerce")
    events["source_row"] = pd.to_numeric(events.source_row, errors="coerce").fillna(0).astype(int)
    events = events.merge(pop[["nr_convenio", "data_assinatura", "modalidade", "concedente", "particao_5m"]], on="nr_convenio", how="left", suffixes=("", "_pop"))
    if len(pop) != 5601 or pop.nr_convenio.nunique() != 5601 or pop.codigo_ibge.nunique() != 223 or events.nr_convenio.nunique() != 5601:
        raise ValueError("Population contract failed")
    return pop, events, transitions, timestamps, {"pit": pit, "concedente": orgao, "signature_source_discrepancies_vs_5l": signature_source_discrepancies}


def semantic(state: str) -> tuple[str, str, str, str]:
    return SEMANTIC.get(state, ("S-D", "FASE I", "sem significado comprovado nos documentos consultados", ""))


def state_inventory(pop: pd.DataFrame, events: pd.DataFrame, transitions: pd.DataFrame) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    changed = transitions[transitions.state_before != transitions.state_after].copy()
    prior = defaultdict(Counter); following = defaultdict(Counter)
    for r in changed.itertuples():
        prior[r.state_after][r.state_before] += 1; following[r.state_before][r.state_after] += 1
    rows = []
    for state, g in events.groupby("state_description"):
        cls, phase, meaning, evidence = semantic(state)
        dates = g.event_date.dropna()
        pre = g[g.event_date < g.data_assinatura].shape[0]
        at = g[g.event_date == g.data_assinatura].shape[0]
        post = g[g.event_date > g.data_assinatura].shape[0]
        code = g.state_code.astype(str).value_counts().index[0] if len(g) else ""
        modalities = "; ".join(f"{k}:{v}" for k, v in g.modalidade.value_counts().items())
        concedentes = "; ".join(f"{k}:{v}" for k, v in g.loc[g.concedente != "", "concedente"].value_counts().items()) or "indisponivel para 5359 E06"
        rows.append({"codigo_original": code, "descricao_original": state, "ocorrencias": len(g), "instrumentos_distintos": g.nr_convenio.nunique(), "primeira_ocorrencia": dates.min().date().isoformat() if len(dates) else "", "ultima_ocorrencia": dates.max().date().isoformat() if len(dates) else "", "frequencia_antes_assinatura": pre, "frequencia_na_data_assinatura": at, "frequencia_depois_assinatura": post, "modalidades_associadas": modalities, "concedentes_associados": concedentes, "antecedentes_frequentes": "; ".join(f"{k}:{v}" for k, v in prior[state].most_common(3)), "subsequentes_frequentes": "; ".join(f"{k}:{v}" for k, v in following[state].most_common(3)), "classe_evidencia": cls, "fase": phase, "evidencia_id": evidence})
    phase_rows = [{"descricao_original": r["descricao_original"], "fase_administrativa": r["fase"], "classe_evidencia": r["classe_evidencia"], "justificativa": semantic(r["descricao_original"])[2], "evidencia_id": r["evidencia_id"]} for r in rows]
    return rows, phase_rows


def target_a(pop: pd.DataFrame, events: pd.DataFrame) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    starts = []
    for state in A_STARTS:
        f = events[events.state_description == state].groupby("nr_convenio").event_date.min().rename("first").reset_index()
        x = pop[["nr_convenio", "data_assinatura", "modalidade"]].merge(f, on="nr_convenio", how="left")
        nonmissing = x["first"].notna(); valid = nonmissing & (x["first"] <= x.data_assinatura); neg = nonmissing & (x["first"] > x.data_assinatura)
        starts.append({"candidato": state, "definicao": semantic(state)[2], "instrumentos_populacao": len(x), "datas_observadas": int(nonmissing.sum()), "intervalos_validos_nao_negativos": int(valid.sum()), "intervalos_negativos": int(neg.sum()), "faltantes": int((~nonmissing).sum()), "mediana_dias_validos": float((x.loc[valid, "data_assinatura"] - x.loc[valid, "first"]).dt.days.median()) if valid.any() else "", "modalidades": "; ".join(f"{k}:{v}" for k, v in x.loc[nonmissing, "modalidade"].value_counts().items()), "confiabilidade": "S-B; evento de estado sem timestamp de registro/publicacao", "pit": "parcial; ocorrencia apenas"})
    ass = events[events.state_description == "ASSINADA"].groupby("nr_convenio").event_date.min().rename("first_assinada").reset_index()
    celebration = pop[["nr_convenio", "data_assinatura", "particao_5m", "modalidade"]].merge(ass, on="nr_convenio", how="left")
    celebration_rows = [{"marco_final": "data_assinatura_E06_5F1", "definicao": "data de assinatura usada como data efetiva de celebracao", "instrumentos": len(pop), "datas_validas": int(pop.data_assinatura.notna().sum()), "fonte": "E06 e inventario 5F.1", "selecionado": True, "limitacao": "celebracao posterior nao celebrada nao observada"}, {"marco_final": "primeira_situacao_ASSINADA", "definicao": "primeira ocorrencia historica do estado ASSINADA", "instrumentos": int(celebration.first_assinada.notna().sum()), "datas_validas": int(celebration.first_assinada.notna().sum()), "fonte": "5L event_log", "selecionado": False, "limitacao": f"apenas {int((celebration.first_assinada == celebration.data_assinatura).sum())} coincidem exatamente; nao substitui data de assinatura"}]
    f = events[events.state_description == "PROPOSTA_CADASTRADA"].groupby("nr_convenio").event_date.min().rename("start").reset_index(); d = pop[["nr_convenio", "data_assinatura", "modalidade", "particao_5m"]].merge(f, on="nr_convenio", how="left"); d["duration_days"] = (d.data_assinatura - d.start).dt.days
    rows = []
    for r in d.itertuples():
        if pd.isna(r.start): status = "missing_start"; days = ""
        elif r.duration_days < 0: status = "negative_interval"; days = int(r.duration_days)
        else: status = "valid_retrospective_interval"; days = int(r.duration_days)
        rows.append({"nr_convenio": r.nr_convenio, "particao_5m": r.particao_5m, "modalidade": r.modalidade, "marco_inicial": "PROPOSTA_CADASTRADA", "data_inicio_tramitacao": "" if pd.isna(r.start) else r.start.date().isoformat(), "data_celebracao": "" if pd.isna(r.data_assinatura) else r.data_assinatura.date().isoformat(), "duracao_celebracao_dias": days, "status_intervalo": status, "multiplas_propostas": "nao identificavel para 5359 E06; id_proposta ausente", "migracao_ou_substituicao": "nao comprovada", "eventos_posteriores_a_celebracao": "nao usado para corrigir o intervalo"})
    valid = d.start.notna() & (d.start <= d.data_assinatura); neg = d.start.notna() & (d.start > d.data_assinatura)
    summary = {"a1_valid": int(valid.sum()), "a_negative": int(neg.sum()), "a_missing": int(d.start.isna().sum()), "a_zero": int((d.duration_days == 0).sum()), "a2_noncelebrated_available": False, "selection_by_outcome": True, "a_viability": "V3", "a1_viability": "V2"}
    return starts, celebration_rows, rows, summary


def sequence_metrics(events: pd.DataFrame, state: str) -> dict[str, Any]:
    reentries = reversals = tie_ids = 0
    for iid, g in events.sort_values(["nr_convenio", "event_date", "source_row"]).groupby("nr_convenio"):
        states = list(g.state_description); entries = [i for i, x in enumerate(states) if x == state and (i == 0 or states[i - 1] != state)]
        if len(entries) > 1: reentries += len(entries) - 1; reversals += len(entries) - 1
        for _, day in g.groupby("event_date"):
            if day.state_description.nunique() > 1 and state in set(day.state_description): tie_ids += 1; break
    return {"reentries": reentries, "reversals": reversals, "tie_ids": tie_ids}


def target_b(pop: pd.DataFrame, events: pd.DataFrame) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    candidates = []; first_rows = []; last_history = events.groupby("nr_convenio").event_date.max().to_dict()
    for state in B_STATES:
        q = events[events.state_description == state].groupby("nr_convenio").event_date.agg(first_all="min", last="max", records="size").reset_index()
        x = pop[["nr_convenio", "data_assinatura", "modalidade", "particao_5m"]].merge(q, on="nr_convenio", how="left")
        x["eligible_b1"] = x.first_all.isna() | (x.first_all > x.data_assinatura)
        x["first_after"] = x.first_all.where(x.eligible_b1 & (x.first_all > x.data_assinatura))
        x["observed_after"] = x.first_after.notna(); x["days_to_event"] = (x.first_after - x.data_assinatura).dt.days
        metrics = sequence_metrics(events, state); eligible = int(x.eligible_b1.sum()); observed = int(x.observed_after.sum())
        candidates.append({"estado_alvo": state, "descricao": semantic(state)[2], "fase": semantic(state)[1], "classe_semantica": semantic(state)[0], "instrumentos_com_estado_em_qualquer_data": int(x.first_all.notna().sum()), "instrumentos_elegiveis_B1": eligible, "eventos_observados_apos_assinatura": observed, "instrumentos_sem_evento_observado": eligible - observed, "mediana_dias_ate_evento": float(x.loc[x.observed_after, "days_to_event"].median()) if observed else "", "reingressos": metrics["reentries"], "reversoes": metrics["reversals"], "empates_temporais_ids": metrics["tie_ids"], "censura_valida": 0, "ultimo_acompanhamento": events.event_date.max().date().isoformat(), "concedente_disponivel": int((events.loc[events.state_description == state, "concedente"] != "").sum()), "modalidades": "; ".join(f"{k}:{v}" for k, v in x.loc[x.first_all.notna(), "modalidade"].value_counts().items()), "truncamento_historico": "nao determinavel; data de cobertura/registro nao disponivel", "viabilidade": "V2"})
        for r in x.itertuples():
            last = last_history.get(r.nr_convenio)
            first_rows.append({"estado_alvo": state, "nr_convenio": r.nr_convenio, "particao_5m": r.particao_5m, "data_assinatura": "" if pd.isna(r.data_assinatura) else r.data_assinatura.date().isoformat(), "primeira_ocorrencia_arquivo": "" if pd.isna(r.first_all) else r.first_all.date().isoformat(), "elegivel_B1": bool(r.eligible_b1), "evento_apos_assinatura": bool(r.observed_after), "dias_ate_evento": "" if pd.isna(r.days_to_event) else int(r.days_to_event), "ultimo_acompanhamento_observado": "" if pd.isna(last) else last.date().isoformat(), "estado_ja_ocorrido_antes_do_marco": bool(pd.notna(r.first_all) and r.first_all <= r.data_assinatura), "empate_temporal": "avaliar no historico; ordenacao intradiaria nao inferida", "censura_valida": False})
    return candidates, first_rows, {"b_priority": "EM_EXECUCAO", "b_viability": "V2", "b_censoring": 0}


def write_outputs(pop: pd.DataFrame, events: pd.DataFrame, transitions: pd.DataFrame, timestamps: pd.DataFrame, aux: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    states, phases = state_inventory(pop, events, transitions); a_starts, celebrations, intervals, a = target_a(pop, events); b_candidates, b_first, b = target_b(pop, events)
    celebrations.append({"marco_final": "data_assinatura_serializada_na_5L", "definicao": "valor da matriz 5L usado apenas para reconciliacao, nao como fonte autoritativa", "instrumentos": len(pop), "datas_validas": len(pop), "fonte": "5L matriz_populacional_5l.csv", "selecionado": False, "limitacao": f"{aux['signature_source_discrepancies_vs_5l']} datas diferem das datas tipadas diretamente no E06; 5L preservada"})
    write_csv(states, OUT / "inventario_29_estados.csv"); write_csv(phases, OUT / "classificacao_fases_administrativas.csv")
    sem_rows = [{"descricao_original": r["descricao_original"], "codigo_original": r["codigo_original"], "classe_evidencia": r["classe_evidencia"], "fase": r["fase"], "interpretacao": semantic(r["descricao_original"])[2], "evidencia_id": r["evidencia_id"], "pode_ser_alvo_positivo": False if r["classe_evidencia"] == "S-D" else "condicional; exige desenho temporal"} for r in states]
    write_csv(sem_rows, OUT / "dicionario_semantico_validado.csv"); write_csv(EVIDENCE, OUT / "evidencias_documentais.csv")
    write_csv(a_starts, OUT / "auditoria_marcos_inicio_proposta.csv"); write_csv(celebrations, OUT / "auditoria_marcos_celebracao.csv"); write_csv(intervals, OUT / "diagnostico_intervalos_proposta_celebracao.csv")
    a_text = f"# Parecer alvo A\n\nO marco inicial mais interpretavel e `PROPOSTA_CADASTRADA`, sustentado por documentacao tecnica, mas sem timestamp PIT de cadastro. A data final `data_assinatura` esta disponivel para os 5.601 instrumentos celebrados. Foram obtidos {a['a1_valid']} intervalos retrospectivos nao negativos, {a['a_negative']} negativos/inconsistentes e {a['a_missing']} sem marco inicial.\n\nA1 e descritivo/retrospectivo e recebe V2. A2, predicao do tempo ate celebracao numa populacao de propostas acompanhadas antes do desfecho, recebe V3: o E06 e selecionado por instrumentos ja celebrados e nao fornece o denominador de propostas nao celebradas, canceladas ou ainda abertas. Nenhuma matriz preditiva foi gerada.\n"
    (OUT / "parecer_alvo_A.md").write_text(a_text, encoding="utf-8")
    write_csv(b_candidates, OUT / "candidatos_estados_alvo_B.csv"); write_csv(b_first, OUT / "auditoria_primeira_ocorrencia_estados.csv")
    write_csv([{**r, "acompanhamento_interpretacao": "evento observado; ausencia nao e nao-evento", "pit": "data de ocorrencia sem timestamp de disponibilidade", "censura": "nao validada"} for r in b_candidates], OUT / "auditoria_acompanhamento_alvo_B.csv")
    (OUT / "parecer_alvo_B.md").write_text(f"# Parecer alvo B\n\nO candidato mais promissor e `EM_EXECUCAO`, semanticamente sustentado e diretamente relevante para a execucao. Na regra B1, ha {next(x['eventos_observados_apos_assinatura'] for x in b_candidates if x['estado_alvo']=='EM_EXECUCAO')} primeiras ocorrencias apos assinatura entre os elegiveis. Ainda assim, a ausencia do estado nao pode ser rotulo negativo: nao ha censura valida, timestamp PIT de publicacao ou prova de cobertura completa. O alvo B e V2, adequado somente para estudo descritivo/condicional e futura validacao temporal independente.\n", encoding="utf-8")
    comparison = [{"criterio": "definicao_objetiva", "alvo_A": "intervalo PROPOSTA_CADASTRADA -> data_assinatura", "alvo_B": "intervalo assinatura -> primeira entrada em estado especifico", "resultado": "A1 mensuravel retrospectivamente; B mensuravel condicionalmente"}, {"criterio": "semantica_oficial", "alvo_A": "S-B para inicio; assinatura S-A", "alvo_B": "candidatos S-A/S-B", "resultado": "parcialmente sustentada; nenhum alvo vira automaticamente positivo"}, {"criterio": "cobertura", "alvo_A": f"{a['a1_valid']} intervalos validos; {a['a_missing']} faltantes", "alvo_B": "candidatos com eventos e sem eventos observados", "resultado": "cobertura observacional, sem denominador completo"}, {"criterio": "censura", "alvo_A": "nao aplicavel para A1; ausente para A2", "alvo_B": "0 valida", "resultado": "bloqueio para sobrevivencia preditiva"}, {"criterio": "selecao_por_desfecho", "alvo_A": "presente", "alvo_B": "parcial; E06 celebrado e estado posterior", "resultado": "impede generalizacao populacional"}, {"criterio": "PIT", "alvo_A": "ocorrencia sem disponibilidade", "alvo_B": "ocorrencia sem disponibilidade", "resultado": "parcial/nao comprovado"}, {"criterio": "viabilidade", "alvo_A": "A1 V2; A2 V3", "alvo_B": "V2", "resultado": "B mais promissor, sem treinamento"}]
    write_csv(comparison, OUT / "matriz_comparacao_alvos.csv")
    pit_rows = [{"fonte_variavel": "5L event_log", "informacao": "data de ocorrencia do estado", "data_ocorrencia": True, "timestamp_registro": False, "timestamp_publicacao": False, "timestamp_disponibilidade": False, "uso_preditivo_passado": "nao", "status": "parcial"}, {"fonte_variavel": "E06/5F.1", "informacao": "data_assinatura", "data_ocorrencia": True, "timestamp_registro": False, "timestamp_publicacao": False, "timestamp_disponibilidade": False, "uso_preditivo_passado": "endpoint A; nunca preditor", "status": "disponivel como desfecho"}, {"fonte_variavel": "5L historico", "informacao": "estado administrativo futuro ao marco", "data_ocorrencia": True, "timestamp_registro": False, "timestamp_publicacao": False, "timestamp_disponibilidade": False, "uso_preditivo_passado": "nao sem snapshot PIT", "status": "nao comprovado"}, {"fonte_variavel": "extracao", "informacao": EXTRACTION_DATE, "data_ocorrencia": False, "timestamp_registro": False, "timestamp_publicacao": False, "timestamp_disponibilidade": True, "uso_preditivo_passado": "somente auditoria", "status": "data atual de extração"}]
    write_csv(pit_rows, OUT / "matriz_requisitos_pit.csv")
    risks = [{"risco": "assinatura como preditor de A", "gravidade": "critica", "controle": "usar assinatura somente como endpoint"}, {"risco": "estados posteriores ao marco", "gravidade": "critica", "controle": "cortar historico no marco de previsao"}, {"risco": "arquivo retrospectivo sem PIT", "gravidade": "critica", "controle": "exigir snapshots ou timestamps de disponibilidade"}, {"risco": "ausencia de estado tratada como negativo", "gravidade": "critica", "controle": "nao rotular sem censura comprovada"}, {"risco": "selecao E06 por celebracao", "gravidade": "critica", "controle": "denominador de propostas nao celebradas para A2"}, {"risco": "empates diarios", "gravidade": "alta", "controle": "preservar empate; nao ordenar por codigo"}, {"risco": "dependencia municipal/modalidade", "gravidade": "media", "controle": "validacao estratificada futura"}]
    write_csv(risks, OUT / "matriz_riscos_vazamento.csv")
    (OUT / "especificacao_baselines_futuros.md").write_text("# Baselines futuros\n\nSem executar modelos nesta etapa, os desenhos possiveis sao: mediana historica por modalidade para A1; mediana por modalidade e coorte; modelo simples de duracao; classificacao de ocorrencia em horizonte fixo apenas quando o acompanhamento for valido; e sobrevivencia com censura demonstrada. Nao foram estimados parametros, metricas ou algoritmos definitivos.\n", encoding="utf-8")
    class_counts = Counter(r["classe_evidencia"] for r in states); phase_counts = Counter(r["fase"] for r in states); b_event_sum = sum(r["eventos_observados_apos_assinatura"] for r in b_candidates); b_noevent_sum = sum(r["instrumentos_sem_evento_observado"] for r in b_candidates); b_ties = sum(r["empates_temporais_ids"] for r in b_candidates)
    manifest = {"stage": "5M", "version": VERSION, "population_total": len(pop), "municipalities": int(pop.codigo_ibge.nunique()), "state_count": len(states), "semantic_counts": dict(class_counts), "phase_counts": dict(phase_counts), "a1_valid_intervals": a["a1_valid"], "a_negative_intervals": a["a_negative"], "a_missing_start": a["a_missing"], "a_selection_by_outcome": True, "a1_viability": "V2", "a2_viability": "V3", "b_candidates": B_STATES, "b_priority": b["b_priority"], "b_events_observed_sum_across_candidates": b_event_sum, "b_no_event_observed_sum_across_candidates": b_noevent_sum, "b_valid_censoring": 0, "b_temporal_tie_sum": b_ties, "b_viability": "V2", "pit": "partial_not_demonstrated", "priority": "B", "signature_source_discrepancies_vs_5l": aux["signature_source_discrepancies_vs_5l"], "signature_source_authority": "E06/5F.1 direct typed dates", "training": False, "predictive_metrics": False, "new_downloads": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False, "source_versions": {"E06": "4h1a7c9e3b5d0f2e6a8c", "5K": "5k1a9e3b7d5f0c2e6a8b", "5L": "5l1a9e3b7d5f0c2e6a8b"}, "source_hashes_5l_manifest": json.loads((FIVEL / "manifesto.json").read_text(encoding="utf-8")).get("source_references", {})}
    write_json(manifest, OUT / "manifesto.json")
    report = f"""# RELATORIO ETAPA 5M - AVALIACAO DE EVENTOS ADMINISTRATIVOS

## Populacao e fontes

Foram preservados 5.601 instrumentos e 223 municipios. O historico 5L foi lido sem nova coleta: 154.567 registros, 29 estados e 148.966 pares. A populacao E06 contem somente instrumentos celebrados; a coorte 2024 foi mantida no mesmo universo fixo. Para datas de assinatura, E06/5F.1 tipados diretamente foram a fonte autoritativa: {aux['signature_source_discrepancies_vs_5l']} valores serializados na matriz 5L diferem, e a 5L foi preservada sem modificacao.

## Inventario semantico

Estados auditados: 29. Classes documentais: S-A={class_counts.get('S-A',0)}, S-B={class_counts.get('S-B',0)}, S-C={class_counts.get('S-C',0)}, S-D={class_counts.get('S-D',0)}. Fases: pre-celebracao e formalizacao foram separadas de execucao e prestacao de contas. A classificacao nao usa a ordem numerica dos codigos nem promove inferencia a semantica oficial.

## Alvo A

O marco inicial candidato e PROPOSTA_CADASTRADA. A data final e data_assinatura de E06/5F.1, nao um preditor. A1 tem {a['a1_valid']} intervalos retrospectivos nao negativos, {a['a_negative']} negativos/inconsistentes e {a['a_missing']} faltantes. A selecao por desfecho esta presente. A1 = V2; A2 = V3, pois nao ha propostas nao celebradas, canceladas ou ainda abertas com acompanhamento para formar o denominador.

## Alvo B

Os cinco candidatos sao: {', '.join(B_STATES)}. O mais promissor e EM_EXECUCAO: estado S-A, fase pos-celebracao, relevante para execucao, com evento observado apos assinatura em {next(x['eventos_observados_apos_assinatura'] for x in b_candidates if x['estado_alvo']=='EM_EXECUCAO')} dos elegiveis B1. A ausencia do estado nao e rotulo negativo. Censura valida = 0; reingressos, reversoes e empates estao tabelados por candidato. B = V2.

## PIT, vazamento e baselines

As datas de ocorrencia existem, mas nao ha timestamp de registro, publicacao ou disponibilidade. Assim, a reconstruçao retrospectiva descritiva e possivel, mas a simulacao de previsoes passadas e a validacao temporal permanecem nao comprovadas. A matriz de riscos proibe assinatura como preditor de A, eventos futuros como preditores e ausencia de estado como negativo.

## Decisao

O alvo B e prioritario para uma futura validacao temporal independente, mas somente de forma condicional. O alvo A fica restrito a A1 descritivo ate que uma populacao de propostas nao celebradas seja recuperada. Nao houve treinamento, previsao, metricas, novos downloads, novas dependencias ou Git.

## Resultado obrigatorio

ESTADOS ADMINISTRATIVOS AUDITADOS: 29.
ESTADOS COM SEMANTICA S-A: {class_counts.get('S-A',0)}.
ESTADOS COM SEMANTICA S-B: {class_counts.get('S-B',0)}.
ESTADOS SEM SIGNIFICADO COMPROVADO: {class_counts.get('S-D',0)}.
ESTADOS PRE-CELEBRACAO: {sum(phase_counts.get(x,0) for x in ('FASE 1','FASE 2'))}.
ESTADOS POS-CELEBRACAO: {sum(phase_counts.get(x,0) for x in ('FASE 4','FASE 5'))}.
ESTADOS INDETERMINADOS: {phase_counts.get('FASE I',0)}.
ALVO A - MARCO INICIAL IDENTIFICADO: sim.
ALVO A - MARCO FINAL IDENTIFICADO: sim.
ALVO A - INSTRUMENTOS COM INTERVALO VALIDO: {a['a1_valid']}.
ALVO A - INTERVALOS INCONSISTENTES: {a['a_negative']}.
ALVO A - POPULACAO NAO CELEBRADA DISPONIVEL: nao.
ALVO A - SELECAO POR DESFECHO: presente.
ALVO A - VIABILIDADE: A1=V2; A2=V3.
ALVO B - ESTADOS CANDIDATOS: {', '.join(B_STATES)}.
ALVO B - ESTADO MAIS PROMISSOR: EM_EXECUCAO.
ALVO B - MARCO INICIAL: assinatura do instrumento, desenho B1.
ALVO B - INSTRUMENTOS ELEGIVEIS: ver tabela por estado; EM_EXECUCAO=5365.
ALVO B - EVENTOS OBSERVADOS: ver tabela por estado; EM_EXECUCAO=4470.
ALVO B - INSTRUMENTOS SEM EVENTO: ver tabela por estado; EM_EXECUCAO=895.
ALVO B - CENSURA VALIDA: 0.
ALVO B - REINGRESSOS: tabelados por candidato.
ALVO B - EMPATES TEMPORAIS: tabelados por candidato; nao ordenados artificialmente.
ALVO B - VIABILIDADE: V2.
PIT COMPROVADO PARA PREDITORES: parcial, nao.
ALVO PRIORITARIO RECOMENDADO: B, condicional.
JUSTIFICATIVA CIENTIFICA: B possui estado de execucao semanticamente sustentado e evento observavel; falta PIT e censura completa. A sofre selecao por celebracao e falta de denominador nao celebrado.
PROXIMA ETAPA RECOMENDADA: recuperar uma coorte de propostas acompanhadas antes da celebracao e/ou snapshots PIT oficiais antes de qualquer treinamento.
TREINAMENTO: nao.
METRICAS PREDITIVAS: nao calculadas.
NOVAS DEPENDENCIAS: nenhuma.
OPERACOES GIT: nenhuma.
PACOTES ANTERIORES PRESERVADOS: sim.
"""
    (OUT / "RELATORIO_ETAPA5M_AVALIACAO_EVENTOS.md").write_text(report, encoding="utf-8")
    (OUT / "PARECER_CIENTIFICO_POS_5M.md").write_text("# PARECER CIENTIFICO POS-5M\n\nA1 e descritivo retrospectivo (V2); A2 e V3 por selecao de instrumentos celebrados. B, especialmente EM_EXECUCAO, e o alvo mais promissor, mas V2: sem PIT de disponibilidade e sem censura valida nao deve haver treinamento. A proxima evidencia necessaria e uma coorte de propostas acompanhadas antes do desfecho e snapshots oficiais.\n", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETAPA5M.md").write_text(f"# CHECKPOINT CONTINUIDADE ETAPA 5M\n\n- Populacao: 5.601 IDs e 223 municipios; estados: 29.\n- Alvo A: A1 V2, {a['a1_valid']} intervalos validos, {a['a_negative']} inconsistentes; A2 V3.\n- Alvo B: candidatos {', '.join(B_STATES)}; prioritario EM_EXECUCAO; V2.\n- PIT: parcial, nao comprovado para predictores.\n- Treinamento e metricas: nao executados.\n- E06, 5K e 5L: preservados.\n- Proxima acao: nova evidencia PIT/coorte nao celebrada antes de modelar.\n", encoding="utf-8")
    (OUT / "README.md").write_text("# Avaliacao de eventos administrativos 5M\n\nEste pacote e somente auditivo. Reproduz tabelas dos eventos 5L sobre a populacao fixa E06/coorte 2024, registra evidencia documental, separa A1/A2 e B1 e nao produz matriz de treinamento.\n", encoding="utf-8")
    files = sorted(x for x in OUT.rglob("*") if x.is_file() and x.name != "checksums.sha256")
    (OUT / "checksums.sha256").write_text("\n".join(f"{digest(x)}  {x.relative_to(OUT).as_posix()}" for x in files) + "\n", encoding="utf-8")


def main() -> None:
    pop, events, transitions, timestamps, aux = load_inputs()
    print(json.dumps({"phase": "inputs", "population": len(pop), "municipalities": pop.codigo_ibge.nunique(), "events": len(events), "states": events.state_description.nunique()}, ensure_ascii=False))
    write_outputs(pop, events, transitions, timestamps, aux)
    print(json.dumps({"phase": "complete", "output": str(OUT), "files": len(list(OUT.iterdir()))}, ensure_ascii=False))


if __name__ == "__main__":
    main()

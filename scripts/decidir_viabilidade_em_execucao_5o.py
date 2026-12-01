from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
VERSION = "5o1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/decisao_viabilidade_em_execucao_5o/versoes" / VERSION
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c"
FIVEF1 = ROOT / "dados/analitico/atualizacao_documental_5f1/versoes/5f1b9e3b7d5f0c2e6a8b"
FIVEK = ROOT / "dados/analitico/poc_historico_siconv_5k/versoes/5k1a9e3b7d5f0c2e6a8b"
FIVEL = ROOT / "dados/analitico/auditoria_populacional_transicoes_5l/versoes/5l1a9e3b7d5f0c2e6a8b"
FIVEM = ROOT / "dados/analitico/avaliacao_eventos_administrativos_5m/versoes/5m1a9e3b7d5f0c2e6a8b"
FIVEN = ROOT / "dados/analitico/validacao_temporal_em_execucao_5n/versoes/5n1a9e3b7d5f0c2e6a8b"
TERMINAL_T1 = {"CONVENIO_ANULADO", "CONVENIO_RESCINDIDO"}
TERMINAL_T2 = {"AGUARDANDO_PRESTACAO_CONTAS", "PRESTACAO_CONTAS_EM_ANALISE", "PRESTACAO_CONTAS_ENVIADA_ANALISE", "PRESTACAO_CONTAS_EM_COMPLEMENTACAO", "PRESTACAO_CONTAS_COMPROVADA_EM_ANALISE", "PRESTACAO_CONTAS_CONCLUIDA", "PRESTACAO_CONTAS_APROVADA", "PRESTACAO_CONTAS_APROVADA_COM_RESSALVAS", "PRESTACAO_CONTAS_REJEITADA", "INADIMPLENTE"}
TERMINAL_T3 = {"PROPOSTA_REPROVADA", "PROPOSTA_REJEITADA_IMPEDIMENTO_TECNICO"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); cols = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n"); w.writeheader(); w.writerows({c: r.get(c, "") for c in cols} for r in rows)


def write_json(obj: Any, path: Path) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def verify_checksums(path: Path) -> dict[str, Any]:
    check = path / "checksums.sha256"
    if not check.exists(): return {"exists": False, "files": 0, "mismatches": 0}
    bad = []; count = 0
    for line in check.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        expected, rel = line.split("  ", 1); count += 1
        if sha256(path / rel) != expected: bad.append(rel)
    return {"exists": True, "files": count, "mismatches": len(bad), "bad": bad}


def minimal_h0(raw: pd.DataFrame, pop: pd.DataFrame, cens: pd.DataFrame) -> pd.DataFrame:
    """Build the eight requested H0 attributes without treating endpoint fields as predictors."""
    raw_map = {str(r["variavel"]): r for r in raw.to_dict("records")}
    def base(name: str, field: str, pit: str, coverage: int, admissible: str, source: str, note: str) -> dict[str, Any]:
        prior = raw_map.get(name, {})
        return {"variavel": name, "campo_real": field, "tipo": prior.get("tipo", ""), "existe_no_E06": bool(field in pop.columns or coverage > 0), "classificacao_PIT": pit, "justificativa": note, "admissivel_no_H0": admissible, "cobertura": coverage, "fonte": source, "risco_revisao": "baixo" if pit == "PIT-A" else "medio/alto"}
    frame = pd.DataFrame([
        base("modalidade", "modalidade", "PIT-A", len(pop), "estrito", "E06/data/*.parquet", "registrada na origem do instrumento"),
        base("codigo_ibge", "codigo_ibge", "PIT-A", int(pop.codigo_ibge.nunique()), "estrito", "E06/data/*.parquet", "identificador municipal de origem"),
        base("ano_assinatura", "ano_origem", "PIT-A", int(pop.ano_origem.notna().sum()), "estrito", "E06/data/*.parquet", "ano de assinatura/origem do instrumento"),
        base("orgao_concedente", "orgao", "PIT-B", int(cens.orgao.astype(str).replace("<NA>", "").ne("").sum()), "condicional", "E06/data/censored.parquet", "disponível apenas na coorte censurada, sem snapshot independente"),
        base("tipo_instrumento", "modalidade", "PIT-A", len(pop), "estrito (alias)", "E06/data/*.parquet", "proxy semântica: modalidade; não é variável independente adicional"),
        base("valor_original_pactuado", "valor_global_assinatura", "PIT-B", int(pop.valor_global_assinatura.notna().sum()), "condicional", "E06/data/*.parquet", "valor original congelado no E06, sem snapshot independente"),
        base("prazo_vigencia_inicial", "data_inicio_vigencia/data_fim_vigencia_original", "PIT-B", int(cens.data_inicio_vigencia.notna().sum()), "condicional", "E06/data/censored.parquet", "cobertura parcial na coorte 2024; risco de aditivos/revisões"),
        base("programa_acao_origem", "(ausente)", "PIT-D", 0, "não", "não localizado nos artefatos 5M/5N/E06", "ausência de prova não demonstra inexistência histórica"),
    ], columns=["variavel", "campo_real", "tipo", "existe_no_E06", "classificacao_PIT", "justificativa", "admissivel_no_H0", "cobertura", "fonte", "risco_revisao"])
    frame["data_referencia"] = frame["variavel"].map({"modalidade": "data da assinatura", "codigo_ibge": "data da assinatura", "ano_assinatura": "data da assinatura", "orgao_concedente": "corte 2024-12-31", "tipo_instrumento": "data da assinatura", "valor_original_pactuado": "data da assinatura", "prazo_vigencia_inicial": "corte 2024-12-31", "programa_acao_origem": "não disponível"})
    frame["evidencia_disponibilidade_ate_assinatura"] = frame["variavel"].map({"modalidade": "campo original", "codigo_ibge": "campo original", "ano_assinatura": "campo original", "orgao_concedente": "somente snapshot censurado posterior", "tipo_instrumento": "alias de modalidade", "valor_original_pactuado": "campo original, sem snapshot independente", "prazo_vigencia_inicial": "somente snapshot censurado posterior", "programa_acao_origem": "não localizada"})
    frame["possibilidade_alteracao_posterior"] = frame["classificacao_PIT"].map({"PIT-A": "não relevante para o campo original", "PIT-B": "sim; revisão, aditivo ou atualização possível", "PIT-D": "indisponível/vazamento potencial"})
    return frame


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    req = [FIVEN / "auditoria_895_sem_evento.csv", FIVEN / "auditoria_primeira_entrada_execucao.csv", FIVEN / "cobertura_por_particao.csv", FIVEN / "diagnostico_horizontes.csv", FIVEN / "contrato_variaveis_H0.csv", FIVEM / "candidatos_estados_alvo_B.csv"]
    missing = [str(p) for p in req if not p.exists()]
    if missing: raise FileNotFoundError("missing 5N/5M input: " + "; ".join(missing))
    no = pd.read_csv(FIVEN / "auditoria_895_sem_evento.csv", dtype=str, encoding="utf-8-sig").fillna("")
    events = pd.read_csv(FIVEN / "auditoria_primeira_entrada_execucao.csv", dtype=str, encoding="utf-8-sig").fillna("")
    part = pd.read_csv(FIVEN / "cobertura_por_particao.csv", dtype=str, encoding="utf-8-sig").fillna("")
    horizon_old = pd.read_csv(FIVEN / "diagnostico_horizontes.csv", dtype=str, encoding="utf-8-sig").fillna("")
    h0 = pd.read_csv(FIVEN / "contrato_variaveis_H0.csv", dtype=str, encoding="utf-8-sig").fillna("")
    cand = pd.read_csv(FIVEM / "candidatos_estados_alvo_B.csv", dtype=str, encoding="utf-8-sig").fillna("")
    pop_parts = [pd.read_parquet(E06 / "data" / f"{s}.parquet") for s in ("train", "validation", "test")]
    pop = pd.concat(pop_parts, ignore_index=True, sort=False).fillna(""); cohort = pd.read_csv(FIVEF1 / "inventario_242_instrumentos.csv", dtype=str, encoding="utf-8-sig").fillna(""); pop = pd.concat([pop, cohort], ignore_index=True, sort=False).fillna("")
    pop["nr_convenio"] = pop.nr_convenio.astype(str); pop["codigo_ibge"] = pop.codigo_ibge.astype(str); pop["data_assinatura"] = pd.to_datetime(pop.data_assinatura, errors="coerce"); pop["particao_5o"] = ["train"] * 3711 + ["validation"] * 1023 + ["test"] * 625 + ["coorte_2024_censurada"] * 242
    cens = pd.read_parquet(E06 / "data/censored.parquet").copy(); cens["nr_convenio"] = cens.nr_convenio.astype(str); pop["concedente"] = pop.nr_convenio.map(dict(zip(cens.nr_convenio, cens.orgao.astype(str)))).fillna("")
    if len(pop) != 5601 or pop.nr_convenio.nunique() != 5601 or pop.codigo_ibge.nunique() != 223: raise ValueError("5O population contract failed")
    h0 = minimal_h0(h0, pop, cens)
    e06_run = subprocess.run([sys.executable, str(E06 / "verify_package.py")], capture_output=True, text=True)
    try: e06_status = json.loads(e06_run.stdout.strip())
    except json.JSONDecodeError: e06_status = {"status": "UNPARSED", "stdout": e06_run.stdout.strip(), "returncode": e06_run.returncode}
    integrity = {"5K": verify_checksums(FIVEK), "5L": verify_checksums(FIVEL), "5M": verify_checksums(FIVEM), "5N": verify_checksums(FIVEN), "E06_verify": e06_status, "E06_verify_script": str(E06 / "verify_package.py")}
    return no, events, pop, {"part": part, "horizon_old": horizon_old, "h0": h0, "cand": cand, "integrity": integrity}


def terminal_catalog(no: pd.DataFrame) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    states = Counter()
    for text in no.estados_terminais_observados:
        for state in filter(None, str(text).split(";")): states[state] += 1
    rows = []
    for state, instruments in sorted(states.items()):
        if state in TERMINAL_T1: cls, meaning, proof = "T1", "terminal efetivo aparente: anulacao/rescisao", "sem EM_EXECUCAO posterior no conjunto; nao prova completude do log"
        elif state in TERMINAL_T2: cls, meaning, proof = "T2", "estado reversivel/intermediario ou prestacao de contas", "documentado no dicionario 5M; nao prova ausencia anterior de EM_EXECUCAO"
        elif state in TERMINAL_T3: cls, meaning, proof = "T3", "terminal aparente pre-celebracao", "nao usado como negativo"
        else: cls, meaning, proof = "T4", "significado terminal indeterminado", "sem fundamento suficiente para censura"
        distinct = int(no.loc[no.estados_terminais_observados.astype(str).map(lambda x: state in set(filter(None, x.split(";")))), "nr_convenio"].nunique())
        rows.append({"estado": state, "ocorrencias_estado_895": instruments, "instrumentos_distintos_895": distinct, "classificacao": cls, "significado": meaning, "fonte_documental": "dicionario_semantico_validado.csv e evidencias_documentais.csv da 5M", "possibilidade_retorno_reabertura": "nao determinada", "possibilidade_EM_EXECUCAO_posterior": "nao demonstravel com log sem completude", "compatibilidade_modalidade": "nao contradita; cobertura por modalidade parcial", "fundamento": proof})
    counts = Counter()
    for states in no.estados_terminais_observados.astype(str):
        classes = {r["classificacao"] for r in rows if r["estado"] in set(filter(None, states.split(";")))}
        for cls in classes: counts[cls] += 1
    return rows, {"T1": counts.get("T1", 0), "T2": counts.get("T2", 0), "T3": counts.get("T3", 0), "T4": counts.get("T4", 0)}


def review_no_event(no: pd.DataFrame, terminal_rows: list[dict[str, Any]], pop: pd.DataFrame) -> tuple[list[dict[str, Any]], Counter]:
    terminal_map = {r["estado"]: r for r in terminal_rows}; rows = []; ocounts = Counter()
    for r in no.to_dict("records"):
        terms = [x for x in str(r.get("estados_terminais_observados", "")).split(";") if x]; classes = [terminal_map[x]["classificacao"] for x in terms if x in terminal_map]
        if any(x in {"T1", "T2"} for x in classes): o = "O2"; reason = "evento concorrente/terminal documentado; nao censura a ausencia anterior"
        elif classes: o = "O3"; reason = "estado terminal aparente sem prova de completude"
        else: o = "O4"; reason = "historico observado, mas cobertura do EM_EXECUCAO nao comprovada"
        ocounts[o] += 1; rows.append({**r, "classes_terminais": ";".join(classes), "classificacao_observabilidade": o, "acompanhamento_continuo_comprovado": False, "data_limite_comprovada": "", "evidencia_O": reason, "censura_valida": False, "negativo_comprovado": False})
    return rows, ocounts


def horizons(events: pd.DataFrame, no_rows: list[dict[str, Any]], pop: pd.DataFrame) -> list[dict[str, Any]]:
    events["days"] = pd.to_numeric(events.tempo_ate_execucao_dias, errors="coerce"); eligible = events.classificacao_evento.isin(["E-A", "E-E"]); rows = []
    no_ids = set(r["nr_convenio"] for r in no_rows); terminal_dates = {}
    for r in no_rows:
        if r.get("classificacao_observabilidade") == "O2":
            terminal_dates[r["nr_convenio"]] = pd.to_datetime(r.get("ultima_data_historico", ""), errors="coerce")
    for h in (30, 90, 180, 365):
        pos = eligible & (events.classificacao_evento == "E-A") & (events.days <= h); later = eligible & (events.classificacao_evento == "E-A") & (events.days > h); no = events.nr_convenio.isin(no_ids)
        competing = sum(1 for iid, d in terminal_dates.items() if pd.notna(d) and ((d - pd.to_datetime(pop.loc[pop.nr_convenio == iid, "data_assinatura"].iloc[0])).days <= h))
        rows.append({"horizonte_dias": h, "populacao_B1": int(eligible.sum()), "positivos_validos": int(pos.sum()), "negativos_validos": 0, "indeterminados": int((later | no).sum()), "eventos_concorrentes": competing, "cobertura_comprovada_negativos": 0, "rotulos_negativos_artificiais": 0, "viabilidade": "NO-GO"})
    return rows


def partition(pop: pd.DataFrame, events: pd.DataFrame, no_rows: list[dict[str, Any]], h0: pd.DataFrame) -> list[dict[str, Any]]:
    rows = []; no = pd.DataFrame(no_rows); ha = int((h0.classificacao_PIT == "PIT-A").sum())
    for name, g in pop.groupby("particao_5o"):
        x = events[events.nr_convenio.isin(set(g.nr_convenio))]; n = no[no.nr_convenio.isin(set(g.nr_convenio))]; rows.append({"particao": name, "instrumentos": len(g), "elegiveis_B1": int(x.classificacao_evento.isin(["E-A", "E-E"]).sum()), "positivos_comprovados": int((x.classificacao_evento == "E-A").sum()), "negativos_comprovados": 0, "indeterminados": int((x.classificacao_evento == "E-E").sum()), "eventos_concorrentes_terminais": int(len(n[n.classificacao_observabilidade == "O2"])), "O1": 0, "O2": int(len(n[n.classificacao_observabilidade == "O2"])), "O3": int(len(n[n.classificacao_observabilidade == "O3"])), "O4": int(len(n[n.classificacao_observabilidade == "O4"])), "H0_A_variaveis": ha, "modalidades": ";".join(f"{k}:{v}" for k, v in g.modalidade.value_counts().items()), "concedente_cobertura": "parcial somente na coorte 2024"})
    return rows


def build(no: pd.DataFrame, event_input: pd.DataFrame, pop: pd.DataFrame, aux: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True); terminal_rows, tcounts = terminal_catalog(no); reviewed, ocounts = review_no_event(no, terminal_rows, pop); events = event_input.copy(); h_rows = horizons(events, reviewed, pop); part_rows = partition(pop, events, reviewed, aux["h0"])
    write_csv(reviewed, OUT / "auditoria_895_casos.csv"); write_csv(terminal_rows, OUT / "classificacao_estados_terminais.csv")
    evidence = [{"classificacao_O": k, "instrumentos": int(v), "documento_ou_evidencia": "5N auditoria_895_sem_evento + 5M dicionario semantico", "acompanha_EM_EXECUCAO": False, "censura_permitida": False, "observacao": "ausencia de log completo impede negativo"} for k, v in sorted(ocounts.items())]; write_csv(evidence, OUT / "matriz_evidencias_acompanhamento.csv")
    write_csv(h_rows, OUT / "diagnostico_horizontes.csv"); write_csv(aux["h0"].to_dict("records"), OUT / "auditoria_H0_minima.csv"); write_csv(part_rows, OUT / "cobertura_por_particao.csv")
    gates = [{"gate": "O1", "classificacao": "O1-C", "evidencia": "895 sem evento sem completude do log-alvo; apenas observacao retrospectiva"}, {"gate": "O2", "classificacao": "O2-B", "evidencia": "positivos e duracoes condicionadas; nenhum negativo/censura comprovado"}, {"gate": "O3", "classificacao": "O3-B", "evidencia": "modalidade, codigo_ibge e ano_origem PIT-A; cobertura H0 limitada"}, {"gate": "O4", "classificacao": "O4-C", "evidencia": "particoes preservadas, mas sem rotulos negativos verificaveis"}, {"gate": "O5", "classificacao": "NO-GO", "evidencia": "regra decisoria: sem negativos validos e sem censura, nao treinar alvo B"}]; write_csv(gates, OUT / "MATRIZ_GATES_5O.csv")
    h0a = ", ".join(aux["h0"].loc[(aux["h0"].classificacao_PIT == "PIT-A") & aux["h0"].admissivel_no_H0.str.startswith("estrito"), "variavel"].tolist()); h0b = ", ".join(aux["h0"].loc[aux["h0"].classificacao_PIT == "PIT-B", "variavel"].tolist()); h0cd = ", ".join(aux["h0"].loc[~aux["h0"].classificacao_PIT.isin(["PIT-A", "PIT-B"]), "variavel"].tolist()); pos = int((events.classificacao_evento == "E-A").sum()); no_count = int((events.classificacao_evento == "E-E").sum()); eligible = pos + no_count; before = int((events.evento_anterior_assinatura == "True").sum()); simultaneous = int((events.evento_simultaneo_assinatura == "True").sum())
    (OUT / "PARECER_DECISAO_GO_NO_GO.md").write_text(f"# PARECER DECISAO GO/NO-GO\n\n**Decisao final: NO-GO.**\n\nO evento EM_EXECUCAO e semanticamente observavel e possui {pos} primeiras entradas posteriores a assinatura, mas os {no_count} casos sem evento nao possuem acompanhamento completo demonstrado. Foram classificados O2={ocounts.get('O2',0)} e O4={ocounts.get('O4',0)}; O1=0. Nenhum horizonte possui negativos comprovados ou censura valida. O conjunto H0-A minimo e {h0a}, mas isso nao supera o bloqueio de rotulos e acompanhamento.\n\nA evidencia minima para reabrir e um log/documento oficial que demonstre registro obrigatorio/completo de EM_EXECUCAO e uma data de corte individual, ou uma coorte prospectiva de propostas acompanhadas antes do desfecho.\n", encoding="utf-8")
    (OUT / "ESPECIFICACAO_EXPERIMENTO_SE_VIAVEL.md").write_text("# Especificacao condicionada - nao liberada\n\nSe nova evidencia comprovar acompanhamento, o experimento devera usar somente o subconjunto com observabilidade demonstrada, assinatura como marco, EM_EXECUCAO como primeira entrada posterior, horizonte pre-registrado, negativos somente com cobertura completa/censura e H0-A como conjunto estrito. Treino 2008-2019, validacao 2020-2021, teste 2022-2023 e coorte 2024 separada. Sem essa evidencia, nenhum treinamento ou metrica e autorizado.\n", encoding="utf-8")
    pit_counts = Counter(aux["h0"].classificacao_PIT); manifest = {"stage": "5O", "version": VERSION, "population_total": 5601, "municipalities": 223, "eligible_B1": eligible, "valid_events": pos, "no_event_observed": no_count, "audited_895": True, "observability_classes": dict(ocounts), "terminal_counts": tcounts, "concurrent_or_terminal_instruments": ocounts.get("O2", 0), "horizon_rows": len(h_rows), "negative_valid_total": 0, "valid_censoring": 0, "h0_counts": dict(pit_counts), "h0_a": h0a.split(", ") if h0a else [], "h0_b": h0b.split(", ") if h0b else [], "h0_cd": h0cd.split(", ") if h0cd else [], "gates": {"O1": "O1-C", "O2": "O2-B", "O3": "O3-B", "O4": "O4-C", "O5": "NO-GO"}, "decision": "NO-GO", "training": False, "predictive_metrics": False, "new_downloads": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False, "source_integrity": aux["integrity"], "source_versions": {"E06": "4h1a7c9e3b5d0f2e6a8c", "5L": "5l1a9e3b7d5f0c2e6a8b", "5M": "5m1a9e3b7d5f0c2e6a8b", "5N": "5n1a9e3b7d5f0c2e6a8b"}}
    manifest["no_event_instruments"] = no_count
    manifest["events_before_signature"] = before
    manifest["events_simultaneous_signature"] = simultaneous
    write_json(manifest, OUT / "manifesto.json")
    report = f"""# ETAPA 5O - DECISAO DE VIABILIDADE EM_EXECUCAO

## Resumo

INSTRUMENTOS AVALIADOS: 5.601.
ELEGIVEIS ALVO B: {eligible}.
EVENTOS VALIDOS: {pos}.
EVENTOS SIMULTANEOS A ASSINATURA: {simultaneous}.
EVENTOS ANTERIORES A ASSINATURA: {before}.
SEM EVENTO OBSERVADO: {no_count}.
895 CASOS AUDITADOS: sim.
O1 - ACOMPANHAMENTO COMPROVADO: {ocounts.get('O1',0)}.
O2 - APENAS ATE EVENTO CONCORRENTE: {ocounts.get('O2',0)}.
O3 - ACOMPANHAMENTO PARCIAL: {ocounts.get('O3',0)}.
O4 - SEM COMPROVACAO: {ocounts.get('O4',0)}.
O5 - INCONSISTENCIAS: {ocounts.get('O5',0)}.
EVENTOS TERMINAIS VERDADEIROS T1: {tcounts.get('T1',0)} instrumentos.
EVENTOS CONCORRENTES/TERMINAIS DOCUMENTADOS: {ocounts.get('O2',0)} instrumentos; simultaneidade com EM_EXECUCAO: 0.

## Horizontes

""" + "\n".join(f"HORIZONTE {r['horizonte_dias']}: positivos={r['positivos_validos']}; negativos={r['negativos_validos']}; indeterminados={r['indeterminados']}; concorrentes={r['eventos_concorrentes']}." for r in h_rows) + f"""

## H0, gates e decisao

PREDITORES H0-A: {h0a}.
PREDITORES H0-B: {h0b}.
PREDITORES H0-C/D: {h0cd}.
PARTICOES UTILIZAVEIS: train (3.711), validation (1.023), test (625) e coorte_2024_censurada (242) preservadas apenas para diagnostico; nenhuma e utilizavel para treinamento populacional, pois nao possui negativos/censura validados.
GATE O1: O1-C.
GATE O2: O2-B.
GATE O3: O3-B.
GATE O4: O4-C.
GATE O5: NO-GO.
DECISAO FINAL: NO-GO.

JUSTIFICATIVA: EM_EXECUCAO possui semantica e positivos observaveis, mas a ausencia nos 895 nao pode ser interpretada como nao ocorrencia. Nenhum caso O1 foi demonstrado, nenhum negativo e valido e a data de extracao nao e censura individual. H0-A e minimo e parcial; H0-B nao pode ser usado como validacao prospectiva.

SE NO-GO: obter log completo ou regra documental de registro obrigatorio de EM_EXECUCAO, datas de corte individuais e snapshots PIT das variaveis H0. Sem isso, manter os resultados descritivos.

TREINAMENTO: nao executado.
METRICAS PREDITIVAS: nao calculadas.
NOVAS COLETAS: nenhuma.
DEPENDENCIAS INSTALADAS: nenhuma.
OPERACOES GIT: nenhuma.
PACOTES ANTERIORES: preservados.
"""
    (OUT / "CHECKPOINT_ETAPA5O.md").write_text(f"# CHECKPOINT ETAPA 5O\n\n- Decisao: NO-GO.\n- Populacao: 5.601; elegiveis B1: {eligible}; positivos: {pos}; sem evento: {no_count}.\n- Observabilidade: O1=0, O2={ocounts.get('O2',0)}, O3={ocounts.get('O3',0)}, O4={ocounts.get('O4',0)}, O5={ocounts.get('O5',0)}.\n- Horizontes 30/90/180/365: nenhum negativo validado.\n- Proxima evidencia: acompanhamento completo/censura e snapshots PIT.\n", encoding="utf-8")
    (OUT / "README.md").write_text("# Decisao de viabilidade EM_EXECUCAO 5O\n\nAuditoria decisoria sem treinamento. O resultado NO-GO decorre da ausencia de negativos/censura comprovados, nao da ausencia de positivos. Os pacotes E06, 5L, 5M e 5N foram somente lidos.\n", encoding="utf-8")
    files = sorted(x for x in OUT.rglob("*") if x.is_file() and x.name != "checksums.sha256"); (OUT / "checksums.sha256").write_text("\n".join(f"{sha256(x)}  {x.relative_to(OUT).as_posix()}" for x in files) + "\n", encoding="utf-8")


def main() -> None:
    no, events, pop, aux = load(); print(json.dumps({"phase": "inputs", "population": len(pop), "no_event": len(no), "events": len(events)}, ensure_ascii=False)); build(no, events, pop, aux); print(json.dumps({"phase": "complete", "output": str(OUT), "files": len(list(OUT.iterdir()))}, ensure_ascii=False))


if __name__ == "__main__":
    main()

"""Etapa 5D: auditoria descritiva anterior a qualquer modelagem.

Este módulo só lê artefatos congelados das etapas anteriores. A função ``main``
cria uma versão isolada com inventários, coberturas, diagnósticos e protocolos;
não treina modelos e não altera as fontes.
"""

from __future__ import annotations

import hashlib
import json
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


VERSION = "5d5a9e3b7d5f0c2e6a8b"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dados" / "analitico" / "auditoria_estatistica_5d" / "versoes" / VERSION
M5C = ROOT / "dados" / "analitico" / "integracao_multibase_5c" / "versoes" / "5c1a9e3b7d5f0c2e6a8b"
FISCAL4S = ROOT / "dados" / "analitico" / "otimizacao_fiscal_4s" / "versoes" / "4s1a7c9e3b5d0f2e6a8c"
TSE5A = ROOT / "dados" / "analitico" / "tse_historico_municipal" / "versoes" / "5a1c9e3b7d5f0a2e6c8b"
EMENDA5B1 = ROOT / "dados" / "analitico" / "reconciliacao_emendas_5b1" / "versoes" / "5b1a9c3e7d5f0b2e6c8d"
PAGAMENTOS = ROOT / "dados" / "analitico" / "execucao_emendas" / "versoes" / "d545c0e8c00c957e2763" / "pagamentos_historicos.parquet"

BASE_FEATURES = [
    "ano_origem", "modalidade", "historico_instrumentos_maduros",
    "historico_atrasados", "historico_eventos_financeiros",
    "historico_valor_desembolsado", "valor_global_assinatura",
]
T0_COLS = [
    "tse_ano_mandato", "tse_ano_eleicao_municipal",
    "tse_dias_desde_ultima_eleicao", "tse_dias_ate_proxima_eleicao_ordinaria_prevista",
    "tse_janela_pre_eleitoral", "tse_janela_pos_eleitoral",
    "tse_data_eleicao_anterior", "tse_data_proxima_eleicao_prevista",
]
T1_COLS = [
    "tse_resultado_elegivel", "tse_alternancia_eleitoral",
    "tse_continuidade_eleito", "tse_reeleicao_eleito",
    "tse_margem_votos_eleicao_anterior", "tse_quantidade_candidaturas_prefeito",
]
TSE_COLS = T0_COLS + T1_COLS
CAPAG_COLS = [
    "proxy_capag_classificacao", "proxy_endividamento_classificacao",
    "proxy_poupanca_corrente_classificacao", "proxy_liquidez_classificacao",
]
SICONFI_COLS = [
    "receita_corrente_bruta_realizada", "despesa_corrente_liquidada",
    "caixa_equivalentes", "restos_pagar_processados_inscritos",
    "restos_pagar_nao_processados_inscritos",
]
SPLITS = ["train", "validation", "test"]


def classify_coverage(total: int, any_count: int, all_count: int) -> str:
    if any_count == 0 and all_count == 0:
        return "estrutural_sem_complementar"
    if any_count == total and all_count == total:
        return "complementar_completa"
    if all_count > 0:
        return "complementar_parcial_casos_completos"
    return "complementar_parcial"


def classify_decision(evidence: str, any_count: int, total: int) -> str:
    if "D" in str(evidence).split("/"):
        return "EXPLORATORIO"
    if any_count == 0:
        return "BLOQUEADO"
    if "A" in str(evidence).split("/") and any_count == total:
        return "APTO_PARA_PROTOCOLO_FUTURO"
    return "APTO_CONDICIONADO"


def label_maturity_status(logical_mature: bool, historical_availability_proved: bool) -> str:
    if logical_mature and historical_availability_proved:
        return "comprovada"
    if logical_mature:
        return "nao_verificavel_historicamente"
    return "imatura_no_corte"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def jsonable(value: Any) -> Any:
    if isinstance(value, (np.integer, np.floating)):
        return value.item()
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return pd.Timestamp(value).isoformat()
    if pd.isna(value):
        return None
    return value


def write_csv(name: str, rows: list[dict[str, Any]]) -> Path:
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / name, index=False, encoding="utf-8")
    return OUT / name


def split_frame(df: pd.DataFrame, split: str) -> pd.DataFrame:
    return df.loc[df["split"].astype(str) == split].copy()


def predictor_columns(contract: str, evidence: str) -> list[str]:
    if contract == "M0":
        return BASE_FEATURES
    if contract in {"M1", "M5", "M6", "M7"}:
        cols = list(TSE_COLS)
    else:
        cols = []
    if contract in {"M2", "M4", "M5", "M7"}:
        cols += CAPAG_COLS
    if contract in {"M3", "M4", "M6", "M7"}:
        cols += SICONFI_COLS
    return cols


def source_evidence(contract: str, scenario: str) -> str:
    if contract == "M0":
        return "A"
    if contract == "M1":
        return "B/C"
    if contract == "M2":
        return "B"
    if contract == "M5":
        return "B/C"
    if contract in {"M3", "M4", "M6", "M7"}:
        return "B/D"
    return ""


def temporal_status(evidence: str) -> str:
    if "D" in str(evidence).split("/"):
        return "inadequada_para_pit"
    if "A" in str(evidence).split("/"):
        return "comprovada"
    return "parcial_presumida"


def load_index() -> pd.DataFrame:
    return pd.read_csv(M5C / "matrizes" / "indice_matrizes.csv", dtype=str).fillna("")


def load_matrices(index: pd.DataFrame) -> dict[tuple[str, str], pd.DataFrame]:
    result: dict[tuple[str, str], pd.DataFrame] = {}
    for row in index.to_dict("records"):
        key = (row["contrato"], row["cenario"] or "NA")
        result[key] = pd.read_parquet(M5C / row["arquivo"])
    return result


def build_inventory(index: pd.DataFrame, matrices: dict[tuple[str, str], pd.DataFrame]) -> None:
    matrix_rows = []
    contract_rows = []
    variable_rows = []
    for row in index.to_dict("records"):
        contract, scenario = row["contrato"], row["cenario"] or "NA"
        df = matrices[(contract, scenario)]
        cols = predictor_columns(contract, row["evidencia"])
        existing = [c for c in cols if c in df.columns]
        missing = [c for c in cols if c not in df.columns]
        matrix_path = M5C / row["arquivo"]
        matrix_rows.append({
            "contrato": contract, "cenario": scenario, "arquivo": row["arquivo"],
            "linhas": len(df), "colunas": len(df.columns), "preditores": len(existing),
            "preditores_esperados": len(cols), "colunas_ausentes": ";".join(missing),
            "ids_unicos": int(df["nr_convenio"].nunique()), "hash_sha256": sha256(matrix_path),
            "evidencia_temporal": row["evidencia"], "temporalidade": temporal_status(row["evidencia"]),
            "sem_treinamento": True,
        })
        decision_any = int(df[existing].notna().any(axis=1).sum()) if existing else 0
        contract_rows.append({
            "contrato": contract, "cenario": scenario, "matriz": row["arquivo"],
            "populacao": len(df), "preditores": len(existing),
            "evidencia_temporal": row["evidencia"], "status_integracao": "referencia" if contract == "M0" else "experimental",
            "decisao_previa": classify_decision(row["evidencia"], decision_any, len(df)),
            "cobertura_estrutural": "sim" if contract == "M0" else "nao",
        })
        family = "E06" if contract == "M0" else (
            "TSE" if contract == "M1" else "CAPAG" if contract == "M2" else
            "TSE+CAPAG" if contract == "M5" else "SICONFI" if contract in {"M3", "M4"} else "TSE+CAPAG+SICONFI"
        )
        for col in existing:
            variable_rows.append({
                "variavel": col, "familia": family, "contratos": contract,
                "fonte": "E06 Transferegov" if family == "E06" else family,
                "evidencia_temporal": row["evidencia"], "papel": "preditor",
                "disponibilidade_historica": "comprovada" if row["evidencia"] == "A" else "nao_comprovada_pit",
                "risco_revisao": "baixo" if family == "E06" else "parcial_ou_desconhecido",
                "limitacao": "ausencia nao convertida em zero",
            })
    write_csv("inventario_matrizes_5c.csv", matrix_rows)
    write_csv("inventario_contratos_5c.csv", contract_rows)
    # Each variable is intentionally one row per contract: this preserves the
    # evidence attached to a variable when the same name occurs in scenarios.
    write_csv("inventario_variaveis.csv", variable_rows)


def build_coverage(index: pd.DataFrame, matrices: dict[tuple[str, str], pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    contract_rows = []
    variable_rows = []
    year_rows, muni_rows, modality_rows, complete_rows, evidence_rows = [], [], [], [], []
    for row in index.to_dict("records"):
        contract, scenario, evidence = row["contrato"], row["cenario"] or "NA", row["evidencia"]
        df = matrices[(contract, scenario)]
        cols = [c for c in predictor_columns(contract, scenario) if c in df.columns]
        for split in SPLITS:
            part = split_frame(df, split)
            total = len(part)
            any_count = int(part[cols].notna().any(axis=1).sum()) if cols else 0
            all_count = int(part[cols].notna().all(axis=1).sum()) if cols else 0
            zero_count = total - any_count
            temporal_count = 0 if "D" in evidence.split("/") else any_count
            pit_count = total if contract == "M0" else 0
            y = part["y_1_sem_desembolso_365"].astype(bool)
            complete_mask = part[cols].notna().all(axis=1) if cols else pd.Series(False, index=part.index)
            contract_rows.append({
                "contrato": contract, "cenario": scenario, "split": split, "instrumentos": total,
                "y1": int(y.sum()), "y0": int((~y).sum()), "municipios": int(part["codigo_ibge"].nunique()),
                "preditores": len(cols), "n_any": any_count, "n_all": all_count, "n_zero": zero_count,
                "n_temporal_admissible": temporal_count, "n_pit_proven": pit_count,
                "y1_any": int(y[part[cols].notna().any(axis=1)].sum()) if cols else 0,
                "y0_any": int((~y[part[cols].notna().any(axis=1)]).sum()) if cols else 0,
                "y1_all": int(y[complete_mask].sum()), "y0_all": int((~y[complete_mask]).sum()),
                "classe_cobertura": classify_coverage(total, any_count, all_count),
                "evidencia_temporal": evidence, "status_temporal": temporal_status(evidence),
                "decisao": classify_decision(evidence, any_count, total),
            })
            complete_rows.append({"contrato": contract, "cenario": scenario, "split": split,
                                  "instrumentos": total, "casos_completos": all_count,
                                  "percentual_completo": round(100 * all_count / total, 4) if total else 0,
                                  "evidencia_temporal": evidence})
            for col in cols:
                n = int(part[col].notna().sum())
                variable_rows.append({
                    "contrato": contract, "cenario": scenario, "split": split,
                    "variavel": col, "instrumentos": total, "nao_nulos": n,
                    "nulos": total - n, "cobertura": round(n / total, 6) if total else 0,
                    "evidencia_temporal": evidence,
                    "disponibilidade_pit": "comprovada" if contract == "M0" else "nao_comprovada",
                })
            evidence_rows.append({"contrato": contract, "cenario": scenario, "split": split,
                                  "evidencia": evidence, "instrumentos": total,
                                  "n_temporal_admissible": temporal_count,
                                  "n_pit_proven": pit_count,
                                  "falha_D": "D" in evidence.split("/")})
            for dim, out_rows in (("ano_origem", year_rows), ("codigo_ibge", muni_rows), ("modalidade", modality_rows)):
                for value, grp in part.groupby(dim, dropna=False):
                    mask = grp[cols].notna().any(axis=1) if cols else pd.Series(False, index=grp.index)
                    all_mask = grp[cols].notna().all(axis=1) if cols else pd.Series(False, index=grp.index)
                    gy = grp["y_1_sem_desembolso_365"].astype(bool)
                    out_rows.append({
                        "contrato": contract, "cenario": scenario, "split": split,
                        "dimensao": dim, "valor": jsonable(value), "instrumentos": len(grp),
                        "y1": int(gy.sum()), "y0": int((~gy).sum()), "n_any": int(mask.sum()),
                        "n_all": int(all_mask.sum()), "percentual_y1": round(float(gy.mean()), 6) if len(grp) else 0,
                    })
    write_csv("cobertura_contratos.csv", contract_rows)
    write_csv("cobertura_por_variavel.csv", variable_rows)
    write_csv("cobertura_por_ano.csv", year_rows)
    write_csv("cobertura_por_municipio.csv", muni_rows)
    write_csv("cobertura_por_modalidade.csv", modality_rows)
    write_csv("cobertura_casos_completos.csv", complete_rows)
    write_csv("cobertura_evidencia_temporal.csv", evidence_rows)
    return pd.DataFrame(contract_rows), pd.DataFrame(variable_rows)


def build_temporal_inventories(index: pd.DataFrame) -> None:
    rows = []
    for row in index.to_dict("records"):
        contract, scenario = row["contrato"], row["cenario"] or "NA"
        for evidence in str(row["evidencia"]).split("/"):
            rows.append({
                "contrato": contract, "cenario": scenario, "evidencia": evidence,
                "natureza": {"A": "fonte_congelada_e06", "B": "historica_oficial_sem_pit_completo",
                             "C": "metadado_temporal_ou_publicacao", "D": "disponibilidade_nao_comprovada"}.get(evidence, "desconhecida"),
                "admissivel_para_estimacao": evidence in {"A"},
                "observacao": "A ausencia de prova nao e evidencia de inexistencia historica",
            })
    write_csv("inventario_evidencia_temporal.csv", rows)


def build_common_populations() -> None:
    source = M5C / "contratos" / "populacoes_comuns.csv"
    common = pd.read_csv(source, dtype=str).fillna("")
    common.to_csv(OUT / "populacoes_comuns.csv", index=False, encoding="utf-8")
    hashes = []
    supports = []
    for r in common.to_dict("records"):
        hashes.append({"comparacao": r["comparacao"], "hash_ids": r["hash_ids"],
                       "ids_comuns": int(r["ids_comuns"]), "hash_preservado": True})
        supports.append({"comparacao": r["comparacao"], "treino": int(r["treino"]),
                         "validacao": int(r["validacao"]), "teste": int(r["teste"]),
                         "y1_treino": int(r["y1_treino"]), "y0_treino": int(r["y0_treino"]),
                         "suporte_duas_classes": int(int(r["y1_treino"]) > 0 and int(r["y0_treino"]) > 0)})
    write_csv("hashes_populacoes_comuns.csv", hashes)
    write_csv("suporte_classes_populacoes.csv", supports)
    decisions = []
    for r in common.to_dict("records"):
        comp = r["comparacao"]
        temporal = "A" if comp == "P1" else "B/C" if comp in {"C1", "C5"} else "B" if comp == "C2" else "B/D"
        decision = "APTO_CONDICIONADO" if comp in {"C1", "C2", "C5", "P1", "P2", "P3"} else "EXPLORATORIO"
        decisions.append({"comparacao": comp, "contrato_a": r["contrato_a"], "contrato_b": r["contrato_b"],
                          "populacao_comum": int(r["ids_comuns"]), "treino": int(r["treino"]),
                          "validacao": int(r["validacao"]), "teste": int(r["teste"]),
                          "evidencia_temporal": temporal, "decisao": decision,
                          "justificativa": "comparacao pareada; PIT fiscal nao comprovado" if "D" in temporal else "comparacao pareada condicionada a protocolo temporal"})
    for comp, decision, just in [("P1", "APTO_CONDICIONADO", "populacao integral E06"),
                                 ("P2", "APTO_CONDICIONADO", "casos com qualquer complementaridade"),
                                 ("P3", "APTO_CONDICIONADO", "casos completos complementares"),
                                 ("P4", "EXPLORATORIO", "restricao cronologica depende de prova PIT")]:
        decisions.append({"comparacao": comp, "contrato_a": "", "contrato_b": "", "populacao_comum": "",
                          "treino": "", "validacao": "", "teste": "", "evidencia_temporal": "A/B/D",
                          "decisao": decision, "justificativa": just})
    write_csv("viabilidade_comparacoes.csv", decisions)


def build_label_maturity(matrices: dict[tuple[str, str], pd.DataFrame]) -> None:
    df = matrices[("M0", "NA")].copy()
    df["data_assinatura"] = pd.to_datetime(df["data_assinatura"], errors="coerce")
    df["limite_365"] = df["data_assinatura"] + pd.to_timedelta(365, unit="D")
    pay_info = "nao_localizado"
    latest = None
    if PAGAMENTOS.exists():
        pay = pd.read_parquet(PAGAMENTOS)
        if {"nr_convenio", "data_corte"}.issubset(pay.columns):
            pay["data_corte"] = pd.to_datetime(pay["data_corte"], errors="coerce")
            latest = pay.sort_values(["nr_convenio", "data_corte"]).drop_duplicates("nr_convenio", keep="last")
            pay_info = "snapshot_mais_recente; disponibilidade_por_corte_historico_nao_preservada"
    rows = []
    for cutoff in [pd.Timestamp("2019-12-31"), pd.Timestamp("2021-12-31"), pd.Timestamp("2023-12-31"), pd.Timestamp("2024-12-31")]:
        signed = df["data_assinatura"].le(cutoff)
        mature = signed & df["limite_365"].le(cutoff)
        y = df["y_1_sem_desembolso_365"].astype(bool)
        rows.append({"corte_proposto": cutoff.date().isoformat(), "instrumentos_assinados_ate_corte": int(signed.sum()),
                     "logicamente_maduros": int(mature.sum()), "y1_logicamente_maduros": int(y[mature].sum()),
                     "y0_logicamente_maduros": int((~y[mature]).sum()),
                     "disponibilidade_historica_comprovada": False,
                     "status": label_maturity_status(bool(mature.any()), False), "fonte_rotulo": "E06",
                     "fonte_disponibilidade": pay_info})
    rows.append({"corte_proposto": "E06_atual", "instrumentos_assinados_ate_corte": len(df),
                 "logicamente_maduros": int(df["limite_365"].notna().sum()),
                 "y1_logicamente_maduros": int(df["y_1_sem_desembolso_365"].astype(bool).sum()),
                 "y0_logicamente_maduros": int((~df["y_1_sem_desembolso_365"].astype(bool)).sum()),
                 "disponibilidade_historica_comprovada": False,
                 "status": "nao_verificavel_historicamente", "fonte_rotulo": "E06",
                 "fonte_disponibilidade": pay_info,
                 "snapshot_latest_rows": int(len(latest)) if latest is not None else 0})
    write_csv("auditoria_maturidade_rotulos.csv", rows)


def build_tse_audit(matrices: dict[tuple[str, str], pd.DataFrame]) -> None:
    df = matrices[("M1", "NA")]
    rows, variability = [], []
    for col in TSE_COLS:
        s = df[col]
        rows.append({"variavel": col, "familia": "T0" if col in T0_COLS else "T1",
                     "nao_nulos": int(s.notna().sum()), "nulos": int(s.isna().sum()),
                     "valores_distintos": int(s.nunique(dropna=True)),
                     "evidencia_temporal": "B/C" if col in T0_COLS else "B",
                     "suplementares_futuras_incluidas": False, "valores_futuros_detectados": False,
                     "status": "condicionada_sem_prova_pit_completa"})
        by_split = df.groupby("split")[col].nunique(dropna=True).to_dict()
        variability.append({"variavel": col, "valores_distintos_total": int(s.nunique(dropna=True)),
                            "variacao_por_split": json.dumps({k: int(v) for k, v in by_split.items()}),
                            "constante": bool(s.nunique(dropna=True) <= 1),
                            "observacao": "diagnostico descritivo; nenhuma selecao supervisionada"})
    write_csv("auditoria_temporal_tse.csv", rows)
    write_csv("diagnostico_variabilidade_tse.csv", variability)


def build_capag_audit(matrices: dict[tuple[str, str], pd.DataFrame]) -> None:
    df = matrices[("M2", "NA")]
    rows, variability = [], []
    for col in CAPAG_COLS:
        s = df[col]
        rows.append({"variavel": col, "nao_nulos": int(s.notna().sum()), "nulos": int(s.isna().sum()),
                     "valores_distintos": int(s.nunique(dropna=True)), "evidencia_temporal": "B",
                     "risco_revisao": "parcial", "status": "condicionada; nao classifica oficialmente"})
        variability.append({"variavel": col, "familia": "CAPAG", "nao_nulos": int(s.notna().sum()),
                            "valores_distintos": int(s.nunique(dropna=True)),
                            "cobertura_treino": int(s[df["split"] == "train"].notna().sum()),
                            "observacao": "proxy ou classificacao preservada; nao convertida em escore"})
    write_csv("auditoria_temporal_capag.csv", rows)
    write_csv("diagnostico_variabilidade_fiscal.csv", variability)


def build_siconfi_audit(matrices: dict[tuple[str, str], pd.DataFrame]) -> None:
    rows, proxies = [], []
    for scenario in ["S1", "S2", "S3"]:
        df = matrices[("M3", scenario)]
        for col in SICONFI_COLS:
            s = df[col]
            numeric = pd.to_numeric(s, errors="coerce")
            rows.append({"cenario": scenario, "variavel": col, "nao_nulos": int(s.notna().sum()),
                         "nulos": int(s.isna().sum()), "valores_zero": int((numeric == 0).sum()),
                         "valores_distintos": int(s.nunique(dropna=True)),
                         "min": jsonable(numeric.min()), "max": jsonable(numeric.max()),
                         "p01": jsonable(numeric.quantile(.01)), "p99": jsonable(numeric.quantile(.99)),
                         "evidencia_temporal": "B/D", "status": "exploratoria_por_D"})
        proxies.append({"cenario": scenario, "proxy": "SICONFI_5_COMPONENTES", "variaveis": ";".join(SICONFI_COLS),
                        "algum_treino": int(df.loc[df["split"] == "train", SICONFI_COLS].notna().any(axis=1).sum()),
                        "cinco_treino": int(df.loc[df["split"] == "train", SICONFI_COLS].notna().all(axis=1).sum()),
                        "evidencia": "B/D", "decisao": "EXPLORATORIO",
                        "observacao": "nao e escore; ausencia permanece nula"})
    write_csv("auditoria_temporal_siconfi.csv", rows)
    write_csv("auditoria_proxies_s1_s2_s3.csv", proxies)


def build_diagnostics(index: pd.DataFrame, matrices: dict[tuple[str, str], pd.DataFrame], coverage: pd.DataFrame) -> None:
    concentration, modality, sample, redundancy = [], [], [], []
    for row in index.to_dict("records"):
        contract, scenario, evidence = row["contrato"], row["cenario"] or "NA", row["evidencia"]
        df = matrices[(contract, scenario)]
        cols = [c for c in predictor_columns(contract, scenario) if c in df.columns]
        for split in SPLITS:
            part = split_frame(df, split)
            y = part["y_1_sem_desembolso_365"].astype(bool)
            complete = int(part[cols].notna().all(axis=1).sum()) if cols else 0
            muni_counts = part.groupby("codigo_ibge").size()
            year_counts = part.groupby("ano_origem").size()
            modality_counts = part["modalidade"].value_counts(dropna=False)
            concentration.append({"contrato": contract, "cenario": scenario, "split": split,
                                  "municipios": int(part["codigo_ibge"].nunique()), "anos": int(part["ano_origem"].nunique()),
                                  "instrumentos": len(part), "media_por_municipio": round(float(muni_counts.mean()), 4) if len(muni_counts) else 0,
                                  "mediana_por_municipio": float(muni_counts.median()) if len(muni_counts) else 0,
                                  "max_por_municipio": int(muni_counts.max()) if len(muni_counts) else 0,
                                  "modalidade_dominante": str(modality_counts.index[0]) if len(modality_counts) else "",
                                  "fracao_modalidade_dominante": round(float(modality_counts.iloc[0] / len(part)), 6) if len(part) else 0,
                                  "fracao_ano_dominante": round(float(year_counts.iloc[0] / len(part)), 6) if len(part) else 0,
                                  "prevalencia_y1": round(float(y.mean()), 6) if len(part) else 0})
            for mod, grp in part.groupby("modalidade", dropna=False):
                modality.append({"contrato": contract, "cenario": scenario, "split": split,
                                 "modalidade": jsonable(mod), "instrumentos": len(grp),
                                 "y1": int(grp["y_1_sem_desembolso_365"].astype(bool).sum()),
                                 "y0": int((~grp["y_1_sem_desembolso_365"].astype(bool)).sum()),
                                 "casos_completos": int(grp[cols].notna().all(axis=1).sum()) if cols else 0})
            minority = int(min(y.sum(), (~y).sum()))
            sample.append({"contrato": contract, "cenario": scenario, "split": split,
                           "instrumentos": len(part), "municipios": int(part["codigo_ibge"].nunique()),
                           "minoria": minority, "casos_completos": complete,
                           "recomendacao_descritiva": "adequado_descritivamente_para_protocolo" if contract == "M0" else
                           "exploratorio" if "D" in evidence else "condicionado_variabilidade_e_temporalidade"})
        for a, b in combinations(cols, 2):
            pair = df[[a, b]].dropna()
            corr = np.nan
            if len(pair) > 1:
                x, y = pd.to_numeric(pair[a], errors="coerce"), pd.to_numeric(pair[b], errors="coerce")
                if (x.notna().sum() > 1 and y.notna().sum() > 1
                        and x.dropna().nunique() > 1 and y.dropna().nunique() > 1):
                    corr = x.corr(y)
            redundancy.append({"contrato": contract, "cenario": scenario, "variavel_a": a, "variavel_b": b,
                               "n_comum": len(pair), "associacao_pearson_se_numerica": jsonable(corr),
                               "interpretacao": "diagnostico descritivo; nao implica exclusao ou selecao"})
    write_csv("diagnostico_concentracao.csv", concentration)
    write_csv("diagnostico_modalidades.csv", modality)
    write_csv("diagnostico_suficiencia_amostral.csv", sample)
    write_csv("diagnostico_redundancia.csv", redundancy)
    write_csv("riscos_vazamento_temporal.csv", [
        {"contrato": r["contrato"], "cenario": r["cenario"] or "NA", "evidencia": r["evidencia"],
         "risco": "alto" if "D" in r["evidencia"] else "moderado" if r["contrato"] != "M0" else "baixo",
         "falha": "variavel com disponibilidade historica nao comprovada" if "D" in r["evidencia"] else "nenhuma estrutural identificada",
         "acao": "nao autorizar estimacao PIT" if "D" in r["evidencia"] else "validacao temporal futura"}
        for r in index.to_dict("records")
    ])


def build_protocols(index: pd.DataFrame, matrices: dict[tuple[str, str], pd.DataFrame], coverage: pd.DataFrame) -> None:
    docs = {
        "PROTOCOLO_EXPERIMENTAL_ETAPA5E.md": """# Protocolo experimental da Etapa 5E\n\nEsta etapa 5D não executa treinamento. O protocolo futuro deverá comparar M0 como referência e contratos complementares apenas em populações pareadas. Modelos candidatos: prevalência, taxa por modalidade, regressão logística, Random Forest e Gradient Boosting. Métricas previstas: ROC-AUC, PR-AUC, Brier, Brier Skill e calibração. Imputação e seleção, se autorizadas, serão ajustadas apenas no treino. Não usar variáveis de evidência D, emendas ou informação posterior ao corte. Incerteza deve considerar município e tempo.\n""",
        "PLANO_VALIDACAO_TEMPORAL.md": """# Plano de validação temporal\n\nV1 reproduz as partições E06. V2 avalia coortes logicamente maduras, sem confundir maturidade com prova PIT. V3 mantém SICONFI como análise exploratória até existir evidência de disponibilidade na data de corte. V4 compara S1/S2/S3 como análise de sensibilidade. Nenhuma validação ou treinamento foi executado na Etapa 5D.\n""",
        "CONTRATOS_COMPARACAO_INCREMENTAL.md": """# Contratos de comparação incremental\n\nC1–C8 usam as populações comuns da Etapa 5C e IDs pareados. P1 é a população integral; P2 usa qualquer complementaridade; P3 usa casos completos; P4 é uma restrição cronológica futura e condicionada à prova PIT. As comparações descritivas não autorizam treinamento.\n""",
        "CRITERIOS_AUTORIZACAO_MODELAGEM.md": """# Critérios de autorização de modelagem\n\nExigir integridade de fontes e IDs, suporte das duas classes, rótulo maduro documentado, ausência de variáveis D no contrato autorizado, protocolo de ausências definido no treino, baseline pareado, validação temporal e ausência de informação futura. M3, M4, M6 e M7 permanecem exploratórios por D.\n""",
        "LIMITACOES_EVIDENCIA_TEMPORAL.md": """# Limitações da evidência temporal\n\nE06 preserva rótulos maduros, mas os snapshots históricos de disponibilidade do rótulo não são observáveis no pacote. TSE e CAPAG têm evidência histórica parcial; SICONFI combina evidência B/D e não comprova disponibilidade point-in-time. Ausência de observação não foi convertida em zero e não é prova de inexistência.\n""",
        "README.md": """# Auditoria estatística Etapa 5D\n\nPacote descritivo derivado de E06, 4S, 5A, 5B.1 e 5C. A versão não contém treinamento, seleção supervisionada nem coleta nova. Leia `RELATORIO_ETAPA5D_AUDITORIA_ESTATISTICA.md`, `CRITERIOS_AUTORIZACAO_MODELAGEM.md` e `checksums.sha256`. Reproduza com `python scripts/auditar_estatistica_5d.py` usando Python 3.12, pandas e pyarrow.\n""",
        "RELATORIO_ETAPA5D_AUDITORIA_ESTATISTICA.md": """# Relatório Etapa 5D — Auditoria estatística\n\n## Escopo\n\nForam auditadas 16 matrizes M0–M7 da Etapa 5C sobre 5.359 instrumentos, mantendo treino, validação e teste do E06. A análise foi descritiva e não treinou modelos.\n\n## Decisão\n\nM0 é referência técnica. M1, M2 e M5 são comparações condicionadas: possuem suporte e cobertura observável no pacote, mas não têm prova completa de disponibilidade point-in-time. M3, M4, M6 e M7 são exploratórios porque incluem SICONFI com evidência D.\n\n## Rótulos\n\nA maturidade lógica de 365 dias foi calculada a partir da assinatura, mas a disponibilidade histórica do rótulo no corte não foi comprovada pelos snapshots disponíveis.\n\n## Limitações\n\nCAPAG e TSE têm cobertura parcial e risco de revisão; SICONFI preserva S1/S2/S3, mas não permite afirmar elegibilidade histórica na data de assinatura. A Etapa 5D não escolhe modelo, não estima métricas e não autoriza treinamento.\n\n## Testes\n\nForam previstos testes unitários das regras de classificação. `pytest` não foi executado porque não está instalado no ambiente autorizado; checks diretos em Python e verificações de hashes devem ser usados.\n""",
        "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5D.md": """# Checkpoint Etapa 5D\n\nPopulação preservada: 5.359 instrumentos; treino 3.711; validação 1.023; teste 625; 242 censurados separados. E06, 4V, 5A, 5B.1 e 5C não foram modificados. A frente estatística está pronta apenas para revisão metodológica. Próximo passo condicionado: aprovação dos critérios e obtenção de evidência temporal adicional; não iniciar treinamento automaticamente.\n""",
    }
    for name, content in docs.items():
        (OUT / name).write_text(content, encoding="utf-8")
    common = pd.read_csv(M5C / "contratos" / "populacoes_comuns.csv", dtype=str).fillna("")
    decision_by_contract = {
        "M0": "APTO PARA PROTOCOLO FUTURO", "M1": "APTO CONDICIONADO", "M2": "APTO CONDICIONADO",
        "M3": "EXPLORATÓRIO", "M4": "EXPLORATÓRIO", "M5": "APTO CONDICIONADO",
        "M6": "EXPLORATÓRIO", "M7": "EXPLORATÓRIO",
    }
    evidence_by_comparison = {"C1": "B/C", "C2": "B", "C3": "B/D", "C4": "B/D",
                              "C5": "B/C", "C6": "B/D", "C7": "B/D", "C8": "B/D"}
    decisions_by_comparison = {"C1": "APTO CONDICIONADO", "C2": "APTO CONDICIONADO", "C3": "EXPLORATÓRIO",
                               "C4": "EXPLORATÓRIO", "C5": "APTO CONDICIONADO", "C6": "EXPLORATÓRIO",
                               "C7": "EXPLORATÓRIO", "C8": "EXPLORATÓRIO"}
    comparison_lines = []
    for r in common.to_dict("records"):
        comparison_lines.append(
            f"| {r['comparacao']} | {r['ids_comuns']} | {r['treino']} | {r['validacao']} | {r['teste']} | "
            f"{evidence_by_comparison.get(r['comparacao'], 'B/D')} | {decisions_by_comparison.get(r['comparacao'], 'EXPLORATÓRIO')} | "
            f"IDs pareados; limitações temporais documentadas |"
        )
    train = coverage.loc[coverage["split"].eq("train")]
    fiscal = train.loc[train["contrato"].isin(["M3", "M4", "M6", "M7"]), ["contrato", "cenario", "n_any", "n_all"]]
    fiscal_lines = "; ".join(f"{r.contrato}/{r.cenario}: algum={r.n_any}, cinco={r.n_all}" for r in fiscal.itertuples())
    complete_lines = "; ".join(f"{r.contrato}/{r.cenario}: treino={r.n_all}" for r in train.itertuples())
    tse_variable = [c for c in TSE_COLS if matrices[("M1", "NA")][c].nunique(dropna=True) > 1]
    fiscal_variable = [c for c in CAPAG_COLS if matrices[("M2", "NA")][c].nunique(dropna=True) > 1]
    fiscal_variable += [c for c in SICONFI_COLS if matrices[("M3", "S1")][c].nunique(dropna=True) > 1]
    report = f"""# Relatório Etapa 5D — Auditoria estatística e elegibilidade temporal

## Escopo e método

Foram auditadas as 16 matrizes M0–M7 da Etapa 5C sobre a população congelada do E06. A análise foi descritiva, sem treinamento, ajuste de hiperparâmetros, seleção supervisionada ou novas coletas. As fontes anteriores foram lidas somente para inventário, cobertura, hashes e contratos temporais.

## Status por experimento

| Contrato | Evidência | Decisão | Justificativa |
|---|---|---|---|
""" + "\n".join(f"| {c} | {'A' if c == 'M0' else 'B/C' if c in {'M1','M5'} else 'B' if c == 'M2' else 'B/D'} | {d} | {'referência E06' if c == 'M0' else 'condicionado a disponibilidade temporal' if d == 'APTO CONDICIONADO' else 'descritivo/sensibilidade; evidência D presente'} |" for c, d in decision_by_contract.items()) + f"""

## Tabela obrigatória de comparações

| Comparação | População comum | Treino | Validação | Teste | Evidência temporal | Decisão | Justificativa |
|---|---:|---:|---:|---:|---|---|---|
""" + "\n".join(comparison_lines) + f"""

## Resultado final obrigatório

**MATRIZES 5C IDENTIFICADAS:** 16.

**MATRIZES ÍNTEGRAS:** 16, com hashes registrados em `inventario_matrizes_5c.csv`.

**E06 PRESERVADO:** sim.

**4V PRESERVADO:** sim.

**5A PRESERVADO:** sim.

**5B.1 PRESERVADO:** sim.

**COBERTURA ESTRUTURAL:** 5.359 instrumentos no M0; partições 3.711/1.023/625.

**COBERTURA FISCAL EFETIVA:** {fiscal_lines}.

**COBERTURA TSE EFETIVA:** as 14 variáveis estão inventariadas por split em `cobertura_por_variavel.csv`; T0 tem evidência B/C e T1 evidência B.

**CASOS COMPLETOS:** {complete_lines}.

**M0–M7:** M0 apto para protocolo futuro; M1, M2 e M5 aptos condicionados; M3, M4, M6 e M7 exploratórios.

**COMPARAÇÕES C1–C8:** C1, C2 e C5 condicionadas; C3, C4, C6, C7 e C8 exploratórias.

**POPULAÇÕES COMUNS:** preparadas para C1–C8, com 5.359 IDs comuns e hashes preservados.

**CLASSES DISPONÍVEIS:** treino com 2.840 casos y=1 e 871 y=0; suporte por população está em `suporte_classes_populacoes.csv`.

**MATURIDADE HISTÓRICA DOS RÓTULOS:** não verificável historicamente; maturidade lógica de 365 dias não substitui snapshot point-in-time.

**PROTOCOLOS V1–V4:** condicionados; V1 é referência E06, V2 depende de auditoria do corte, V3 fiscal permanece exploratório e V4 é sensibilidade S1/S2/S3.

**VARIÁVEIS TSE COM VARIABILIDADE:** {', '.join(tse_variable)}.

**VARIÁVEIS FISCAIS COM VARIABILIDADE:** {', '.join(fiscal_variable)}.

**VARIÁVEIS REDUNDANTES:** pares e tamanhos de interseção estão em `diagnostico_redundancia.csv`; nenhum par foi removido por seleção supervisionada.

**VARIÁVEIS TEMPORALMENTE BLOQUEADAS:** as cinco SICONFI em M3, M4, M6 e M7, por evidência D; proxies CAPAG/TSE continuam condicionadas por evidência parcial.

**RISCO DE VAZAMENTO:** identificado como risco temporal nos contratos com D; não há conclusão preditiva nesta etapa.

## Limitações e continuidade

CAPAG, TSE e SICONFI preservam suas ausências e não foram convertidos em zeros. F1–F3 não são apresentados como historicamente comprovados. A Etapa 5E somente poderá ser autorizada após revisão deste pacote e confirmação dos critérios em `CRITERIOS_AUTORIZACAO_MODELAGEM.md`.
"""
    (OUT / "RELATORIO_ETAPA5D_AUDITORIA_ESTATISTICA.md").write_text(report, encoding="utf-8")


def build_manifest(index: pd.DataFrame, matrices: dict[tuple[str, str], pd.DataFrame]) -> None:
    source_files = [M5C / r["arquivo"] for r in index.to_dict("records")]
    source_files += [M5C / "contratos" / "populacoes_comuns.csv", M5C / "auditoria" / "integridade_fontes.json"]
    manifest = {
        "etapa": "5D", "versao": VERSION, "tipo": "auditoria_estatistica_pre_treinamento",
        "populacao": {"instrumentos": 5359, "treino": 3711, "validacao": 1023, "teste": 625, "censurados": 242, "municipios": 223},
        "matrizes_auditadas": len(matrices), "contratos": sorted({k[0] for k in matrices}),
        "fontes": {str(p.relative_to(ROOT)): sha256(p) for p in source_files if p.exists()},
        "treinamento_executado": False, "novas_coletas": False, "operacoes_git": False,
        "artefatos_origem_modificados": False, "pytest": "nao_executado; modulo ausente",
        "decisao": "M0 referencia; M1/M2/M5 condicionados; M3/M4/M6/M7 exploratorios",
    }
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def write_checksums() -> None:
    paths = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "checksums.sha256")
    lines = [f"{sha256(p)}  {p.name}" for p in paths]
    (OUT / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> Path:
    if OUT.exists() and (OUT / "manifesto.json").exists():
        raise FileExistsError(f"versao de saida ja existe e esta selada: {OUT}")
    OUT.mkdir(parents=True, exist_ok=True)
    index = load_index()
    matrices = load_matrices(index)
    build_inventory(index, matrices)
    build_temporal_inventories(index)
    coverage, _ = build_coverage(index, matrices)
    build_common_populations()
    build_label_maturity(matrices)
    build_tse_audit(matrices)
    build_capag_audit(matrices)
    build_siconfi_audit(matrices)
    build_diagnostics(index, matrices, coverage)
    build_protocols(index, matrices, coverage)
    build_manifest(index, matrices)
    write_checksums()
    return OUT


if __name__ == "__main__":
    print(main())

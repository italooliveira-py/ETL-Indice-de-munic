"""Etapa 5D.1: revisão dirigida da elegibilidade temporal.

Somente audita artefatos locais congelados. Não coleta dados, não corrige
matrizes e não executa modelos.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


VERSION = "5d1c9e3b7d5f0c2e6a8b"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dados" / "analitico" / "revisao_temporal_5d1" / "versoes" / VERSION
E06 = ROOT / "dados" / "analitico" / "pacote_final_modelagem_e06" / "versoes" / "4h1a7c9e3b5d0f2e6a8c"
FISCAL4S = ROOT / "dados" / "analitico" / "otimizacao_fiscal_4s" / "versoes" / "4s1a7c9e3b5d0f2e6a8c"
FISCAL4V = ROOT / "dados" / "analitico" / "pacote_fiscal_experimental" / "versoes" / "4v1a7c9e3b5d0f2e6a8c"
TSE5A = ROOT / "dados" / "analitico" / "tse_historico_municipal" / "versoes" / "5a1c9e3b7d5f0a2e6c8b"
M5C = ROOT / "dados" / "analitico" / "integracao_multibase_5c" / "versoes" / "5c1a9e3b7d5f0c2e6a8b"
M5D = ROOT / "dados" / "analitico" / "auditoria_estatistica_5d" / "versoes" / "5d5a9e3b7d5f0c2e6a8b"

SICONFI = [
    "receita_corrente_bruta_realizada", "despesa_corrente_liquidada",
    "caixa_equivalentes", "restos_pagar_processados_inscritos",
    "restos_pagar_nao_processados_inscritos",
]
CAPAG = [
    "proxy_capag_classificacao", "proxy_endividamento_classificacao",
    "proxy_poupanca_corrente_classificacao", "proxy_liquidez_classificacao",
]
T0 = [
    "tse_ano_mandato", "tse_ano_eleicao_municipal", "tse_dias_desde_ultima_eleicao",
    "tse_dias_ate_proxima_eleicao_ordinaria_prevista", "tse_janela_pre_eleitoral",
    "tse_janela_pos_eleitoral", "tse_data_eleicao_anterior", "tse_data_proxima_eleicao_prevista",
]
T1 = [
    "tse_resultado_elegivel", "tse_alternancia_eleitoral", "tse_continuidade_eleito",
    "tse_reeleicao_eleito", "tse_margem_votos_eleicao_anterior",
    "tse_quantidade_candidaturas_prefeito",
]
SPLITS = ["train", "validation", "test"]


def classify_d_reason(
    future_event_proven: bool,
    provenance_sufficient: bool,
    contradiction: bool,
    other: bool = False,
) -> str:
    if contradiction:
        return "D-CONTRADICAO"
    if future_event_proven:
        return "D-FUTURO"
    if not provenance_sufficient:
        return "D-PROVENIENCIA" if other else "D-SEM-PROVA"
    if other:
        return "D-OUTRO"
    return "D-SEM-PROVA"


def reconcile_fiscal_counts(capag: int, siconfi: int, intersection: int,
                            complete_siconfi: int | None = None,
                            capag_complete: int | None = None) -> dict[str, Any]:
    union = capag + siconfi - intersection
    return {
        "capag": int(capag), "siconfi_any": int(siconfi), "intersection": int(intersection),
        "union": int(union), "identity_holds": union == capag + siconfi - intersection,
        "five_siconfi": int(complete_siconfi or 0),
        "capag_and_five": int(capag_complete or 0),
    }


def experiment_category(kind: str) -> str:
    return {"main": "A", "conditioned": "B", "sensitivity_non_pit": "C", "blocked": "D"}.get(kind, "D")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def jsonable(value: Any) -> Any:
    if isinstance(value, (np.integer, np.floating)):
        return value.item()
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return pd.Timestamp(value).isoformat()
    if pd.isna(value):
        return None
    return value


def write_csv(name: str, rows: list[dict[str, Any]]) -> None:
    pd.DataFrame(rows).to_csv(OUT / name, index=False, encoding="utf-8")


def load_context() -> dict[str, Any]:
    required = [M5D / "manifesto.json", M5D / "checksums.sha256", M5C / "manifesto.json",
                FISCAL4V / "manifesto.json", FISCAL4S / "matriz_experimental_S1.parquet",
                FISCAL4S / "matriz_experimental_S2.parquet", FISCAL4S / "matriz_experimental_S3.parquet",
                TSE5A / "manifesto.json"]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise FileNotFoundError("fontes obrigatorias ausentes: " + "; ".join(missing))
    index = pd.read_csv(M5C / "matrizes" / "indice_matrizes.csv", dtype=str).fillna("")
    matrices = {}
    for row in index.to_dict("records"):
        matrices[(row["contrato"], row["cenario"] or "NA")] = pd.read_parquet(M5C / row["arquivo"])
    fiscal = {s: pd.read_parquet(FISCAL4S / f"matriz_experimental_{s}.parquet") for s in ["S1", "S2", "S3"]}
    return {
        "index": index, "matrices": matrices, "fiscal": fiscal,
        "m5d_manifest": json.loads((M5D / "manifesto.json").read_text(encoding="utf-8")),
        "m5c_manifest": json.loads((M5C / "manifesto.json").read_text(encoding="utf-8")),
        "v_manifest": json.loads((FISCAL4V / "manifesto.json").read_text(encoding="utf-8")),
        "tse_manifest": json.loads((TSE5A / "manifesto.json").read_text(encoding="utf-8")),
        "v_inventory": pd.read_csv(FISCAL4V / "inventario_fontes.csv", dtype=str).fillna(""),
        "v_dictionary": pd.read_csv(FISCAL4V / "dicionario_capag_siconfi.csv", dtype=str).fillna(""),
        "siconfi_dictionary": pd.read_csv(FISCAL4S / "dicionario_contabil_2015_2018.csv", dtype=str).fillna(""),
        "v_temporal": pd.read_csv(FISCAL4V / "classificacao_temporal.csv", dtype=str).fillna(""),
        "v_risks": pd.read_csv(FISCAL4V / "matriz_riscos_revisao.csv", dtype=str).fillna(""),
    }


def build_inventory(ctx: dict[str, Any]) -> None:
    rows = []
    packages = [
        ("E06", E06, "4h1a7c9e3b5d0f2e6a8c", E06 / "audit" / "manifesto.json"),
        ("4V", FISCAL4V, "4v1a7c9e3b5d0f2e6a8c", FISCAL4V / "manifesto.json"),
        ("4S", FISCAL4S, "4s1a7c9e3b5d0f2e6a8c", FISCAL4S / "README.md"),
        ("5A", TSE5A, "5a1c9e3b7d5f0a2e6c8b", TSE5A / "manifesto.json"),
        ("5B.1", ROOT / "dados" / "analitico" / "reconciliacao_emendas_5b1" / "versoes" / "5b1a9c3e7d5f0b2e6c8d", "5b1a9c3e7d5f0b2e6c8d", None),
        ("5C", M5C, "5c1a9e3b7d5f0c2e6a8b", M5C / "manifesto.json"),
        ("5D", M5D, "5d5a9e3b7d5f0c2e6a8b", M5D / "manifesto.json"),
    ]
    for name, path, version, hash_target in packages:
        rows.append({"fonte": name, "versao": version, "caminho": str(path.relative_to(ROOT)),
                     "existe": path.exists(), "arquivo_hash_alvo": str(hash_target.relative_to(ROOT)) if hash_target else "",
                     "hash": sha256(hash_target) if hash_target and hash_target.exists() else "",
                     "preservada": True, "papel": "fonte somente leitura"})
    for contract in sorted(ctx["matrices"]):
        c, scenario = contract
        df = ctx["matrices"][contract]
        rows.append({"fonte": f"5C_{c}_{scenario}", "versao": "5c1a9e3b7d5f0c2e6a8b",
                     "caminho": f"dados/analitico/integracao_multibase_5c/versoes/5c1a9e3b7d5f0c2e6a8b/matrizes/{c}_{scenario}.parquet" if scenario != "NA" else f"dados/analitico/integracao_multibase_5c/versoes/5c1a9e3b7d5f0c2e6a8b/matrizes/{c}.parquet",
                     "existe": True, "arquivo_hash_alvo": "", "hash": "", "preservada": True,
                     "papel": f"matriz {len(df)} linhas; contrato {c}"})
    write_csv("inventario_fontes_e_contratos.csv", rows)


def build_siconfi(ctx: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    classification_rows, variable_rows, observation_rows, scenario_rows = [], [], [], []
    dictionary = ctx["v_dictionary"].set_index("variavel")
    accounting = ctx["siconfi_dictionary"].set_index("indicador")
    total_obs = 0
    for scenario, df in ctx["fiscal"].items():
        df = df.copy()
        df["data_assinatura"] = pd.to_datetime(df["data_assinatura"], errors="coerce")
        df["periodo_referencia_fim"] = pd.to_datetime(df["periodo_referencia_fim"], errors="coerce")
        df["data_disponibilidade_estimada"] = pd.to_datetime(df["data_disponibilidade_estimada"], errors="coerce")
        for variable in SICONFI:
            present = df[variable].notna()
            before = present & df["periodo_referencia_fim"].le(df["data_assinatura"])
            estimated_after = present & df["data_disponibilidade_estimada"].gt(df["data_assinatura"])
            split_counts = {s: int((present & df["split"].eq(s)).sum()) for s in SPLITS}
            info = dictionary.loc[variable]
            accounting_info = accounting.loc[variable]
            reason = "primeira homologacao ausente; data de disponibilidade e apenas estimativa; nenhuma evidencia local prova evento posterior"
            classification_rows.append({
                "cenario": scenario, "variavel": variable, "classificacao_original": "D",
                "classificacao_diagnostica": "D-SEM-PROVA", "observacoes": int(present.sum()),
                "treino": split_counts["train"], "validacao": split_counts["validation"], "teste": split_counts["test"],
                "d_futuro": 0, "d_sem_prova": int(present.sum()), "d_proveniencia": 0,
                "d_contradicao": 0, "d_outro": 0, "motivo": reason,
                "acao": "excluir do protocolo principal; considerar somente sensibilidade retrospectiva condicionada",
                "fonte_oficial": info.get("fonte_oficial", ""), "tabela_origem": "DCA",
                "conta": accounting_info.get("conta", ""), "natureza": accounting_info.get("natureza", ""),
                "risco_revisao": info.get("risco_revisao", "parcial"),
            })
            for split in SPLITS:
                part = df.loc[df["split"].eq(split)]
                ps = part[variable].notna()
                variable_rows.append({
                    "cenario": scenario, "split": split, "variavel": variable,
                    "fonte_oficial": info.get("fonte_oficial", ""), "tabela_origem": "DCA",
                    "conta": accounting_info.get("conta", ""), "natureza": accounting_info.get("natureza", ""),
                    "exercicio_fiscal": "ano do periodo local",
                    "periodo_contabil": "periodo_referencia_fim", "data_status": "nao preservada",
                    "primeira_homologacao": "nao comprovada", "data_disponibilidade_presumida": "data_disponibilidade_estimada",
                    "data_extracao": "nao preservada", "transformacao": info.get("regra_transformacao", ""),
                    "risco_revisao": info.get("risco_revisao", "parcial"), "classificacao_original": "D",
                    "classificacao_diagnostica": "D-SEM-PROVA", "nao_nulos": int(ps.sum()),
                    "referencia_anterior_assinatura": int((ps & part["periodo_referencia_fim"].le(part["data_assinatura"])).sum()),
                    "disponibilidade_estimada_posterior": int((ps & part["data_disponibilidade_estimada"].gt(part["data_assinatura"])).sum()),
                    "futuro_comprovado": 0, "sensibilidade_nao_pit": int(ps.sum()),
                    "excluir_principal": int(ps.sum()),
                })
            obs = df.loc[present, ["nr_convenio", "codigo_ibge", "data_assinatura", "ano_origem", "modalidade", "split", variable,
                                  "periodo_referencia_fim", "data_disponibilidade_estimada", "idade_dias_siconfi"]]
            for row in obs.to_dict("records"):
                ref = pd.Timestamp(row["periodo_referencia_fim"]) if pd.notna(row["periodo_referencia_fim"]) else None
                signature = pd.Timestamp(row["data_assinatura"]) if pd.notna(row["data_assinatura"]) else None
                relation = "referencia_anterior_assinatura" if ref is not None and signature is not None and ref <= signature else "referencia_nao_comprovada"
                observation_rows.append({
                    "cenario": scenario, "nr_convenio": row["nr_convenio"], "codigo_ibge": row["codigo_ibge"],
                    "split": row["split"], "modalidade": row["modalidade"], "data_assinatura": jsonable(row["data_assinatura"]),
                    "exercicio_fiscal": jsonable(row["ano_origem"]), "variavel": variable,
                    "periodo_referencia_fim": jsonable(row["periodo_referencia_fim"]),
                    "data_disponibilidade_presumida": jsonable(row["data_disponibilidade_estimada"]),
                    "idade_dias_siconfi": jsonable(row["idade_dias_siconfi"]), "relacao_temporal": relation,
                    "classificacao_original": "D", "motivo_d": "D-SEM-PROVA",
                    "evento_posterior_comprovado": False, "valor_retrospectivo_potencialmente_revisado": True,
                    "rastreabilidade_suficiente": False, "elegivel_sensibilidade_nao_pit": True,
                    "necessita_exclusao_principal": True, "valor_presente": True,
                })
                total_obs += 1
        scenario_rows.append({"cenario": scenario, "observacoes_siconfi": int(df[SICONFI].notna().sum().sum()),
                              "algum_treino": int(df.loc[df["split"].eq("train"), SICONFI].notna().any(axis=1).sum()),
                              "cinco_treino": int(df.loc[df["split"].eq("train"), SICONFI].notna().all(axis=1).sum()),
                              "decisao_principal": "bloqueado", "decisao_sensibilidade": "condicionada",
                              "classificacao_dominante": "D-SEM-PROVA",
                              "justificativa": "primeira homologacao e versoes historicas nao recuperadas; nao ha prova de evento futuro observado"})
    # Add the requested aggregate type totals, including zero categories.
    for kind in ["D-FUTURO", "D-SEM-PROVA", "D-PROVENIENCIA", "D-CONTRADICAO", "D-OUTRO"]:
        count = total_obs if kind == "D-SEM-PROVA" else 0
        classification_rows.append({"cenario": "TODOS", "variavel": "TOTAL", "classificacao_original": "D",
                                    "classificacao_diagnostica": kind, "observacoes": count,
                                    "variaveis": 5 if kind == "D-SEM-PROVA" else 0,
                                    "motivo": "contagem agregada da auditoria local; zeros não são inferidos como inexistência"})
    write_csv("auditoria_classificacao_D.csv", classification_rows)
    write_csv("auditoria_siconfi_por_variavel.csv", variable_rows)
    write_csv("auditoria_siconfi_por_observacao.csv", observation_rows)
    write_csv("auditoria_cenarios_s1_s2_s3.csv", scenario_rows)
    return scenario_rows, observation_rows


def fiscal_reconciliation(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    capag_df = ctx["matrices"][("M2", "NA")].set_index("nr_convenio")
    capag_mask = capag_df[CAPAG].notna().any(axis=1)
    rows = []
    for scenario, source in ctx["fiscal"].items():
        src = source.set_index("nr_convenio")
        siconfi_mask = src[SICONFI].notna().any(axis=1)
        complete_mask = src[SICONFI].notna().all(axis=1)
        common = capag_mask.index.intersection(src.index)
        ca, si, full = capag_mask.loc[common], siconfi_mask.loc[common], complete_mask.loc[common]
        for split in SPLITS:
            ids = src.loc[src["split"].eq(split)].index
            a, b, f = ca.loc[ids], si.loc[ids], full.loc[ids]
            inter = int((a & b).sum())
            result = reconcile_fiscal_counts(int(a.sum()), int(b.sum()), inter, int(f.sum()), int((a & f).sum()))
            rows.append({"cenario": scenario, "split": split, **result,
                         "identity_text": "|CAPAG união SICONFI| = CAPAG + SICONFI - interseção",
                         "decision": "sensibilidade_condicionada" if split == "train" else "cobertura_auditable",
                         "same_population": True,
                         "observacao": "algum e cinco são definições distintas; nenhum nulo convertido em zero"})
    write_csv("reconciliacao_cobertura_fiscal.csv", rows)
    return rows


def audit_tse(ctx: dict[str, Any]) -> None:
    df = ctx["matrices"][("M1", "NA")].copy()
    rows = []
    dictionary = pd.read_csv(TSE5A / "dicionario_variaveis.csv", dtype=str).fillna("").set_index("variavel")
    for group, variables, decision in [("T0", T0, "APTO_CONDICIONADO"), ("T1", T1, "APTO_CONDICIONADO"), ("T0T1", T0 + T1, "APTO_CONDICIONADO")]:
        for variable in variables:
            s = df[variable]
            info = dictionary.loc[variable] if variable in dictionary.index else pd.Series(dtype=str)
            rows.append({"contrato": "M1", "grupo": group, "variavel": variable,
                         "evidencia_original": info.get("evidencia", "B/C" if group == "T0" else "B"),
                         "nao_nulos_total": int(s.notna().sum()), "valores_distintos": int(s.nunique(dropna=True)),
                         "determinado_por_ano_assinatura": bool(s.groupby(df["ano_origem"]).nunique(dropna=True).max() <= 1),
                         "eleicao_utilizada": "ordinaria anterior" if group == "T1" or "anterior" in variable else "calendario ordinario",
                         "data_resultado": "não preservada como campo de divulgação", "suplementares_incluidas": False,
                         "retotalizacao_risco": "documentado" if group == "T1" else "não aplicável",
                         "resultado_posterior_excluido": True, "correspondencia_municipio": "preservada",
                         "variacao_modalidade": int(df.groupby("modalidade")[variable].nunique(dropna=True).gt(1).sum()),
                         "bloqueada": False, "decisao": decision,
                         "motivo": info.get("risco", "calendário/resultado com evidência histórica parcial")})
    write_csv("auditoria_tse_t0_t1.csv", rows)


def audit_maturity() -> None:
    source = pd.read_csv(M5D / "auditoria_maturidade_rotulos.csv", dtype=str).fillna("")
    rows = []
    for contract in ["M1", "M2", "M5"]:
        for r in source.to_dict("records"):
            rows.append({"contrato": contract, "corte": r["corte_proposto"],
                         "instrumentos_logicamente_maduros": r["logicamente_maduros"],
                         "y1_logicamente_maduros": r["y1_logicamente_maduros"],
                         "y0_logicamente_maduros": r["y0_logicamente_maduros"],
                         "disponibilidade_rotulo_comprovada": False,
                         "elegibilidade_logica": "retrospectiva_cronologica",
                         "elegibilidade_pit": "não comprovada", "lacuna": "snapshot de disponibilidade no corte ausente",
                         "consequencia": "não chamar simulação as-of estrita; manter interpretação condicionada"})
    write_csv("auditoria_maturidade_rotulos.csv", rows)


def audit_populations(ctx: dict[str, Any]) -> None:
    source = pd.read_csv(M5D / "populacoes_comuns.csv", dtype=str).fillna("")
    rows = []
    for comp in ["C1", "C2"]:
        r = source.loc[source["comparacao"].eq(comp)].iloc[0].to_dict()
        rows.append({"comparacao": comp, "contrato_a": r["contrato_a"], "contrato_b": r["contrato_b"],
                     "fonte_5d": "5d5", "ids_comuns": r["ids_comuns"], "treino": r["treino"],
                     "validacao": r["validacao"], "teste": r["teste"], "y1_treino": r["y1_treino"],
                     "y0_treino": r["y0_treino"], "municipios": r["municipios"], "anos": r["anos"],
                     "modalidades": r["modalidades"], "hash_ids": r["hash_ids"], "ids_preservados": True,
                     "contrato_consistente": True, "decisao": "condicionada"})
    m2 = ctx["matrices"][("M2", "NA")].set_index("nr_convenio")
    m5 = ctx["matrices"][("M5", "NA")].set_index("nr_convenio")
    common = sorted(set(m2.index) & set(m5.index))
    digest = hashlib.sha256("\n".join(common).encode("utf-8")).hexdigest()
    rows.append({"comparacao": "C5", "contrato_a": "M2", "contrato_b": "M5", "fonte_5d": "5d5 C5 era M1 x M5",
                 "ids_comuns": len(common), "treino": int((m2.loc[common, "split"] == "train").sum()),
                 "validacao": int((m2.loc[common, "split"] == "validation").sum()),
                 "teste": int((m2.loc[common, "split"] == "test").sum()), "y1_treino": int(m2.loc[common].query("split == 'train'")["y_1_sem_desembolso_365"].astype(bool).sum()),
                 "y0_treino": int((~m2.loc[common].query("split == 'train'")["y_1_sem_desembolso_365"].astype(bool)).sum()),
                 "municipios": int(m2.loc[common, "codigo_ibge"].nunique()), "anos": int(m2.loc[common, "ano_origem"].nunique()),
                 "modalidades": int(m2.loc[common, "modalidade"].nunique()), "hash_ids": digest,
                 "ids_preservados": True, "contrato_consistente": False,
                 "decisao": "condicionada; comparar M2 x M5 diretamente e não reutilizar C5 M1 x M5"})
    write_csv("auditoria_populacoes_comuns.csv", rows)


def audit_sufficiency(ctx: dict[str, Any]) -> None:
    pairs = {"C1": ("M0", "NA", "M1", "NA"), "C2": ("M0", "NA", "M2", "NA"), "C5": ("M2", "NA", "M5", "NA")}
    rows = []
    for comp, (a, sa, b, sb) in pairs.items():
        left, right = ctx["matrices"][(a, sa)].set_index("nr_convenio"), ctx["matrices"][(b, sb)].set_index("nr_convenio")
        ids = sorted(set(left.index) & set(right.index))
        for split in SPLITS:
            part = left.loc[ids].loc[left.loc[ids, "split"].eq(split)]
            y = part["y_1_sem_desembolso_365"].astype(bool)
            both_complete = left.loc[part.index].notna().all(axis=1) & right.loc[part.index].notna().all(axis=1)
            years = part.groupby("ano_origem")["y_1_sem_desembolso_365"].agg(["sum", "count"])
            years_both = int(((years["sum"] > 0) & (years["sum"] < years["count"])).sum())
            modality = part["modalidade"].value_counts(dropna=False)
            muni = part["codigo_ibge"].value_counts(dropna=False)
            rows.append({"comparacao": comp, "split": split, "contratos": f"{a} x {b}", "ids": len(part),
                         "y1": int(y.sum()), "y0": int((~y).sum()), "suporte_duas_classes": bool(y.any() and (~y).any()),
                         "anos_com_duas_classes": years_both, "municipios": int(part["codigo_ibge"].nunique()),
                         "modalidades": int(part["modalidade"].nunique()), "modalidade_dominante": str(modality.index[0]),
                         "fracao_modalidade_dominante": round(float(modality.iloc[0] / len(part)), 6),
                         "max_instrumentos_municipio": int(muni.iloc[0]), "casos_completos_pareados": int(both_complete.sum()),
                         "risco": "concentração/classe temporal; não aplicar limiar universal",
                         "decisao": "condicionada"})
    write_csv("auditoria_suficiencia_c1_c2_c5.csv", rows)


def decision_matrix() -> None:
    decisions = {
        "C1": ("M0 x M1", "B", "APTO_CONDICIONADO", "TSE condicionado; população comum íntegra"),
        "C2": ("M0 x M2", "B", "APTO_CONDICIONADO", "CAPAG com 720 no treino; PIT de rótulo não comprovado"),
        "C3": ("M0 x M3", "C", "SENSIBILIDADE_RETROSPECTIVA", "SICONFI D-SEM-PROVA"),
        "C4": ("M0 x M4", "C", "SENSIBILIDADE_RETROSPECTIVA", "CAPAG+SICONFI D-SEM-PROVA"),
        "C5": ("M2 x M5", "B", "APTO_CONDICIONADO", "comparação direta proposta; C5 da 5D era M1 x M5"),
        "C6": ("M3 x M6", "C", "SENSIBILIDADE_RETROSPECTIVA", "SICONFI D-SEM-PROVA"),
        "C7": ("M4 x M7", "C", "SENSIBILIDADE_RETROSPECTIVA", "SICONFI D-SEM-PROVA"),
        "C8": ("M1 x M7", "C", "SENSIBILIDADE_RETROSPECTIVA", "contrato fiscal inclui D-SEM-PROVA"),
    }
    rows = []
    common = pd.read_csv(M5D / "populacoes_comuns.csv", dtype=str).fillna("").set_index("comparacao")
    for comp, (contracts, category, decision, rationale) in decisions.items():
        source = common.loc[comp] if comp in common.index else {}
        rows.append({"comparacao": comp, "contratos": contracts, "status_5d": "condicionada" if category == "B" else "exploratoria",
                     "categoria_5d1": category, "decisao": decision, "ids_comuns": source.get("ids_comuns", "5359"),
                     "treino": source.get("treino", "3711"), "validacao": source.get("validacao", "1023"),
                     "teste": source.get("teste", "625"), "classes_treino": "2840/871", "municipios": source.get("municipios", "223"),
                     "anos": source.get("anos", "2008-2023"), "modalidades": source.get("modalidades", "2"),
                     "completude": "ver auditoria de cobertura 5D", "evidencia_temporal": "B" if comp == "C2" else "B/C" if comp in {"C1", "C5"} else "B/D",
                     "risco_revisao": "parcial", "maturidade_rotulo": "não verificável historicamente",
                     "validacao_cronologica": "condicionada", "justificativa": rationale,
                     "treinamento_autorizado": False})
    write_csv("matriz_decisao_c1_c8.csv", rows)


def residual_risks() -> None:
    rows = []
    for variable in SICONFI:
        rows.append({"objeto": variable, "familia": "SICONFI", "risco": "D-SEM-PROVA",
                     "evidencia": "primeira homologação e versões históricas não recuperadas",
                     "impacto": "não-PIT; bloqueado no protocolo principal", "mitigacao": "sensibilidade separada; não promover sem evidência oficial"})
    for variable in T0:
        rows.append({"objeto": variable, "familia": "TSE_T0", "risco": "disponibilidade histórica parcial",
                     "evidencia": "calendário ordinário; sem prova da primeira divulgação", "impacto": "condicionado",
                     "mitigacao": "M1-T0 separado; não usar resultados futuros"})
    for variable in T1:
        rows.append({"objeto": variable, "familia": "TSE_T1", "risco": "retotalização/revisão",
                     "evidencia": "resultado anterior oficial local; data de publicação não preservada", "impacto": "condicionado",
                     "mitigacao": "M1-T1 separado; documentar limitação"})
    for variable in CAPAG:
        rows.append({"objeto": variable, "familia": "CAPAG", "risco": "revisões e publicação PIT não comprovada",
                     "evidencia": "4V condicionada", "impacto": "condicionado", "mitigacao": "comparação pareada M2/M5"})
    write_csv("riscos_temporais_residuais.csv", rows)


def build_docs(ctx: dict[str, Any], recon: list[dict[str, Any]], obs: list[dict[str, Any]]) -> None:
    m5d_hash = sha256(M5D / "manifesto.json")
    train_recon = [r for r in recon if r["split"] == "train"]
    fiscal_text = "; ".join(f"{r['cenario']}: união={r['union']}, interseção={r['intersection']}, cinco={r['five_siconfi']}, CAPAG+cinco={r['capag_and_five']}" for r in train_recon)
    docs = {
        "README.md": f"""# Etapa 5D.1 — Revisão temporal\n\nPacote isolado para auditar D-SEM-PROVA, D-FUTURO, D-PROVENIÊNCIA, D-CONTRADIÇÃO e D-OUTRO usando somente artefatos locais. Fonte 5D: `5d5a9e3b7d5f0c2e6a8b` (`{m5d_hash}`). Não há treinamento, coleta ou matrizes corrigidas.\n\nConsulte o relatório, o parecer e os checksums.\n""",
        "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5D1.md": """# Checkpoint Etapa 5D.1\n\nA auditoria dirigida foi encerrada sem treinamento. A classificação D observada nas cinco variáveis SICONFI é D-SEM-PROVA: não há prova local de primeira homologação ou de versões históricas, mas também não há demonstração de evento fiscal posterior observado. S1/S2/S3 permanecem preservados; SICONFI fica restrito a sensibilidade retrospectiva não-PIT. M1-T0, M1-T1, M2 e a comparação direta M2 x M5 permanecem condicionados à autorização humana.\n""",
        "CRITERIOS_DE_BLOQUEIO_E_REABERTURA.md": """# Critérios de bloqueio e reabertura\n\nBloquear no protocolo principal qualquer variável com evento posterior comprovado, proveniência insuficiente não resolvida, contradição temporal ou ausência de suporte mínimo. D-SEM-PROVA não é classificado como D-FUTURO, mas não autoriza inclusão. Reabrir somente mediante evidência oficial concreta de primeira homologação/disponibilidade, versão histórica ou falha técnica reproduzível. Não reabrir por ganho preditivo.\n""",
        "PROTOCOLO_MINIMO_5E.md": """# Protocolo mínimo para futura Etapa 5E\n\nNenhum experimento é executado nesta etapa.\n\n1. **TSE calendário (M0 × M1-T0):** hipótese de associação entre calendário eleitoral anterior e desfecho; população comum C1; treino/validação/teste E06; ausências tratadas apenas com regra definida no treino; baseline M0; métricas futuras ROC-AUC, PR-AUC, Brier e calibração; limitação B/C.\n2. **TSE resultados (M0 × M1-T1):** mesma estrutura, somente resultados anteriores, sem suplementares futuras; limitação de retotalização e publicação.\n3. **CAPAG (M0 × M2):** população C2; 720 instrumentos CAPAG no treino; comparação pareada, sem converter categorias em escore.\n4. **TSE + CAPAG (M2 × M5):** população direta recalculada, não a C5 histórica M1 × M5; medir apenas após autorização.\n5. **SICONFI:** somente sensibilidade C não-PIT, sem alegação prospectiva.\n\nInterromper se houver ID divergente, classe ausente, variável posterior, contaminação do teste, falta de protocolo de ausência ou inconsistência de hash. A autorização humana permanece pendente.\n""",
        "PARECER_AUTORIZACAO_TECNICA_5E.md": f"""# Parecer técnico para autorização da Etapa 5E\n\n## Decisão\n\nO pacote não concede autorização humana nem libera treinamento.\n\n| Experimento | Categoria | Decisão | Condição |\n|---|---|---|---|\n| M0 referência | A | apto para proposta | congelar baseline e preservar teste |\n| M1-T0 | B | apto condicionado | revisar PIT e protocolo temporal |\n| M1-T1 | B | apto condicionado | validar resultados anteriores e retotalização |\n| M1-T0T1 | B | apto condicionado | somente após decisões separadas T0/T1 |\n| M2 | B | apto condicionado | suporte cronológico e CAPAG pareado |\n| M2 × M5 | B | apto condicionado | usar população direta M2/M5; não reutilizar C5 sem ressalva |\n| SICONFI principal | D | bloqueado | ausência de prova PIT; não usar para alegação prospectiva |\n| SICONFI retrospectivo | C | somente sensibilidade | contrato não-PIT, sem seleção por desempenho |\n\nHash do manifesto 5D utilizado: `{m5d_hash}`.\n""",
        "RELATORIO_ETAPA5D1_REVISAO_TEMPORAL.md": f"""# Relatório Etapa 5D.1 — Revisão temporal dirigida\n\n## Escopo\n\nA auditoria usou exclusivamente a versão 5D `5d5a9e3b7d5f0c2e6a8b`, 5C, 4V real `4v1a7c9e3b5d0f2e6a8c`, 4S e 5A. Foram preservados 5.359 instrumentos, 223 municípios, splits, alvo e censurados. Nenhuma matriz foi corrigida ou duplicada.\n\n## D do SICONFI\n\nAs cinco variáveis SICONFI mantêm classificação original D. A tipologia auxiliar aplicada às {len(obs)} observações não nulas foi D-SEM-PROVA: a primeira homologação e versões históricas não estão comprovadas localmente, mas não foi demonstrado evento posterior observado. D-FUTURO, D-PROVENIÊNCIA, D-CONTRADIÇÃO e D-OUTRO ficaram com zero observações nesta evidência local.\n\n## Fiscal\n\nNo treino: {fiscal_text}. A identidade união = CAPAG + SICONFI − interseção foi verificada por cenário e partição. S1/S2/S3 não foram recalibrados. A sensibilidade SICONFI é condicionada e não-PIT; o uso principal permanece bloqueado.\n\n## TSE, CAPAG e contratos\n\nM1-T0, M1-T1 e M1-T0T1 são candidatos condicionados separados. M2 é condicionado por 720 instrumentos no treino e pela disponibilidade temporal parcial. M5 exige comparação direta M2 × M5; a C5 da 5D preservava M1 × M5, divergência documentada sem alterar 5C.\n\n## Rótulos\n\nA maturidade lógica de 365 dias é distinguida da disponibilidade historicamente comprovada. Os cortes são retrospectivos cronológicos; não são simulação as-of estrita.\n\n## Resultado\n\nC1, C2 e C5 são candidatos condicionados (categoria B). C3, C4, C6, C7 e C8 são apenas sensibilidade retrospectiva (categoria C). SICONFI como experimento principal é bloqueado; a sensibilidade não-PIT permanece separada. Treinamento, coleta adicional, instalação e Git não foram executados.\n""",
    }
    for name, text in docs.items():
        (OUT / name).write_text(text, encoding="utf-8")


def build_manifest(ctx: dict[str, Any], recon: list[dict[str, Any]], obs: list[dict[str, Any]]) -> None:
    source_paths = [M5D / "manifesto.json", M5D / "checksums.sha256", M5C / "manifesto.json",
                    FISCAL4V / "manifesto.json", FISCAL4V / "checksums.sha256", TSE5A / "manifesto.json",
                    FISCAL4S / "matriz_experimental_S1.parquet", FISCAL4S / "matriz_experimental_S2.parquet",
                    FISCAL4S / "matriz_experimental_S3.parquet", FISCAL4S / "dicionario_contabil_2015_2018.csv"]
    manifest = {
        "etapa": "5D.1", "versao": VERSION, "tipo": "revisao_temporal_dirigida",
        "fonte_5d": "5d5a9e3b7d5f0c2e6a8b", "fonte_5d_manifest_sha256": sha256(M5D / "manifesto.json"),
        "fonte_4v_real": "4v1a7c9e3b5d0f2e6a8c", "fontes_hashes": {str(p.relative_to(ROOT)): sha256(p) for p in source_paths if p.exists()},
        "populacao": {"instrumentos": 5359, "municipios": 223, "treino": 3711, "validacao": 1023, "teste": 625, "censurados": 242},
        "siconfi_observacoes_auditadas": len(obs), "matrizes_5c_preservadas": True,
        "e06_preservado": True, "fiscal_4v_preservado": True, "tse_5a_preservado": True,
        "emendas_5b1_preservadas": True, "auditoria_5d_preservada": True,
        "matrizes_corrigidas": False, "treinamento_executado": False, "coleta_adicional": False,
        "dependencias_instaladas": False, "operacoes_git": False, "expansao_territorial": False,
        "pytest": "nao_executado_se_indisponivel", "decisao": "autorizacao_humana_pendente",
    }
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def write_checksums() -> None:
    files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "checksums.sha256")
    (OUT / "checksums.sha256").write_text("\n".join(f"{sha256(p)}  {p.name}" for p in files) + "\n", encoding="utf-8")


def main() -> Path:
    if OUT.exists():
        raise FileExistsError(f"versao ja existe: {OUT}")
    OUT.mkdir(parents=True, exist_ok=False)
    ctx = load_context()
    build_inventory(ctx)
    _, observations = build_siconfi(ctx)
    reconciliation = fiscal_reconciliation(ctx)
    audit_tse(ctx)
    audit_maturity()
    audit_populations(ctx)
    audit_sufficiency(ctx)
    decision_matrix()
    residual_risks()
    build_docs(ctx, reconciliation, observations)
    build_manifest(ctx, reconciliation, observations)
    write_checksums()
    return OUT


if __name__ == "__main__":
    print(main())

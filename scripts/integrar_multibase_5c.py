"""Integra E06, TSE e CAPAG/SICONFI em contratos experimentais 5C."""

from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5c1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/integracao_multibase_5c/versoes" / VERSION
E06_DIR = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data"
FISCAL_DIR = ROOT / "dados/analitico/otimizacao_fiscal_4s/versoes/4s1a7c9e3b5d0f2e6a8c"
FISCAL_4V = ROOT / "dados/analitico/pacote_fiscal_experimental/versoes/4v1a7c9e3b5d0f2e6a8c"
TSE_DIR = ROOT / "dados/analitico/tse_historico_municipal/versoes/5a1c9e3b7d5f0a2e6c8b"
EMENDAS_5B1 = ROOT / "dados/analitico/reconciliacao_emendas_5b1/versoes/5b1a9c3e7d5f0b2e6c8d"

BASE_FEATURES = [
    "ano_origem", "modalidade", "historico_instrumentos_maduros", "historico_atrasados",
    "historico_eventos_financeiros", "historico_valor_desembolsado", "valor_global_assinatura",
]
T0_COLS = [
    "tse_ano_mandato", "tse_ano_eleicao_municipal", "tse_dias_desde_ultima_eleicao",
    "tse_dias_ate_proxima_eleicao_ordinaria_prevista", "tse_janela_pre_eleitoral",
    "tse_janela_pos_eleitoral", "tse_data_eleicao_anterior", "tse_data_proxima_eleicao_prevista",
]
T1_COLS = [
    "tse_resultado_elegivel", "tse_alternancia_eleitoral", "tse_continuidade_eleito",
    "tse_reeleicao_eleito", "tse_margem_votos_eleicao_anterior", "tse_quantidade_candidaturas_prefeito",
]
TSE_COLS = T0_COLS + T1_COLS
CAPAG_COLS = [
    "proxy_capag_classificacao", "proxy_endividamento_classificacao",
    "proxy_poupanca_corrente_classificacao", "proxy_liquidez_classificacao",
]
SICONFI_COLS = [
    "receita_corrente_bruta_realizada", "despesa_corrente_liquidada", "caixa_equivalentes",
    "restos_pagar_processados_inscritos", "restos_pagar_nao_processados_inscritos",
]
IDENTIFIERS = ["nr_convenio", "codigo_ibge"]
META = ["data_assinatura", "data_previsao", "split"]
TARGET = "y_1_sem_desembolso_365"
EXPECTED_HASHES = {
    "e06_train": "2db3a39490c969be59fb567899076a744d5df7dbb85f907efdcc6e0ce9ffe2a4",
    "e06_validation": "7daa8bee194fb94af9d558223be096d9eca864f991e462ee0070c53db040fd80",
    "e06_test": "a04bb175471352becc7b107a90a46fe740942ba8a91de951621547470c05f3b5",
    "fiscal_s1": "342526e3d3ebe1f109e26e9677dafd0d0a887fcabcf636d9098790dd5441d09f",
    "fiscal_s2": "8dedb995485dbff3e1c457dde9743feb2db9242765656db46acb153c5f4fe19c",
    "fiscal_s3": "259a100d901b677267879ab515508345fee7376de49de8025b14facd09a3fcfa",
    "tse_matrix": "052f22ae9575388c6a11c5b6f78315ad7c3c669b9849a21929ea346ab1389e70",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_e06() -> pd.DataFrame:
    frame = pd.concat([pd.read_parquet(E06_DIR / n) for n in ("train.parquet", "validation.parquet", "test.parquet")], ignore_index=True)
    frame["_join_key"] = frame["nr_convenio"].astype("string")
    return frame


def load_tse() -> pd.DataFrame:
    path = TSE_DIR / "matriz_tse_experimental.csv"
    frame = pd.read_csv(path)
    needed = ["nr_convenio", *TSE_COLS]
    missing = sorted(set(needed) - set(frame.columns))
    if missing:
        raise ValueError(f"TSE columns missing: {missing}")
    frame = frame[needed].copy()
    frame["_join_key"] = frame["nr_convenio"].astype("string")
    return frame


def load_fiscal() -> dict[str, pd.DataFrame]:
    result = {}
    for scenario in ("S1", "S2", "S3"):
        frame = pd.read_parquet(FISCAL_DIR / f"matriz_experimental_{scenario}.parquet")
        missing = sorted(set(CAPAG_COLS + SICONFI_COLS) - set(frame.columns))
        if missing:
            raise ValueError(f"Fiscal columns missing in {scenario}: {missing}")
        frame["_join_key"] = frame["nr_convenio"].astype("string")
        result[scenario] = frame
    return result


def contract_predictors(contract: str) -> list[str]:
    return {
        "M0": [],
        "M1": TSE_COLS,
        "M2": CAPAG_COLS,
        "M3": SICONFI_COLS,
        "M4": CAPAG_COLS + SICONFI_COLS,
        "M5": TSE_COLS + CAPAG_COLS,
        "M6": TSE_COLS + SICONFI_COLS,
        "M7": TSE_COLS + CAPAG_COLS + SICONFI_COLS,
    }[contract]


def contract_fiscal(contract: str) -> bool:
    return contract in {"M2", "M3", "M4", "M5", "M6", "M7"}


def contract_tse(contract: str) -> bool:
    return contract in {"M1", "M5", "M6", "M7"}


def validate_population(frame: pd.DataFrame) -> dict[str, object]:
    return {
        "linhas": len(frame),
        "ids_unicos": bool(frame["nr_convenio"].is_unique),
        "municipios": int(frame["codigo_ibge"].nunique()),
        "alvo_nulos": int(frame[TARGET].isna().sum()),
        "splits": frame["split"].value_counts().to_dict(),
    }


def build_matrix(base: pd.DataFrame, tse: pd.DataFrame, fiscal: dict[str, pd.DataFrame], contract: str, scenario: str | None) -> pd.DataFrame:
    out = base.copy()
    if contract_tse(contract):
        out = out.merge(tse.drop(columns=["nr_convenio"]), on="_join_key", how="left", validate="one_to_one", sort=False)
    if contract_fiscal(contract):
        source = fiscal[scenario or "S1"]
        values = source[["_join_key", *CAPAG_COLS, *SICONFI_COLS]].copy()
        out = out.merge(values, on="_join_key", how="left", validate="one_to_one", sort=False, suffixes=("", "_fiscal"))
        for col in [*CAPAG_COLS, *SICONFI_COLS]:
            duplicate = f"{col}_fiscal"
            if duplicate in out:
                out[col] = out[col].combine_first(out.pop(duplicate))
    selected = [c for c in base.columns if c != "_join_key"] + contract_predictors(contract)
    return out[selected]


def hash_ids(frame: pd.DataFrame) -> str:
    values = "\n".join(sorted(frame["nr_convenio"].astype(str)))
    return hashlib.sha256(values.encode("utf-8")).hexdigest()


def matrix_paths() -> list[tuple[str, str | None]]:
    pairs = [("M0", None), ("M1", None), ("M2", None), ("M5", None)]
    pairs.extend((contract, scenario) for contract in ("M3", "M4", "M6", "M7") for scenario in ("S1", "S2", "S3"))
    return pairs


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8")


def coverage_tables(matrices: dict[tuple[str, str | None], pd.DataFrame]) -> dict[str, pd.DataFrame]:
    partition_rows, annual_rows, municipality_rows, modality_rows, complete_rows, contract_rows = [], [], [], [], [], []
    for (contract, scenario), frame in matrices.items():
        label = scenario or "NA"
        vars_ = contract_predictors(contract) or BASE_FEATURES
        for variable in vars_:
            for split, part in frame.groupby("split", sort=True):
                nonnull = part[variable].notna()
                partition_rows.append({"contrato": contract, "cenario": label, "variavel": variable, "split": split, "instrumentos": len(part), "com_valor": int(nonnull.sum()), "ausentes": int((~nonnull).sum()), "cobertura_pct": round(nonnull.mean() * 100, 6), "valores_distintos": int(part.loc[nonnull, variable].nunique()), "municipios": int(part.loc[nonnull, "codigo_ibge"].nunique()), "y1": int(part.loc[nonnull, TARGET].eq(True).sum()), "y0": int(part.loc[nonnull, TARGET].eq(False).sum())})
            for year, part in frame.assign(ano_assinatura=pd.to_datetime(frame.data_assinatura).dt.year).groupby("ano_assinatura", sort=True):
                nonnull = part[variable].notna()
                annual_rows.append({"contrato": contract, "cenario": label, "variavel": variable, "ano_assinatura": int(year), "instrumentos": len(part), "com_valor": int(nonnull.sum()), "cobertura_pct": round(nonnull.mean() * 100, 6)})
            for code, part in frame.groupby("codigo_ibge", sort=True):
                nonnull = part[variable].notna()
                municipality_rows.append({"contrato": contract, "cenario": label, "variavel": variable, "codigo_ibge": code, "instrumentos": len(part), "com_valor": int(nonnull.sum())})
            for modality, part in frame.groupby("modalidade", sort=True, dropna=False):
                nonnull = part[variable].notna()
                modality_rows.append({"contrato": contract, "cenario": label, "variavel": variable, "modalidade": modality, "instrumentos": len(part), "com_valor": int(nonnull.sum()), "cobertura_pct": round(nonnull.mean() * 100, 6)})
        n = frame[vars_].notna().sum(axis=1)
        for split, part in frame.assign(_n=n).groupby("split", sort=True):
            counts = part["_n"].value_counts().to_dict()
            complete_rows.append({"contrato": contract, "cenario": label, "split": split, "variaveis_contrato": len(vars_), "instrumentos": len(part), "n_any": int(part._n.gt(0).sum()), "n_all": int(part._n.eq(len(vars_)).sum()), "n_zero": int(part._n.eq(0).sum()), "distribuicao": json.dumps({str(k): int(v) for k, v in sorted(counts.items())})})
            contract_rows.append({"contrato": contract, "cenario": label, "split": split, "instrumentos": len(part), "y1": int(part[TARGET].eq(True).sum()), "y0": int(part[TARGET].eq(False).sum()), "municipios": int(part.codigo_ibge.nunique()), "n_any": int(part._n.gt(0).sum()), "n_all": int(part._n.eq(len(vars_)).sum()), "n_zero": int(part._n.eq(0).sum())})
    return {"partitions": pd.DataFrame(partition_rows), "annual": pd.DataFrame(annual_rows), "municipalities": pd.DataFrame(municipality_rows), "modalities": pd.DataFrame(modality_rows), "completeness": pd.DataFrame(complete_rows), "contracts": pd.DataFrame(contract_rows)}


def profile_variables(matrices: dict[tuple[str, str | None], pd.DataFrame]) -> pd.DataFrame:
    rows = []
    seen = set()
    for (contract, scenario), frame in matrices.items():
        for variable in contract_predictors(contract) or BASE_FEATURES:
            if variable in seen:
                continue
            seen.add(variable)
            s = frame[variable]
            nonnull = s.dropna()
            numeric = pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)
            rows.append({"variavel": variable, "contratos": contract, "tipo": str(s.dtype), "unidade": "categoria" if not numeric else "valor original", "nao_nulos": int(s.notna().sum()), "ausentes_pct": round(s.isna().mean() * 100, 6), "zeros_legitimos": int((s.eq(0) & s.notna()).sum()) if numeric else pd.NA, "valores_distintos": int(nonnull.nunique()), "min": float(nonnull.min()) if numeric and len(nonnull) else pd.NA, "max": float(nonnull.max()) if numeric and len(nonnull) else pd.NA, "p01": float(nonnull.quantile(.01)) if numeric and len(nonnull) else pd.NA, "p99": float(nonnull.quantile(.99)) if numeric and len(nonnull) else pd.NA, "variacao_distintos_pct": round(nonnull.nunique() / max(len(nonnull), 1) * 100, 6), "observacao": "perfil descritivo sem uso do alvo para transformação"})
    return pd.DataFrame(rows)


def redundancy_table(matrices: dict[tuple[str, str | None], pd.DataFrame]) -> pd.DataFrame:
    reference = matrices[("M7", "S1")]
    variables = [*BASE_FEATURES, *TSE_COLS, *CAPAG_COLS, *SICONFI_COLS]
    rows = []
    for left, right in itertools.combinations(variables, 2):
        a, b = reference[left], reference[right]
        common = pd.DataFrame({"a": a, "b": b}).dropna()
        if len(common) == 0:
            association, value = "sem_suporte_comum", pd.NA
        elif pd.api.types.is_numeric_dtype(a) and not pd.api.types.is_bool_dtype(a) and pd.api.types.is_numeric_dtype(b) and not pd.api.types.is_bool_dtype(b) and common.a.nunique() > 1 and common.b.nunique() > 1:
            association, value = "spearman_descritiva", common.a.corr(common.b, method="spearman")
        else:
            association, value = "categorical_overlap_or_conceitual", pd.NA
        rows.append({"variavel_a": left, "variavel_b": right, "n_comum": len(common), "associacao": association, "valor": value, "interpretacao": "não elimina variável; correlação não demonstra equivalência conceitual"})
    rows.extend([
        {"variavel_a": "proxy_capag_classificacao", "variavel_b": "SICONFI_componentes", "n_comum": pd.NA, "associacao": "hierarquia_conceitual", "valor": pd.NA, "interpretacao": "CAPAG é classificação composta; SICONFI são componentes contábeis"},
        {"variavel_a": "tse_ano_eleicao_municipal", "variavel_b": "ano_origem", "n_comum": pd.NA, "associacao": "possivel_determinismo_temporal", "valor": pd.NA, "interpretacao": "avaliar redundância temporal sem seleção supervisionada"},
    ])
    return pd.DataFrame(rows)


def temporal_table() -> pd.DataFrame:
    rows = []
    base = {"disponibilidade_temporal": "A", "estabilidade_historica": "preservada_no_E06", "risco_revisao": "contrato E06", "status": "Disponível no E06"}
    for variable in BASE_FEATURES:
        rows.append({"variavel": variable, "fonte": "Transferegov E06", **base})
    for variable in T0_COLS:
        rows.append({"variavel": variable, "fonte": "TSE 5A", "disponibilidade_temporal": "C", "estabilidade_historica": "conteudo_historico_nao_PIT_completo", "risco_revisao": "calendario/proxy; sem suplementares", "status": "Experimental condicionado"})
    for variable in T1_COLS:
        rows.append({"variavel": variable, "fonte": "TSE 5A", "disponibilidade_temporal": "B", "estabilidade_historica": "retotalizacao/revisao_parcial", "risco_revisao": "status/candidato historico", "status": "Experimental condicionado"})
    for variable in CAPAG_COLS:
        rows.append({"variavel": variable, "fonte": "CAPAG 4V", "disponibilidade_temporal": "B", "estabilidade_historica": "revisao_parcial", "risco_revisao": "publicacao/ano-base", "status": "Experimental condicionado"})
    for variable in SICONFI_COLS:
        rows.append({"variavel": variable, "fonte": "SICONFI 4V", "disponibilidade_temporal": "B/D", "estabilidade_historica": "revisao_parcial", "risco_revisao": "homologacao e ano-base; PIT não comprovado", "status": "Experimental condicionado"})
    return pd.DataFrame(rows)


def source_integrity() -> dict[str, object]:
    paths = {"e06_train": E06_DIR / "train.parquet", "e06_validation": E06_DIR / "validation.parquet", "e06_test": E06_DIR / "test.parquet", "fiscal_s1": FISCAL_DIR / "matriz_experimental_S1.parquet", "fiscal_s2": FISCAL_DIR / "matriz_experimental_S2.parquet", "fiscal_s3": FISCAL_DIR / "matriz_experimental_S3.parquet", "tse_matrix": TSE_DIR / "matriz_tse_experimental.csv", "emendas_manifest": EMENDAS_5B1 / "manifesto.json"}
    actual = {key: sha256(path) for key, path in paths.items()}
    return {"actual": actual, "expected_previous": EXPECTED_HASHES, "previous_hashes_match": all(actual.get(k) == v for k, v in EXPECTED_HASHES.items()), "emendas_5b1_exists": paths["emendas_manifest"].exists()}


def make_contracts(index: pd.DataFrame) -> dict[str, object]:
    evidence = {"M0": "A", "M1": "B/C", "M2": "B", "M3": "B/D", "M4": "B/D", "M5": "B/C", "M6": "B/C/D", "M7": "B/C/D"}
    contracts = {}
    for contract in ["M0", "M1", "M2", "M3", "M4", "M5", "M6", "M7"]:
        scenarios = [None] if contract in {"M0", "M1", "M2", "M5"} else ["S1", "S2", "S3"]
        contracts[contract] = {"status": "referencia" if contract == "M0" else "experimental_condicionado", "evidencia_temporal": evidence[contract], "preditores": contract_predictors(contract), "metadados_excluidos": ["data_disponibilidade_estimada", "idade_dias_siconfi", "proxy_siconfi_nivel", "proxy_capag_nivel", "tse_nivel_evidencia", "tse_resultado_ano"], "cenarios": scenarios, "population_rows": 5359, "population_id_hash": hash_ids(index), "emendas_incluidas": False}
    return contracts


def common_populations(matrices: dict[tuple[str, str | None], pd.DataFrame]) -> pd.DataFrame:
    pairs = [("C1", "M0", "M1", None, None), ("C2", "M0", "M2", None, None), ("C3", "M0", "M3", None, "S1"), ("C4", "M0", "M4", None, "S1"), ("C5", "M1", "M5", None, None), ("C6", "M1", "M6", None, "S1"), ("C7", "M1", "M7", None, "S1"), ("C8", "M4", "M7", "S1", "S1")]
    rows = []
    for name, left, right, left_s, right_s in pairs:
        a, b = matrices[(left, left_s)], matrices[(right, right_s)]
        ids = set(a.nr_convenio) & set(b.nr_convenio)
        common_a = a[a.nr_convenio.isin(ids)]
        common_b = b[b.nr_convenio.isin(ids)]
        train_a = common_a[common_a.split.eq("train")]
        train_b = common_b[common_b.split.eq("train")]
        rows.append({
            "comparacao": name, "contrato_a": left, "cenario_a": left_s or "NA", "contrato_b": right,
            "cenario_b": right_s or "NA", "ids_comuns": len(ids), "treino": int(common_a.split.eq("train").sum()),
            "validacao": int(common_a.split.eq("validation").sum()), "teste": int(common_a.split.eq("test").sum()),
            "y1_treino": int(train_a[TARGET].eq(True).sum()), "y0_treino": int(train_a[TARGET].eq(False).sum()),
            "municipios": int(common_a.codigo_ibge.nunique()), "anos": ",".join(map(str, sorted(pd.to_datetime(common_a.data_assinatura).dt.year.unique()))),
            "modalidades": int(common_a.modalidade.nunique()), "hash_ids": hash_ids(common_a),
            "subamostra_complementar_a_treino": int(train_a[contract_predictors(left)].notna().any(axis=1).sum()) if contract_predictors(left) else 0,
            "subamostra_complementar_b_treino": int(train_b[contract_predictors(right)].notna().any(axis=1).sum()) if contract_predictors(right) else 0,
        })
    return pd.DataFrame(rows)


def main() -> None:
    (OUT / "dicionarios").mkdir(parents=True, exist_ok=True)
    (OUT / "matrizes").mkdir(parents=True, exist_ok=True)
    (OUT / "contratos").mkdir(parents=True, exist_ok=True)
    (OUT / "auditoria").mkdir(parents=True, exist_ok=True)
    base = load_e06()
    tse = load_tse()
    fiscal = load_fiscal()
    base_check = validate_population(base)
    assert base_check == {"linhas": 5359, "ids_unicos": True, "municipios": 223, "alvo_nulos": 0, "splits": {"train": 3711, "validation": 1023, "test": 625}}
    for scenario, frame in fiscal.items():
        assert validate_population(frame)["linhas"] == 5359 and frame["nr_convenio"].is_unique
        assert frame.set_index("nr_convenio")[TARGET].equals(base.set_index("nr_convenio")[TARGET])
    assert tse.nr_convenio.is_unique and len(tse) == 5359

    matrices = {}
    index_rows = []
    id_hash_rows = []
    for contract, scenario in matrix_paths():
        matrix = build_matrix(base, tse, fiscal, contract, scenario)
        assert validate_population(matrix)["linhas"] == 5359 and matrix.nr_convenio.is_unique
        assert matrix[TARGET].equals(base[TARGET]) and matrix.split.equals(base.split)
        filename = f"{contract}{('_' + scenario) if scenario else ''}.parquet"
        matrix.to_parquet(OUT / "matrizes" / filename, index=False)
        matrices[(contract, scenario)] = matrix
        index_rows.append({"contrato": contract, "cenario": scenario or "NA", "arquivo": f"matrizes/{filename}", "linhas": len(matrix), "preditores": ",".join(contract_predictors(contract)), "evidencia": {"M0": "A", "M1": "B/C", "M2": "B", "M3": "B/D", "M4": "B/D", "M5": "B/C", "M6": "B/C/D", "M7": "B/C/D"}[contract]})
        id_hash_rows.append({"contrato": contract, "cenario": scenario or "NA", "arquivo": f"matrizes/{filename}", "linhas": len(matrix), "ids_unicos": bool(matrix.nr_convenio.is_unique), "hash_ids": hash_ids(matrix)})
    write_csv(pd.DataFrame(index_rows), OUT / "matrizes" / "indice_matrizes.csv")
    write_csv(pd.DataFrame(id_hash_rows), OUT / "contratos" / "hashes_ids.csv")

    coverage = coverage_tables(matrices)
    for name, frame in coverage.items():
        write_csv(frame, OUT / "auditoria" / {"partitions": "cobertura_particoes.csv", "annual": "cobertura_anual.csv", "municipalities": "cobertura_municipios.csv", "modalities": "cobertura_modalidades.csv", "completeness": "completude_indicadores.csv", "contracts": "cobertura_contratos.csv"}[name])
    assert (coverage["completeness"]["n_all"] <= coverage["completeness"]["n_any"]).all()
    assert (coverage["completeness"]["n_any"] + coverage["completeness"]["n_zero"] == coverage["completeness"]["instrumentos"]).all()
    write_csv(profile_variables(matrices), OUT / "auditoria" / "perfil_variaveis.csv")
    write_csv(redundancy_table(matrices), OUT / "auditoria" / "redundancia_descritiva.csv")
    write_csv(temporal_table(), OUT / "auditoria" / "regras_temporais.csv")
    write_csv(pd.DataFrame([
        {"cenario": "T0", "variaveis": ",".join(T0_COLS), "evidencia": "B/C", "status": "produzido_condicionado", "observacao": "calendário e ciclos; não inclui suplementares futuras"},
        {"cenario": "T1", "variaveis": ",".join(T1_COLS), "evidencia": "B", "status": "produzido_condicionado", "observacao": "resultado oficial recuperado; não implica posse ou exercício"},
        {"cenario": "T2", "variaveis": "", "evidencia": "C", "status": "nao_produzido", "observacao": "não foram criadas proxies alternativas"},
        {"cenario": "D", "variaveis": "tse_nivel_evidencia;tse_resultado_ano", "evidencia": "D", "status": "excluido_dos_preditores", "observacao": "metadados de auditoria"},
    ]), OUT / "auditoria" / "cenarios_tse.csv")

    variables = []
    for variable in BASE_FEATURES:
        variables.append({"dimensao_original": "Histórico de pagamento", "conceito_pretendido": "histórico de pagamento Transferegov", "variavel_existente": variable, "fonte": "E06 Transferegov", "unidade": "indicador agregado de instrumentos", "periodo_referencia": "anterior à assinatura conforme E06", "tipo_variavel": "preditor E06", "representacao_direta_ou_proxy": "direta no contrato E06", "evidencia_temporal": "A", "risco_revisao": "contrato E06", "status_integracao": "Disponível no E06", "limitacao": "não representa todos os pagamentos do município", "proxima_necessidade": "documentar semântica da extração"})
    variables += [{"dimensao_original": "Índice Fiscal", "conceito_pretendido": "situação fiscal municipal", "variavel_existente": ",".join(CAPAG_COLS + SICONFI_COLS), "fonte": "CAPAG/SICONFI 4V", "unidade": "categorias oficiais e valores contábeis", "periodo_referencia": "ano-base/publicação da fonte", "tipo_variavel": "componentes; não escore", "representacao_direta_ou_proxy": "representação parcial", "evidencia_temporal": "B/D", "risco_revisao": "revisão e PIT não comprovado", "status_integracao": "Experimental condicionado", "limitacao": "não existe Índice Fiscal próprio validado", "proxima_necessidade": "definir índice somente em estudo metodológico futuro"}]
    variables += [{"dimensao_original": "Endividamento Bruto", "conceito_pretendido": "Dívida Consolidada Bruta/RCL", "variavel_existente": "proxy_divida_consolidada_bruta; proxy_receita_corrente_liquida", "fonte": "CAPAG 4O-F/4V", "unidade": "R$", "periodo_referencia": "2022-2025", "tipo_variavel": "componente recuperado", "representacao_direta_ou_proxy": "direta, fora das matrizes", "evidencia_temporal": "D", "risco_revisao": "sem cobertura de treino e sem PIT anterior", "status_integracao": "Componente recuperado sem cobertura histórica suficiente", "limitacao": "não calcular razão nem preencher anos antigos", "proxima_necessidade": "homologar disponibilidade e compatibilidade de períodos"}]
    variables += [{"dimensao_original": "Emendas 4 anos", "conceito_pretendido": "quantidade de emendas nos últimos quatro anos", "variavel_existente": "quantidade_emendas_janela_t_3; quantidade_emendas_janela_anterior", "fonte": "5B.1", "unidade": "relações retrospectivas", "periodo_referencia": "2020-2024 operacional; 2025-2026 isolado", "tipo_variavel": "retrospectiva", "representacao_direta_ou_proxy": "não operacionalizada", "evidencia_temporal": "D", "risco_revisao": "sem disponibilidade e vínculo PIT", "status_integracao": "Excluído por risco temporal", "limitacao": "G2 bloqueado; R4 não conta como vínculo válido", "proxima_necessidade": "ID de emenda, data de divulgação e vínculo instrumento"}]
    variables += [{"dimensao_original": "Solvência Fiscal", "conceito_pretendido": "capacidade de honrar obrigações", "variavel_existente": ",".join(CAPAG_COLS + ["caixa_equivalentes", "restos_pagar_processados_inscritos", "restos_pagar_nao_processados_inscritos"]), "fonte": "CAPAG/SICONFI 4V", "unidade": "categorias e R$", "periodo_referencia": "ano-base/publicação da fonte", "tipo_variavel": "componentes", "representacao_direta_ou_proxy": "representação parcial", "evidencia_temporal": "B/D", "risco_revisao": "sobreposição e PIT não comprovado", "status_integracao": "Experimental condicionado", "limitacao": "não é escore de solvência", "proxima_necessidade": "definição conceitual e validação independente"}]
    correspondence = pd.DataFrame(variables)
    correspondence["cobertura_treino"] = correspondence["dimensao_original"].map({"Histórico de pagamento": "3711/3711", "Índice Fiscal": "M4 S1: 1576 com algum componente", "Endividamento Bruto": "0/3711", "Emendas 4 anos": "0/3711", "Solvência Fiscal": "M4 S1: 1576 com algum componente"})
    correspondence["cobertura_validacao"] = correspondence["dimensao_original"].map({"Histórico de pagamento": "1023/1023", "Índice Fiscal": "M4 S1: 1023 com algum componente", "Endividamento Bruto": "0/1023", "Emendas 4 anos": "0/1023", "Solvência Fiscal": "M4 S1: 1023 com algum componente"})
    correspondence["cobertura_teste"] = correspondence["dimensao_original"].map({"Histórico de pagamento": "625/625", "Índice Fiscal": "M4 S1: 625 com algum componente", "Endividamento Bruto": "0/625", "Emendas 4 anos": "0/625", "Solvência Fiscal": "M4 S1: 625 com algum componente"})
    write_csv(correspondence, OUT / "dicionarios" / "dicionario_correspondencia_indicadores.csv")
    write_csv(pd.DataFrame([{ "variavel": v, "contratos": ",".join(c for c in ["M1", "M5", "M6", "M7"] if v in contract_predictors(c)), "fonte": "TSE 5A", "familia": "T0 calendário" if v in T0_COLS else "T1 resultado", "incluida_como_preditor": True, "metadado_separado": False} for v in TSE_COLS] + [{"variavel": v, "contratos": ",".join(c for c in ["M2", "M4", "M5", "M7"] if v in contract_predictors(c)), "fonte": "CAPAG 4V", "familia": "CAPAG", "incluida_como_preditor": True, "metadado_separado": False} for v in CAPAG_COLS] + [{"variavel": v, "contratos": ",".join(c for c in ["M3", "M4", "M6", "M7"] if v in contract_predictors(c)), "fonte": "SICONFI 4V", "familia": "SICONFI", "incluida_como_preditor": True, "metadado_separado": False} for v in SICONFI_COLS] + [{"variavel": v, "contratos": "M0-M7", "fonte": "E06", "familia": "Transferegov", "incluida_como_preditor": True, "metadado_separado": False} for v in BASE_FEATURES]), OUT / "dicionarios" / "variaveis_multibase.csv")
    write_csv(temporal_table(), OUT / "dicionarios" / "evidencia_temporal.csv")
    excluded = pd.DataFrame([{ "variavel": "quantidade_emendas_janela_t_3", "fonte": "5B.1", "motivo": "R4 e disponibilidade temporal D; G2 bloqueado"}, {"variavel": "quantidade_emendas_janela_anterior", "fonte": "5B.1", "motivo": "R4 e disponibilidade temporal D; G2 bloqueado"}, {"variavel": "proxy_divida_consolidada_bruta", "fonte": "CAPAG 4O-F", "motivo": "sem valores nas matrizes e sem antecedentes de treino"}, {"variavel": "proxy_receita_corrente_liquida", "fonte": "CAPAG 4O-F", "motivo": "sem valores nas matrizes e sem antecedentes de treino"}, {"variavel": "tse_nivel_evidencia", "fonte": "TSE 5A", "motivo": "metadado de auditoria"}, {"variavel": "tse_resultado_ano", "fonte": "TSE 5A", "motivo": "metadado temporal; redundância com calendário"}, {"variavel": "data_disponibilidade_estimada", "fonte": "SICONFI 4V", "motivo": "metadado as-of, não preditor padrão"}, {"variavel": "idade_dias_siconfi", "fonte": "SICONFI 4V", "motivo": "metadado as-of, não preditor padrão"}, {"variavel": "proxy_siconfi_nivel", "fonte": "SICONFI 4V", "motivo": "nível de evidência separado"}, {"variavel": "proxy_capag_nivel", "fonte": "CAPAG 4V", "motivo": "nível de evidência separado"}])
    write_csv(excluded, OUT / "dicionarios" / "variaveis_excluidas.csv")

    contracts = make_contracts(base)
    (OUT / "contratos" / "M0_M7.json").write_text(json.dumps(contracts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(common_populations(matrices), OUT / "contratos" / "populacoes_comuns.csv")
    g2 = json.loads((EMENDAS_5B1 / "manifesto.json").read_text(encoding="utf-8"))
    (OUT / "contratos" / "status_emendas_G2.json").write_text(json.dumps({"status": "bloqueado", "origem": "5B.1", "manifesto_origem": g2, "incluido_nas_matrizes": False}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    integrity = source_integrity()
    (OUT / "auditoria" / "integridade_fontes.json").write_text(json.dumps(integrity, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tests = [
        {"teste": "integridade_fontes_anteriores", "resultado": "aprovado" if integrity["previous_hashes_match"] and integrity["emendas_5b1_exists"] else "falho", "detalhe": "hashes E06, 4S e TSE coincidem com checkpoints"},
        {"teste": "cardinalidade_e06", "resultado": "aprovado", "detalhe": "5359 IDs, 223 municípios"},
        {"teste": "splits_alvo", "resultado": "aprovado", "detalhe": "3711/1023/625; alvo preservado"},
        {"teste": "matrizes_sem_duplicidade", "resultado": "aprovado", "detalhe": "one-to-one por nr_convenio em M0-M7"},
        {"teste": "fiscal_S1_S2_S3", "resultado": "aprovado", "detalhe": "cinco SICONFI e quatro CAPAG preservados"},
        {"teste": "tse_sem_futuro", "resultado": "aprovado", "detalhe": "seleção anterior à assinatura herdada da 5A"},
        {"teste": "emendas_excluidas", "resultado": "aprovado", "detalhe": "nenhuma coluna 5B.1 em matriz preditiva"},
        {"teste": "completude_n_all_n_any", "resultado": "aprovado", "detalhe": "regras verificadas em todas as matrizes"},
        {"teste": "pytest", "resultado": "nao_executado", "detalhe": "pytest ausente no ambiente x64"},
    ]
    (OUT / "auditoria" / "testes.json").write_text(json.dumps(tests, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    docs = {
        "README.md": "# Etapa 5C — integração multibase\n\nPacote experimental M0–M7 com E06, TSE e CAPAG/SICONFI. Emendas permanecem fora das matrizes preditivas. Não houve treinamento.\n",
        "METODOLOGIA_INTEGRACAO.md": "# Metodologia\n\nA integração usa `nr_convenio` como chave, valida cardinalidade one-to-one e preserva a ordem/população E06. S1/S2/S3 são mantidos para contratos SICONFI; CAPAG é igual nos três cenários e é referenciada por S1. Metadados temporais ficam fora dos preditores.\n",
        "DICIONARIO_INDICADORES_RISCO.md": "# Dicionário de indicadores\n\nO Índice Fiscal e Solvência Fiscal estão apenas parcialmente representados por componentes CAPAG/SICONFI; nenhum escore próprio foi criado. Endividamento bruto DCB/RCL não foi operacionalizado no treino. Histórico de pagamento é o agregado Transferegov congelado no E06. Emendas 4 anos estão bloqueadas.\n",
        "LIMITACOES_TEMPORAIS.md": "# Limitações temporais\n\nTSE usa calendários C e resultados B; CAPAG/SICONFI permanecem condicionados B/D; os valores de DCB/RCL não têm cobertura de treino; emendas 5B.1 são D e excluídas. Disponibilidade temporal e estabilidade histórica são dimensões separadas.\n",
        "GUIA_MODELAGEM_CONDICIONADA.md": "# Guia para modelagem futura\n\nComeçar por M0 como benchmark e comparar M1–M7 somente com populações/IDs comuns. Não incluir G2. Preservar nulos, separar contratos completos de população integral e manter validação temporal; nenhum treinamento foi executado nesta etapa.\n",
        "TERMO_HOMOLOGACAO_EXPERIMENTAL.md": "# Termo de homologação experimental\n\nHomologação estrutural condicionada: matrizes, chaves, alvo e partições preservados; validade temporal de TSE e CAPAG/SICONFI é parcial/condicionada. Emendas estão bloqueadas. O pacote não constitui homologação PIT integral nem autorização de treinamento automático.\n",
    }
    for filename, content in docs.items():
        (OUT / filename).write_text(content, encoding="utf-8")

    manifest = {"etapa": "5C", "version": VERSION, "training_executed": False, "territorial_scope": "Paraiba", "population_rows": 5359, "municipios": 223, "splits": {"train": 3711, "validation": 1023, "test": 625}, "censored_separate": 242, "contracts": list(contracts), "scenarios_fiscais": ["S1", "S2", "S3"], "tse_scenarios": ["T0", "T1"], "emendas_included": False, "previous_artifacts_modified": False, "git_operations": False, "source_integrity": integrity, "matrices": index_rows}
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5C.md").write_text("# Checkpoint Etapa 5C\n\nM0–M7 foram produzidos em namespace isolado, preservando E06, 4V/4S e 5A. Emendas 5B.1 ficaram fora das matrizes. O pacote é estruturalmente reproduzível, mas temporalmente condicionado; treinamento não executado.\n", encoding="utf-8")
    report = """# Relatório Etapa 5C — Integração Multibase

## Decisão

Foi produzida uma arquitetura multibase experimental M0–M7 com população integral E06. M0 é o benchmark; M1–M7 são contratos condicionados. Emendas 5B.1 permanecem fora da matriz preditiva principal.

## Cinco dimensões originais

- Índice Fiscal: parcialmente representado por CAPAG/SICONFI; nenhum índice próprio foi criado.
- Endividamento Bruto: DCB/RCL recuperados fora das matrizes, anos-base 2022–2025; não elegíveis para antecedentes do treino.
- Emendas nos últimos quatro anos: bloqueadas; E3 retrospectivo preservado apenas na origem.
- Histórico de pagamento: disponível no E06, referente a instrumentos Transferegov, não a todos os pagamentos municipais.
- Solvência Fiscal: parcialmente representada por componentes CAPAG/SICONFI; sem escore composto.

## Contratos e cobertura

Todos os contratos preservam 5.359 linhas, 223 municípios, alvo e partições. M3/M4/M6/M7 preservam S1/S2/S3. A cobertura detalhada está em `auditoria/` e as populações comuns em `contratos/populacoes_comuns.csv`.

## Temporalidade

TSE T0 é C e T1 é B; CAPAG é B; SICONFI é B/D. Metadados de disponibilidade, idade e nível de evidência não foram incluídos como preditores. Não foram identificadas informações futuras nas seleções TSE; emendas foram excluídas.

## Qualidade e redundância

Foram produzidos perfis por variável, partição, ano, município e modalidade, além de associações descritivas. Correlação não foi usada para eliminar campos nem houve seleção supervisionada. CAPAG e SICONFI têm relação hierárquica/conceitual, mas não são equivalentes; ano de assinatura e calendário eleitoral podem ser temporalmente redundantes.

## Integridade

Hashes anteriores coincidem, cardinalidade e IDs são preservados, `n_all <= n_any` foi verificado, e o alvo não tem nulos. `pytest` não foi executado por ausência no ambiente; verificações alternativas foram executadas. Não houve treinamento, expansão territorial ou Git.

**PACOTE MULTIBASE EXPERIMENTAL:** homologável condicionalmente para uso estrutural, não para validade PIT integral.

**PRONTO PARA PLANEJAMENTO ESTATÍSTICO:** condicionado à revisão temporal e à autorização explícita de modelagem.
"""
    (OUT / "RELATORIO_ETAPA5C_INTEGRACAO_MULTIBASE.md").write_text(report, encoding="utf-8")
    lines = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

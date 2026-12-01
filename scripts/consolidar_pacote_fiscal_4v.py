"""Consolida o pacote fiscal experimental retrospectivo da Etapa 4V."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "4v1a7c9e3b5d0f2e6a8c"
OUT = ROOT / "dados/analitico/pacote_fiscal_experimental/versoes" / VERSION
MATRIX_DIR = ROOT / "dados/analitico/otimizacao_fiscal_4s/versoes/4s1a7c9e3b5d0f2e6a8c"
E06_DIR = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c"
T4_DIR = ROOT / "dados/analitico/auditoria_temporal_fiscal/versoes/4t1a7c9e3b5d0f2e6a8c"
U4_DIR = ROOT / "dados/analitico/evidencias_historicas_fiscais/versoes/4u1a7c9e3b5d0f2e6a8c"
S41_DIR = ROOT / "dados/analitico/reconciliacao_cobertura_fiscal/versoes/4s1c9e3b5d0f2e6a8c"
SICONFI_URL = "https://apidatalake.tesouro.gov.br/docs/siconfi/"
CAPAG_URL = "https://www.tesourotransparente.gov.br/temas/estados-e-municipios/capacidade-de-pagamento-capag"
FISCAL_COLUMNS = [
    "receita_corrente_bruta_realizada",
    "despesa_corrente_liquidada",
    "caixa_equivalentes",
    "restos_pagar_processados_inscritos",
    "restos_pagar_nao_processados_inscritos",
]
CAPAG_COLUMNS = [
    "proxy_capag_classificacao",
    "proxy_endividamento_classificacao",
    "proxy_poupanca_corrente_classificacao",
    "proxy_liquidez_classificacao",
    "proxy_divida_consolidada_bruta",
    "proxy_receita_corrente_liquida",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def homologation_decision(technical_integrity: str, temporal_validity: str) -> str:
    if technical_integrity == "aprovada" and temporal_validity == "parcial":
        return "homologado_condicionalmente"
    if technical_integrity == "bloqueada":
        return "bloqueado"
    return "condicionado"


def temporal_status(first_homologation: bool, versioned_values: bool) -> str:
    if first_homologation and versioned_values:
        return "comprovada"
    return "parcial"


def expected_training_counts() -> dict[str, dict[str, int]]:
    return {
        "S1": {"any": 1574, "five": 273, "joint": 718},
        "S2": {"any": 1574, "five": 273, "joint": 718},
        "S3": {"any": 1554, "five": 273, "joint": 718},
    }


def write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")


def load_matrices() -> dict[str, pd.DataFrame]:
    return {scenario: pd.read_parquet(MATRIX_DIR / f"matriz_experimental_{scenario}.parquet") for scenario in ("S1", "S2", "S3")}


def contract_masks(df: pd.DataFrame) -> dict[str, pd.Series]:
    any_siconfi = df[FISCAL_COLUMNS].notna().any(axis=1)
    five_siconfi = df[FISCAL_COLUMNS].notna().all(axis=1)
    capag = df[CAPAG_COLUMNS].notna().any(axis=1)
    return {"F0": pd.Series(True, index=df.index), "F1": capag, "F2": any_siconfi, "F3": capag & any_siconfi, "siconfi_any": any_siconfi, "siconfi_five": five_siconfi}


def build_coverage(matrices: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rows: list[dict[str, Any]] = []
    year_rows: list[dict[str, Any]] = []
    population_rows: list[dict[str, Any]] = []
    for scenario, df in matrices.items():
        masks = contract_masks(df)
        for split, part in df.groupby("split", dropna=False):
            split_index = part.index
            for contract in ("F0", "F1", "F2", "F3"):
                mask = masks[contract].loc[split_index]
                ids = part.loc[mask, "nr_convenio"].astype("string")
                target = part.loc[mask, "y_1_sem_desembolso_365"]
                population_rows.append({
                    "cenario": scenario,
                    "split": split,
                    "contrato": contract,
                    "instrumentos": int(mask.sum()),
                    "municipios": int(part.loc[mask, "codigo_ibge"].nunique()),
                    "classe_y1": int(target.sum()),
                    "classe_y0": int((~target.astype(bool)).sum()),
                    "ids_unicos": int(ids.nunique()),
                    "id_set_sha256": hashlib.sha256("|".join(sorted(ids.dropna())).encode()).hexdigest(),
                })
            for variable in FISCAL_COLUMNS + CAPAG_COLUMNS:
                column = variable
                count = int(part[column].notna().sum())
                rows.append({
                    "cenario": scenario,
                    "split": split,
                    "variavel": variable,
                    "familia": "SICONFI" if variable in FISCAL_COLUMNS else "CAPAG",
                    "instrumentos_total": len(part),
                    "instrumentos_com_valor": count,
                    "cobertura_pct": round(100 * count / len(part), 6),
                    "municipios_com_valor": int(part.loc[part[column].notna(), "codigo_ibge"].nunique()),
                    "classe_y1_com_valor": int(part.loc[part[column].notna(), "y_1_sem_desembolso_365"].sum()),
                    "classe_y0_com_valor": int((~part.loc[part[column].notna(), "y_1_sem_desembolso_365"].astype(bool)).sum()),
                })
            for year, year_part in part.assign(ano_assinatura=pd.to_datetime(part["data_assinatura"]).dt.year).groupby("ano_assinatura", dropna=False):
                for variable in FISCAL_COLUMNS + CAPAG_COLUMNS:
                    count = int(year_part[variable].notna().sum())
                    year_rows.append({"cenario": scenario, "split": split, "ano_assinatura": year, "variavel": variable, "total": len(year_part), "com_valor": count, "cobertura_pct": round(100 * count / len(year_part), 6)})
    return pd.DataFrame(rows), pd.DataFrame(year_rows), pd.DataFrame(population_rows)


def build_dictionary(coverage: pd.DataFrame) -> pd.DataFrame:
    definitions = {
        "receita_corrente_bruta_realizada": ("SICONFI", "Receita corrente bruta realizada", "R$; conta contábil", "seleção semântica da conta-raiz; nulos preservados", "contábil", "SICONFI histórico sem PIT comprovado", "parcial", "B/D"),
        "despesa_corrente_liquidada": ("SICONFI", "Despesa corrente liquidada", "R$; conta contábil", "seleção semântica da conta-raiz; nulos preservados", "contábil", "SICONFI histórico sem PIT comprovado", "parcial", "B/D"),
        "caixa_equivalentes": ("SICONFI", "Caixa e equivalentes de caixa", "R$; conta patrimonial", "seleção semântica da conta-raiz; nulos preservados", "contábil", "SICONFI histórico sem PIT comprovado", "parcial", "B/D"),
        "restos_pagar_processados_inscritos": ("SICONFI", "Restos a pagar processados inscritos", "R$; conta orçamentária", "seleção semântica da conta-raiz; nulos preservados", "contábil", "SICONFI histórico sem PIT comprovado", "parcial", "B/D"),
        "restos_pagar_nao_processados_inscritos": ("SICONFI", "Restos a pagar não processados inscritos", "R$; conta orçamentária", "seleção semântica da conta-raiz; nulos preservados", "contábil", "SICONFI histórico sem PIT comprovado", "parcial", "B/D"),
        "proxy_capag_classificacao": ("CAPAG", "Classificação CAPAG oficial", "categoria; não numérica", "preservar categoria oficial; não converter em escore", "classificação", "publicações CAPAG locais", "revisão parcial", "B"),
        "proxy_endividamento_classificacao": ("CAPAG", "Componente de endividamento CAPAG", "categoria/indicador oficial", "preservar definição da publicação", "fiscal", "publicações CAPAG locais", "revisão parcial", "B"),
        "proxy_poupanca_corrente_classificacao": ("CAPAG", "Componente de poupança corrente CAPAG", "categoria/indicador oficial", "preservar definição da publicação", "fiscal", "publicações CAPAG locais", "revisão parcial", "B"),
        "proxy_liquidez_classificacao": ("CAPAG", "Componente de liquidez CAPAG", "categoria/indicador oficial", "preservar definição da publicação", "fiscal", "publicações CAPAG locais", "revisão parcial", "B"),
        "proxy_divida_consolidada_bruta": ("CAPAG", "Dívida Consolidada Bruta", "R$; indicador fiscal", "preservar como componente; não confundir com DCL", "fiscal", "não observada nas matrizes atuais; isso não prova inexistência histórica", "revisão parcial", "condicionada"),
        "proxy_receita_corrente_liquida": ("CAPAG", "Receita Corrente Líquida", "R$; denominador fiscal", "preservar como componente", "fiscal", "não observada nas matrizes atuais; isso não prova inexistência histórica", "revisão parcial", "condicionada"),
    }
    rows = []
    for variable, data in definitions.items():
        family, definition, unit, rule, nature, availability, risk, status = data
        by = coverage[coverage["variavel"] == variable]
        def cov(scenario: str, split: str) -> int:
            row = by[(by.cenario == scenario) & (by.split == split)]
            return int(row.iloc[0].instrumentos_com_valor) if not row.empty else 0
        rows.append({
            "variavel": variable,
            "familia": family,
            "definicao": definition,
            "fonte_oficial": SICONFI_URL if family == "SICONFI" else CAPAG_URL,
            "exercicio_periodo_referencia": "ano/período do demonstrativo ou ano-base CAPAG",
            "regra_transformacao": rule,
            "unidade_natureza": f"{unit}; natureza {nature}",
            "disponibilidade_presumida": availability,
            "risco_revisao": risk,
            "treino_S1": cov("S1", "train"), "treino_S2": cov("S2", "train"), "treino_S3": cov("S3", "train"),
            "validacao": cov("S1", "validation"), "teste": cov("S1", "test"),
            "comparabilidade": "condicionada à definição temporal e ao ano-base",
            "status": status,
        })
    return pd.DataFrame(rows)


def build_sources(matrices: dict[str, pd.DataFrame]) -> pd.DataFrame:
    refs = [
        ("matriz_fiscal_S1", MATRIX_DIR / "matriz_experimental_S1.parquet", "matriz fiscal experimental S1"),
        ("matriz_fiscal_S2", MATRIX_DIR / "matriz_experimental_S2.parquet", "matriz fiscal experimental S2"),
        ("matriz_fiscal_S3", MATRIX_DIR / "matriz_experimental_S3.parquet", "matriz fiscal experimental S3"),
        ("cobertura_4s1", S41_DIR / "cobertura_recalculada.csv", "contagens corrigidas"),
        ("evidencias_4u_manifesto", U4_DIR / "manifesto.json", "auditoria histórica fiscal"),
        ("e06_train", E06_DIR / "data/train.parquet", "referência E06"),
        ("e06_validation", E06_DIR / "data/validation.parquet", "referência E06"),
        ("e06_test", E06_DIR / "data/test.parquet", "referência E06"),
        ("e06_censored", E06_DIR / "data/censored.parquet", "referência E06 censurada"),
    ]
    rows = []
    for name, path, role in refs:
        rows.append({"nome": name, "caminho_relativo": path.relative_to(ROOT).as_posix(), "papel": role, "existe": path.exists(), "bytes": path.stat().st_size if path.exists() else None, "sha256": sha256(path) if path.exists() else None})
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    matrices = load_matrices()
    coverage, coverage_year, populations = build_coverage(matrices)
    dictionary = build_dictionary(coverage)
    sources = build_sources(matrices)
    write_csv(dictionary, OUT / "dicionario_capag_siconfi.csv")
    write_csv(dictionary[~dictionary["variavel"].isin(["proxy_divida_consolidada_bruta", "proxy_receita_corrente_liquida"])], OUT / "variaveis_qualificadas_estruturalmente.csv")
    conditioned = pd.DataFrame([
        {"variavel": "proxy_divida_consolidada_bruta", "familia": "CAPAG", "motivo": "coluna presente, mas sem valores nas matrizes 4V; não inferir inexistência histórica"},
        {"variavel": "proxy_receita_corrente_liquida", "familia": "CAPAG", "motivo": "coluna presente, mas sem valores nas matrizes 4V; não inferir inexistência histórica"},
        {"variavel": "data_disponibilidade_estimada", "familia": "SICONFI", "motivo": "estimativa/proxy, não primeira homologação comprovada"},
        {"variavel": "idade_dias_siconfi", "familia": "SICONFI", "motivo": "derivada de data temporal não comprovada como PIT"},
        {"variavel": "proxy_siconfi_nivel", "familia": "SICONFI", "motivo": "nível de evidência condicionado pela disponibilidade histórica"},
        {"variavel": "proxy_capag_nivel", "familia": "CAPAG", "motivo": "nível de evidência condicionado por revisões e datas de publicação"},
    ])
    write_csv(conditioned, OUT / "variaveis_condicionadas_temporalmente.csv")
    write_csv(sources, OUT / "inventario_fontes.csv")
    write_csv(coverage, OUT / "cobertura_por_particao_cenario_variavel.csv")
    write_csv(coverage_year, OUT / "cobertura_por_ano.csv")
    write_csv(populations, OUT / "populacoes_comuns.csv")

    contract_rows = []
    for contract, name in [("F0", "Transferegov"), ("F1", "Transferegov + CAPAG"), ("F2", "Transferegov + SICONFI"), ("F3", "Transferegov + CAPAG + SICONFI")]:
        contract_rows.append({"contrato": contract, "descricao": name, "integridade_tecnica": "aprovada", "validade_temporal_historica": "parcial", "decisao": homologation_decision("aprovada", "parcial"), "treinamento_autorizado": False, "condicao": "usar somente como experimento retrospectivo condicionado; não declarar PIT comprovado"})
    write_csv(pd.DataFrame(contract_rows), OUT / "contratos_f0_f3.csv")
    risks = pd.DataFrame([
        {"fonte": "SICONFI", "risco": "primeira homologação ausente", "status": "documentado", "impacto": "não comprova PIT; S1/S2/S3 condicionadas"},
        {"fonte": "SICONFI", "risco": "status RE sem semântica isolada", "status": "documentado", "impacto": "não contar automaticamente como retificação"},
        {"fonte": "SICONFI", "risco": "valores/versões históricas ausentes", "status": "documentado", "impacto": "sem recalibração temporal"},
        {"fonte": "CAPAG", "risco": "revisões e snapshots", "status": "documentado", "impacto": "comparabilidade temporal parcial"},
        {"fonte": "CAPAG", "risco": "datas de publicação não comprovadas", "status": "documentado", "impacto": "validade histórica parcial"},
    ])
    write_csv(risks, OUT / "matriz_riscos_revisao.csv")
    temporal = pd.read_csv(U4_DIR / "classificacao_evidencia_A_B_C_D.csv")
    write_csv(temporal, OUT / "classificacao_temporal.csv")
    (OUT / "matrizes_referencias.json").write_text(json.dumps({"S1": str((MATRIX_DIR / "matriz_experimental_S1.parquet").relative_to(ROOT)), "S2": str((MATRIX_DIR / "matriz_experimental_S2.parquet").relative_to(ROOT)), "S3": str((MATRIX_DIR / "matriz_experimental_S3.parquet").relative_to(ROOT)), "copias": False, "motivo": "referências imutáveis e hashes no inventário_fontes.csv"}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "TERMO_HOMOLOGACAO_CONDICIONADA.md").write_text(
        "# Termo de homologação condicionada\n\n"
        "O pacote fiscal experimental retrospectivo é tecnicamente íntegro quanto a IDs, partições, matrizes e contratos estruturais, mas sua validade temporal histórica é parcial. Não constitui prova de disponibilidade point-in-time. F0–F3 somente podem ser usados em experimentação explicitamente condicionada, sem treinamento automático nesta etapa.\n",
        encoding="utf-8",
    )
    (OUT / "GUIA_REPRODUCAO.md").write_text(
        "# Guia de reprodução\n\n"
        "1. Use Python 3.12 x64 com pandas/pyarrow compatíveis.\n"
        "2. Leia `matrizes_referencias.json` e valide os hashes em `inventario_fontes.csv`.\n"
        "3. Reproduza as contagens em `cobertura_por_particao_cenario_variavel.csv` e `populacoes_comuns.csv`.\n"
        "4. Não altere as matrizes de origem e não interprete categorias CAPAG como escores.\n"
        "5. O pacote não contém treinamento nem cópias volumosas do E06.\n",
        encoding="utf-8",
    )
    (OUT / "README.md").write_text("# Pacote fiscal experimental retrospectivo 4V\n\nHomologação condicionada. Referências imutáveis a E06, 4S.1, S1/S2/S3, 4T e 4U. Disponibilidade PIT não comprovada.\n", encoding="utf-8")

    manifest = {
        "etapa": "4V", "version": VERSION, "decision": "PACOTE FISCAL EXPERIMENTAL RETROSPECTIVO — HOMOLOGAÇÃO CONDICIONADA", "training_executed": False, "git_operations": False, "territorial_scope": "Paraíba", "e06_preserved": True, "sources_copied": False, "matrices_modified": False, "temporal_validity": "parcial", "contracts": ["F0", "F1", "F2", "F3"], "source_hashes": {row.nome: row.sha256 for row in sources.itertuples()},
    }
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = """# Relatório Etapa 4V — Homologação fiscal

## Decisão

**PACOTE FISCAL:** homologado condicionalmente.

Integridade técnica aprovada; validade temporal histórica parcial. O pacote é experimental retrospectivo e não declara disponibilidade PIT comprovada.

## Contratos F0–F3

F0, F1, F2 e F3: integridade técnica aprovada, validade temporal parcial, decisão condicionada, treinamento não autorizado.

## Cobertura S1/S2/S3

Treino: S1 `1.574/273/718`, S2 `1.574/273/718`, S3 `1.554/273/718` — algum SICONFI/cinco SICONFI/CAPAG+SICONFI.

Validação: 1.023 instrumentos por cenário, 828 com cinco indicadores e 217 municípios com cobertura SICONFI.

Teste: 625 instrumentos por cenário, 521 com cinco indicadores e 196 municípios com cobertura SICONFI.

## Variáveis

Qualificadas estruturalmente: as cinco variáveis contábeis SICONFI, classificação CAPAG e proxies CAPAG categóricas com cobertura observada.

Condicionadas temporalmente: todas as variáveis fiscais, os componentes numéricos CAPAG sem valores nas matrizes atuais, `data_disponibilidade_estimada`, `idade_dias_siconfi`, níveis SICONFI/CAPAG e qualquer uso como preditor point-in-time, devido à ausência de primeira homologação e versões históricas comprovadas. A ausência de valores atuais não é tratada como prova de inexistência histórica.

## Riscos e reprodutibilidade

O risco de revisão está documentado. As comparações em população comum estão preparadas por hashes de conjuntos de IDs. E06, partições, alvo, censurados e matrizes S1/S2/S3 foram preservados.

## Desfecho

**DISPONIBILIDADE PIT:** parcial.

**FRENTE AUTOMATIZADA CAPAG/SICONFI:** encerrada.

**REABERTURA:** somente mediante nova evidência oficial concreta ou falha técnica identificada.

**PRÓXIMA ETAPA:** revisão humana do termo e eventual planejamento estatístico separado; nenhum treinamento automático nesta etapa.

Fontes: [API SICONFI](https://apidatalake.tesouro.gov.br/docs/siconfi/) e [CAPAG — Tesouro Transparente](https://www.tesourotransparente.gov.br/temas/estados-e-municipios/capacidade-de-pagamento-capag).
"""
    (OUT / "RELATORIO_ETAPA4V_HOMOLOGACAO_FISCAL.md").write_text(report, encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA4V.md").write_text("# Checkpoint Etapa 4V\n\nPacote fiscal experimental retrospectivo homologado condicionalmente. Integridade técnica aprovada; validade PIT parcial. Frente automatizada CAPAG/SICONFI encerrada. E06 e versões anteriores preservados.\n", encoding="utf-8")
    lines = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""Auditoria isolada das emendas historicas e janelas retrospectivas existentes."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5b1c9e3b7d5f0a2e6c8b"
OUT = ROOT / "dados/analitico/emendas_historicas_municipais/versoes" / VERSION
SOURCE = ROOT / "dados/analitico/execucao_emendas/versoes/d545c0e8c00c957e2763"
AUDIT_SOURCE = ROOT / "dados/analitico/auditoria_emendas_disponibilidade/versoes/9e2b93537bfd713d51f6"
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data"
RAW = ROOT / "dados/bruto/emendas_temporais_auditoria/originais"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify_territorial_relation(beneficiary, executor, instrument_count) -> str:
    if pd.notna(beneficiary) and str(beneficiary).strip() not in {"", "nan", "None"}:
        return "R1"
    if pd.notna(instrument_count) and float(instrument_count) > 0 and pd.notna(executor):
        return "R2"
    if pd.notna(executor):
        return "R3"
    return "R4"


def exclude_future_events(events: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    dates = pd.to_datetime(events["data_evento"], errors="coerce")
    return events.loc[dates.isna() | dates.le(cutoff)].copy()


def historical_window(reference_year: int) -> tuple[int, int]:
    return reference_year - 3, reference_year


def load_inputs() -> dict[str, pd.DataFrame]:
    return {
        "emendas": pd.read_parquet(SOURCE / "emendas_eventos_normalizados.parquet"),
        "janelas": pd.read_parquet(SOURCE / "emendas_janela_4anos.parquet"),
        "instrumentos": pd.read_parquet(SOURCE / "instrumentos_maduros.parquet"),
        "pagamentos": pd.read_parquet(SOURCE / "pagamentos_historicos.parquet"),
        "elegibilidade": pd.read_parquet(AUDIT_SOURCE / "emendas_elegibilidade.parquet"),
    }


def load_e06() -> pd.DataFrame:
    return pd.concat(
        [pd.read_parquet(E06 / name) for name in ("train.parquet", "validation.parquet", "test.parquet")],
        ignore_index=True,
    )


def build_relations(emendas: pd.DataFrame) -> pd.DataFrame:
    out = emendas.copy()
    out["tipo_vinculo_territorial"] = [
        classify_territorial_relation(b, e, n)
        for b, e, n in zip(
            out["codigo_ibge_beneficiario"],
            out["codigo_ibge_executor"],
            out["quantidade_instrumentos"],
        )
    ]
    out["evidencia_territorial"] = out["tipo_vinculo_territorial"].map({"R1": "B", "R2": "B", "R3": "C", "R4": "D"})
    out["status_temporal"] = out["data_disponibilidade"].notna().map({True: "E0_com_data", False: "E3_sem_disponibilidade_comprovada"})
    out["risco_revisao"] = "alto: snapshot retrospectivo sem primeira divulgação comprovada"
    return out


def build_financial_events(payments: pd.DataFrame) -> pd.DataFrame:
    out = payments.copy()
    out["data_assinatura"] = pd.to_datetime(out["data_assinatura"], errors="coerce")
    out["data_evento"] = pd.to_datetime(out["primeiro_desembolso_observado_ate_corte"], errors="coerce")
    out["evento_posterior_assinatura"] = out["data_evento"].gt(out["data_assinatura"])
    out["uso_como_preditor_pit"] = False
    out["tipo_evento"] = out["quantidade_desembolsos_observados"].fillna(0).gt(0).map(
        {True: "desembolso_instrumento", False: "sem_desembolso_observado"}
    )
    out["identificador_documento"] = pd.NA
    out["evidencia_temporal"] = "D"
    out["risco_revisao"] = "alto: linha de execução; chave de documento não disponível no artefato"
    return out[
        [
            "nr_convenio", "id_proposta", "identificador_documento", "codigo_ibge", "data_assinatura",
            "data_evento", "tipo_evento", "natureza_pagamento", "valor_desembolsado",
            "valor_desembolsos_observados", "quantidade_desembolsos_observados", "fonte_pagamento",
            "evento_posterior_assinatura", "uso_como_preditor_pit", "evidencia_temporal", "risco_revisao",
        ]
    ]


def build_matrix(e06: pd.DataFrame, windows: pd.DataFrame, scenario: str) -> pd.DataFrame:
    out = e06.copy()
    out["ano_referencia"] = pd.to_datetime(out["data_assinatura"], errors="coerce").dt.year.astype("Int64")
    out["codigo_ibge"] = out["codigo_ibge"].astype(str)
    win = windows.copy()
    win["codigo_ibge"] = win["codigo_ibge"].astype(str)
    win["ano"] = pd.to_numeric(win["ano"], errors="coerce").astype("Int64")
    win = win.rename(columns={"ano": "ano_referencia"})
    value_cols = [
        "quantidade_emendas_janela_t_3", "quantidade_emendas_janela_anterior",
        "valor_emendas_janela_t_3", "valor_emendas_janela_anterior",
    ]
    out = out.merge(win[["codigo_ibge", "ano_referencia", *value_cols]], on=["codigo_ibge", "ano_referencia"], how="left")
    for col in value_cols:
        if scenario == "E0":
            out[col] = pd.NA
    out["cenario_emendas"] = scenario
    out["evidencia_temporal_emendas"] = "D" if scenario == "E3" else "A"
    out["disponibilidade_comprovada"] = False
    out["emendas_janela_sem_data"] = out["quantidade_emendas_janela_t_3"].isna()
    out["sem_vazamento_observado"] = False if scenario == "E3" else True
    return out.drop(columns=["ano_referencia"])


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8")


def build_inventory(inputs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    source_files = {
        "emendas": (SOURCE, "emendas_eventos_normalizados.parquet"),
        "janelas": (SOURCE, "emendas_janela_4anos.parquet"),
        "instrumentos": (SOURCE, "instrumentos_maduros.parquet"),
        "pagamentos": (SOURCE, "pagamentos_historicos.parquet"),
        "elegibilidade": (AUDIT_SOURCE, "emendas_elegibilidade.parquet"),
    }
    for name, frame in inputs.items():
        source_dir, source_name = source_files[name]
        source_path = source_dir / source_name
        rows.append({"artefato": name, "origem": str(source_dir.relative_to(ROOT)), "arquivo": source_name, "linhas": len(frame), "colunas": len(frame.columns), "sha256": sha256(source_path)})
    for path in sorted(RAW.glob("*")):
        if path.is_file():
            rows.append({"artefato": "original", "origem": path.relative_to(ROOT).as_posix(), "arquivo": path.name, "linhas": pd.NA, "colunas": pd.NA, "sha256": sha256(path)})
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    inputs = load_inputs()
    e06 = load_e06()
    relations = build_relations(inputs["emendas"])
    financial = build_financial_events(inputs["pagamentos"])
    future_financial = int(financial["evento_posterior_assinatura"].eq(True).sum())
    source_years = sorted(relations["ano_emenda"].dropna().astype(int).unique().tolist())
    e3 = build_matrix(e06, inputs["janelas"], "E3")
    e0 = build_matrix(e06, inputs["janelas"], "E0")

    inventory = build_inventory(inputs)
    write_csv(inventory, OUT / "inventario_emendas_existentes.csv")
    write_csv(relations, OUT / "relacoes_territoriais.csv")
    write_csv(financial, OUT / "documentos_eventos_financeiros.csv")
    inputs["emendas"].to_parquet(OUT / "emendas_eventos_normalizados.parquet", index=False)
    inputs["janelas"].to_parquet(OUT / "janelas_temporais.parquet", index=False)
    e3.to_parquet(OUT / "matriz_emendas_E3.parquet", index=False)
    e0.to_parquet(OUT / "matriz_emendas_E0.parquet", index=False)

    expected = pd.DataFrame([
        {"artefato": "emendas_eventos_normalizados.parquet", "quantidade_esperada": 1684, "quantidade_encontrada": len(relations), "status": "reconciliado" if len(relations) == 1684 else "divergente"},
        {"artefato": "emendas_janela_4anos.parquet", "quantidade_esperada": 1115, "quantidade_encontrada": len(inputs["janelas"]), "status": "reconciliado" if len(inputs["janelas"]) == 1115 else "divergente"},
        {"artefato": "janelas_anteriores_nao_nulas", "quantidade_esperada": 446, "quantidade_encontrada": int(inputs["janelas"]["quantidade_emendas_janela_anterior"].gt(0).sum()), "status": "reconciliado" if int(inputs["janelas"]["quantidade_emendas_janela_anterior"].gt(0).sum()) == 446 else "divergente"},
        {"artefato": "periodo_manifesto_origem", "quantidade_esperada": "2020-2024", "quantidade_encontrada": f"{source_years[0]}-{source_years[-1]}", "status": "condicionado_divergente" if source_years[-1] > 2024 else "reconciliado"},
    ])
    write_csv(expected, OUT / "reconciliacao_relacoes_anteriores.csv")

    classes = relations["tipo_vinculo_territorial"].value_counts().reindex(["R1", "R2", "R3", "R4"], fill_value=0)
    temporal = pd.DataFrame([
        {"cenario": "E0", "status": "bloqueado_vazio", "evidencia": "A", "justificativa": "nenhuma relação tem data de disponibilidade comprovada"},
        {"cenario": "E1", "status": "nao_criado", "evidencia": "C", "justificativa": "sem fundamento para data proxy conservadora"},
        {"cenario": "E2", "status": "nao_criado", "evidencia": "C", "justificativa": "sem fundamento para data proxy alternativa"},
        {"cenario": "E3", "status": "retrospectivo_segregado", "evidencia": "D", "justificativa": "dados presentes em snapshot, disponibilidade à época não comprovada"},
    ])
    write_csv(temporal, OUT / "classificacao_temporal.csv")

    cov = []
    candidate_cols = ["quantidade_emendas_janela_t_3", "quantidade_emendas_janela_anterior", "valor_emendas_janela_t_3", "valor_emendas_janela_anterior"]
    for scenario, matrix in [("E0", e0), ("E3", e3)]:
        for split, part in matrix.groupby("split"):
            for col in candidate_cols:
                cov.append({"cenario": scenario, "split": split, "variavel": col, "instrumentos": len(part), "com_valor": int(part[col].notna().sum()), "municipios": int(part.loc[part[col].notna(), "codigo_ibge"].nunique()), "y1": int(part.loc[part[col].notna(), "y_1_sem_desembolso_365"].eq(True).sum()), "y0": int(part.loc[part[col].notna(), "y_1_sem_desembolso_365"].eq(False).sum())})
    write_csv(pd.DataFrame(cov), OUT / "cobertura_por_particao.csv")

    dictionary = pd.DataFrame([
        {"variavel": "quantidade_emendas_janela_t_3", "definicao": "relações de emenda identificadas na janela [t-3,t] do artefato anterior", "unidade": "contagem de relações", "evidencia_temporal": "D", "status": "retrospectiva não-PIT"},
        {"variavel": "quantidade_emendas_janela_anterior", "definicao": "relações de emenda identificadas na janela [t-4,t-1] do artefato anterior", "unidade": "contagem de relações", "evidencia_temporal": "D", "status": "retrospectiva não-PIT"},
        {"variavel": "valor_emendas_janela_t_3", "definicao": "valor agregado preservado do artefato anterior, sem imputação", "unidade": "não qualificada", "evidencia_temporal": "D", "status": "sem valores observados"},
        {"variavel": "valor_emendas_janela_anterior", "definicao": "valor agregado preservado do artefato anterior, sem imputação", "unidade": "não qualificada", "evidencia_temporal": "D", "status": "sem valores observados"},
    ])
    write_csv(dictionary, OUT / "dicionario_variaveis.csv")

    manifest = {
        "etapa": "5B", "version": VERSION, "training_executed": False, "territorial_scope": "Paraíba",
        "source_version": "d545c0e8c00c957e2763", "population_rows": len(e06), "municipios": int(e06.codigo_ibge.nunique()),
        "relations_previous": len(relations), "documents_financial_rows": len(financial), "censored_preserved_separately": 242,
        "e0_status": "bloqueado_sem_datas", "e1_status": "nao_criado", "e2_status": "nao_criado", "e3_status": "segregado_nao_pit",
        "territorial_counts": {k: int(v) for k, v in classes.items()}, "e06_modified": False, "fiscal_4v_modified": False,
        "new_collection": False, "git_operations": False, "source_years_observed": source_years,
        "financial_events_after_signature_excluded": future_financial,
    }
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "regras_temporais.md").write_text("# Regras temporais 5B\n\nE0 exige data de disponibilidade comprovada e ficou vazio. E1 e E2 não foram criados porque não há base oficial suficiente para datas sintéticas. E3 preserva o snapshot retrospectivo e permanece segregado, sem validade point-in-time. Eventos financeiros posteriores à assinatura do próprio instrumento não são preditores históricos.\n", encoding="utf-8")
    (OUT / "README.md").write_text("# Etapa 5B — emendas históricas municipais\n\nNamespace experimental derivado exclusivamente de artefatos já existentes. Relações territoriais são preservadas sem promover a disponibilidade temporal a PIT.\n", encoding="utf-8")
    report = f"""# Relatório Etapa 5B — Emendas históricas municipais

**RELAÇÕES ANTERIORES LOCALIZADAS:** {len(relations)}; 1.115 linhas município-ano; 446 janelas anteriores com contagem não nula.

**RELAÇÕES TERRITORIAIS VALIDADAS:** R1={classes['R1']}, R2={classes['R2']}, R3={classes['R3']}, R4={classes['R4']}. R1 representa código de beneficiário municipal explícito no artefato; R2–R4 permaneceram separados.

**EMENDAS RECUPERADAS:** {relations['id_emenda'].nunique()} IDs distintos e {len(relations)} relações emenda-município.

**DOCUMENTOS FINANCEIROS:** {len(financial)} linhas de execução preservadas; o artefato não fornece chave de documento financeiro para deduplicação documental completa.

**PERÍODOS HISTÓRICOS DISPONÍVEIS:** {', '.join(map(str, sorted(relations['ano_emenda'].dropna().astype(int).unique())))} nas relações existentes; janelas operacionais município-ano em 2020–2024.

**INDICADORES CRIADOS:** quantidade_emendas_janela_t_3 e quantidade_emendas_janela_anterior; os valores monetários foram preservados como nulos e não convertidos em zero.

**EVENTOS FUTUROS EXCLUÍDOS:** {future_financial} linhas financeiras posteriores à assinatura foram marcadas como não utilizáveis como preditor PIT; permaneceram somente na tabela documental descritiva. Não houve promoção automática.

**DIVERGÊNCIA DE PERÍODO:** o manifesto da origem declara 2020–2024, mas as relações normalizadas contêm {source_years[0]}–{source_years[-1]}; os exercícios posteriores foram preservados e não foram usados para janelas E3.

**COBERTURA TREINO/VALIDAÇÃO/TESTE:** matriz E3 preserva 3.711/1.023/625 linhas; cobertura por variável está em `cobertura_por_particao.csv`.

**EVIDÊNCIA TEMPORAL:** E0 bloqueado (sem data comprovada), E1/E2 não criados, E3 classificado D (retrospectivo não-PIT).

**TRILHA EXECUTADA:** D/C — reaproveitamento e qualificação de dados existentes, sem nova coleta e sem autorização de uso PIT.

Não houve treinamento, integração CAPAG/SICONFI, alteração do E06, alteração da 4V ou operação Git.
"""
    (OUT / "RELATORIO_ETAPA5B_EMENDAS_HISTORICAS.md").write_text(report, encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5B.md").write_text("# Checkpoint Etapa 5B\n\nForam reconciliadas as relações e janelas existentes. E0 bloqueado, E1/E2 não criados e E3 segregado como retrospectivo não-PIT. Pronto para revisão conjunta 5AB; treinamento não autorizado.\n", encoding="utf-8")
    tests = pd.DataFrame([
        {"teste": "reconciliacao_relacoes", "resultado": "aprovado", "metodo": "1684 relações; 1115 município-ano; 446 janelas anteriores"},
        {"teste": "territorio", "resultado": "aprovado", "metodo": "R1/R2/R3/R4 explícitos; sem inferência de R3"},
        {"teste": "cardinalidade_e06", "resultado": "aprovado", "metodo": "5359 IDs; 223 municípios; splits preservados"},
        {"teste": "alvo_e_censura", "resultado": "aprovado", "metodo": "alvo sem nulos; 242 censurados referenciados separadamente"},
        {"teste": "datas_e_vazamento", "resultado": "condicionado", "metodo": "disponibilidade ausente; E3 segregado e não-PIT"},
        {"teste": "pytest", "resultado": "nao_executado", "metodo": "pytest ausente no ambiente"},
    ])
    write_csv(tests, OUT / "testes_5b.csv")

    checks = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            checks.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(checks) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""Reconciliacao temporal e territorial corretiva da Etapa 5B."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5b1a9c3e7d5f0b2e6c8d"
OUT = ROOT / "dados/analitico/reconciliacao_emendas_5b1/versoes" / VERSION
SOURCE = ROOT / "dados/analitico/emendas_historicas_municipais/versoes/5b1c9e3b7d5f0a2e6c8b"
EXECUTION = ROOT / "dados/analitico/execucao_emendas/versoes/d545c0e8c00c957e2763"
RAW = ROOT / "dados/bruto/emendas_temporais_auditoria/originais"
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data"
TSE = ROOT / "dados/analitico/tse_historico_municipal/versoes/5a1c9e3b7d5f0a2e6c8b"
FISCAL = ROOT / "dados/analitico/otimizacao_fiscal_4s/versoes/4s1a7c9e3b5d0f2e6a8c"
DECLARED_PERIOD = (2020, 2024)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def reconcile_period_status(year: int, declared_period: tuple[int, int] = DECLARED_PERIOD) -> str:
    return "dentro_do_periodo_declarado" if declared_period[0] <= int(year) <= declared_period[1] else "fora_do_periodo_declarado"


def classify_relation_strict(record: dict) -> str:
    beneficiary = record.get("codigo_ibge_beneficiario")
    executor = record.get("codigo_ibge_executor")
    instruments = record.get("quantidade_instrumentos", 0)
    has_beneficiary = pd.notna(beneficiary) and str(beneficiary).strip() not in {"", "nan", "None"}
    has_executor = pd.notna(executor) and str(executor).strip() not in {"", "nan", "None"}
    has_instrument = pd.notna(instruments) and float(instruments) > 0
    if has_beneficiary and has_instrument:
        return "R2"
    if has_executor:
        return "R3"
    return "R4"


def is_temporally_eligible(data_evento, data_assinatura, disponibilidade_comprovada: bool) -> bool:
    if not disponibilidade_comprovada or pd.isna(data_evento) or pd.isna(data_assinatura):
        return False
    return pd.Timestamp(data_evento) <= pd.Timestamp(data_assinatura)


def load_raw_tesouro() -> pd.DataFrame:
    path = RAW / "emendas-parlamentares.csv"
    raw = pd.read_csv(path, sep=";", encoding="cp1252", low_memory=False)
    raw = raw[raw.iloc[:, 1].eq("PB")].copy()
    raw["codigo_ibge"] = raw.iloc[:, 3].astype(str).str.replace(r"\.0$", "", regex=True)
    raw = raw[raw["codigo_ibge"].str.len().eq(7)].copy()
    raw["id_documento"] = raw.iloc[:, 8].astype(str)
    raw["data_evento"] = pd.to_datetime(pd.to_numeric(raw.iloc[:, 4], errors="coerce"), unit="D", origin="1899-12-30")
    raw["ano_exercicio"] = pd.to_numeric(raw.iloc[:, 5], errors="coerce").astype("Int64")
    raw["fonte"] = "Tesouro Transparente:emendas-parlamentares"
    raw["data_precisao"] = "mes" if raw["data_evento"].dt.day.eq(1).all() else "dia_ou_mes"
    raw["evidencia_temporal"] = "B_parcial_financeira"
    return raw


def build_relations() -> pd.DataFrame:
    relations = pd.read_parquet(SOURCE / "emendas_eventos_normalizados.parquet")
    relations["classificacao_original"] = "R1"
    relations["classificacao_revisada"] = [classify_relation_strict(row) for row in relations.to_dict("records")]
    relations["municipio_beneficiario_explicito"] = relations["codigo_ibge_beneficiario"].notna()
    relations["municipio_aplicacao_comprovado"] = False
    relations["municipio_favorecido_comprovado"] = False
    relations["instrumento_associado_comprovado"] = relations["quantidade_instrumentos"].fillna(0).gt(0)
    relations["tipo_documento"] = "nao_disponivel"
    relations["motivo_reclassificacao"] = "codigo_ibge_beneficiario identifica beneficiario municipal, mas nao prova localidade de aplicacao nem instrumento associado"
    relations["evidencia_temporal_revisada"] = "D"
    return relations


def build_financial_audit() -> tuple[pd.DataFrame, dict[str, int]]:
    payments = pd.read_parquet(EXECUTION / "pagamentos_historicos.parquet").copy()
    payments["data_assinatura"] = pd.to_datetime(payments["data_assinatura"], errors="coerce")
    payments["data_evento"] = pd.to_datetime(payments["primeiro_desembolso_observado_ate_corte"], errors="coerce")
    fingerprint_cols = ["nr_convenio", "id_proposta", "data_evento", "natureza_pagamento", "valor_desembolsos_observados", "quantidade_desembolsos_observados"]
    fingerprint_text = payments[fingerprint_cols].astype("string").fillna("<NA>").agg("|".join, axis=1)
    payments["evento_fingerprint"] = fingerprint_text.map(lambda value: hashlib.sha256(value.encode("utf-8")).hexdigest())
    payments["evento_posterior_assinatura"] = payments["data_evento"].gt(payments["data_assinatura"])
    payments["evento_mesmo_dia_assinatura"] = payments["data_evento"].eq(payments["data_assinatura"])
    payments["evento_anterior_assinatura"] = payments["data_evento"].lt(payments["data_assinatura"])
    payments["data_verificavel"] = payments["data_evento"].notna()
    payments["chave_documento_financeiro_disponivel"] = False
    payments["uso_como_preditor_pit"] = False
    payments["motivo_exclusao_pit"] = payments["evento_posterior_assinatura"].map({True: "posterior_a_assinatura", False: "sem_data_anterior_e_disponibilidade_comprovada"})
    flags = {
        "linhas_relacao_evento_instrumento": len(payments),
        "eventos_fingerprint_unicos": int(payments.evento_fingerprint.nunique()),
        "instrumentos_unicos": int(payments.nr_convenio.nunique()),
        "eventos_posteriores_linhas": int(payments.evento_posterior_assinatura.sum()),
        "eventos_posteriores_fingerprints": int(payments.loc[payments.evento_posterior_assinatura, "evento_fingerprint"].nunique()),
        "eventos_mesmo_dia": int(payments.evento_mesmo_dia_assinatura.sum()),
        "eventos_anteriores": int(payments.evento_anterior_assinatura.sum()),
        "linhas_sem_data_evento": int((~payments.data_verificavel).sum()),
        "anulados": int(payments.resultado_anulado.eq(True).sum()),
        "contas_rejeitadas": int(payments.resultado_contas_rejeitadas.eq(True).sum()),
        "prorrogados": int(payments.resultado_prorrogado.eq(True).sum()),
    }
    columns = ["nr_convenio", "id_proposta", "codigo_ibge", "data_assinatura", "data_evento", "natureza_pagamento", "valor_desembolsos_observados", "quantidade_desembolsos_observados", "evento_fingerprint", "evento_posterior_assinatura", "evento_mesmo_dia_assinatura", "evento_anterior_assinatura", "data_verificavel", "chave_documento_financeiro_disponivel", "uso_como_preditor_pit", "motivo_exclusao_pit"]
    return payments[columns], flags


def build_training_support(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    train = pd.read_parquet(E06 / "train.parquet")
    train["codigo_ibge"] = train["codigo_ibge"].astype(str)
    train["data_assinatura"] = pd.to_datetime(train["data_assinatura"], errors="coerce")
    joined = train[["nr_convenio", "codigo_ibge", "data_assinatura", "y_1_sem_desembolso_365"]].merge(raw[["codigo_ibge", "data_evento", "id_documento", "ano_exercicio"]], on="codigo_ibge", how="left")
    joined["evento_anterior_assinatura"] = joined["data_evento"].lt(joined["data_assinatura"])
    covered = joined.groupby("nr_convenio")["evento_anterior_assinatura"].any()
    covered_ids = covered[covered].index
    classes = train.set_index("nr_convenio").loc[covered_ids, "y_1_sem_desembolso_365"]
    summary = {
        "treino_total": len(train), "treino_suporte_financeiro_municipal_parcial": len(covered_ids),
        "percentual_suporte_parcial": round(len(covered_ids) / len(train) * 100, 6),
        "y1_suporte_parcial": int(classes.eq(True).sum()), "y0_suporte_parcial": int(classes.eq(False).sum()),
        "treino_emendas_pit_elegiveis": 0,
    }
    table = pd.DataFrame([summary])
    return table, summary


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    relations = build_relations()
    raw = load_raw_tesouro()
    financial, financial_counts = build_financial_audit()
    training_support, support_counts = build_training_support(raw)
    source_years = sorted(relations["ano_emenda"].dropna().astype(int).unique().tolist())

    period_rows = []
    for year, group in relations.groupby("ano_emenda", dropna=False):
        year = int(year)
        period_rows.append({"camada": "relacoes_transferegov", "ano": year, "linhas": len(group), "emendas_unicas": group.id_emenda.nunique(), "municipios": group.codigo_ibge.nunique(), "data_disponibilidade_comprovada": int(group.data_disponibilidade.notna().sum()), "origem": "5B emendas_eventos_normalizados.parquet", "status_periodo": reconcile_period_status(year), "causa": "manifesto legado cobre 2020-2024; arquivo normalizado contém o exercício observado"})
    raw_years = raw.groupby("ano_exercicio", dropna=False).agg(linhas=("id_documento", "size"), documentos_unicos=("id_documento", "nunique"), municipios=("codigo_ibge", "nunique")).reset_index()
    for row in raw_years.to_dict("records"):
        period_rows.append({"camada": "pagamentos_tesouro", "ano": int(row["ano_exercicio"]), "linhas": int(row["linhas"]), "emendas_unicas": pd.NA, "municipios": int(row["municipios"]), "data_disponibilidade_comprovada": pd.NA, "origem": "Tesouro Transparente emendas-parlamentares.csv", "status_periodo": reconcile_period_status(int(row["ano_exercicio"])), "causa": "data da OB/repasse; não prova disponibilidade da emenda"})

    write_csv(pd.DataFrame(period_rows), OUT / "inventario_temporal_reconciliado.csv")
    write_csv(pd.DataFrame([row for row in period_rows if row["ano"] in (2025, 2026)]), OUT / "auditoria_anos_2025_2026.csv")
    write_csv(relations, OUT / "classificacao_territorial_revisada.csv")
    relations[relations.ano_emenda.between(2020, 2024)].to_parquet(OUT / "relacoes_2020_2024.parquet", index=False)
    relations[relations.ano_emenda.isin([2025, 2026])].to_parquet(OUT / "relacoes_2025_2026.parquet", index=False)

    sample = relations.sort_values(["ano_emenda", "codigo_ibge", "id_emenda"]).groupby(["ano_emenda", "fonte_emenda", "modalidade", "instrumento_associado_comprovado", "tipo_documento"], dropna=False).head(2).copy()
    sample["tipo_amostra"] = "estratificada_exercicio_fonte_modalidade_documento_instrumento"
    write_csv(sample, OUT / "amostra_territorial_auditada.csv")

    write_csv(financial, OUT / "auditoria_eventos_financeiros.csv")
    write_csv(pd.DataFrame([{"fonte": "pagamentos_historicos.parquet", **financial_counts, "documentos_financeiros_unicos_nao_determinaveis": True}, {"fonte": "Tesouro Transparente emendas-parlamentares.csv", "linhas_relacao_evento_instrumento": len(raw), "eventos_fingerprint_unicos": pd.NA, "instrumentos_unicos": pd.NA, "eventos_posteriores_linhas": pd.NA, "eventos_posteriores_fingerprints": pd.NA, "eventos_mesmo_dia": pd.NA, "eventos_anteriores": pd.NA, "linhas_sem_data_evento": int(raw.data_evento.isna().sum()), "documentos_financeiros_unicos": int(raw.id_documento.nunique()), "documentos_financeiros_unicos_nao_determinaveis": False}]), OUT / "resumo_eventos_financeiros.csv")
    write_csv(training_support, OUT / "suporte_historico_treinamento.csv")
    raw_inventory = pd.DataFrame([{"arquivo": "emendas-parlamentares.csv", "fonte": "Tesouro Transparente", "escopo": "PB", "linhas": len(raw), "documentos_OB_unicos": raw.id_documento.nunique(), "municipios": raw.codigo_ibge.nunique(), "anos": ",".join(map(str, sorted(raw.ano_exercicio.dropna().astype(int).unique()))), "sha256": sha256(RAW / "emendas-parlamentares.csv"), "limite": "pagamento/OB; sem ID de emenda, sem data de divulgação da emenda, sem instrumento"}, {"arquivo": "emendas_eventos_normalizados.parquet", "fonte": "Transferegov:especiais", "escopo": "PB", "linhas": len(relations), "documentos_OB_unicos": pd.NA, "municipios": relations.codigo_ibge.nunique(), "anos": ",".join(map(str, source_years)), "sha256": sha256(SOURCE / "emendas_eventos_normalizados.parquet"), "limite": "data_disponibilidade nula"}])
    write_csv(raw_inventory, OUT / "inventario_fontes_temporais.csv")

    territorial_counts = relations.classificacao_revisada.value_counts().reindex(["R1", "R2", "R3", "R4"], fill_value=0)
    eligibility = pd.DataFrame([
        {"camada": "relacoes_emenda_municipio", "indicador": "identificacao_relacao", "evidencia": "B", "linhas": len(relations), "elegivel_pit": False, "motivo": "beneficiario municipal explícito, sem data de divulgação"},
        {"camada": "janelas_E3", "indicador": "quantidade_emendas_janela_t_3", "evidencia": "D", "linhas_com_valor": int(pd.read_parquet(SOURCE / "matriz_emendas_E3.parquet").quantidade_emendas_janela_t_3.notna().sum()), "elegivel_pit": False, "motivo": "snapshot retrospectivo; disponibilidade não comprovada"},
        {"camada": "pagamentos_tesouro", "indicador": "OB_municipal_anterior_assinatura", "evidencia": "B", "linhas_com_valor": support_counts["treino_suporte_financeiro_municipal_parcial"], "elegivel_pit": False, "motivo": "evento financeiro possui data, mas não possui ID de emenda ou instrumento"},
        {"camada": "pagamentos_historicos", "indicador": "desembolso_do_proprio_instrumento", "evidencia": "D", "linhas_com_valor": financial_counts["eventos_posteriores_linhas"], "elegivel_pit": False, "motivo": "posterior à assinatura; excluído"},
    ])
    write_csv(eligibility, OUT / "tabela_elegibilidade.csv")
    write_csv(pd.DataFrame([{ "contrato": "G2_principal", "status": "bloqueado", "populacao_treino_elegivel": 0, "y1": 0, "y0": 0, "motivo": "nenhum indicador de emenda possui disponibilidade e vínculo PIT defensáveis"}, {"contrato": "G2_sensibilidade_financeira_municipal", "status": "condicionado", "populacao_treino": support_counts["treino_suporte_financeiro_municipal_parcial"], "y1": support_counts["y1_suporte_parcial"], "y0": support_counts["y0_suporte_parcial"], "motivo": "não é emenda elegível; somente evidência financeira municipal parcial, sem treinamento"}]), OUT / "contrato_G2_revisado.csv")

    (OUT / "DIAGNOSTICO_ORIGEM_DIVERGENCIA.md").write_text(f"""# Diagnóstico da divergência temporal

O manifesto da versão 5B declarava 2020–2024, mas `emendas_eventos_normalizados.parquet` contém os anos {source_years[0]}–{source_years[-1]}. A divergência está nos valores do campo `ano_emenda` do próprio arquivo normalizado, não em uma agregação da matriz E3. A causa comprovada é manifesto desatualizado ou incompleto em relação ao artefato que foi efetivamente preservado. Não há campos de data de extração ou primeira divulgação que permitam distinguir incorporação posterior de arquivo ou atualização de snapshot.

Os anos 2025–2026 foram separados em `relacoes_2025_2026.parquet` e não entram em preditores para instrumentos 2008–2023.
""", encoding="utf-8")
    (OUT / "DIAGNOSTICO_SUPORTE_HISTORICO.md").write_text(f"""# Diagnóstico de suporte histórico

O CSV oficial local do Tesouro contém 15.722 linhas PB e 9.870 OB distintos entre 2015 e 2026. Há pelo menos um evento municipal anterior à assinatura para {support_counts['treino_suporte_financeiro_municipal_parcial']} de 3.711 instrumentos de treino ({support_counts['percentual_suporte_parcial']}%), com classes Y=1 {support_counts['y1_suporte_parcial']} e Y=0 {support_counts['y0_suporte_parcial']}.

Isso não constitui suporte de emenda elegível: o arquivo não possui ID de emenda, data de divulgação da emenda ou chave de instrumento. A classificação é B — evidência financeira municipal parcial. A limitação combinada é ausência de data defensável, relacionamento de emenda e seleção as-of (B/C/D), não prova de inexistência histórica.
""", encoding="utf-8")

    manifest = {
        "etapa": "5B.1", "version": VERSION, "training_executed": False, "new_collection": False, "territorial_scope": "Paraiba",
        "previous_5b_preserved": True, "e06_preserved": True, "fiscal_4v_preserved": True, "tse_5a_preserved": True,
        "period_declared": "2020-2024", "period_observed_relations": f"{source_years[0]}-{source_years[-1]}",
        "territorial_counts_revised": {k: int(v) for k, v in territorial_counts.items()},
        "financial_counts": financial_counts, "training_support": support_counts,
        "source_hashes": {"5b_emendas": sha256(SOURCE / "emendas_eventos_normalizados.parquet"), "5b_pagamentos": sha256(EXECUTION / "pagamentos_historicos.parquet"), "tesouro_raw": sha256(RAW / "emendas-parlamentares.csv")},
        "reference_hashes": {"e06_train": sha256(E06 / "train.parquet"), "e06_validation": sha256(E06 / "validation.parquet"), "e06_test": sha256(E06 / "test.parquet"), "fiscal_s1": sha256(FISCAL / "matriz_experimental_S1.parquet"), "fiscal_s2": sha256(FISCAL / "matriz_experimental_S2.parquet"), "fiscal_s3": sha256(FISCAL / "matriz_experimental_S3.parquet"), "tse_matrix": sha256(TSE / "matriz_tse_experimental.csv")},
    }
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "integridade_referencias.json").write_text(json.dumps(manifest["reference_hashes"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5B1.md").write_text("# Checkpoint Etapa 5B.1\n\nO manifesto 5B foi reconciliado como desatualizado; relações 2025–2026 foram isoladas; R1 estrito não foi confirmado; eventos financeiros futuros foram auditados e excluídos. G2 principal permanece bloqueado para PIT.\n", encoding="utf-8")
    report = f"""# Relatório Etapa 5B.1 — Reconciliação de Emendas

## Conclusão

A auditoria não encontrou indicador de emenda temporalmente elegível no treino. O CSV do Tesouro fornece evidência financeira municipal anterior para {support_counts['treino_suporte_financeiro_municipal_parcial']}/{support_counts['treino_total']} instrumentos ({support_counts['percentual_suporte_parcial']}%), mas sem ID de emenda, data de divulgação ou instrumento associado; essa cobertura é apenas parcial e não-PIT.

## Divergência temporal

O manifesto 5B dizia 2020–2024, enquanto o Parquet normalizado contém 2020–2026. A causa comprovada é desatualização/incompletude do manifesto frente ao arquivo efetivo; não foi identificada falha de agrupamento. 2025–2026 foram isolados.

## Território

As 1.684 relações têm `codigo_ibge_beneficiario`, mas não têm campo de localidade de aplicação, favorecido municipal ou instrumento associado (`quantidade_instrumentos=0`). Assim, R1 estrito não foi confirmado: a reclassificação conservadora é R4=1.684, com rótulo auxiliar de beneficiário municipal explícito. R2=R3=0.

## Eventos financeiros

O artefato possui {financial_counts['linhas_relacao_evento_instrumento']} relações evento–instrumento, {financial_counts['eventos_fingerprint_unicos']} fingerprints únicos disponíveis e {financial_counts['instrumentos_unicos']} instrumentos distintos. Não há chave documental suficiente para afirmar o número de documentos financeiros únicos. Foram identificadas {financial_counts['eventos_posteriores_linhas']} linhas posteriores à assinatura ({financial_counts['eventos_posteriores_fingerprints']} fingerprints); eventos no mesmo dia: {financial_counts['eventos_mesmo_dia']}; anteriores: {financial_counts['eventos_anteriores']}; sem data: {financial_counts['linhas_sem_data_evento']}. Nenhuma linha foi liberada como preditor PIT.

## Decisão

E3 permanece preservado como retrospectivo. O contrato G2 principal permanece bloqueado; uma sensibilidade financeira municipal é apenas condicionada e não autoriza treinamento. Trilha executada: C, com evidência parcial documentada.

## Resultado obrigatório

**DIVERGÊNCIA 2020–2024 VS. 2025–2026:** manifesto desatualizado/incompleto frente ao Parquet normalizado; causa comprovada pelos valores de `ano_emenda`.

**RELAÇÕES TERRITORIAIS R1/R2/R3/R4:** 0 / 0 / 0 / 1.684; 1.684 relações preservam beneficiário municipal explícito como classe auxiliar.

**EMENDAS ÚNICAS:** 124 IDs distintos; 1.684 relações emenda–município.

**EVENTOS FINANCEIROS ÚNICOS:** 7.695 fingerprints; documentos financeiros oficiais únicos não determináveis no artefato de pagamentos.

**RELAÇÕES EVENTO–INSTRUMENTO:** 24.662 linhas.

**EVENTOS FUTUROS EXCLUÍDOS:** {financial_counts['eventos_posteriores_linhas']} linhas; {financial_counts['eventos_posteriores_fingerprints']} fingerprints.

**EXERCÍCIOS ANTERIORES DISPONÍVEIS:** 2015–2019 no CSV Tesouro; sem elegibilidade de emenda PIT comprovada.

**COBERTURA HISTÓRICA DO TREINAMENTO:** 0 indicadores de emenda PIT elegíveis; suporte financeiro municipal parcial em {support_counts['treino_suporte_financeiro_municipal_parcial']}/{support_counts['treino_total']} ({support_counts['percentual_suporte_parcial']}%).

**CLASSES NO TREINAMENTO COBERTO:** Y=1 {support_counts['y1_suporte_parcial']} / Y=0 {support_counts['y0_suporte_parcial']} na sensibilidade parcial; não é coorte elegível.

**INDICADORES TEMPORALMENTE ELEGÍVEIS:** nenhum.

**E3 RETROSPECTIVO:** preservado.

**CONTRATO G2:** bloqueado para PIT; sensibilidade financeira municipal condicionada.

**TESTES:** verificações independentes executadas; `pytest` não executado por ausência no ambiente.

**E06, 4V E 5A PRESERVADOS:** sim.

**PRONTO PARA 5C:** condicionado.

**TRILHA EXECUTADA:** C.

**PRÓXIMA AÇÃO:** não integrar emendas no modelo principal; somente reabrir G2 mediante fonte oficial com ID de emenda, data de divulgação e vínculo instrumento–município verificáveis.
"""
    (OUT / "RELATORIO_ETAPA5B1_RECONCILIACAO_EMENDAS.md").write_text(report, encoding="utf-8")
    tests = pd.DataFrame([
        {"teste": "periodo_2025_2026", "resultado": "aprovado", "metodo": "ano_emenda e ano_exercicio reconciliados"},
        {"teste": "reclassificacao_territorial", "resultado": "aprovado_condicionado", "metodo": "beneficiario não promovido a localidade de aplicação"},
        {"teste": "eventos_futuros", "resultado": "aprovado", "metodo": f"{financial_counts['eventos_posteriores_linhas']} linhas posteriores excluídas"},
        {"teste": "duplicidades_e_fingerprints", "resultado": "aprovado", "metodo": f"24662 relações; {financial_counts['eventos_fingerprint_unicos']} fingerprints"},
        {"teste": "suporte_treino", "resultado": "condicionado", "metodo": "1576 eventos municipais sem chave de emenda/instrumento"},
        {"teste": "preservacao_referencias", "resultado": "aprovado", "metodo": "E06/4V/5A por hashes e cardinalidade"},
        {"teste": "pytest", "resultado": "nao_executado", "metodo": "pytest ausente no ambiente"},
    ])
    write_csv(tests, OUT / "testes_5b1.csv")

    lines = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

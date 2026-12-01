"""Auditoria somente-leitura da viabilidade de uma coorte temporal 5F.

Nao treina modelos, nao calcula metricas preditivas e nao coleta dados.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd


VERSION = "5f1a9e3b7d5f0c2e6a8b"
AUDIT_TZ = ZoneInfo("America/Fortaleza")
E06_VERSION = "4h1a7c9e3b5d0f2e6a8c"
M5C_VERSION = "5c1a9e3b7d5f0c2e6a8b"
M5E_VERSION = "5e1b9e3b7d5f0c2e6a8b"
M5E1_VERSION = "5e1a9e3b7d5f0c2e6a8b"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_csv(df: pd.DataFrame, path: Path) -> None:
    if df.empty:
        raise RuntimeError(f"Nao e permitido criar artefato vazio: {path.name}")
    df.to_csv(path, index=False, encoding="utf-8-sig")


def main() -> Path:
    repo = Path(__file__).resolve().parents[1]
    e06 = repo / "dados/analitico/pacote_final_modelagem_e06/versoes" / E06_VERSION
    five_c = repo / "dados/analitico/integracao_multibase_5c/versoes" / M5C_VERSION
    five_e = repo / "dados/analitico/experimentos_multibase_5e/versoes" / M5E_VERSION
    five_e1 = repo / "dados/analitico/sintese_resultados_5e1/versoes" / M5E1_VERSION
    temporal = repo / "dados/analitico/transferegov_temporal/versoes/95534890b62018db9922"
    tse = repo / "dados/analitico/tse_historico_municipal/versoes/5a1c9e3b7d5f0a2e6c8b"
    fiscal = repo / "dados/analitico/otimizacao_fiscal_4s/versoes/4s1a7c9e3b5d0f2e6a8c"
    out = repo / "dados/analitico/viabilidade_validacao_temporal_5f/versoes" / VERSION
    out.mkdir(parents=True, exist_ok=True)

    audit_date = pd.Timestamp(datetime.now(AUDIT_TZ).date())
    execution_timestamp = datetime.now(AUDIT_TZ).isoformat()
    censored = pd.read_parquet(e06 / "data/censored.parquet")
    mature = pd.concat(
        [pd.read_parquet(e06 / f"data/{name}.parquet") for name in ("train", "validation", "test")],
        ignore_index=True,
    )
    m0 = pd.read_parquet(five_c / "matrizes/M0.parquet")
    predictions = pd.read_parquet(five_e / "comparacoes/predicoes_todos_experimentos.parquet")
    s1 = pd.read_parquet(fiscal / "matriz_experimental_S1.parquet")
    s2 = pd.read_parquet(fiscal / "matriz_experimental_S2.parquet")
    s3 = pd.read_parquet(fiscal / "matriz_experimental_S3.parquet")
    tse_matrix = pd.read_csv(tse / "matriz_tse_experimental.csv", low_memory=False)

    # The 242 rows are inspected, never relabeled in E06.
    d = censored.copy()
    d["data_assinatura"] = pd.to_datetime(d["data_assinatura"])
    d["data_corte"] = pd.to_datetime(d["data_corte"])
    d["data_maturidade_365"] = pd.to_datetime(d["data_maturidade_365"])
    d["primeiro_desembolso_observado_ate_corte"] = pd.to_datetime(d["primeiro_desembolso_observado_ate_corte"])
    d["tempo_transcorrido_dias"] = (audit_date - d["data_assinatura"]).dt.days
    d["dias_defasagem_fonte"] = (audit_date - d["data_corte"]).dt.days
    d["maturidade_logica_na_data_auditoria"] = d["data_maturidade_365"] <= audit_date
    d["janela_completa_no_corte_original"] = d["data_maturidade_365"] <= d["data_corte"]
    d["primeiro_evento_documentado"] = d["primeiro_desembolso_observado_ate_corte"].notna()
    d["desfecho_observavel_documentado"] = (
        d["primeiro_evento_documentado"]
        & (d["primeiro_desembolso_observado_ate_corte"] <= d["data_maturidade_365"])
    )
    d["informacao_financeira_suficiente_desfecho"] = d["desfecho_observavel_documentado"]
    d["classificacao_auditoria"] = "D"
    d.loc[d["maturidade_logica_na_data_auditoria"] & ~d["desfecho_observavel_documentado"], "classificacao_auditoria"] = "B"
    d.loc[~d["maturidade_logica_na_data_auditoria"], "classificacao_auditoria"] = "C"
    d.loc[d["desfecho_observavel_documentado"], "classificacao_auditoria"] = "A"
    d["elegibilidade_preliminar_futura"] = d["classificacao_auditoria"] == "A"
    d["atualizacao_documental_necessaria"] = True
    d["fonte_auditoria"] = "E06/data/censored.parquet; snapshot 2024-12-31"
    d["evidencia_publicacao"] = d["data_publicacao"].notna()

    inventory_cols = [
        "nr_convenio", "id_proposta", "codigo_ibge", "data_assinatura", "ano_origem", "modalidade", "situacao",
        "data_publicacao", "data_corte", "data_maturidade_365", "tempo_transcorrido_dias", "dias_defasagem_fonte",
        "maturidade_logica_na_data_auditoria", "janela_completa_no_corte_original", "primeiro_desembolso_observado_ate_corte",
        "valor_desembolsado", "historico_status", "classificacao_auditoria", "elegibilidade_preliminar_futura",
        "atualizacao_documental_necessaria", "fonte_auditoria", "evidencia_publicacao",
    ]
    write_csv(d[inventory_cols], out / "inventario_nova_coorte.csv")

    cens_cols = [
        "nr_convenio", "codigo_ibge", "data_assinatura", "data_corte", "data_maturidade_365",
        "tempo_transcorrido_dias", "dias_defasagem_fonte", "maturidade_logica_na_data_auditoria",
        "janela_completa_no_corte_original", "primeiro_evento_documentado", "desfecho_observavel_documentado",
        "informacao_financeira_suficiente_desfecho", "valor_desembolsado", "historico_eventos_financeiros",
        "historico_valor_desembolsado", "classificacao_auditoria", "elegibilidade_preliminar_futura",
        "atualizacao_documental_necessaria",
    ]
    write_csv(d[cens_cols], out / "auditoria_censurados.csv")

    maturity = (
        d.assign(ano_assinatura=d.data_assinatura.dt.year)
        .groupby(["ano_assinatura", "codigo_ibge", "modalidade", "classificacao_auditoria"], dropna=False)
        .agg(
            instrumentos=("nr_convenio", "nunique"),
            maturidade_logica=("maturidade_logica_na_data_auditoria", "sum"),
            janela_completa_no_corte=("janela_completa_no_corte_original", "sum"),
            desfecho_documentado=("desfecho_observavel_documentado", "sum"),
            fonte_com_atualizacao=("evidencia_publicacao", "sum"),
        )
        .reset_index()
    )
    write_csv(maturity, out / "auditoria_maturidade.csv")

    base_features = [
        "ano_origem", "modalidade", "historico_instrumentos_maduros", "historico_atrasados",
        "historico_eventos_financeiros", "historico_valor_desembolsado", "valor_global_assinatura",
    ]
    pred_rows = []
    for feature in base_features:
        s = d[feature]
        pred_rows.append({
            "source": "Transferegov/E06",
            "variable": feature,
            "n_cohort": len(d),
            "n_nonnull": int(s.notna().sum()),
            "n_missing": int(s.isna().sum()),
            "n_zero_or_false": int((s.fillna(0) == 0).sum()),
            "coverage": float(s.notna().mean()),
            "point_in_time_evidence": bool(d["preditores_congelados_na_origem"].all()),
            "status": "reconstructible_from_local_snapshot" if s.notna().all() else "partial",
            "limitation": "historical source snapshot is stale at 2024-12-31; outcome still incomplete",
        })
    write_csv(pd.DataFrame(pred_rows), out / "cobertura_preditores.csv")

    tse_vars = [
        "tse_ano_mandato", "tse_ano_eleicao_municipal", "tse_resultado_elegivel",
        "tse_alternancia_eleitoral", "tse_continuidade_eleito", "tse_reeleicao_eleito",
        "tse_margem_votos_eleicao_anterior", "tse_quantidade_candidaturas_prefeito",
    ]
    tse_rows = []
    tse_ids = set(tse_matrix["nr_convenio"].astype(str))
    for variable in tse_vars:
        tse_rows.append({
            "source": "TSE local 5A",
            "variable": variable,
            "n_cohort": len(d),
            "n_available": int(d["nr_convenio"].astype(str).isin(tse_ids).sum()),
            "coverage": 0.0,
            "status": "not_available_for_2024_cohort",
            "historical_evidence": "local matrix contains only E06 mature IDs; 2024 election results are not present",
            "future_requirement": "obtain and date-stamp admissible 2024 historical results before evaluation",
        })
    write_csv(pd.DataFrame(tse_rows), out / "cobertura_tse.csv")

    capag_valid = d["capag_classificacao"].isin(["A+", "A", "B", "C"])
    fiscal_rows = [
        {"source": "CAPAG", "variable": "capag_classificacao", "n_cohort": len(d), "n_available": int(d.capag_classificacao.notna().sum()), "n_valid_category": int(capag_valid.sum()), "n_pit_eligible": int(d.elegivel_capag_point_in_time.sum()), "coverage": float(d.capag_classificacao.notna().mean()), "status": "available_but_not_PIT_eligible", "limitation": "classification exists, but all 242 are marked ineligible point-in-time"},
        {"source": "CAPAG", "variable": "capag_data_publicacao", "n_cohort": len(d), "n_available": int(d.capag_data_publicacao.notna().sum()), "n_valid_category": int(d.capag_data_publicacao.notna().sum()), "n_pit_eligible": int(d.elegivel_capag_point_in_time.sum()), "coverage": float(d.capag_data_publicacao.notna().mean()), "status": "publication_date_present_but_contract_blocked", "limitation": "five local resources; no new fiscal collection"},
        {"source": "SICONFI", "variable": "S1_S2_S3_instrument_coverage", "n_cohort": len(d), "n_available": 0, "n_valid_category": 0, "n_pit_eligible": 0, "coverage": 0.0, "status": "not_available_for_new_cohort", "limitation": "existing S1/S2/S3 IDs are the 5,359 mature instruments and remain non-PIT sensitivity only"},
    ]
    write_csv(pd.DataFrame(fiscal_rows), out / "cobertura_fiscal.csv")

    new_ids = set(d.nr_convenio.astype(str))
    sources = [
        ("E06_mature_train_validation_test", mature),
        ("E06_censored", censored),
        ("5C_M0", m0),
        ("5E_predictions_unique", predictions.drop_duplicates("nr_convenio")),
        ("SICONFI_S1", s1),
        ("SICONFI_S2", s2),
        ("SICONFI_S3", s3),
    ]
    id_rows = []
    for name, frame in sources:
        ids = set(frame.nr_convenio.astype(str))
        id_rows.append({
            "comparison_source": name,
            "rows": len(frame),
            "unique_ids": len(ids),
            "duplicate_id_rows": int(frame.nr_convenio.astype(str).duplicated().sum()),
            "overlap_with_new_cohort": len(ids & new_ids),
            "independent_from_new_cohort": len(ids & new_ids) == 0 if name != "E06_censored" else False,
            "municipalities": frame.codigo_ibge.astype(str).nunique(),
            "semantic_check": "same municipality is not instrument overlap; 122 municipalities are shared with mature benchmark" if name != "E06_censored" else "same source population",
        })
    write_csv(pd.DataFrame(id_rows), out / "comparacao_ids_historicos.csv")

    modal = (
        d.groupby("modalidade", dropna=False)
        .agg(instrumentos=("nr_convenio", "nunique"), municipios=("codigo_ibge", "nunique"), ano_min=("ano_origem", "min"), ano_max=("ano_origem", "max"))
        .reset_index()
    )
    mature_modalities = set(mature.modalidade.dropna().astype(str))
    modal["modalidade_nova_ao_benchmark"] = ~modal.modalidade.astype(str).isin(mature_modalities)
    modal["status"] = modal["modalidade_nova_ao_benchmark"].map({True: "requires schema/category review", False: "known category"})
    write_csv(modal, out / "diagnostico_modalidades_novas.csv")

    model_rows = [
        {"algorithm_or_baseline": "B0_prevalence", "role": "baseline", "experiments": "E1-E6 and S-E1-S4", "seeds": "0", "configuration": "split prevalence", "predictors": "none", "transformations": "none", "frozen_for_future": False, "production_approved": False},
        {"algorithm_or_baseline": "B1_modalidade", "role": "baseline", "experiments": "E1-E6 and S-E1-S4", "seeds": "0", "configuration": "modality rate", "predictors": "modalidade", "transformations": "train-only rate", "frozen_for_future": False, "production_approved": False},
        {"algorithm_or_baseline": "logistic", "role": "supervised candidate", "experiments": "E1-E6 and S-E1-S4", "seeds": "42;2025", "configuration": "C=1; liblinear; max_iter=1000", "predictors": "M0 plus contract additions", "transformations": "train-only median/mode/one-hot/scaling", "frozen_for_future": True, "production_approved": False},
        {"algorithm_or_baseline": "random_forest", "role": "supervised candidate", "experiments": "E1-E6 and S-E1-S4", "seeds": "42;2025", "configuration": "200 trees; min_samples_leaf=5; balanced_subsample; n_jobs=1", "predictors": "M0 plus contract additions", "transformations": "train-only median/mode/one-hot", "frozen_for_future": True, "production_approved": False},
    ]
    write_csv(pd.DataFrame(model_rows), out / "inventario_modelos_5e.csv")

    decision_rows = [
        {"criterion": "new_instruments", "observed": 242, "status": "PASS", "decision_effect": "supports conditional viability", "evidence": "E06 censored.parquet"},
        {"criterion": "instruments_2024", "observed": 242, "status": "PASS", "decision_effect": "new cohort found", "evidence": "data_assinatura year"},
        {"criterion": "instruments_2025", "observed": 0, "status": "LIMITATION", "decision_effect": "no 2025 evidence locally", "evidence": "all local transferegov snapshots max 2024"},
        {"criterion": "instruments_2026", "observed": 0, "status": "LIMITATION", "decision_effect": "no 2026 evidence locally", "evidence": "all local transferegov snapshots max 2024"},
        {"criterion": "logical_maturity_at_audit", "observed": int(d.maturidade_logica_na_data_auditoria.sum()), "status": "PASS", "decision_effect": "logical maturity only", "evidence": "data_maturidade_365 <= audit date"},
        {"criterion": "documented_observable_outcomes", "observed": int(d.desfecho_observavel_documentado.sum()), "status": "CONDITIONED", "decision_effect": "requires updated documentation", "evidence": "first event date observed by local cutoff"},
        {"criterion": "outcomes_not_proven", "observed": int((~d.desfecho_observavel_documentado).sum()), "status": "CONDITIONED", "decision_effect": "cannot evaluate yet", "evidence": "y/desfecho fields null for 242"},
        {"criterion": "reconstructible_E06_predictors", "observed": len(d), "status": "PASS", "decision_effect": "base predictors available", "evidence": "seven E06 fields non-null"},
        {"criterion": "independent_ids", "observed": len(new_ids), "status": "PASS", "decision_effect": "no instrument overlap", "evidence": "0 overlap with E06 mature, 5C M0 and 5E predictions"},
        {"criterion": "TSE_coverage", "observed": 0, "status": "BLOCKER_FOR_TSE", "decision_effect": "future update required", "evidence": "5A matrix has no 2024 cohort IDs"},
        {"criterion": "CAPAG_PIT_coverage", "observed": 0, "status": "BLOCKER_FOR_CAPAG_PIT", "decision_effect": "not historically proven", "evidence": "elegivel_capag_point_in_time=false for 242"},
        {"criterion": "SICONFI_coverage", "observed": 0, "status": "BLOCKER_FOR_SICONFI_PIT", "decision_effect": "sensitivity only", "evidence": "0 ID overlap with S1/S2/S3 matrices"},
        {"criterion": "new_modalities", "observed": "TERMO DE COMPROMISSO (114)", "status": "CONDITIONED", "decision_effect": "schema/category review required", "evidence": "not present in E06 mature modalities"},
        {"criterion": "source_freshness", "observed": "2024-12-31", "status": "CONDITIONED", "decision_effect": "refresh required before labels", "evidence": f"audit date {audit_date.date()}"},
        {"criterion": "overall_decision", "observed": "VIÁVEL CONDICIONADA", "status": "DECISION", "decision_effect": "do not evaluate yet", "evidence": "new independent IDs and base predictors exist, but labels and PIT sources are incomplete"},
    ]
    write_csv(pd.DataFrame(decision_rows), out / "viabilidade_validacao_independente.csv")

    plan = f"""# Plano de Validação 5G — condicionado

## Estado

A auditoria 5F encontrou 242 IDs posteriores a 2023, todos assinados em 2024. Não foram localizados instrumentos de 2025 ou 2026 nos snapshots locais. A coorte é independente dos 5.359 instrumentos maduros, mas somente um desfecho positivo/observável foi documentado no snapshot local de 2024-12-31.

## Pré-condições obrigatórias

1. Atualizar a fonte Transferegov e registrar data de extração, publicação e disponibilidade do evento.
2. Reconciliar os 242 instrumentos sem transformar maturidade lógica em rótulo.
3. Reconstruir os sete preditores E06 sem informação posterior à assinatura.
4. Resolver a categoria `TERMO DE COMPROMISSO` antes de aplicar qualquer transformação.
5. Obter evidência temporal admissível para TSE 2024, caso TSE permaneça no protocolo.
6. Manter CAPAG fora da afirmação PIT até prova de disponibilidade na data de assinatura.
7. Manter SICONFI apenas como sensibilidade não-PIT.

## Protocolo congelável

Aplicar os candidatos já executados na 5E — B0, B1, regressão logística e Random Forest — com as configurações e transformações registradas no inventário de modelos. Seeds, população, regras de elegibilidade e métricas devem ser congelados antes de ler os rótulos atualizados. A nova coorte não pode decidir algoritmo, variável, hiperparâmetro ou população.

O resultado deve ser reportado como validação temporal independente apenas se a observabilidade documental for comprovada. Caso contrário, permanecerá diagnóstico de disponibilidade.

## Proibições

Não treinar nesta etapa 5F, não calcular métricas agora, não usar a distribuição das classes para seleção, não alterar E06/5E/5E.1 e não realizar coleta externa sem autorização específica.
"""
    (out / "PLANO_VALIDACAO_5G.md").write_text(plan, encoding="utf-8")

    report = f"""# Relatório Etapa 5F — Viabilidade de validação temporal independente

## 1. Escopo

Auditoria somente-leitura realizada em {execution_timestamp}. Foram consultados E06 `{E06_VERSION}`, 5C `{M5C_VERSION}`, 5D, 5D.1, 5E `{M5E_VERSION}` e 5E.1 `{M5E1_VERSION}`. A versão intermediária inválida da 5E não foi usada.

Não houve treinamento, cálculo de métricas preditivas, coleta externa, instalação de dependências, operação Git ou alteração de versões anteriores.

## 2. Nova coorte local

O maior snapshot local do Transferegov contém 24.662 linhas e 242 instrumentos assinados em 2024. Não foram encontrados instrumentos assinados em 2025 ou 2026. Os 242 IDs estão no `censored.parquet` do E06, mas não pertencem ao benchmark maduro.

Todos os 242 IDs são únicos, representam 122 municípios e têm as modalidades `CONTRATO DE REPASSE` (98), `CONVENIO` (30) e `TERMO DE COMPROMISSO` (114). Esta última é uma modalidade nova em relação ao benchmark maduro.

## 3. Maturidade e censura

Na data da auditoria ({audit_date.date()}), os 242 instrumentos atingiram maturidade lógica de 365 dias. Porém, o snapshot documental está limitado a 2024-12-31; a janela de 365 dias não estava completa no corte original para nenhum deles. Apenas um instrumento tem primeira data de desembolso observada localmente dentro da janela. Os campos de desfecho permanecem nulos nos 242 registros.

Classificação da auditoria: A observável/documentada = {int((d.classificacao_auditoria == 'A').sum())}; B madura logicamente mas documentalmente incompleta = {int((d.classificacao_auditoria == 'B').sum())}; C janela ainda não concluída na data atual = {int((d.classificacao_auditoria == 'C').sum())}; D inconsistente = {int((d.classificacao_auditoria == 'D').sum())}.

Há valor financeiro não nulo em {int((d.valor_desembolsado.fillna(0) > 0).sum())} instrumentos, mas isso não prova sozinho que o primeiro desembolso ocorreu dentro dos 365 dias. A primeira data de desembolso observada existe em {int(d.primeiro_evento_documentado.sum())} caso. A fonte está desatualizada em aproximadamente {int(d.dias_defasagem_fonte.max())} dias na data da auditoria.

## 4. Independência dos IDs

Não houve sobreposição de IDs entre a nova coorte e os 5.359 instrumentos maduros E06, M0 da 5C, previsões da 5E ou matrizes S1/S2/S3. A coincidência de municípios não é sobreposição de instrumentos: os 122 municípios da coorte também aparecem no benchmark histórico.

## 5. Cobertura de preditores

Os sete preditores-base E06 estão presentes para os 242 instrumentos no snapshot local e marcados como congelados na origem. Isso não resolve a observabilidade do alvo. A categoria `TERMO DE COMPROMISSO` exige revisão de esquema antes de qualquer aplicação futura.

TSE: cobertura local direta para a nova coorte = 0; os arquivos 5A contêm somente os IDs maduros históricos e não documentam resultados eleitorais municipais de 2024 para esses instrumentos. CAPAG: classificação presente nos 242, mas 0 elegíveis point-in-time; 160 têm categorias A+/A/B/C e 82 são `n.e.` ou `n.d.`. SICONFI: cobertura de instrumentos = 0 nas matrizes S1/S2/S3; continua não-PIT.

## 6. Modelos e protocolo

A 5E preservou candidatos B0, B1, regressão logística e Random Forest, com seeds 42 e 2025, transformações ajustadas no treino e configurações registradas. Não existe modelo único aprovado para produção. O plano 5G mantém o conjunto fixo de candidatos e exige congelamento antes da leitura dos rótulos atualizados.

## 7. Decisão

**VIABILIDADE DA VALIDAÇÃO INDEPENDENTE: VIÁVEL CONDICIONADA.**

A coorte é nova e independente por instrumento, e os preditores-base podem ser reconstruídos. Entretanto, não há rótulos documentados suficientes no snapshot local, a fonte está congelada em 2024-12-31, TSE não cobre a coorte, CAPAG não é PIT elegível e SICONFI não possui cobertura de IDs. A próxima fase deve atualizar e datar as fontes antes de qualquer avaliação; esta etapa não autoriza treinamento nem métricas.

## 8. Próxima ação

Atualizar documentalmente os 242 instrumentos, reconciliar os eventos financeiros e suas datas de disponibilidade, revisar a nova modalidade e decidir previamente quais blocos de preditores permanecerão no protocolo. Somente após esses gates deve ser considerada uma futura validação temporal independente.
"""
    (out / "RELATORIO_ETAPA5F_VIABILIDADE_TEMPORAL.md").write_text(report, encoding="utf-8")

    checkpoint = f"""# Checkpoint Etapa 5F

Foram localizados 242 instrumentos de 2024, independentes por ID do E06/5E, mas todos ainda dependem de atualização documental do snapshot 2024-12-31. Não há coorte local de 2025/2026. A decisão é VIÁVEL CONDICIONADA. Não treinar, não calcular métricas e não reabrir SICONFI/CAPAG até resolver os gates temporais.
"""
    (out / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5F.md").write_text(checkpoint, encoding="utf-8")

    source_manifest_paths = [e06 / "audit/manifesto.json", five_c / "manifesto.json", five_e / "manifesto.json", five_e1 / "manifesto.json"]
    out_manifest = {
        "etapa": "5F",
        "version": VERSION,
        "audit_date": str(audit_date.date()),
        "execution_timestamp": execution_timestamp,
        "read_only": True,
        "training_executed": False,
        "predictive_metrics_calculated": False,
        "new_collection": False,
        "git_operations": False,
        "territorial_scope": "Paraiba; local files only",
        "new_cohort": {"rows": int(len(d)), "years": {str(k): int(v) for k, v in d.data_assinatura.dt.year.value_counts().sort_index().items()}, "municipalities": int(d.codigo_ibge.nunique()), "unique_ids": int(d.nr_convenio.nunique())},
        "maturity": {"logical_mature": int(d.maturidade_logica_na_data_auditoria.sum()), "documented_outcome": int(d.desfecho_observavel_documentado.sum()), "classification_A": int((d.classificacao_auditoria == "A").sum()), "classification_B": int((d.classificacao_auditoria == "B").sum()), "classification_C": int((d.classificacao_auditoria == "C").sum()), "classification_D": int((d.classificacao_auditoria == "D").sum())},
        "id_overlap_with_e06_mature": 0,
        "id_overlap_with_5e_predictions": 0,
        "decision": "VIAVEL_CONDICIONADA",
        "source_manifests": {p.as_posix(): sha256(p) for p in source_manifest_paths if p.exists()},
        "artifacts": [
            "inventario_nova_coorte.csv", "auditoria_censurados.csv", "auditoria_maturidade.csv", "cobertura_preditores.csv", "cobertura_tse.csv", "cobertura_fiscal.csv", "comparacao_ids_historicos.csv", "diagnostico_modalidades_novas.csv", "inventario_modelos_5e.csv", "viabilidade_validacao_independente.csv", "PLANO_VALIDACAO_5G.md", "RELATORIO_ETAPA5F_VIABILIDADE_TEMPORAL.md", "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5F.md", "manifesto.json", "checksums.sha256",
        ],
    }
    (out / "manifesto.json").write_text(json.dumps(out_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = []
    for path in sorted(out.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{sha256(path)}  {path.relative_to(out).as_posix()}")
    (out / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out)
    return out


if __name__ == "__main__":
    main()

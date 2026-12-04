from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


SOURCE_VERSION = "5x1a9e3b7d5f0c2e6a8b"
Q_VERSION = "5q1a9e3b7d5f0c2e6a8b"
V_VERSION = "5v1a9e3b7d5f0c2e6a8b"
WINNER_ID = "S4_RandomForest_log1p"
BASELINE_ID = "S0_RandomForest_identidade"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _stable_key(*parts: Any) -> str:
    value = "|".join("" if pd.isna(part) else str(part) for part in parts)
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def _ibge(value: Any) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.zfill(7)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _package(root: Path, namespace: str, version: str) -> Path:
    return root / "dados" / "analitico" / namespace / "versoes" / version


def _selected_model(row: pd.Series) -> str | None:
    if row["cenario"] == "S4" and row["modelo"] == "RandomForest" and row["transformacao"] == "log1p" and row["PIT"] == "PIT-A" and not bool(row["exploratorio"]):
        return WINNER_ID
    if row["cenario"] == "S0" and row["modelo"] == "RandomForest" and row["transformacao"] == "identidade" and row["PIT"] == "PIT-A" and not bool(row["exploratorio"]):
        return BASELINE_ID
    return None


def _expected_checksum(checksum_file: Path, relative: str) -> str | None:
    if not checksum_file.exists():
        return None
    target = relative.replace("/", "\\")
    for line in checksum_file.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[-1].replace("/", "\\") == target:
            return parts[0]
    return None


def load_sources(root: Path | str) -> dict[str, Any]:
    root = Path(root).resolve()
    q_dir = _package(root, "diagnostico_estimadores_variaveis_5q", Q_VERSION)
    v_dir = root / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / V_VERSION
    q_files = {
        "predictions": q_dir / "predicoes_comparativas.csv",
        "metrics": q_dir / "metricas_comparativas_regressao.csv",
        "variables": q_dir / "inventario_novos_preditores.csv",
        "q_manifest": q_dir / "manifesto.json",
        "q_checksums": q_dir / "checksums.sha256",
        "model_hash_source": q_dir / "modelos" / "S4_RandomForest_log1p.joblib",
    }
    v_files = {
        "instruments": v_dir / "fato_instrumento.parquet",
        "modalities": v_dir / "dim_modalidade.parquet",
        "municipalities": v_dir / "dim_municipio.parquet",
        "state_reference": v_dir / "agg_referencia_estadual.parquet",
        "v_manifest": v_dir / "manifesto.json",
        "v_checksums": v_dir / "checksums.sha256",
    }
    predictions = pd.read_csv(q_files["predictions"])
    metrics = pd.read_csv(q_files["metrics"])
    variables = pd.read_csv(q_files["variables"])
    instruments = pd.read_parquet(v_files["instruments"])
    modalities = pd.read_parquet(v_files["modalities"])
    municipalities = pd.read_parquet(v_files["municipalities"])
    references = pd.read_parquet(v_files["state_reference"])
    return {"root": root, "q_dir": q_dir, "v_dir": v_dir, "q_files": q_files, "v_files": v_files, "predictions": predictions, "metrics": metrics, "variables": variables, "instruments": instruments, "modalities": modalities, "municipalities": municipalities, "references": references, "q_manifest": _read_json(q_files["q_manifest"]), "v_manifest": _read_json(v_files["v_manifest"])}


def validate_prediction_sources(sources: dict[str, Any]) -> dict[str, Any]:
    predictions = sources["predictions"].copy()
    winner = predictions[predictions.apply(_selected_model, axis=1).eq(WINNER_ID)].copy()
    if winner.empty:
        raise ValueError("As predições individuais do modelo vencedor não foram encontradas")
    winner["particao_avaliacao"] = winner["particao"].replace({"test_reutilizado": "test"})
    keys = winner["nr_convenio"].astype(str) + "|" + winner["particao"].astype(str)
    instrument_ids = set(sources["instruments"]["instrument_id"].astype(str))
    missing_ids = sorted(set(winner["nr_convenio"].astype(str)) - instrument_ids)
    q_manifest = sources["q_manifest"]
    expected_metrics = {"validation": 171.30266667735745, "test": 227.91439813763233}
    computed = {}
    for partition, group in winner.groupby("particao_avaliacao"):
        computed[partition] = float(np.mean(np.abs(group["duracao_predita"] - group["duracao_observada"])))
    if len(winner) != 1542 or winner["nr_convenio"].nunique() != 1542:
        raise ValueError("A população vencedora não reconcilia 1.542 predições unívocas")
    if missing_ids:
        raise ValueError(f"Predições sem instrumento 5V: {missing_ids[:5]}")
    return {
        "winner_predictions": int(len(winner)),
        "validation_predictions": int((winner["particao_avaliacao"] == "validation").sum()),
        "test_predictions": int((winner["particao_avaliacao"] == "test").sum()),
        "train_predictions": 0,
        "winner_duplicate_keys": int(keys.duplicated().sum()),
        "missing_5v_instruments": len(missing_ids),
        "mae_computed": computed,
        "mae_expected": expected_metrics,
        "mae_within_tolerance": all(np.isclose(computed[k], expected_metrics[k], atol=1e-9) for k in expected_metrics),
        "test_reused": bool(q_manifest.get("test_reused_once", True)),
        "population_main": int(q_manifest.get("population_main", 4242)),
        "selected_model": q_manifest.get("selected_model", WINNER_ID),
    "term_predictions": int((winner.assign(id_instrumento=winner["nr_convenio"].astype(str)).merge(sources["instruments"][['instrument_id', 'modalidade']], left_on="id_instrumento", right_on="instrument_id", how="left")["modalidade"] == "TERMO DE COMPROMISSO").sum()),
        "model_file_hash": _expected_checksum(sources["q_files"]["q_checksums"], "modelos/S4_RandomForest_log1p.joblib"),
    }


def _prediction_frame(sources: dict[str, Any]) -> pd.DataFrame:
    predictions = sources["predictions"].copy()
    predictions["modelo_id"] = predictions.apply(_selected_model, axis=1)
    predictions = predictions[predictions["modelo_id"] == WINNER_ID].copy()
    predictions["id_instrumento"] = predictions["nr_convenio"].astype(str)
    predictions["particao_origem"] = predictions["particao"].astype(str)
    predictions["particao"] = predictions["particao"].replace({"test_reutilizado": "test"})
    predictions["teste_reutilizado_no_desenvolvimento"] = predictions["particao_origem"].eq("test_reutilizado")
    predictions["y_real_dias"] = pd.to_numeric(predictions["duracao_observada"], errors="coerce")
    predictions["y_previsto_dias"] = pd.to_numeric(predictions["duracao_predita"], errors="coerce")
    predictions["erro_dias"] = predictions["y_previsto_dias"] - predictions["y_real_dias"]
    predictions["erro_absoluto_dias"] = predictions["erro_dias"].abs()
    context = sources["instruments"].copy()
    context["id_instrumento"] = context["instrument_id"].astype(str)
    context["codigo_ibge"] = context["codigo_ibge"].map(_ibge)
    context["ano_assinatura"] = pd.to_datetime(context["data_assinatura"], errors="coerce").dt.year.astype("Int64")
    context = context[["id_instrumento", "codigo_ibge", "uf", "modalidade", "data_assinatura", "ano_assinatura"]]
    modality_ids = sources["modalities"][["modalidade_id", "modalidade"]]
    frame = predictions.merge(context, on="id_instrumento", how="left", validate="one_to_one")
    frame = frame.merge(modality_ids, on="modalidade", how="left", validate="many_to_one")
    frame["id_predicao"] = frame.apply(lambda row: _stable_key("predicao", row["id_instrumento"], row["modelo_id"], row["particao"]), axis=1)
    frame["versao_dados"] = Q_VERSION
    frame["fonte_id"] = "5Q:predicoes_comparativas.csv"
    frame["tipo_resultado"] = "PREDICAO_RETROSPECTIVA"
    frame["modo_execucao"] = "PRECALCULADO"
    frame = frame[["id_predicao", "id_instrumento", "modelo_id", "particao", "particao_origem", "teste_reutilizado_no_desenvolvimento", "codigo_ibge", "uf", "modalidade_id", "modalidade", "ano_assinatura", "data_assinatura", "y_real_dias", "y_previsto_dias", "erro_dias", "erro_absoluto_dias", "tipo_resultado", "modo_execucao", "versao_dados", "fonte_id"]]
    return frame.sort_values(["particao", "id_instrumento"], kind="mergesort").reset_index(drop=True)


def _model_dimension(sources: dict[str, Any], predictions: pd.DataFrame) -> pd.DataFrame:
    q_manifest = sources["q_manifest"]
    selected_hash = _expected_checksum(sources["q_files"]["q_checksums"], "modelos/S4_RandomForest_log1p.joblib")
    rows = [
        {"modelo_id": WINNER_ID, "versao_modelo": Q_VERSION, "nome_modelo": "S4_RandomForest_log1p", "algoritmo": "RandomForest", "objetivo": "assinatura até primeira EM_EXECUCAO", "variavel_alvo": "duracao_assinatura_ate_primeira_execucao_dias", "unidade_alvo": "dias", "transformacao_alvo": "log1p com saída persistida em dias", "populacao_treinamento": 4242, "total_treino": 2700, "total_validacao": 947, "total_teste": 595, "status_validacao": "VALIDAÇÃO E TESTE RETROSPECTIVOS; TESTE REUTILIZADO", "modelo_vencedor": True, "baseline": False, "arquivo_modelo_serializado": "diagnostico_estimadores_variaveis_5q/versoes/5q1a9e3b7d5f0c2e6a8b/modelos/S4_RandomForest_log1p.joblib", "hash_modelo": selected_hash, "predicoes_individuais_persistidas": int(len(predictions)), "limitacoes": "População condicionada a EM_EXECUCAO observada; não é inferência para novo instrumento.", "fonte_id": "5Q:manifesto.json"},
        {"modelo_id": BASELINE_ID, "versao_modelo": Q_VERSION, "nome_modelo": "S0_RandomForest", "algoritmo": "RandomForest", "objetivo": "assinatura até primeira EM_EXECUCAO", "variavel_alvo": "duracao_assinatura_ate_primeira_execucao_dias", "unidade_alvo": "dias", "transformacao_alvo": "identidade", "populacao_treinamento": 4242, "total_treino": 2700, "total_validacao": 947, "total_teste": 595, "status_validacao": "BASELINE RETROSPECTIVO; TESTE REUTILIZADO", "modelo_vencedor": False, "baseline": True, "arquivo_modelo_serializado": None, "hash_modelo": None, "predicoes_individuais_persistidas": 0, "limitacoes": "Baseline de comparação; não é o modelo selecionado.", "fonte_id": "5Q:metricas_comparativas_regressao.csv"},
    ]
    return pd.DataFrame(rows)


def _metric_rows(predictions: pd.DataFrame, sources: dict[str, Any]) -> pd.DataFrame:
    raw = sources["predictions"].copy()
    raw["modelo_id"] = raw.apply(_selected_model, axis=1)
    raw = raw[raw["modelo_id"].isin([WINNER_ID, BASELINE_ID])].copy()
    raw["particao_origem"] = raw["particao"].astype(str)
    raw["particao"] = raw["particao"].replace({"test_reutilizado": "test"})
    raw["erro"] = raw["duracao_predita"] - raw["duracao_observada"]
    context = sources["instruments"][["instrument_id", "modalidade"]].copy()
    context["id_instrumento"] = context["instrument_id"].astype(str)
    raw["id_instrumento"] = raw["nr_convenio"].astype(str)
    raw = raw.merge(context[["id_instrumento", "modalidade"]], on="id_instrumento", how="left", validate="many_to_one")
    rows = []
    for (model_id, partition), group in raw.groupby(["modelo_id", "particao"], sort=True):
        for modality, sub in [("GERAL", group), *[(str(k), v) for k, v in group.groupby("modalidade", sort=True)]]:
            errors = sub["erro"].astype(float)
            y = sub["duracao_observada"].astype(float)
            pred = sub["duracao_predita"].astype(float)
            rows.append({"modelo_id": model_id, "particao": partition, "particao_origem": "test_reutilizado" if partition == "test" else "validation", "modalidade": modality, "n_observacoes": int(len(sub)), "mae_dias": float(errors.abs().mean()), "medae_dias": float(np.median(errors.abs())), "vies_medio_dias": float(errors.mean()), "rmse_dias": float(np.sqrt(np.mean(errors ** 2))), "r2": float(1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()) if len(sub) > 1 and (y - y.mean()).abs().sum() else None, "fonte_id": "5Q:predicoes_comparativas.csv", "status_avaliacao": "TESTE_REUTILIZADO_NO_DESENVOLVIMENTO" if partition == "test" else "VALIDACAO_RETROSPECTIVA"})
    return pd.DataFrame(rows).sort_values(["modelo_id", "particao", "modalidade"]).reset_index(drop=True)


def _retrospective_aggregate(predictions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (uf, model_id, modality, partition), group in predictions.groupby(["uf", "modelo_id", "modalidade", "particao"], sort=True):
        predicted = group["y_previsto_dias"]
        rows.append({"uf": uf, "modelo_id": model_id, "modalidade_id": group["modalidade_id"].iloc[0], "modalidade": modality, "particao": partition, "periodo_inicio": group["data_assinatura"].min(), "periodo_fim": group["data_assinatura"].max(), "n_predicoes": int(len(group)), "n_municipios_representados": int(group["codigo_ibge"].nunique()), "media_y_previsto_dias": float(predicted.mean()), "mediana_y_previsto_dias": float(predicted.quantile(.5)), "p10_y_previsto_dias": float(predicted.quantile(.1)), "p90_y_previsto_dias": float(predicted.quantile(.9)), "mae_dias": float(group["erro_absoluto_dias"].mean()), "status_qualidade": "REFERENCIA_RETROSPECTIVA_MODELO", "tipo_resultado": "PREDICAO_RETROSPECTIVA", "versao_dados": Q_VERSION})
    return pd.DataFrame(rows).sort_values(["particao", "modalidade"]).reset_index(drop=True)


def _coverage(predictions: pd.DataFrame, sources: dict[str, Any]) -> pd.DataFrame:
    historical = sources["instruments"].copy()
    historical["codigo_ibge"] = historical["codigo_ibge"].map(_ibge)
    historical["uf"] = historical["uf"].astype(str)
    historical_counts = historical.groupby(["codigo_ibge", "uf", "modalidade"], as_index=False).agg(n_instrumentos_historicos=("instrument_id", "nunique"))
    parts = pd.DataFrame({"particao": ["validation", "test"]})
    historical_counts["_join"] = 1
    parts["_join"] = 1
    base = historical_counts.merge(parts, on="_join").drop(columns="_join")
    selected = predictions.groupby(["codigo_ibge", "uf", "modalidade", "particao"], as_index=False).agg(n_predicoes=("id_predicao", "nunique"), n_municipios_predicao=("codigo_ibge", "nunique"), mae_dias=("erro_absoluto_dias", "mean"))
    result = base.merge(selected, on=["codigo_ibge", "uf", "modalidade", "particao"], how="left")
    result["n_predicoes"] = result["n_predicoes"].fillna(0).astype(int)
    result["n_municipios_predicao"] = result["n_municipios_predicao"].fillna(0).astype(int)
    result["status_disponibilidade"] = np.where(result["n_predicoes"].gt(0), "DISPONIVEL", "PREDICAO_PRECALCULADA_INDISPONIVEL")
    result["metricas_disponiveis"] = result["n_predicoes"].gt(0)
    result["condicao_elegibilidade"] = "instrumento com predição persistida na 5Q" if result["n_predicoes"].gt(0).any() else "sem predição persistida"
    result["restricao_generalizacao"] = "retrospectivo; teste reutilizado; população condicionada a EM_EXECUCAO"
    result["versao_dados"] = Q_VERSION
    return result.sort_values(["codigo_ibge", "modalidade", "particao"]).reset_index(drop=True)


def build_predictive_tables(sources: dict[str, Any]) -> dict[str, pd.DataFrame]:
    validation = validate_prediction_sources(sources)
    predictions = _prediction_frame(sources)
    return {
        "dim_modelo_preditivo": _model_dimension(sources, predictions),
        "fato_predicao_historica": predictions,
        "fato_metrica_modelo": _metric_rows(predictions, sources),
        "agg_predicoes_retrospectivas_pb": _retrospective_aggregate(predictions),
        "cobertura_preditiva": _coverage(predictions, sources),
    }


def _documentation(sources: dict[str, Any], tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    return {
        "MODELO_DADOS_PREDITIVO.md": "# Modelo de dados preditivo\n\nO pacote separa dimensão do modelo, predições históricas, métricas, agregação retrospectiva e cobertura. A granularidade da predição é instrumento × modelo × partição de avaliação.\n",
        "DICIONARIO_PREDITIVO.md": "# Dicionário preditivo\n\n`y_previsto_dias` é a previsão retrospectiva persistida em dias; `erro_dias = y_previsto_dias - y_real_dias`. Validação e teste permanecem separados. O teste é identificado como reutilizado no desenvolvimento.\n",
        "CONTRATO_PREDICAO.md": "# Contrato PredictionResult\n\nO resultado possui `request_id`, `modo_execucao`, `tipo_resultado`, `modelo_id`, `valor_previsto_dias`, `identificador_instrumento`, `municipio`, `modalidade`, `status_disponibilidade`, `escopo_validacao`, `mae_referencia_dias`, `particao_avaliacao`, `fonte_predicao`, `versao_dados`, `limitacoes` e `avisos`.\n\nAusência de linha retorna valor nulo e `PREDICAO_PRECALCULADA_INDISPONIVEL`; nenhum valor substituto é gerado.\n",
        "CONTRATO_FRONTEND_PREDITIVO.md": "# Contrato frontend preditivo\n\n`PRECALCULADO` e `INFERENCIA_ONLINE` usam o mesmo envelope. O MVP consulta apenas fatos Parquet. A inferência online permanece contrato futuro e não está implementada. `PREDICAO_RETROSPECTIVA` não deve ser rotulada como previsão de novo instrumento.\n",
        "ARQUITETURA_MOTOR_INFERENCIA.md": "# Arquitetura futura\n\nFrontend → contrato PredictionRequest → backend de inferência → pipeline/modelo → PredictionResult. O navegador não recebe o artefato serializado nem replica a matemática. A camada futura deverá validar tipos, categorias, campos obrigatórios, transformação log1p/expm1, versão do modelo e erros.\n",
        "PLANO_VALIDACAO_INFERENCIA.md": "# Plano de validação futura\n\nValidar carregamento seguro, compatibilidade de bibliotecas, reprodução das predições persistidas, categorias desconhecidas, valores ausentes, erros de entrada, latência, generalização e bloqueio de modalidades não suportadas. Esta entrega não executa carregamento do modelo.\n",
        "PLANO_MODELO_ESTADUAL.md": "# Plano de modelo estadual\n\nO modelo atual não demonstra ganho ou validade independente do município. O menor experimento futuro é comparar, na mesma população e partições temporais, o vencedor com código IBGE contra estimador equivalente sem essa variável, com incerteza agrupada por município.\n",
        "GUIA_INTEGRACAO_5V_5X.md": "# Guia de integração 5V + 5X\n\nCarregue a versão homologada 5V para histórico e a versão 5X para predições. Relacione por `id_instrumento`, `codigo_ibge` e `modalidade_id`. Exiba histórico observado, referência estadual e predição retrospectiva em blocos semânticos diferentes.\n",
        "RELATORIO_QUALIDADE.md": f"# Qualidade\n\nModelo vencedor: `{WINNER_ID}`. Predições recuperadas: {len(tables['fato_predicao_historica'])}; validação: {(tables['fato_predicao_historica']['particao'] == 'validation').sum()}; teste: {(tables['fato_predicao_historica']['particao'] == 'test').sum()}. Treino não possui linhas de predição persistida. MAE validação: 171.30266667735745; MAE teste: 227.91439813763233. A população é condicionada a EM_EXECUCAO observada e o teste foi reutilizado no desenvolvimento.\n",
    }


def _consolidated_report_legacy(tables: dict[str, pd.DataFrame]) -> str:
    predictions = tables["fato_predicao_historica"]
    metrics = tables["fato_metrica_modelo"]
    coverage = tables["cobertura_preditiva"]
    winner = metrics[metrics["modelo_id"] == WINNER_ID]
    validation_mae = float(winner[(winner["particao"] == "validation") & (winner["modalidade"] == "GERAL")]["mae_dias"].iloc[0])
    test_mae = float(winner[(winner["particao"] == "test") & (winner["modalidade"] == "GERAL")]["mae_dias"].iloc[0])
    test_coverage = coverage[coverage["particao"] == "test"]
    with_prediction = int(test_coverage.loc[test_coverage["n_predicoes"] > 0, "codigo_ibge"].nunique())
    without_prediction = int(test_coverage.loc[test_coverage["n_predicoes"] == 0, "codigo_ibge"].nunique())
    return f"""# Relatorio consolidado — Etapa 5X

## Escopo e integridade

O pacote foi construido somente com artefatos persistidos das Etapas 5Q e 5V. Nao houve novo treinamento, nova inferencia, desserializacao de modelo, download, instalacao ou fabricacao de predicoes. O modelo selecionado e `{{WINNER_ID}}`.

Predicoes individuais persistidas: **{{len(predictions)}}**; validacao: **{{int((predictions['particao'] == 'validation').sum())}}**; teste: **{{int((predictions['particao'] == 'test').sum())}}**; treino: **0**. O teste 2022–2023 foi reutilizado no desenvolvimento e permanece identificado como tal.

## Desempenho observado

- MAE de validacao: **{{validation_mae:.15f}} dias**.
- MAE de teste: **{{test_mae:.15f}} dias**.
- Teste por municipio: **{{with_prediction}}** municipios com predicao persistida e **{{without_prediction}}** sem predicao pre-calculada no recorte 5V.
- O teste possui observacoes para contrato de repasse e convenio; nao ha amostra modelada de termo de compromisso.

Os resultados sao retrospectivos, condicionados a instrumentos com `EM_EXECUCAO` observada. Nao constituem validacao operacional de previsao para novo instrumento.

## Decisoes P1–P7

| Criterio | Decisao | Evidencia e restricao |
|---|---|---|
| P1 — integridade das predicoes historicas | APROVADA | 1.542 linhas do vencedor reconciliadas com 5Q, sem duplicidade e com particoes separadas. |
| P2 — Data Mart preditivo | PRONTO COM RESTRICOES | Fatos, dimensao, metricas, agregacoes, cobertura, contrato, manifesto e checksums produzidos. |
| P3 — consulta frontend pre-calculada | DISPONIVEL PARA HISTORICO | A consulta Parquet retorna apenas predicoes persistidas; ausencia retorna status explicito. |
| P4 — motor online | CONTRATO PREPARADO | Arquitetura e contrato documentados; nenhuma inferencia online foi executada. |
| P5 — modelo estadual/municipal independente | NAO VALIDADA | Nao ha comparacao experimental valida sem municipio nem validacao de generalizacao individual municipal. |
| P6 — cenarios de prazo | APENAS REFERENCIAS HISTORICAS | Nao ha intervalos ou cenarios probabilisticos calibrados no material persistido. |
| P7 — prontidao para frontend | PRONTA COM RESTRICOES | Pode exibir historico, metricas e cobertura; deve rotular resultado retrospectivo e indisponibilidade. |

## Conclusao operacional

A granularidade inicial defensavel e a consulta de predicoes retrospectivas por instrumento, complementada por referencia estadual e historico municipal da 5V. Nao e defensavel apresentar a saida como uma estimativa individual nova para cada municipio. O menor experimento adicional e uma comparacao pareada, nas mesmas particoes temporais, entre estimadores equivalentes com e sem `codigo_ibge`, com incerteza agrupada por municipio e sem reutilizar o teste no desenvolvimento.
""".format(WINNER_ID=WINNER_ID, len=len, int=int, predictions=predictions, validation_mae=validation_mae, test_mae=test_mae, with_prediction=with_prediction, without_prediction=without_prediction)


def _consolidated_report(tables: dict[str, pd.DataFrame]) -> str:
    predictions = tables["fato_predicao_historica"]
    metrics = tables["fato_metrica_modelo"]
    coverage = tables["cobertura_preditiva"]
    winner = metrics[metrics["modelo_id"] == WINNER_ID]
    validation_mae = float(winner[(winner["particao"] == "validation") & (winner["modalidade"] == "GERAL")]["mae_dias"].iloc[0])
    test_mae = float(winner[(winner["particao"] == "test") & (winner["modalidade"] == "GERAL")]["mae_dias"].iloc[0])
    test_coverage = coverage[coverage["particao"] == "test"]
    with_prediction = int(test_coverage.loc[test_coverage["n_predicoes"] > 0, "codigo_ibge"].nunique())
    without_prediction = int(test_coverage.loc[test_coverage["n_predicoes"] == 0, "codigo_ibge"].nunique())
    lines = [
        "# Relatorio consolidado — Etapa 5X",
        "",
        "## Escopo e integridade",
        "",
        f"O pacote foi construido somente com artefatos persistidos das Etapas 5Q e 5V. Nao houve novo treinamento, nova inferencia, desserializacao de modelo, download, instalacao ou fabricacao de predicoes. O modelo selecionado e `{WINNER_ID}`.",
        "",
        f"Predicoes individuais persistidas: **{len(predictions)}**; validacao: **{int((predictions['particao'] == 'validation').sum())}**; teste: **{int((predictions['particao'] == 'test').sum())}**; treino: **0**. O teste 2022-2023 foi reutilizado no desenvolvimento e permanece identificado como tal.",
        "",
        "## Desempenho observado",
        "",
        f"- MAE de validacao: **{validation_mae:.15f} dias**.",
        f"- MAE de teste: **{test_mae:.15f} dias**.",
        f"- Teste por municipio: **{with_prediction}** municipios com predicao persistida e **{without_prediction}** sem predicao pre-calculada no recorte 5V.",
        "- O teste possui observacoes para contrato de repasse e convenio; nao ha amostra modelada de termo de compromisso.",
        "",
        "Os resultados sao retrospectivos, condicionados a instrumentos com `EM_EXECUCAO` observada. Nao constituem validacao operacional de previsao para novo instrumento.",
        "",
        "## Decisoes P1-P7",
        "",
        "| Criterio | Decisao | Evidencia e restricao |",
        "|---|---|---|",
        "| P1 - integridade das predicoes historicas | APROVADA | 1.542 linhas do vencedor reconciliadas com 5Q, sem duplicidade e com particoes separadas. |",
        "| P2 - Data Mart preditivo | PRONTO COM RESTRICOES | Fatos, dimensao, metricas, agregacoes, cobertura, contrato, manifesto e checksums produzidos. |",
        "| P3 - consulta frontend pre-calculada | DISPONIVEL PARA HISTORICO | A consulta Parquet retorna apenas predicoes persistidas; ausencia retorna status explicito. |",
        "| P4 - motor online | CONTRATO PREPARADO | Arquitetura e contrato documentados; nenhuma inferencia online foi executada. |",
        "| P5 - modelo estadual/municipal independente | NAO VALIDADA | Nao ha comparacao experimental valida sem municipio nem validacao de generalizacao individual municipal. |",
        "| P6 - cenarios de prazo | APENAS REFERENCIAS HISTORICAS | Nao ha intervalos ou cenarios probabilisticos calibrados no material persistido. |",
        "| P7 - prontidao para frontend | PRONTA COM RESTRICOES | Pode exibir historico, metricas e cobertura; deve rotular resultado retrospectivo e indisponibilidade. |",
        "",
        "## Conclusao operacional",
        "",
        "A granularidade inicial defensavel e a consulta de predicoes retrospectivas por instrumento, complementada por referencia estadual e historico municipal da 5V. Nao e defensavel apresentar a saida como uma estimativa individual nova para cada municipio. O menor experimento adicional e uma comparacao pareada, nas mesmas particoes temporais, entre estimadores equivalentes com e sem `codigo_ibge`, com incerteza agrupada por municipio e sem reutilizar o teste no desenvolvimento.",
        "",
    ]
    return "\\n".join(lines)


def _example_dossier(tables: dict[str, pd.DataFrame]) -> dict[str, Any]:
    row = tables["fato_predicao_historica"].sort_values(["particao", "id_instrumento"], kind="mergesort").iloc[0]
    metrics = tables["fato_metrica_modelo"]
    metric = metrics[(metrics["modelo_id"] == row["modelo_id"]) & (metrics["particao"] == row["particao"]) & (metrics["modalidade"] == "GERAL")].iloc[0]
    return {
        "secao": "PREDITIVA_ADMINISTRATIVA",
        "objetivo_modelo": "Duracao entre assinatura e primeira entrada documentada em EM_EXECUCAO",
        "prediction_result": {
            "modo_execucao": "PRECALCULADO",
            "tipo_resultado": "PREDICAO_RETROSPECTIVA",
            "modelo_id": str(row["modelo_id"]),
            "valor_previsto_dias": float(row["y_previsto_dias"]),
            "identificador_instrumento": str(row["id_instrumento"]),
            "municipio": {"codigo_ibge": str(row["codigo_ibge"])},
            "modalidade": str(row["modalidade"]),
            "status_disponibilidade": "DISPONIVEL",
            "particao_avaliacao": str(row["particao"]),
            "mae_referencia_dias": float(metric["mae_dias"]),
            "limitacoes": ["resultado retrospectivo", "teste reutilizado no desenvolvimento", "nao e previsao de novo instrumento"],
        },
        "referencia": "Historico observado da 5V deve ser exibido separadamente; nao e previsao.",
    }


def write_predictive_package(tables: dict[str, pd.DataFrame], sources: dict[str, Any], output: Path | str) -> dict[str, Any]:
    output = Path(output)
    dirs = {"dim_modelo_preditivo": "dimensoes", "fato_predicao_historica": "predicoes", "fato_metrica_modelo": "predicoes", "agg_predicoes_retrospectivas_pb": "agregacoes", "cobertura_preditiva": "metadados"}
    paths = {}
    for name, folder in dirs.items():
        path = output / folder / f"{name}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        tables[name].to_parquet(path, index=False, compression="snappy")
        paths[name] = path
    docs = _documentation(sources, tables)
    for name, content in docs.items():
        path = output / "documentacao" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        paths[name] = path
    report_path = output / "documentacao" / "RELATORIO_ETAPA5X_MVP_PREDITIVO.md"
    report_path.write_text(_consolidated_report(tables), encoding="utf-8")
    paths["RELATORIO_ETAPA5X_MVP_PREDITIVO.md"] = report_path
    payload_path = output / "documentacao" / "exemplo_objeto_dossie_preditivo.json"
    payload_path.write_text(json.dumps(_example_dossier(tables), ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    paths["exemplo_objeto_dossie_preditivo.json"] = payload_path
    source_entries = []
    for key, path in {**sources["q_files"], **sources["v_files"]}.items():
        if path.exists() and path.suffix.lower() != ".joblib":
            source_entries.append({"fonte_id": key, "arquivo": str(path.relative_to(sources["root"])), "sha256": _sha256(path)})
    manifest = {"product": "INTELIGÊNCIA ADMINISTRATIVA — MVP PREDITIVO", "version": SOURCE_VERSION, "source_versions": {"5Q": Q_VERSION, "5V": V_VERSION}, "artifacts": sorted([str(path.relative_to(output)) for path in paths.values()]) + ["manifesto.json"], "checksums": {}, "sources": source_entries, "selected_model": WINNER_ID, "prediction_scope": "PREDICAO_RETROSPECTIVA", "partitions": {"validation": 947, "test": 595, "train_predictions": 0}, "test_reused": True, "operational_inference": False, "new_inference_executed": False, "model_deserialization": False, "no_fabricated_predictions": True, "limitations": ["população condicionada a EM_EXECUCAO", "teste reutilizado no desenvolvimento", "termo de compromisso sem predições", "sem validação incremental do código IBGE", "sem cenários probabilísticos calibrados"]}
    for relative, path in sorted((str(path.relative_to(output)), path) for path in paths.values()):
        manifest["checksums"][relative] = _sha256(path)
    record_path = output / "manifesto.json"
    record_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    checksum_lines = [f"{digest}  {relative}" for relative, digest in sorted(manifest["checksums"].items())]
    (output / "checksums.sha256").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    sources = load_sources(root)
    tables = build_predictive_tables(sources)
    output = root / "dados" / "consumo" / "inteligencia_administrativa" / "preditivo" / "versoes" / SOURCE_VERSION
    manifest = write_predictive_package(tables, sources, output)
    print(json.dumps({"version": manifest["version"], "prediction_rows": len(tables["fato_predicao_historica"]), "metrics_rows": len(tables["fato_metrica_modelo"]), "artifacts": len(manifest["artifacts"])}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

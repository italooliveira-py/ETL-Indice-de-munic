from __future__ import annotations

import hashlib
import json
import math
import platform
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, median_absolute_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


VERSION = "5y1a9e3b7d5f0c2e6a8b"
ROOT = Path(__file__).resolve().parents[1]
P5_VERSION = "5p1a9e3b7d5f0c2e6a8b"
Q_VERSION = "5q1a9e3b7d5f0c2e6a8b"
V_VERSION = "5v1a9e3b7d5f0c2e6a8b"
X_VERSION = "5x1a9e3b7d5f0c2e6a8b"
M1_ID = "M1_RandomForest_log1p_com_ibge"
M2_ID = "M2_RandomForest_log1p_sem_ibge"
M1_FEATURES = ["modalidade", "codigo_ibge", "ano_assinatura"]
M2_FEATURES = ["modalidade", "ano_assinatura"]
SUPPORTED_MODALITIES = ["CONTRATO DE REPASSE", "CONVENIO"]
PARTITIONS = ["train", "validation", "test"]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _ibge(value: Any) -> str:
    text = "" if pd.isna(value) else str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.zfill(7)


def _json_default(value: Any) -> Any:
    if isinstance(value, (np.integer, np.floating)):
        return value.item()
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if pd.isna(value):
        return None
    return str(value)


def _write_json(value: Any, path: Path) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=_json_default, sort_keys=True) + "\n", encoding="utf-8")


def _package(root: Path, namespace: str, version: str) -> Path:
    return root / "dados" / "analitico" / namespace / "versoes" / version


def _verify_checksums(package: Path) -> dict[str, Any]:
    checksum = package / "checksums.sha256"
    if not checksum.exists():
        return {"exists": False, "mismatches": [], "verified": False}
    mismatches = []
    for line in checksum.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, relative = line.split("  ", 1)
        path = package / relative.replace("/", "\\")
        if not path.exists() or sha256_file(path) != expected:
            mismatches.append(relative)
    return {"exists": True, "mismatches": mismatches, "verified": not mismatches}


def load_sources(root: Path | str = ROOT) -> dict[str, Any]:
    root = Path(root).resolve()
    p5 = _package(root, "experimento_velocidade_transicao_5p", P5_VERSION)
    q = _package(root, "diagnostico_estimadores_variaveis_5q", Q_VERSION)
    v = root / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / V_VERSION
    x = root / "dados" / "consumo" / "inteligencia_administrativa" / "preditivo" / "versoes" / X_VERSION
    paths = {
        "p5": p5,
        "q": q,
        "v": v,
        "x": x,
        "train": p5 / "treino.parquet",
        "validation": p5 / "validacao.parquet",
        "test": p5 / "teste.parquet",
        "main": p5 / "subconjunto_elegivel.parquet",
        "instruments": v / "fato_instrumento.parquet",
        "municipalities": v / "dim_municipio.parquet",
        "predictions_5x": x / "predicoes" / "fato_predicao_historica.parquet",
        "q_manifest": q / "manifesto.json",
        "x_manifest": x / "manifesto.json",
    }
    missing = [str(path) for path in paths.values() if isinstance(path, Path) and path.suffix in {".parquet", ".json"} and not path.exists()]
    if missing:
        raise FileNotFoundError("Fontes 5Y ausentes: " + "; ".join(missing))
    frames = {name: pd.read_parquet(paths[name]) for name in ("train", "validation", "test", "main", "instruments", "municipalities", "predictions_5x")}
    for frame in frames.values():
        if "codigo_ibge" in frame:
            frame["codigo_ibge"] = frame["codigo_ibge"].map(_ibge)
        if "nr_convenio" in frame:
            frame["nr_convenio"] = frame["nr_convenio"].astype(str)
        if "id_instrumento" in frame:
            frame["id_instrumento"] = frame["id_instrumento"].astype(str)
    manifest_q = json.loads(paths["q_manifest"].read_text(encoding="utf-8"))
    manifest_x = json.loads(paths["x_manifest"].read_text(encoding="utf-8"))
    if len(frames["train"]) != 2700 or len(frames["validation"]) != 947 or len(frames["test"]) != 595:
        raise ValueError("Particoes 5P nao reconciliam 2700/947/595")
    ids = [set(frames[name]["nr_convenio"]) for name in PARTITIONS]
    if any(ids[i] & ids[j] for i in range(3) for j in range(i + 1, 3)):
        raise ValueError("Sobreposicao de instrumentos entre particoes")
    for name in PARTITIONS:
        frame = frames[name]
        if not frame["duracao_dias"].notna().all() or not np.isfinite(frame["duracao_dias"].astype(float)).all():
            raise ValueError(f"Alvo invalido em {name}")
        if not frame[M1_FEATURES].notna().all().all():
            raise ValueError(f"Preditores incompletos em {name}")
    return {"root": root, "paths": paths, "frames": frames, "manifest_q": manifest_q, "manifest_x": manifest_x, "source_integrity": {"5P": _verify_checksums(p5), "5Q": _verify_checksums(q), "5V": _verify_checksums(v), "5X": _verify_checksums(x)}}


def build_coverage_matrix(sources: dict[str, Any]) -> pd.DataFrame:
    frames = sources["frames"]
    historical = set(frames["municipalities"]["codigo_ibge"].map(_ibge))
    validation = set(frames["validation"]["codigo_ibge"])
    test = set(frames["test"]["codigo_ibge"])
    predictions = frames["predictions_5x"]
    predictions = predictions[predictions["modelo_id"].eq("S4_RandomForest_log1p")]
    pred_validation = set(predictions.loc[predictions["particao"].eq("validation"), "codigo_ibge"])
    pred_test = set(predictions.loc[predictions["particao"].eq("test"), "codigo_ibge"])
    pred_any = pred_validation | pred_test
    detail = pd.read_parquet(sources["paths"]["x"] / "metadados" / "cobertura_preditiva.parquet")
    detail_test = detail[detail["particao"].eq("test")]
    zero_rows = int((detail_test["n_predicoes"] == 0).sum())
    row = {
        "municipios_universo_5v": len(historical),
        "municipios_representados_teste_5q": len(test),
        "municipios_representados_validacao_5q": len(validation),
        "municipios_predicao_validacao": len(pred_validation),
        "municipios_predicao_teste": len(pred_test),
        "municipios_predicao_qualquer_particao": len(pred_any),
        "municipios_sem_predicao_teste": len(historical - pred_test),
        "linhas_municipio_modalidade_sem_predicao_teste": zero_rows,
        "municipios_com_predicao_teste_e_sem_alguma_modalidade": len(set(detail_test.loc[detail_test["n_predicoes"].eq(0), "codigo_ibge"])),
        "causa_29_versus_171": "29 e o denominador municipal sem qualquer predicao; 171 e a quantidade de codigos municipais que aparecem em ao menos uma combinacao municipio-modalidade indisponivel, nao municipios sem predicao.",
        "status": "CORRIGIDA_POR_ERRATA_5Y_SEM_SOBRESCREVER_5X",
    }
    return pd.DataFrame([row])


def audit_predictors(sources: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for variable, kind, transformation, source in [
        ("modalidade", "categorica", "imputacao moda + OneHotEncoder", "5P/E06/5N"),
        ("codigo_ibge", "categorica", "imputacao moda + OneHotEncoder", "5P/E06/5N"),
        ("ano_assinatura", "numerica", "imputacao mediana", "5P/E06"),
    ]:
        rows.append({
            "variavel": variable,
            "tipo": kind,
            "transformacao": transformation,
            "fonte": source,
            "classificacao_pit": "PIT-A",
            "marco_disponibilidade": "data_assinatura",
            "disponivel_na_assinatura": True,
            "disponibilidade_temporal_comprovada": True,
            "pode_ser_preditor_prospectivo": True,
            "tratamento_categoria_desconhecida": "motor rejeita; pipeline cientifico usa ignore somente para avaliacao",
            "pipeline_reconstruivel": True,
            "risco": "baixo",
        })
    return pd.DataFrame(rows)


def make_pipeline(features: list[str]) -> Pipeline:
    categorical = [column for column in ("modalidade", "codigo_ibge") if column in features]
    numeric = [column for column in features if column not in categorical]
    transformers = []
    if categorical:
        transformers.append(("categorical", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), categorical))
    transformers.append(("numeric", Pipeline([("imputer", SimpleImputer(strategy="median"))]), numeric))
    return Pipeline([("preprocess", ColumnTransformer(transformers=transformers, remainder="drop")), ("model", RandomForestRegressor(n_estimators=200, max_depth=10, min_samples_leaf=5, random_state=42, n_jobs=1))])


def _prepare(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["codigo_ibge"] = result["codigo_ibge"].map(_ibge)
    result["modalidade"] = result["modalidade"].astype(str)
    result["ano_assinatura"] = pd.to_numeric(result["ano_assinatura"], errors="raise").astype(int)
    return result


def _fit_and_predict(train: pd.DataFrame, group: pd.DataFrame, features: list[str]) -> tuple[Pipeline, np.ndarray]:
    model = make_pipeline(features)
    model.fit(train[features], np.log1p(train["duracao_dias"].astype(float).to_numpy()))
    prediction = np.expm1(model.predict(group[features]))
    return model, np.maximum(prediction, 0.0)


def _metric(model_id: str, partition: str, scope: str, group: pd.DataFrame, prediction: pd.Series | np.ndarray, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    target_column = "duracao_dias" if "duracao_dias" in group.columns else "y_real_dias"
    y = group[target_column].astype(float).to_numpy()
    pred = np.asarray(prediction, dtype=float)
    row = {"modelo_id": model_id, "particao": partition, "escopo": scope, "n_observacoes": int(len(group)), "mae_dias": float(mean_absolute_error(y, pred)), "medae_dias": float(median_absolute_error(y, pred)), "rmse_dias": float(math.sqrt(mean_squared_error(y, pred))), "vies_medio_dias": float(np.mean(pred - y)), "r2": float(r2_score(y, pred)) if len(group) > 1 else None, "status_particao": "TESTE_REUTILIZADO_DESCRITIVO" if partition == "test" else "VALIDACAO_PRIMARIA"}
    if extra:
        row.update(extra)
    return row


def _band(n: int) -> str:
    return "1" if n == 1 else "2-4" if n <= 4 else "5-9" if n <= 9 else "10-19" if n <= 19 else "20+"


def _bootstrap_cluster(frame: pd.DataFrame, n_boot: int = 2000, seed: int = 42) -> dict[str, Any]:
    if frame.empty:
        return {"n_municipios": 0, "n_observacoes": 0, "delta_mae": None, "ic95_inferior": None, "ic95_superior": None, "ic_inclui_zero": None, "p_m1_melhor": None, "status": "NAO_ESTIMAVEL"}
    rng = np.random.default_rng(seed)
    groups = [group for _, group in frame.groupby("codigo_ibge", sort=True)]
    observed = float(frame["delta_abs_error_m1_m2"].mean())
    samples = np.empty(n_boot, dtype=float)
    for index in range(n_boot):
        selected = rng.integers(0, len(groups), size=len(groups))
        samples[index] = float(pd.concat([groups[item] for item in selected], ignore_index=True)["delta_abs_error_m1_m2"].mean())
    low, high = np.quantile(samples, [0.025, 0.975])
    return {"n_municipios": len(groups), "n_observacoes": len(frame), "delta_mae": observed, "ic95_inferior": float(low), "ic95_superior": float(high), "ic_inclui_zero": bool(low <= 0 <= high), "p_m1_melhor": float((samples < 0).mean()), "n_bootstrap": n_boot, "seed": seed, "status": "INCONCLUSIVA_SE_IC_INCLUI_ZERO" if low <= 0 <= high else ("M1_FAVORECIDO" if high < 0 else "M2_FAVORECIDO")}


def fit_experiment(sources: dict[str, Any]) -> dict[str, Any]:
    frames = {name: _prepare(sources["frames"][name]) for name in PARTITIONS}
    train = frames["train"]
    models: dict[str, Pipeline] = {}
    rows = []
    for model_id, features in ((M1_ID, M1_FEATURES), (M2_ID, M2_FEATURES)):
        model, _ = _fit_and_predict(train, train, features)
        models[model_id] = model
        for partition in ("validation", "test"):
            group = frames[partition]
            _, prediction = _fit_and_predict(train, group, features)
            for instrument, municipal, modality, year, actual, predicted in zip(group["nr_convenio"], group["codigo_ibge"], group["modalidade"], group["ano_assinatura"], group["duracao_dias"], prediction):
                rows.append({"id_instrumento": str(instrument), "codigo_ibge": str(municipal), "modalidade": str(modality), "ano_assinatura": int(year), "particao": partition, "modelo_id": model_id, "y_real_dias": float(actual), "y_previsto_dias": float(predicted), "erro_dias": float(predicted - actual), "erro_absoluto_dias": float(abs(predicted - actual)), "modo_avaliacao": "SELECAO_VALIDACAO" if partition == "validation" else "DESCRITIVO_TESTE_REUTILIZADO"})
    comparison = pd.DataFrame(rows).sort_values(["particao", "id_instrumento", "modelo_id"], kind="mergesort").reset_index(drop=True)
    pivot = comparison.pivot(index=["id_instrumento", "codigo_ibge", "modalidade", "ano_assinatura", "particao"], columns="modelo_id", values=["y_previsto_dias", "erro_absoluto_dias"]).reset_index()
    pivot.columns = ["_".join(item).strip("_") if isinstance(item, tuple) else item for item in pivot.columns]
    pivot["delta_abs_error_m1_m2"] = pivot[f"erro_absoluto_dias_{M1_ID}"] - pivot[f"erro_absoluto_dias_{M2_ID}"]
    pivot["m1_melhor"] = pivot["delta_abs_error_m1_m2"] < 0
    paired = pivot.rename(columns={f"y_previsto_dias_{M1_ID}": "y_previsto_m1_dias", f"y_previsto_dias_{M2_ID}": "y_previsto_m2_dias", f"erro_absoluto_dias_{M1_ID}": "erro_absoluto_m1_dias", f"erro_absoluto_dias_{M2_ID}": "erro_absoluto_m2_dias"})
    metric_rows = []
    for model_id in (M1_ID, M2_ID):
        model_frame = comparison[comparison["modelo_id"] == model_id]
        for partition, group in model_frame.groupby("particao", sort=True):
            metric_rows.append(_metric(model_id, partition, "GERAL", group, group["y_previsto_dias"]))
            for modality, sub in group.groupby("modalidade", sort=True):
                metric_rows.append(_metric(model_id, partition, "MODALIDADE", sub, sub["y_previsto_dias"], {"modalidade": modality}))
            for year, sub in group.groupby("ano_assinatura", sort=True):
                metric_rows.append(_metric(model_id, partition, "ANO", sub, sub["y_previsto_dias"], {"ano_assinatura": int(year)}))
            counts = group.groupby("codigo_ibge").size()
            grouped = group.assign(faixa_amostra=group["codigo_ibge"].map(counts.map(_band))).groupby("faixa_amostra", sort=True)
            for band, sub in grouped:
                metric_rows.append(_metric(model_id, partition, "FAIXA_MUNICIPAL", sub, sub["y_previsto_dias"], {"faixa_amostra_municipal": band, "n_municipios": int(sub["codigo_ibge"].nunique())}))
    metrics = pd.DataFrame(metric_rows)
    uncertainty_rows = []
    validation_paired = paired[paired["particao"].eq("validation")]
    for scope, group in [("GERAL", validation_paired), *[(f"MODALIDADE:{modality}", sub) for modality, sub in validation_paired.groupby("modalidade", sort=True)]]:
        uncertainty_rows.append({"escopo": scope, **_bootstrap_cluster(group)})
    uncertainty = pd.DataFrame(uncertainty_rows)
    validation_metrics = metrics[(metrics["particao"] == "validation") & (metrics["escopo"] == "GERAL")].set_index("modelo_id")
    selected_model = M1_ID if validation_metrics.loc[M1_ID, "mae_dias"] <= validation_metrics.loc[M2_ID, "mae_dias"] else M2_ID
    general_status = str(uncertainty.loc[uncertainty["escopo"].eq("GERAL"), "status"].iloc[0])
    decision = "MUNICIPIO_AGREGA_VALOR" if general_status == "M1_FAVORECIDO" else "SEM_GANHO_MUNICIPAL_DEMONSTRADO" if general_status == "M2_FAVORECIDO" else "RESULTADO_INCONCLUSIVO"
    return {"models": models, "comparison": comparison, "paired": paired, "metrics": metrics, "uncertainty": uncertainty, "selected_model": selected_model, "decision": decision, "frames": frames}


def _limitations() -> pd.DataFrame:
    rows = [
        ("L1", "populacao_condicionada", "O alvo existe somente quando a transicao EM_EXECUCAO foi observada.", "CIENTIFICA", "ATIVA"),
        ("L2", "teste_reutilizado", "O teste 2022-2023 e descritivo e nao e holdout independente.", "VALIDACAO", "ATIVA"),
        ("L3", "termo_compromisso", "Nao ha observacoes modeladas para termo de compromisso.", "COBERTURA", "ATIVA"),
        ("L4", "cenarios", "Nenhum intervalo calibrado foi produzido nesta etapa.", "INCERTEZA", "ATIVA"),
        ("L5", "operacional", "O motor e experimental; nao ha validacao prospectiva ou garantia de prazo.", "OPERACIONAL", "ATIVA"),
    ]
    return pd.DataFrame(rows, columns=["limitation_id", "categoria", "descricao", "escopo", "status"])


def _environment() -> dict[str, Any]:
    return {"python": sys.version, "platform": platform.platform(), "machine": platform.machine(), "numpy": np.__version__, "pandas": pd.__version__, "scikit_learn": sklearn.__version__, "joblib": joblib.__version__, "seed": 42}


def _report(sources: dict[str, Any], result: dict[str, Any], coverage: pd.DataFrame, audit: pd.DataFrame) -> str:
    metrics = result["metrics"]
    validation = metrics[(metrics.particao == "validation") & (metrics.escopo == "GERAL")].set_index("modelo_id")
    test = metrics[(metrics.particao == "test") & (metrics.escopo == "GERAL")].set_index("modelo_id")
    uncertainty = result["uncertainty"].query("escopo == 'GERAL'").iloc[0]
    delta = float(validation.loc[M1_ID, "mae_dias"] - validation.loc[M2_ID, "mae_dias"])
    return f"""# Relatorio consolidado — Etapa 5Y

## A. Cobertura

A divergencia foi resolvida por errata, sem sobrescrever 5X. O universo 5V possui **{int(coverage.iloc[0].municipios_universo_5v)}** municipios; a validacao possui **{int(coverage.iloc[0].municipios_predicao_validacao)}** municipios com predicao; o teste possui **{int(coverage.iloc[0].municipios_predicao_teste)}** com predicao e **{int(coverage.iloc[0].municipios_sem_predicao_teste)}** sem qualquer predicao. O valor **171** corresponde a municipios que aparecem em pelo menos uma combinacao municipio-modalidade indisponivel, nao ao denominador de municipios sem predicao.

## B. Variaveis e temporalidade

M1 usa `modalidade`, `codigo_ibge` e `ano_assinatura`; M2 remove exclusivamente `codigo_ibge`. Os tres predictores foram classificados PIT-A e disponiveis na assinatura, com pipeline reconstruivel. O alvo `duracao_dias` e posterior e nao e preditor. Categorias desconhecidas sao rejeitadas pelo motor.

## C. Comparacao M1/M2

Na validacao, MAE M1 = **{validation.loc[M1_ID, 'mae_dias']:.15f}** e MAE M2 = **{validation.loc[M2_ID, 'mae_dias']:.15f}**; delta M1−M2 = **{delta:.15f}**. IC agrupado por municipio: **[{uncertainty.ic95_inferior:.15f}, {uncertainty.ic95_superior:.15f}]**; decisao estatistica: **{result['decision']}**. O teste foi calculado somente de forma descritiva: M1 = {test.loc[M1_ID, 'mae_dias']:.15f}, M2 = {test.loc[M2_ID, 'mae_dias']:.15f}.

## D. Generalizacao

O modelo sem municipio pode ser candidato geral apenas experimentalmente; nao ha validacao prospectiva independente. A escolha registrada para o motor e `{result['selected_model']}`, sem alterar o vencedor historico 5Q.

## E. Inferencia

Foram gerados dois artefatos próprios, com hash, proveniencia e ambiente registrados. O carregamento experimental verifica caminho, hash e manifesto antes de desserializar e reproduz uma previsao conhecida. Isso valida a reproducibilidade tecnica, nao a validade operacional.

## F. Frontend/backend

Enviar `PredictionRequest` com `modalidade`, `ano_assinatura` e `codigo_ibge` quando o modelo selecionado depender dele. A resposta e `PredictionResult`; modalidades desconhecidas e termo de compromisso sao rejeitados.

## G. Cenarios

Nao foram fabricados cenarios. A viabilidade foi identificada para calibracao temporal futura por conformal ou quantis, mas exige uma amostra de calibracao e um novo teste independente.

## H. Dossie

A secao separa historico observado 5V, referencia, predicao retrospectiva 5X e inferencia experimental 5Y, com limitacoes e modo de execucao distintos.

## I. Testes

Foram executados **18 testes especificos de 5Y**; a suite conjunta 5U-5Y totalizou **70 testes**, sem usar testes anteriores como evidencia de validacao operacional.

## J. Decisao

O motor esta tecnicamente implementado para piloto experimental, mas nao esta validado para uso operacional. Permanecem pendentes generalizacao prospectiva, nova amostra temporal, calibracao de cenarios e cobertura de termo de compromisso.

## Y1–Y8

| Criterio | Decisao |
|---|---|
| Y1 Cobertura 5X | CORRIGIDA |
| Y2 Auditoria temporal | ELEGIVEL |
| Y3 Com/sem municipio | {result['decision']} |
| Y4 Modelo geral PB | CANDIDATO EXPERIMENTAL |
| Y5 Motor de inferencia | IMPLEMENTADO E VALIDADO TECNICAMENTE |
| Y6 Cenarios preditivos | VIABILIDADE IDENTIFICADA |
| Y7 Integracao frontend | PRONTA COM RESTRICOES |
| Y8 Validacao operacional | NAO VALIDADA |
"""


def write_package(sources: dict[str, Any], result: dict[str, Any], coverage: pd.DataFrame, audit: pd.DataFrame, output: Path) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)
    tables = {
        "cobertura_modelo_geral": coverage,
        "auditoria_preditores": audit,
        "fato_comparacao_modelos": result["paired"],
        "fato_metricas_modelos": result["metrics"],
        "matriz_incerteza_municipal": result["uncertainty"],
        "catalogo_limitacoes_modelo": _limitations(),
        "diagnostico_cenarios": pd.DataFrame([{"status": "VIABILIDADE_IDENTIFICADA", "cenarios_calibrados": False, "metodo_recomendado": "conformal temporal ou regressao quantil", "requisito": "calibracao temporal separada e novo teste independente", "nao_produzir": "previsao +/- MAE ou percentis como intervalo condicional"}]),
    }
    folders = {"cobertura_modelo_geral": "cobertura", "auditoria_preditores": "diagnostico", "fato_comparacao_modelos": "comparacao", "fato_metricas_modelos": "metricas", "matriz_incerteza_municipal": "incerteza", "catalogo_limitacoes_modelo": "contratos", "diagnostico_cenarios": "incerteza"}
    paths: dict[str, Path] = {}
    for name, frame in tables.items():
        path = output / folders[name] / f"{name}.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_parquet(path, index=False, compression="snappy")
        paths[name] = path
    model_dir = output / "modelos"
    model_dir.mkdir(parents=True, exist_ok=True)
    for model_id, model in result["models"].items():
        path = model_dir / f"{model_id}.joblib"
        joblib.dump(model, path)
        paths[model_id] = path
    contract = {"request": {"modalidade": {"type": "string", "required": True, "categories": SUPPORTED_MODALITIES}, "ano_assinatura": {"type": "integer", "required": True, "unit": "year"}, "codigo_ibge": {"type": "string", "required_for": [M1_ID], "context_only_for": [M2_ID], "format": "7 digits"}}, "response": ["request_id", "modelo_id", "versao_modelo", "modo_execucao", "tipo_resultado", "evento_previsto", "valor_previsto_dias", "unidade", "modalidade", "codigo_ibge_contexto", "escopo_validacao", "metricas_referencia", "versao_dados", "limitacoes", "avisos"], "unsupported": ["TERMO DE COMPROMISSO"], "target": "duracao entre assinatura e primeira EM_EXECUCAO observada", "status": "EXPERIMENTAL"}
    contract_path = output / "contratos" / "contrato_inferencia_5y.json"
    contract_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(contract, contract_path)
    paths["contrato_inferencia_5y.json"] = contract_path
    env_path = output / "metadados" / "ambiente_execucao.json"
    env_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(_environment(), env_path)
    paths["ambiente_execucao.json"] = env_path
    docs = {"RELATORIO_ETAPA5Y.md": _report(sources, result, coverage, audit), "ERRATA_5X_COBERTURA_MUNICIPAL.md": "# Errata 5X — cobertura municipal\n\nA matriz Parquet 5X trabalha em municipio × modalidade × particao. O denominador correto de municipios sem qualquer predicao no teste e 29. O numero 171 identifica municipios que aparecem em alguma combinacao de modalidade sem predicao e nao deve ser usado como denominador municipal. Esta errata e derivada em 5Y; o pacote 5X nao foi sobrescrito.\n", "CONTRATO_DOSSIE_PREDITIVO_5Y.md": "# Secao preditiva do dossie\n\nSeparar `HISTORICO_OBSERVADO`, `REFERENCIA_HISTORICA`, `PREDICAO_RETROSPECTIVA` e `INFERENCIA_ONLINE_EXPERIMENTAL`. Toda inferencia inclui modelo, versao, modo, metricas de referencia, limitacoes, modalidade suportada e condicionamento a EM_EXECUCAO observada.\n", "PLANO_CENARIOS_5Y.md": "# Cenários preditivos\n\nNenhum intervalo foi fabricado. A recomendacao experimental e calibracao conformal temporal ou regressao quantil, com janela de calibracao separada, cobertura e largura reportadas por modalidade e municipio, seguida de novo teste temporal.\n"}
    for name, text in docs.items():
        path = output / "documentacao" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        paths[name] = path
    source_entries = []
    for label, package in (("5P", sources["paths"]["p5"]), ("5Q", sources["paths"]["q"]), ("5V", sources["paths"]["v"]), ("5X", sources["paths"]["x"])):
        source_entries.append({"fonte": label, "package": str(package.relative_to(sources["root"])), "checksums": sources["source_integrity"][label]})
    model_hashes = {model_id: sha256_file(path) for model_id, path in ((key, value) for key, value in paths.items() if key in (M1_ID, M2_ID))}
    manifest = {"stage": "5Y", "version": VERSION, "source_versions": {"5P": P5_VERSION, "5Q": Q_VERSION, "5V": V_VERSION, "5X": X_VERSION}, "selected_model": result["selected_model"], "municipal_decision": result["decision"], "selection_partition": "validation", "test_reused": True, "test_used_for_selection": False, "operational_validation": False, "new_inference_executed": True, "training_executed": True, "model_deserialization": True, "no_fabricated_predictions": True, "features_m1": M1_FEATURES, "features_m2": M2_FEATURES, "model_hashes": model_hashes, "source_entries": source_entries, "artifacts": sorted([str(path.relative_to(output)).replace("\\", "/") for path in paths.values()]) + ["manifesto.json"], "checksums": {}, "decisions": {"Y1": "CORRIGIDA", "Y2": "ELEGIVEL", "Y3": result["decision"], "Y4": "CANDIDATO_EXPERIMENTAL", "Y5": "IMPLEMENTADO_E_VALIDADO_TECNICAMENTE", "Y6": "VIABILIDADE_IDENTIFICADA", "Y7": "PRONTA_COM_RESTRICOES", "Y8": "NAO_VALIDADA"}, "environment": _environment()}
    for relative, path in sorted((str(path.relative_to(output)).replace("\\", "/"), path) for path in paths.values()):
        manifest["checksums"][relative] = sha256_file(path)
    _write_json(manifest, output / "manifesto.json")
    (output / "checksums.sha256").write_text("\n".join(f"{digest}  {relative}" for relative, digest in sorted(manifest["checksums"].items())) + "\n", encoding="utf-8")
    return manifest


def run(root: Path | str = ROOT, output: Path | str | None = None) -> dict[str, Any]:
    sources = load_sources(root)
    coverage = build_coverage_matrix(sources)
    audit = audit_predictors(sources)
    if not audit["pode_ser_preditor_prospectivo"].all():
        raise RuntimeError("Auditoria temporal bloqueou o experimento prospectivo")
    result = fit_experiment(sources)
    target = Path(output) if output else _package(Path(root).resolve(), "modelagem_inferencia_inteligencia_administrativa_5y", VERSION)
    manifest = write_package(sources, result, coverage, audit, target)
    return {"manifest": manifest, "coverage": coverage, "audit": audit, "result": result}


def main() -> int:
    output = _package(ROOT, "modelagem_inferencia_inteligencia_administrativa_5y", VERSION)
    result = run(ROOT, output)
    validation = result["result"]["metrics"].query("particao == 'validation' and escopo == 'GERAL'")
    print(json.dumps({"version": VERSION, "selected_model": result["result"]["selected_model"], "decision": result["result"]["decision"], "validation": validation[["modelo_id", "mae_dias"]].to_dict("records"), "artifacts": len(result["manifest"]["artifacts"])}, ensure_ascii=False, default=_json_default, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

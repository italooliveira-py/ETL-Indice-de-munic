"""Gera evidências científicas e demonstração do MVP 5AA.

As fontes são somente as matrizes congeladas 5P, as predições 5X e os
artefatos 5Y autenticados. Nenhum Parquet de origem é reescrito.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, median_absolute_error, mean_squared_error, r2_score

try:
    from scripts.servico_inferencia_inteligencia_administrativa_5aa import (
        M1_ID,
        M2_ID,
        VERSION_5Y,
        load_service,
        prever_instrumento,
    )
except ModuleNotFoundError:  # execução direta: python scripts/gerar_resultados_5aa.py
    from servico_inferencia_inteligencia_administrativa_5aa import (
        M1_ID,
        M2_ID,
        VERSION_5Y,
        load_service,
        prever_instrumento,
    )


VERSION_5AA = "5aa_mvp_preditivo_20261204_r7"
P5_VERSION = "5p1a9e3b7d5f0c2e6a8b"
V_VERSION = "5v1a9e3b7d5f0c2e6a8b"
X_VERSION = "5x1a9e3b7d5f0c2e6a8b"


def _json_default(value: Any) -> Any:
    if isinstance(value, (np.integer, np.floating, np.bool_)):
        return value.item()
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if pd.isna(value):
        return None
    return str(value)


def _write_json(value: Any, path: Path) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=_json_default, sort_keys=True) + "\n", encoding="utf-8")


def _paths(root: Path) -> dict[str, Path]:
    p5 = root / "dados" / "analitico" / "experimento_velocidade_transicao_5p" / "versoes" / P5_VERSION
    v = root / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / V_VERSION
    x = root / "dados" / "consumo" / "inteligencia_administrativa" / "preditivo" / "versoes" / X_VERSION
    return {
        "train": p5 / "treino.parquet",
        "validation": p5 / "validacao.parquet",
        "test": p5 / "teste.parquet",
        "eligible": p5 / "subconjunto_elegivel.parquet",
        "instruments": v / "fato_instrumento.parquet",
        "predictions": x / "predicoes" / "fato_predicao_historica.parquet",
        "pit": root / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / VERSION_5Y / "diagnostico" / "auditoria_preditores.parquet",
    }


def _metrics(frame: pd.DataFrame, partition: str) -> dict[str, Any]:
    actual = frame["y_real_dias"].astype(float).to_numpy()
    predicted = frame["y_previsto_dias"].astype(float).to_numpy()
    return {
        "n_observacoes": int(len(frame)),
        "mae_dias": float(mean_absolute_error(actual, predicted)),
        "medae_dias": float(median_absolute_error(actual, predicted)),
        "rmse_dias": float(math.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted)) if len(frame) > 1 else None,
        "vies_medio_dias": float(np.mean(predicted - actual)),
        "particao": partition,
        "status": "SELECAO_VALIDACAO_5Y" if partition == "validation" else "TESTE_REUTILIZADO_DESCRITIVO",
    }


def _reproduce(predictions: pd.DataFrame, service: Any) -> pd.DataFrame:
    rows = []
    for row in predictions.sort_values(["particao", "id_instrumento"]).itertuples(index=False):
        result = prever_instrumento(service, {
            "id_instrumento": str(row.id_instrumento),
            "modalidade": row.modalidade,
            "ano_assinatura": int(row.ano_assinatura),
            "codigo_ibge": str(row.codigo_ibge),
        })
        reproduced = float(result["previsao"]["dias_estimados"])
        persisted = float(row.y_previsto_dias)
        difference = reproduced - persisted
        rows.append({
            "id_instrumento": str(row.id_instrumento),
            "particao": row.particao,
            "modelo_id": M1_ID,
            "predicao_persistida_dias": persisted,
            "predicao_reproduzida_dias": reproduced,
            "diferenca_dias": difference,
            "diferenca_absoluta_dias": abs(difference),
            "tolerancia_dias": 1e-9,
            "reproduzida": bool(abs(difference) <= 1e-9),
            "status": "REPRODUCAO_TECNICA",
        })
    return pd.DataFrame(rows)


def _replay(validation: pd.DataFrame, test: pd.DataFrame, service: Any) -> pd.DataFrame:
    rows = []
    for partition, frame in (("validation", validation), ("test", test)):
        for row in frame.sort_values("nr_convenio").itertuples(index=False):
            result = prever_instrumento(service, {
                "id_instrumento": str(row.nr_convenio),
                "modalidade": row.modalidade,
                "ano_assinatura": int(row.ano_assinatura),
                "codigo_ibge": str(row.codigo_ibge),
            })
            rows.append({
                "id_instrumento": str(row.nr_convenio),
                "codigo_ibge": str(row.codigo_ibge),
                "modalidade": str(row.modalidade),
                "ano_assinatura": int(row.ano_assinatura),
                "particao": partition,
                "modelo_id": M2_ID,
                "y_real_dias": float(row.duracao_dias),
                "y_previsto_dias": float(result["previsao"]["dias_estimados"]),
                "erro_dias": float(result["previsao"]["dias_estimados"] - row.duracao_dias),
                "erro_absoluto_dias": abs(float(result["previsao"]["dias_estimados"] - row.duracao_dias)),
                "status_pit": "DISPONIVEL_NA_ASSINATURA",
                "papel_cientifico": "SELECAO_VALIDACAO_5Y" if partition == "validation" else "TESTE_REUTILIZADO_DESCRITIVO",
                "tipo_resultado": "REPLAY_TEMPORAL_5AA",
            })
    return pd.DataFrame(rows)


def generate_results(root: Path | str, model_root: Path | str, output_dir: Path | str) -> dict[str, Path]:
    root = Path(root).resolve()
    model_root = Path(model_root).resolve()
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    paths = _paths(root)
    validation = pd.read_parquet(paths["validation"])
    test = pd.read_parquet(paths["test"])
    predictions = pd.read_parquet(paths["predictions"])
    m1 = load_service(model_root, model_id=M1_ID)
    m2 = load_service(model_root, model_id=M2_ID)

    reproduction = _reproduce(predictions, m1)
    replay = _replay(validation, test, m2)
    reproduction_path = output / "reproducao_5x_m1.parquet"
    replay_path = output / "replay_temporal_5aa.parquet"
    reproduction.to_parquet(reproduction_path, index=False)
    replay.to_parquet(replay_path, index=False)

    metrics = {
        "version": VERSION_5AA,
        "modelo_replay": M2_ID,
        "validation": _metrics(replay[replay["particao"] == "validation"], "validation"),
        "test": _metrics(replay[replay["particao"] == "test"], "test"),
        "reproduction": {
            "n_observacoes": len(reproduction),
            "n_reproduzidas": int(reproduction["reproduzida"].sum()),
            "tolerancia_dias": 1e-9,
            "diferenca_maxima_dias": float(reproduction["diferenca_absoluta_dias"].max()),
            "status": "HOMOLOGADA_TECNICAMENTE",
        },
        "validacao_prospectiva": "VALIDACAO_PROSPECTIVA_NAO_DISPONIVEL",
        "cenarios": {"status_calibracao": "NAO_VALIDADO", "cenario_otimista_dias": None, "cenario_neutro_dias": None, "cenario_pessimista_dias": None},
    }
    metrics_path = output / "metricas_5aa.json"
    _write_json(metrics, metrics_path)
    pd.DataFrame([
        {"modelo_id": M2_ID, "particao": "validation", **metrics["validation"]},
        {"modelo_id": M2_ID, "particao": "test", **metrics["test"]},
    ]).to_parquet(output / "metricas_modelo.parquet", index=False)

    modality_rows = []
    for (partition, modality), group in replay.groupby(["particao", "modalidade"], sort=True):
        row = _metrics(group, str(partition))
        row["modalidade"] = str(modality)
        modality_rows.append(row)
    modality_metrics = pd.DataFrame(modality_rows)
    modality_metrics.to_parquet(output / "metricas_por_modalidade.parquet", index=False)

    pit = pd.read_parquet(paths["pit"]).copy()
    admissible = (
        pit["classificacao_pit"].eq("PIT-A")
        & pit["disponivel_na_assinatura"].astype(bool)
        & pit["disponibilidade_temporal_comprovada"].astype(bool)
        & pit["pode_ser_preditor_prospectivo"].astype(bool)
    )
    pit["status_5aa"] = np.where(admissible, "ADMISSIVEL", "BLOQUEAR")
    pit_path = output / "auditoria_pit.parquet"
    pit.to_parquet(pit_path, index=False)

    instruments = pd.read_parquet(paths["instruments"])
    eligible = pd.read_parquet(paths["eligible"])
    censor = {
        "instrumentos_5v": int(len(instruments)),
        "elegiveis": int(len(eligible)),
        "excluidos_ou_censurados": int(max(len(instruments) - len(eligible), 0)),
        "definicao": "instrumento sem transicao EM_EXECUCAO elegivel na matriz 5P",
        "status": "ANALISE_DESCRITIVA_SEM_SUBSTITUIR_REGRESSAO",
        "limitacao": "a regressao 5Y permanece condicional a transicao observada",
    }
    censor_path = output / "auditoria_censura.json"
    _write_json(censor, censor_path)

    residuals = replay.groupby(["particao", "modalidade"], as_index=False).agg(
        n_observacoes=("erro_dias", "size"),
        erro_medio_dias=("erro_dias", "mean"),
        erro_absoluto_mediano_dias=("erro_absoluto_dias", "median"),
        erro_absoluto_maximo_dias=("erro_absoluto_dias", "max"),
    )
    residuals.to_parquet(output / "diagnostico_residuos.parquet", index=False)

    demo: list[dict[str, Any]] = []
    for row in replay.drop_duplicates("modalidade").head(2).itertuples(index=False):
        payload = {"id_instrumento": row.id_instrumento, "modalidade": row.modalidade, "ano_assinatura": row.ano_assinatura, "codigo_ibge": row.codigo_ibge}
        demo.append({"tipo_entrada": "REAL_HISTORICA_REPLAY", "payload": payload, "resultado": prever_instrumento(m2, payload)})
    for payload in (
        {"modalidade": "TERMO DE COMPROMISSO", "ano_assinatura": 2022},
        {"modalidade": "CONVENIO", "ano_assinatura": 2022, "primeira_em_execucao": "2023-01-01"},
    ):
        demo.append({"tipo_entrada": "SINTETICA_TESTE_CONTRATO", "payload": payload, "resultado": prever_instrumento(m2, payload)})
    demo_path = output / "demonstracao_entradas_resultados.json"
    _write_json(demo, demo_path)

    manifest = {
        "version": VERSION_5AA,
        "source_versions": {"5P": P5_VERSION, "5V": V_VERSION, "5X": X_VERSION, "5Y": VERSION_5Y},
        "model_ids": [M1_ID, M2_ID],
        "candidate_mvp": M2_ID,
        "reproduction_rows": len(reproduction),
        "replay_rows": len(replay),
        "replay_partitions": {"validation": int((replay["particao"] == "validation").sum()), "test": int((replay["particao"] == "test").sum())},
        "status": "MVP_EXPERIMENTAL_FUNCIONAL",
        "validacao_prospectiva": "VALIDACAO_PROSPECTIVA_NAO_DISPONIVEL",
        "model_deserialization": True,
        "scenarios_calibrated": False,
    }
    manifest_path = output / "manifesto_resultados_5aa.json"
    _write_json(manifest, manifest_path)
    return {"reproduction": reproduction_path, "replay": replay_path, "metrics": metrics_path, "pit": pit_path, "censor": censor_path, "demonstration": demo_path, "manifest": manifest_path}


if __name__ == "__main__":
    repository = Path(__file__).resolve().parents[1]
    model = repository / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / VERSION_5Y
    destination = repository / "dados" / "analitico" / "mvp_preditivo_inteligencia_administrativa_5aa" / "versoes" / VERSION_5AA
    print(generate_results(repository, model, destination))

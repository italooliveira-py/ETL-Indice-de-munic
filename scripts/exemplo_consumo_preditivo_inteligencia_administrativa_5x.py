from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


VERSION = "5x1a9e3b7d5f0c2e6a8b"


class PredictivePackage:
    def __init__(self, root: Path, tables: dict[str, pd.DataFrame], record: dict[str, Any]):
        self.root = root
        self.tables = tables
        self.record = record


def load_predictive_package(package_dir: Path | str) -> PredictivePackage:
    root = Path(package_dir).resolve()
    record = json.loads((root / "manifesto.json").read_text(encoding="utf-8"))
    paths = {
        "models": root / "dimensoes" / "dim_modelo_preditivo.parquet",
        "predictions": root / "predicoes" / "fato_predicao_historica.parquet",
        "metrics": root / "predicoes" / "fato_metrica_modelo.parquet",
        "retrospective": root / "agregacoes" / "agg_predicoes_retrospectivas_pb.parquet",
        "coverage": root / "metadados" / "cobertura_preditiva.parquet",
    }
    return PredictivePackage(root, {name: pd.read_parquet(path) for name, path in paths.items()}, record)


def _json_value(value: Any) -> Any:
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if pd.isna(value):
        return None
    return value.item() if hasattr(value, "item") else value


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return [{key: _json_value(value) for key, value in row.items()} for row in frame.to_dict(orient="records")]


def query_prediction(package: PredictivePackage, instrument_id: str, model_id: str = "S4_RandomForest_log1p", partition: str | None = None) -> dict[str, Any]:
    frame = package.tables["predictions"]
    result = frame[(frame["id_instrumento"].astype(str) == str(instrument_id)) & (frame["modelo_id"] == model_id)]
    if partition is not None:
        result = result[result["particao"] == partition]
    if result.empty:
        return {
            "request_id": None,
            "modo_execucao": "PRECALCULADO",
            "tipo_resultado": "PREDICAO_RETROSPECTIVA",
            "modelo_id": model_id,
            "versao_modelo": package.record.get("source_versions", {}).get("5Q"),
            "evento_previsto": "assinatura até primeira EM_EXECUCAO",
            "unidade": "dias",
            "valor_previsto_dias": None,
            "identificador_instrumento": str(instrument_id),
            "municipio": None,
            "modalidade": None,
            "status_disponibilidade": "PREDICAO_PRECALCULADA_INDISPONIVEL",
            "escopo_validacao": "não aplicável sem linha persistida",
            "mae_referencia_dias": None,
            "particao_avaliacao": partition,
            "fonte_predicao": "fato_predicao_historica.parquet",
            "versao_dados": package.record.get("version"),
            "limitacoes": ["não gerar valor substituto", "não executar inferência oculta"],
            "avisos": ["A ausência não representa duração zero."],
        }
    row = result.iloc[0]
    metric = package.tables["metrics"][(package.tables["metrics"]["modelo_id"] == model_id) & (package.tables["metrics"]["particao"] == row["particao"]) & (package.tables["metrics"]["modalidade"] == "GERAL")]
    return {
        "request_id": None,
        "modo_execucao": "PRECALCULADO",
        "tipo_resultado": "PREDICAO_RETROSPECTIVA",
        "modelo_id": model_id,
        "versao_modelo": package.record.get("source_versions", {}).get("5Q"),
        "evento_previsto": "assinatura até primeira EM_EXECUCAO",
        "unidade": "dias",
        "valor_previsto_dias": _json_value(row["y_previsto_dias"]),
        "identificador_instrumento": str(row["id_instrumento"]),
        "municipio": {"codigo_ibge": str(row["codigo_ibge"])},
        "modalidade": row["modalidade"],
        "status_disponibilidade": "DISPONIVEL",
        "escopo_validacao": "retrospectivo; população condicionada a EM_EXECUCAO",
        "mae_referencia_dias": _json_value(metric.iloc[0]["mae_dias"]) if len(metric) else None,
        "particao_avaliacao": row["particao"],
        "fonte_predicao": row["fonte_id"],
        "versao_dados": row["versao_dados"],
        "limitacoes": ["teste reutilizado no desenvolvimento", "não é previsão de novo instrumento", "não é calibração municipal"],
        "avisos": ["Resultado retrospectivo pré-calculado."],
    }


def query_metrics(package: PredictivePackage, model_id: str = "S4_RandomForest_log1p", modalidade: str = "GERAL") -> pd.DataFrame:
    frame = package.tables["metrics"]
    return frame[(frame["modelo_id"] == model_id) & (frame["modalidade"] == modalidade)].sort_values("particao").reset_index(drop=True)


def query_coverage(package: PredictivePackage, codigo_ibge: str | None = None, modalidade: str | None = None) -> pd.DataFrame:
    frame = package.tables["coverage"]
    if codigo_ibge is not None:
        frame = frame[frame["codigo_ibge"].astype(str) == str(codigo_ibge).zfill(7)]
    if modalidade is not None:
        frame = frame[frame["modalidade"] == modalidade]
    return frame.reset_index(drop=True)


def build_predictive_dossier(package: PredictivePackage, instrument_id: str) -> dict[str, Any]:
    prediction = query_prediction(package, instrument_id)
    return {
        "secao": "PREDITIVA_ADMINISTRATIVA",
        "objetivo_modelo": "Duração entre assinatura e primeira entrada documentada em EM_EXECUCAO",
        "prediction_result": prediction,
        "metricas_modelo": _records(query_metrics(package)),
        "cobertura": _records(query_coverage(package, prediction.get("municipio", {}).get("codigo_ibge") if prediction.get("municipio") else None, prediction.get("modalidade"))),
        "referencia": "Consultar separadamente as referências históricas observadas da 5V; elas não são previsões.",
    }


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    package = load_predictive_package(root / "dados" / "consumo" / "inteligencia_administrativa" / "preditivo" / "versoes" / VERSION)
    instrument_id = str(package.tables["predictions"].iloc[0]["id_instrumento"])
    print(json.dumps(build_predictive_dossier(package, instrument_id), ensure_ascii=False, default=str, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Camada somente leitura para consumo da distribuição 5Z.

O módulo lê apenas Parquets administrativos e preditivos. Não importa modelos,
não desserializa ``.joblib`` e não executa treinamento ou inferência nova.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


VERSION_5V = "5v1a9e3b7d5f0c2e6a8b"
VERSION_5X = "5x1a9e3b7d5f0c2e6a8b"
MODEL_5X = "S4_RandomForest_log1p"
PRODUCT = "INTELIGÊNCIA ADMINISTRATIVA"


_ADMINISTRATIVE_FILES = {
    "municipal_stats": "agg_historico_municipal.parquet",
    "references": "agg_referencia_estadual.parquet",
    "state_transitions": "agg_transicoes_estado.parquet",
    "sources": "catalogo_fontes.parquet",
    "coverage_queries": "cobertura_consultas.parquet",
    "states": "dim_estado_administrativo.parquet",
    "events_dim": "dim_evento_analitico.parquet",
    "phases": "dim_fase_administrativa.parquet",
    "modalities": "dim_modalidade.parquet",
    "municipalities": "dim_municipio.parquet",
    "episodes": "fato_episodio_analise_externa.parquet",
    "events": "fato_evento_administrativo.parquet",
    "instruments": "fato_instrumento.parquet",
    "transitions": "fato_transicao_administrativa.parquet",
}

_PREDICTIVE_FILES = {
    "predictive_aggregate": "agregacoes/agg_predicoes_retrospectivas_pb.parquet",
    "model_dimension": "dimensoes/dim_modelo_preditivo.parquet",
    "predictive_coverage": "metadados/cobertura_preditiva.parquet",
    "metrics": "predicoes/fato_metrica_modelo.parquet",
    "predictions": "predicoes/fato_predicao_historica.parquet",
}


@dataclass(frozen=True)
class DistributionBundle:
    root: Path
    tables: dict[str, pd.DataFrame]
    metadata: dict[str, Any]


def _json_value(value: Any) -> Any:
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, (np.integer, np.floating, np.bool_)):
        return value.item()
    if value is None:
        return None
    try:
        if bool(pd.isna(value)):
            return None
    except (TypeError, ValueError):
        pass
    return value


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return [
        {key: _json_value(value) for key, value in row.items()}
        for row in frame.to_dict(orient="records")
    ]


def _code(value: Any) -> str:
    text = "" if value is None or pd.isna(value) else str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.zfill(7)


def _resolve_paths(root: Path) -> tuple[dict[str, Path], dict[str, Any]]:
    package_admin = root / "administrativo"
    package_pred = root / "preditivo"
    if package_admin.exists() and package_pred.exists():
        admin_base = package_admin
        pred_base = package_pred
        metadata = {"source_versions": {"5V": VERSION_5V, "5X": VERSION_5X}, "layout": "5Z"}
    else:
        admin_base = root / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / VERSION_5V
        pred_base = root / "dados" / "consumo" / "inteligencia_administrativa" / "preditivo" / "versoes" / VERSION_5X
        metadata = {"source_versions": {"5V": VERSION_5V, "5X": VERSION_5X}, "layout": "source"}

    paths = {name: admin_base / relative for name, relative in _ADMINISTRATIVE_FILES.items()}
    paths.update({name: pred_base / relative for name, relative in _PREDICTIVE_FILES.items()})
    missing = [str(path) for path in paths.values() if not path.exists()]
    if missing:
        raise FileNotFoundError("Artefatos 5Z ausentes: " + ", ".join(sorted(missing)))
    return paths, metadata


def load_bundle(bundle_dir: Path | str) -> DistributionBundle:
    root = Path(bundle_dir).resolve()
    paths, metadata = _resolve_paths(root)
    tables = {name: pd.read_parquet(path) for name, path in paths.items()}
    metadata.update({"table_count": len(tables), "product": PRODUCT})
    return DistributionBundle(root=root, tables=tables, metadata=metadata)


def listar_municipios(bundle: DistributionBundle, codigo_ibge: str | None = None) -> list[dict[str, Any]]:
    frame = bundle.tables["municipalities"].copy()
    if codigo_ibge is not None:
        frame = frame[frame["codigo_ibge"].map(_code) == _code(codigo_ibge)]
    return _records(frame.sort_values("codigo_ibge"))


def listar_modalidades(bundle: DistributionBundle, modalidade: str | None = None) -> list[dict[str, Any]]:
    frame = bundle.tables["modalities"].copy()
    if modalidade is not None:
        frame = frame[frame["modalidade"] == str(modalidade).strip().upper()]
    return _records(frame.sort_values("modalidade"))


def listar_instrumentos(
    bundle: DistributionBundle,
    municipio: str | None = None,
    modalidade: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    frame = bundle.tables["instruments"].copy()
    if municipio is not None:
        frame = frame[frame["codigo_ibge"].map(_code) == _code(municipio)]
    if modalidade is not None:
        frame = frame[frame["modalidade"] == str(modalidade).strip().upper()]
    frame = frame.sort_values("instrument_id")
    if limit is not None:
        frame = frame.head(max(int(limit), 0))
    return _records(frame)


def consultar_historico_instrumento(bundle: DistributionBundle, id_instrumento: str) -> dict[str, Any]:
    instrument_id = str(id_instrumento)
    instruments = bundle.tables["instruments"]
    selected = instruments[instruments["instrument_id"].astype(str) == instrument_id]
    if selected.empty:
        return {
            "status": "INDISPONIVEL",
            "id_instrumento": instrument_id,
            "instrumento": None,
            "eventos": [],
            "transicoes": [],
            "episodios": [],
            "avisos": ["Instrumento não encontrado no Data Mart administrativo."],
        }
    instrument = selected.iloc[0]
    select_children = lambda key: bundle.tables[key][bundle.tables[key]["instrument_id"].astype(str) == instrument_id]
    return {
        "status": "DISPONIVEL",
        "id_instrumento": instrument_id,
        "instrumento": _records(selected)[0],
        "eventos": _records(select_children("events")),
        "transicoes": _records(select_children("transitions")),
        "episodios": _records(select_children("episodes")),
        "limitacoes": ["Histórico observado; não é previsão individual."],
    }


def consultar_indicadores_administrativos(
    bundle: DistributionBundle,
    municipio: str | None = None,
    modalidade: str | None = None,
) -> list[dict[str, Any]]:
    frame = bundle.tables["municipal_stats"].copy()
    if municipio is not None:
        frame = frame[frame["codigo_ibge"].map(_code) == _code(municipio)]
    if modalidade is not None:
        frame = frame[frame["modalidade"] == str(modalidade).strip().upper()]
    return _records(frame)


def consultar_referencia_estadual(
    bundle: DistributionBundle,
    modalidade: str | None = None,
    evento: str | None = None,
    metodo: str | None = None,
    uf: str | None = None,
) -> list[dict[str, Any]]:
    frame = bundle.tables["references"].copy()
    if modalidade is not None:
        frame = frame[frame["modalidade"] == str(modalidade).strip().upper()]
    if evento is not None:
        frame = frame[frame["evento_id"] == evento]
    if metodo is not None:
        frame = frame[frame["metodo"] == metodo]
    if uf is not None:
        frame = frame[frame["uf"].astype(str).str.zfill(2) == str(uf).zfill(2)]
    return _records(frame)


def _prediction_unavailable(
    instrument_id: str,
    modalidade: str | None = None,
    partition: str | None = None,
) -> dict[str, Any]:
    limitations = ["Não gerar valor substituto.", "Não executar inferência oculta."]
    if modalidade == "TERMO DE COMPROMISSO":
        limitations.append("TERMO DE COMPROMISSO não possui modelo 5X.")
    return {
        "status": "RETROSPECTIVO",
        "status_disponibilidade": "INDISPONIVEL",
        "modo_execucao": "PRECALCULADO",
        "tipo_resultado": "PREDICAO_RETROSPECTIVA",
        "id_instrumento": instrument_id,
        "modelo_id": MODEL_5X,
        "versao_modelo": VERSION_5X,
        "particao": partition,
        "valor_previsto_dias": None,
        "limitacoes": limitations,
        "avisos": ["A ausência não representa duração zero."],
    }


def consultar_predicao_historica(
    bundle: DistributionBundle,
    id_instrumento: str,
    partition: str | None = None,
) -> dict[str, Any]:
    instrument_id = str(id_instrumento)
    frame = bundle.tables["predictions"]
    result = frame[(frame["id_instrumento"].astype(str) == instrument_id) & (frame["modelo_id"] == MODEL_5X)]
    if partition is not None:
        result = result[result["particao"] == partition]
    if result.empty:
        instruments = bundle.tables["instruments"]
        rows = instruments[instruments["instrument_id"].astype(str) == instrument_id]
        modality = str(rows.iloc[0]["modalidade"]) if not rows.empty else None
        return _prediction_unavailable(instrument_id, modality, partition)
    row = result.iloc[0]
    metrics = bundle.tables["metrics"]
    metric = metrics[
        (metrics["modelo_id"] == MODEL_5X)
        & (metrics["particao"] == row["particao"])
        & (metrics["modalidade"] == "GERAL")
    ]
    payload = _records(result)[0]
    return {
        "status": "RETROSPECTIVO",
        "status_disponibilidade": "DISPONIVEL",
        "modo_execucao": "PRECALCULADO",
        "tipo_resultado": "PREDICAO_RETROSPECTIVA",
        "id_instrumento": instrument_id,
        "modelo_id": MODEL_5X,
        "versao_modelo": VERSION_5X,
        "particao": payload.get("particao"),
        "particao_origem": payload.get("particao_origem"),
        "valor_previsto_dias": payload.get("y_previsto_dias"),
        "erro_absoluto_dias": payload.get("erro_absoluto_dias"),
        "modalidade": payload.get("modalidade"),
        "codigo_ibge": payload.get("codigo_ibge"),
        "metrica_referencia": _records(metric)[0] if not metric.empty else None,
        "limitacoes": ["Teste reutilizado no desenvolvimento.", "Não é previsão de novo instrumento."],
        "avisos": ["Resultado retrospectivo pré-calculado."],
    }


def consultar_cobertura_preditiva(
    bundle: DistributionBundle,
    municipio: str | None = None,
    modalidade: str | None = None,
) -> list[dict[str, Any]]:
    frame = bundle.tables["predictive_coverage"].copy()
    if municipio is not None:
        frame = frame[frame["codigo_ibge"].map(_code) == _code(municipio)]
    if modalidade is not None:
        frame = frame[frame["modalidade"] == str(modalidade).strip().upper()]
    return _records(frame)


def prever_tempo_administrativo(bundle: DistributionBundle, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "BLOQUEADO",
        "modo_execucao": "INFERENCIA_EXPERIMENTAL",
        "tipo_resultado": "INFERENCIA_EXPERIMENTAL",
        "payload_recebido": {"modalidade": payload.get("modalidade"), "ano_assinatura": payload.get("ano_assinatura")},
        "motivo": "A inferência 5Y exige desserialização controlada de .joblib e não é habilitada no pacote frontend.",
        "limitacoes": ["5Y não validada prospectivamente.", "Cenários preditivos não calibrados."],
    }


def gerar_dossie_administrativo(
    bundle: DistributionBundle,
    municipio: str,
    modalidade: str,
    id_instrumento: str | None = None,
) -> dict[str, Any]:
    instruments = listar_instrumentos(bundle, municipio, modalidade)
    if not instruments:
        return {
            "status": "INDISPONIVEL",
            "produto": PRODUCT,
            "codigo_ibge": _code(municipio),
            "modalidade": modalidade,
            "historico_observado": [],
            "referencia_estadual": [],
            "predicao_retrospectiva": _prediction_unavailable(str(id_instrumento or ""), modalidade),
            "inferencia_experimental": prever_tempo_administrativo(bundle, {"modalidade": modalidade}),
            "avisos": ["Não há instrumentos para o filtro informado."],
        }
    selected_id = str(id_instrumento or instruments[0]["instrument_id"])
    selected = next((row for row in instruments if str(row["instrument_id"]) == selected_id), instruments[0])
    history = consultar_historico_instrumento(bundle, selected_id)
    uf = str(selected.get("uf", ""))
    return {
        "status": "DISPONIVEL",
        "produto": PRODUCT,
        "codigo_ibge": _code(municipio),
        "modalidade": modalidade,
        "instrumento_selecionado": selected_id,
        "quantidade_instrumentos": len(instruments),
        "historico_observado": history,
        "referencia_estadual": consultar_referencia_estadual(bundle, modalidade=modalidade, uf=uf),
        "predicao_retrospectiva": consultar_predicao_historica(bundle, selected_id),
        "inferencia_experimental": prever_tempo_administrativo(bundle, {"modalidade": modalidade}),
        "limitacoes": ["Histórico observado e referência estadual são descritivos.", "Predição 5X é retrospectiva.", "Inferência 5Y está bloqueada no pacote frontend."],
    }


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    bundle = load_bundle(root)
    print(json.dumps(gerar_dossie_administrativo(bundle, "0000000", "CONVENIO"), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

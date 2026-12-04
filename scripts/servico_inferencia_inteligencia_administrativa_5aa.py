"""Serviço experimental 5AA sobre os modelos locais autenticados da 5Y.

Este módulo não treina, não baixa dados e não altera artefatos científicos.
O carregamento de um modelo ocorre somente depois de validar o manifesto, o
SHA-256, a origem 5Y e o ambiente registrado.
"""

from __future__ import annotations

import hashlib
import json
import platform
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import joblib
import numpy as np
import pandas as pd
import sklearn


VERSION_5Y = "5y1a9e3b7d5f0c2e6a8b"
M1_ID = "M1_RandomForest_log1p_com_ibge"
M2_ID = "M2_RandomForest_log1p_sem_ibge"
SUPPORTED_MODALITIES = {"CONTRATO DE REPASSE", "CONVENIO"}
MODEL_IDS = (M1_ID, M2_ID)
TRUSTED_MODEL_HASHES = {
    M1_ID: "655395f196718022dac3a42ff7c949124bac104348e9f27273fdc74a2e1f86e5",
    M2_ID: "a43f39393bd032e7ff4212b79305cff65754fd319d0ebbdee00029bf3ff49eca",
}
M1_FEATURES = ["modalidade", "codigo_ibge", "ano_assinatura"]
M2_FEATURES = ["modalidade", "ano_assinatura"]
ALLOWED_INPUT_FIELDS = {
    "id_instrumento",
    "request_id",
    "modalidade",
    "ano_assinatura",
    "data_assinatura",
    "codigo_ibge",
}
POSTERIOR_FIELDS = {
    "primeira_em_execucao",
    "data_primeiro_EM_EXECUCAO",
    "ultima_data_historico",
    "ultimo_estado_observado",
    "y_real_dias",
    "duracao_dias",
    "pagamentos",
    "estado_final",
}


class ModelLoadError(RuntimeError):
    """Falha de autenticidade, compatibilidade ou carregamento do modelo."""


@dataclass(frozen=True)
class PredictionService:
    root: Path
    record: dict[str, Any]
    environment: dict[str, Any]
    model_id: str
    model: Any
    categories: dict[str, list[str]]
    metrics: dict[str, Any]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _ibge(value: Any) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return ""
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.zfill(7)


def _manifest_paths(root: Path) -> tuple[Path, Path]:
    package_manifest = root / "manifestos" / "manifesto_modelos_5aa.json"
    if package_manifest.exists():
        environment = root / "metadados" / "ambiente_execucao.json"
        return package_manifest, environment
    return root / "manifesto.json", root / "metadados" / "ambiente_execucao.json"


def _load_categories(root: Path, model_id: str) -> dict[str, list[str]]:
    comparison = root / "comparacao" / "fato_comparacao_modelos.parquet"
    if not comparison.exists():
        comparison = root / "metadados" / "categorias_modelos.parquet"
    if not comparison.exists():
        raise ModelLoadError("Categorias do modelo ausentes")
    frame = pd.read_parquet(comparison)
    categories = {"modalidade": sorted(frame["modalidade"].dropna().astype(str).str.upper().unique().tolist())}
    if model_id == M1_ID:
        categories["codigo_ibge"] = sorted(frame["codigo_ibge"].dropna().map(_ibge).unique().tolist())
    return categories


def _load_metrics(root: Path, model_id: str) -> dict[str, Any]:
    candidates = [
        root / "metricas" / "fato_metricas_modelos.parquet",
        root / "resultados" / "metricas_modelo.parquet",
    ]
    for path in candidates:
        if path.exists():
            frame = pd.read_parquet(path)
            selected = frame[(frame["modelo_id"] == model_id) & (frame["particao"] == "validation")]
            if "escopo" in selected.columns:
                selected = selected[selected["escopo"] == "GERAL"]
            if not selected.empty:
                return {key: (None if pd.isna(value) else value.item() if hasattr(value, "item") else value) for key, value in selected.iloc[0].to_dict().items()}
    return {}


def _validate_environment(expected: dict[str, Any]) -> None:
    current = {
        "python": sys.version,
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
    }
    expected_python = str(expected.get("python", "")).split(" (")[0]
    current_python = sys.version.split(" (")[0]
    if expected_python != current_python:
        raise ModelLoadError("AMBIENTE_PYTHON_INCOMPATIVEL")
    for key in ("numpy", "pandas", "scikit_learn", "joblib"):
        if expected.get(key) != current[key]:
            raise ModelLoadError(f"AMBIENTE_{key.upper()}_INCOMPATIVEL")
    expected_platform = str(expected.get("platform", ""))
    if expected_platform and not expected_platform.startswith(platform.system() + "-"):
        raise ModelLoadError("AMBIENTE_PLATAFORMA_INCOMPATIVEL")
    if expected.get("machine") and str(expected["machine"]).upper() != platform.machine().upper():
        raise ModelLoadError("AMBIENTE_ARQUITETURA_INCOMPATIVEL")


def load_service(model_root: Path | str, model_id: str | None = None) -> PredictionService:
    root = Path(model_root).resolve()
    manifest_path, environment_path = _manifest_paths(root)
    if not manifest_path.exists() or not environment_path.exists():
        raise ModelLoadError("MANIFESTO_OU_AMBIENTE_AUSENTE")
    record = json.loads(manifest_path.read_text(encoding="utf-8"))
    if record.get("stage") not in ("5Y", "5AA") or record.get("model_deserialization") is not True:
        raise ModelLoadError("ORIGEM_MODELO_NAO_AUTORIZADA")
    selected = model_id or record.get("selected_model") or M2_ID
    if selected not in MODEL_IDS:
        raise ModelLoadError("MODELO_NAO_AUTORIZADO")
    model_path = root / "modelos" / f"{selected}.joblib"
    expected_hash = record.get("model_hashes", {}).get(selected)
    trusted_hash = TRUSTED_MODEL_HASHES[selected]
    if expected_hash != trusted_hash or not model_path.exists() or _sha256(model_path) != trusted_hash:
        raise ModelLoadError("HASH_MODELO_NAO_VERIFICADO")
    environment = json.loads(environment_path.read_text(encoding="utf-8"))
    _validate_environment(environment)
    try:
        model = joblib.load(model_path)
    except Exception as exc:  # pragma: no cover - concrete exception depends on artifact
        raise ModelLoadError("DESSERIALIZACAO_FALHOU") from exc
    return PredictionService(
        root=root,
        record=record,
        environment=environment,
        model_id=selected,
        model=model,
        categories=_load_categories(root, selected),
        metrics=_load_metrics(root, selected),
    )


def listar_modelos_disponiveis(service: PredictionService) -> list[dict[str, Any]]:
    return [
        {
            "modelo_id": model_id,
            "versao_modelo": VERSION_5Y,
            "features": M1_FEATURES if model_id == M1_ID else M2_FEATURES,
            "hash_sha256": service.record.get("model_hashes", {}).get(model_id),
            "candidato_mvp": model_id == M2_ID,
            "status_cientifico": "EXPERIMENTAL",
        }
        for model_id in MODEL_IDS
        if service.record.get("model_hashes", {}).get(model_id)
    ]


def validar_entrada_preditiva(service: PredictionService, payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {"valida": False, "codigo_erro": "PAYLOAD_INVALIDO", "mensagem": "Payload deve ser objeto JSON."}
    posterior = sorted(set(payload) & POSTERIOR_FIELDS)
    if posterior:
        return {"valida": False, "codigo_erro": "CAMPO_POSTERIOR_A_ASSINATURA", "campos": posterior}
    unknown = sorted(set(payload) - ALLOWED_INPUT_FIELDS)
    if unknown:
        return {"valida": False, "codigo_erro": "CAMPOS_DESCONHECIDOS", "campos": unknown}
    modalidade = str(payload.get("modalidade", "")).strip().upper()
    if modalidade not in SUPPORTED_MODALITIES:
        return {"valida": False, "codigo_erro": "MODALIDADE_NAO_SUPORTADA", "modalidade": modalidade}
    try:
        ano = int(payload.get("ano_assinatura"))
    except (TypeError, ValueError):
        return {"valida": False, "codigo_erro": "ANO_ASSINATURA_INVALIDO"}
    if ano < 1900 or ano > 2100:
        return {"valida": False, "codigo_erro": "ANO_ASSINATURA_INVALIDO"}
    if payload.get("data_assinatura") is not None:
        try:
            if pd.Timestamp(payload["data_assinatura"]).year != ano:
                return {"valida": False, "codigo_erro": "DATA_ASSINATURA_INCOMPATIVEL"}
        except (TypeError, ValueError):
            return {"valida": False, "codigo_erro": "DATA_ASSINATURA_INVALIDA"}
    code = _ibge(payload.get("codigo_ibge")) if payload.get("codigo_ibge") is not None else None
    if service.model_id == M1_ID:
        if not code or len(code) != 7 or not code.isdigit():
            return {"valida": False, "codigo_erro": "CODIGO_IBGE_OBRIGATORIO"}
        if code not in service.categories.get("codigo_ibge", []):
            return {"valida": False, "codigo_erro": "CATEGORIA_IBGE_DESCONHECIDA", "codigo_ibge": code}
    return {"valida": True, "codigo_erro": None, "normalizado": {"modalidade": modalidade, "ano_assinatura": ano, "codigo_ibge": code}}


def _invalid_result(payload: Any, validation: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "INVALIDO",
        "codigo_erro": validation.get("codigo_erro", "PAYLOAD_INVALIDO"),
        "mensagem": validation.get("mensagem", "Entrada recusada pelo contrato 5AA."),
        "entrada": payload,
        "limitacoes": ["Nenhuma inferência foi executada para esta entrada."],
    }


def prever_instrumento(service: PredictionService, payload: dict[str, Any]) -> dict[str, Any]:
    validation = validar_entrada_preditiva(service, payload)
    if not validation["valida"]:
        return _invalid_result(payload, validation)
    normalized = validation["normalizado"]
    features = M1_FEATURES if service.model_id == M1_ID else M2_FEATURES
    frame = pd.DataFrame([{key: normalized[key] for key in features}], columns=features)
    try:
        predicted_log = float(service.model.predict(frame)[0])
        predicted = float(max(np.expm1(predicted_log), 0.0))
    except Exception as exc:
        return {
            "status": "INVALIDO",
            "codigo_erro": "INFERENCIA_FALHOU",
            "mensagem": "O modelo não produziu uma saída utilizável para esta entrada.",
            "detalhe_tecnico": type(exc).__name__,
            "entrada": payload,
            "limitacoes": ["Nenhuma inferência válida foi disponibilizada para esta entrada."],
        }
    if not np.isfinite(predicted_log) or not np.isfinite(predicted):
        return {
            "status": "INVALIDO",
            "codigo_erro": "PREDICAO_NAO_FINITA",
            "mensagem": "A saída do modelo não é finita.",
            "entrada": payload,
            "limitacoes": ["Nenhuma inferência válida foi disponibilizada para esta entrada."],
        }
    request_id = str(payload.get("request_id") or f"5aa-{uuid.uuid4().hex[:16]}")
    return {
        "status": "EXPERIMENTAL",
        "funcionalidade": "previsao_tempo_administrativo",
        "request_id": request_id,
        "instrumento": {"identificador": payload.get("id_instrumento"), "modalidade": normalized["modalidade"]},
        "previsao": {
            "alvo": "dias_assinatura_ate_primeira_observacao_em_execucao",
            "dias_estimados": predicted,
            "cenario_otimista_dias": None,
            "cenario_neutro_dias": None,
            "cenario_pessimista_dias": None,
            "metodo_incerteza": None,
            "nivel_cobertura": None,
            "status_calibracao": "NAO_VALIDADO",
        },
        "modelo": {"id": service.model_id, "versao": VERSION_5Y, "features": features},
        "validacao": {
            "status_pit": "DISPONIVEL_NA_ASSINATURA",
            "status_cientifico": "EXPERIMENTAL",
            "limitacoes": [
                "Populacao condicionada a EM_EXECUCAO observada.",
                "Sem validacao prospectiva independente.",
                "A duracao estimada nao e promessa de data de execucao.",
            ],
        },
    }


def prever_lote(service: PredictionService, payloads: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for payload in payloads:
        identifier = str(payload.get("id_instrumento")) if isinstance(payload, dict) and payload.get("id_instrumento") is not None else ""
        if identifier and identifier in seen:
            results.append({"status": "INVALIDO", "codigo_erro": "DUPLICIDADE_LOTE", "id_instrumento": identifier})
            continue
        if identifier:
            seen.add(identifier)
        results.append(prever_instrumento(service, payload))
    return results


def consultar_predicao_historica(bundle: Any, id_instrumento: str) -> dict[str, Any]:
    """Consulta a predição 5X persistida sem executar inferência nova."""
    try:
        from scripts.consumir_inteligencia_administrativa_5z import consultar_predicao_historica as _query
    except ModuleNotFoundError:
        from consumir_inteligencia_administrativa_5z import consultar_predicao_historica as _query

    return _query(bundle, str(id_instrumento))


def consultar_cobertura_preditiva(bundle: Any, municipio: str | None = None, modalidade: str | None = None) -> list[dict[str, Any]]:
    """Consulta a cobertura 5X persistida."""
    try:
        from scripts.consumir_inteligencia_administrativa_5z import consultar_cobertura_preditiva as _query
    except ModuleNotFoundError:
        from consumir_inteligencia_administrativa_5z import consultar_cobertura_preditiva as _query

    return _query(bundle, municipio, modalidade)


def consultar_metricas_modelo(service: PredictionService) -> dict[str, Any]:
    return {
        "modelo_id": service.model_id,
        "versao_modelo": VERSION_5Y,
        "status": "EXPERIMENTAL",
        "metricas_validacao": service.metrics,
        "validacao_prospectiva": "VALIDACAO_PROSPECTIVA_NAO_DISPONIVEL",
        "cenarios": {"status_calibracao": "NAO_VALIDADO", "intervalos_disponiveis": False},
    }


def _replay_result(service: PredictionService, instrument_id: str) -> dict[str, Any]:
    replay_path = service.root / "resultados" / "replay_temporal_5aa.parquet"
    if not replay_path.exists():
        return {
            "status": "INDISPONIVEL",
            "tipo_resultado": "REPLAY_TEMPORAL_5AA",
            "id_instrumento": instrument_id,
            "limitacoes": ["Replay pré-processado não está anexado a este diretório de modelo."],
        }
    frame = pd.read_parquet(replay_path)
    rows = frame[frame["id_instrumento"].astype(str) == str(instrument_id)]
    if rows.empty:
        return {"status": "INDISPONIVEL", "tipo_resultado": "REPLAY_TEMPORAL_5AA", "id_instrumento": instrument_id}
    row = rows.iloc[0]
    return {
        "status": "REPLAY_TEMPORAL",
        "tipo_resultado": "REPLAY_TEMPORAL_5AA",
        "id_instrumento": instrument_id,
        "modelo_id": row["modelo_id"],
        "particao": row["particao"],
        "valor_previsto_dias": float(row["y_previsto_dias"]),
        "valor_observado_dias": float(row["y_real_dias"]),
        "erro_absoluto_dias": float(row["erro_absoluto_dias"]),
        "papel_cientifico": row["papel_cientifico"],
    }


def gerar_dossie_com_previsao(
    bundle: Any,
    service: PredictionService,
    municipio: str,
    modalidade: str,
    id_instrumento: str | None = None,
) -> dict[str, Any]:
    """Acrescenta inferência 5AA ao dossiê 5Z sem misturar naturezas."""
    try:
        from scripts.consumir_inteligencia_administrativa_5z import gerar_dossie_administrativo
    except ModuleNotFoundError:
        from consumir_inteligencia_administrativa_5z import gerar_dossie_administrativo

    instruments = bundle.tables["instruments"]
    selected = instruments[
        (instruments["codigo_ibge"].map(lambda value: str(value).split(".")[0].zfill(7)) == str(municipio).zfill(7))
        & (instruments["modalidade"] == str(modalidade).strip().upper())
    ]
    instrument_found = bool(
        id_instrumento is not None
        and selected["instrument_id"].astype(str).eq(str(id_instrumento)).any()
    )
    if id_instrumento is not None and not instrument_found:
        dossier = gerar_dossie_administrativo(bundle, municipio, modalidade, None)
        return {
            "status": "INDISPONIVEL",
            "produto": dossier.get("produto"),
            "codigo_ibge": str(municipio).zfill(7),
            "modalidade": str(modalidade).strip().upper(),
            "id_instrumento": str(id_instrumento),
            "codigo_erro": "INSTRUMENTO_NAO_ENCONTRADO",
            "predicao_retrospectiva": consultar_predicao_historica(bundle, str(id_instrumento)),
            "inferencia_experimental_5aa": _invalid_result(
                {"id_instrumento": str(id_instrumento)},
                {"codigo_erro": "INSTRUMENTO_NAO_ENCONTRADO", "mensagem": "Instrumento não encontrado no filtro informado."},
            ),
            "replay_temporal_5aa": {"status": "INDISPONIVEL", "tipo_resultado": "REPLAY_TEMPORAL_5AA", "id_instrumento": str(id_instrumento)},
            "previsao_operacional": {"status": "NAO_VALIDADO"},
            "limitacoes_5aa": ["Nenhum instrumento alternativo foi selecionado automaticamente."],
        }
    dossier = gerar_dossie_administrativo(bundle, municipio, modalidade, id_instrumento)
    if selected.empty:
        experimental = prever_instrumento(service, {"modalidade": modalidade})
        replay = {"status": "INDISPONIVEL", "tipo_resultado": "REPLAY_TEMPORAL_5AA", "id_instrumento": id_instrumento}
    else:
        row = selected[selected["instrument_id"].astype(str) == str(id_instrumento)].iloc[0] if id_instrumento and not selected[selected["instrument_id"].astype(str) == str(id_instrumento)].empty else selected.iloc[0]
        signature_date = pd.Timestamp(row["data_assinatura"])
        payload = {"id_instrumento": str(row["instrument_id"]), "modalidade": str(row["modalidade"]), "ano_assinatura": int(signature_date.year), "data_assinatura": signature_date.isoformat(), "codigo_ibge": _ibge(row["codigo_ibge"])}
        experimental = prever_instrumento(service, payload)
        replay = _replay_result(service, str(row["instrument_id"]))
    dossier["inferencia_experimental_5aa"] = experimental
    dossier["replay_temporal_5aa"] = replay
    dossier["previsao_operacional"] = {"status": "NAO_VALIDADO", "mensagem": "Não há validação prospectiva independente."}
    dossier["limitacoes_5aa"] = ["Resultado experimental condicionado ao alvo observado.", "Cenários não calibrados."]
    return dossier


if __name__ == "__main__":
    repository = Path(__file__).resolve().parents[1]
    model_root = repository / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / VERSION_5Y
    service = load_service(model_root)
    print(json.dumps(prever_instrumento(service, {"modalidade": "CONTRATO DE REPASSE", "ano_assinatura": 2022}), ensure_ascii=False, indent=2))

from __future__ import annotations

import hashlib
import json
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn


VERSION = "5y1a9e3b7d5f0c2e6a8b"
M1_ID = "M1_RandomForest_log1p_com_ibge"
M2_ID = "M2_RandomForest_log1p_sem_ibge"
SUPPORTED_MODALITIES = {"CONTRATO DE REPASSE", "CONVENIO"}


class InputValidationError(ValueError):
    pass


@dataclass(frozen=True)
class PredictionRequest:
    modalidade: str
    ano_assinatura: int
    codigo_ibge: str | None = None
    request_id: str | None = None


class EnginePackage:
    def __init__(self, root: Path, record: dict[str, Any], model: Any, model_id: str, categories: dict[str, list[str]], metrics: dict[str, Any]):
        self.root = root
        self.record = record
        self.model = model
        self.model_id = model_id
        self.categories = categories
        self.metrics = metrics


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _ibge(value: Any) -> str:
    text = "" if value is None or pd.isna(value) else str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.zfill(7)


def _load_categories(root: Path, model_id: str) -> dict[str, list[str]]:
    audit = pd.read_parquet(root / "diagnostico" / "auditoria_preditores.parquet")
    experiment = pd.read_parquet(root / "comparacao" / "fato_comparacao_modelos.parquet")
    categories = {"modalidade": sorted(experiment["modalidade"].dropna().astype(str).unique().tolist())}
    if model_id == M1_ID:
        categories["codigo_ibge"] = sorted(experiment["codigo_ibge"].dropna().map(_ibge).unique().tolist())
    if audit.empty:
        raise RuntimeError("Auditoria de preditores ausente")
    return categories


def load_engine(package_dir: Path | str, model_id: str | None = None) -> EnginePackage:
    root = Path(package_dir).resolve()
    record = json.loads((root / "manifesto.json").read_text(encoding="utf-8"))
    selected = model_id or record["selected_model"]
    if selected not in (M1_ID, M2_ID):
        raise RuntimeError(f"Modelo 5Y nao autorizado: {selected}")
    relative = Path("modelos") / f"{selected}.joblib"
    model_path = (root / relative).resolve()
    if root not in model_path.parents:
        raise RuntimeError("Caminho do modelo fora do pacote 5Y")
    expected = record.get("model_hashes", {}).get(selected)
    if not expected or not model_path.exists() or _sha256(model_path) != expected:
        raise RuntimeError("Hash/proveniencia do modelo 5Y nao verificado")
    if record.get("stage") != "5Y" or not record.get("training_executed"):
        raise RuntimeError("Manifesto nao identifica artefato 5Y proprio")
    environment_path = root / "metadados" / "ambiente_execucao.json"
    if not environment_path.exists():
        raise RuntimeError("Ambiente de execucao nao registrado")
    expected_environment = json.loads(environment_path.read_text(encoding="utf-8"))
    current_environment = {"python": sys.version, "numpy": np.__version__, "pandas": pd.__version__, "scikit_learn": sklearn.__version__, "joblib": joblib.__version__}
    expected_python = ".".join(str(expected_environment.get("python", "")).split()[0].split(".")[:2])
    current_python = ".".join(sys.version.split()[0].split(".")[:2])
    if expected_python != current_python or any(expected_environment.get(key) != value for key, value in current_environment.items() if key != "python"):
        raise RuntimeError("Ambiente de bibliotecas incompatível com o artefato 5Y")
    model = joblib.load(model_path)
    metrics_frame = pd.read_parquet(root / "metricas" / "fato_metricas_modelos.parquet")
    selected_metric = metrics_frame[(metrics_frame["modelo_id"] == selected) & (metrics_frame["particao"] == "validation") & (metrics_frame["escopo"] == "GERAL")]
    metrics = selected_metric.iloc[0].to_dict() if not selected_metric.empty else {}
    return EnginePackage(root, record, model, selected, _load_categories(root, selected), metrics)


def _validate(request: PredictionRequest, package: EnginePackage) -> tuple[str, int, str | None]:
    modality = str(request.modalidade).strip().upper()
    if modality not in SUPPORTED_MODALITIES:
        raise InputValidationError("MODALIDADE_NAO_SUPORTADA")
    try:
        year = int(request.ano_assinatura)
    except (TypeError, ValueError) as exc:
        raise InputValidationError("ANO_ASSINATURA_INVALIDO") from exc
    if year < 1900 or year > 2100:
        raise InputValidationError("ANO_ASSINATURA_INVALIDO")
    code = _ibge(request.codigo_ibge) if request.codigo_ibge is not None else None
    if package.model_id == M1_ID:
        if code is None or len(code) != 7 or not code.isdigit():
            raise InputValidationError("CODIGO_IBGE_OBRIGATORIO")
        if code not in package.categories.get("codigo_ibge", []):
            raise InputValidationError("CATEGORIA_IBGE_DESCONHECIDA")
    return modality, year, code


def predict(package: EnginePackage, request: PredictionRequest) -> dict[str, Any]:
    modality, year, code = _validate(request, package)
    row = {"modalidade": [modality], "ano_assinatura": [year]}
    if package.model_id == M1_ID:
        row["codigo_ibge"] = [code]
    features = ["modalidade", "codigo_ibge", "ano_assinatura"] if package.model_id == M1_ID else ["modalidade", "ano_assinatura"]
    frame = pd.DataFrame(row)[features]
    predicted_log = float(package.model.predict(frame)[0])
    predicted = float(max(np.expm1(predicted_log), 0.0))
    request_id = request.request_id or f"5y-{uuid.uuid4().hex[:16]}"
    return {
        "request_id": request_id,
        "modelo_id": package.model_id,
        "versao_modelo": VERSION,
        "modo_execucao": "INFERENCIA_ONLINE_EXPERIMENTAL",
        "tipo_resultado": "INFERENCIA_EXPERIMENTAL",
        "evento_previsto": "assinatura ate primeira EM_EXECUCAO observada",
        "valor_previsto_dias": predicted,
        "unidade": "dias",
        "modalidade": modality,
        "codigo_ibge_contexto": code,
        "escopo_validacao": "validacao retrospectiva; teste 2022-2023 reutilizado e nao usado na selecao",
        "status_disponibilidade": "DISPONIVEL",
        "metricas_referencia": {"mae_validacao_dias": package.metrics.get("mae_dias"), "n_validacao": package.metrics.get("n_observacoes")},
        "versao_dados": VERSION,
        "limitacoes": ["populacao condicionada a EM_EXECUCAO observada", "sem validacao prospectiva independente", "nao e promessa de prazo", "termo de compromisso nao suportado"],
        "avisos": ["resultado experimental; nao usar como data garantida de execucao"],
    }


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    package = load_engine(root / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / VERSION)
    request = PredictionRequest(modalidade="CONTRATO DE REPASSE", ano_assinatura=2022, codigo_ibge="2512077")
    print(json.dumps(predict(package, request), ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Contratos e validações do pacote de transferência para a modelagem E06."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


MAIN_FEATURES = ["ano_origem", "modalidade", "historico_instrumentos_maduros", "historico_atrasados", "historico_eventos_financeiros", "historico_valor_desembolsado"]
TARGET = "y_1_sem_desembolso_365"
IDENTIFIERS = ["nr_convenio", "codigo_ibge"]
PROHIBITED = {TARGET, "desfecho_365", "instrumento_maduro", "instrumento_censurado", "data_maturidade_365", "data_observacao_desfecho", "status_temporal_corrigido", "capag_data_disponibilidade", "capag_data_publicacao", "motivo_censura", "emendas_no_benchmark", "siconfi_no_benchmark"}


def build_feature_eligibility() -> pd.DataFrame:
    rows = [
        ("ano_origem", "Transferegov instrumento", "ano", "ano da assinatura", "observado no registro de origem", "sem transformação", "A", "controle temporal"),
        ("modalidade", "Transferegov instrumento", "categoria", "data_assinatura", "registro do instrumento", "one-hot no treino", "A", "controle"),
        ("historico_instrumentos_maduros", "Transferegov eventos/instrumentos", "contagem", "data_previsao", "somente instrumentos maduros anteriores", "nulo se sem histórico; não zero imputado", "A", "preditor principal"),
        ("historico_atrasados", "Transferegov eventos/instrumentos", "contagem", "data_previsao", "somente instrumentos maduros anteriores", "nulo se sem histórico; não zero imputado", "A", "preditor principal"),
        ("historico_eventos_financeiros", "Transferegov eventos_financeiros", "contagem", "data_previsao", "eventos estritamente anteriores", "nulo se sem observação", "A", "preditor principal"),
        ("historico_valor_desembolsado", "Transferegov eventos_financeiros", "valor monetário", "data_previsao", "eventos estritamente anteriores", "nulo se sem observação", "A", "preditor principal"),
        ("capag_classificacao", "CAPAG oficial", "categoria textual", "data_previsao", "publicação <= previsão", "somente subconjunto CAPAG", "A_restrita", "experimento M2"),
        ("valor_repasse", "Transferegov instrumento", "R$", "data_assinatura", "sem evidência independente de disponibilidade", "fora da matriz principal", "B", "sensibilidade"),
        ("valor_global", "Transferegov instrumento", "R$", "data_assinatura", "sem evidência independente de disponibilidade", "fora da matriz principal", "B", "sensibilidade"),
        (TARGET, "contrato temporal", "booleano", "data_observacao_desfecho", "desfecho futuro", "somente alvo; proibido como preditor", "C", "alvo"),
        ("data_observacao_desfecho", "contrato temporal", "data", "futuro", "data do resultado", "metadata; proibida como preditor", "C", "auditoria"),
        ("instrumento_censurado", "contrato temporal", "booleano", "data_corte", "maturidade insuficiente", "excluído da classificação", "C", "auditoria"),
    ]
    return pd.DataFrame(rows, columns=["variavel", "fonte", "unidade_tipo", "data_referencia", "disponibilidade", "transformacao_preenchimento", "elegibilidade", "papel"])


def validate_package_frames(train: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame) -> bool:
    frames = [train, validation, test]
    ids = [set(frame["nr_convenio"].astype(str)) for frame in frames]
    if any(ids[i].intersection(ids[j]) for i in range(3) for j in range(i + 1, 3)):
        raise ValueError("instrumentos repetidos entre partições")
    for expected, frame in zip(["train", "validation", "test"], frames):
        if not frame["split"].eq(expected).all():
            raise ValueError(f"split inválido: {expected}")
        if frame[TARGET].isna().any():
            raise ValueError("alvo nulo em partição de modelagem")
    return True


def write_manifest(root: str | Path, *, source_versions: dict[str, str], metadata: dict[str, Any]) -> dict[str, Any]:
    root = Path(root)
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file() and p.name not in {"manifesto.json", "checksums.sha256"}}
    manifest = {"schema": "pacote_modelagem_e06.v1", "source_versions": source_versions, "metadata": metadata, "hashes": hashes, "relative_paths_only": True, "training_executed": False}
    (root / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    checksums = "\n".join(f"{digest}  {name}" for name, digest in sorted(hashes.items())) + "\n"
    (root / "checksums.sha256").write_text(checksums, encoding="utf-8")
    return manifest

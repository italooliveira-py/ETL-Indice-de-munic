"""Contratos bitemporais para a auditoria histórica da Etapa 4J."""
from __future__ import annotations

from typing import Any

import pandas as pd


def classificar_evidencia_temporal(row: dict[str, Any] | pd.Series) -> str:
    """Classifica a força da data sem confundir cadastro CKAN com disponibilidade."""
    evidence = str(row.get("evidencia_data", "")).strip().casefold()
    if evidence in {"documento_oficial", "pagina_oficial_datada", "arquivo_preservado_datado"}:
        return "comprovada"
    if evidence in {"catalog_created", "catalog_modified", "resource_created", "resource_modified"}:
        return "indeterminado"
    return "ausente"


def selecionar_capag_asof(
    capag: pd.DataFrame,
    *,
    assinaturas: pd.DataFrame,
) -> pd.DataFrame:
    """Seleciona a última CAPAG comprovada disponível até a assinatura.

    A chave é município + instrumento; a proveniência da linha CAPAG é mantida.
    Não há preenchimento de ausências e nenhuma classificação é convertida em número.
    """
    required_capag = {"codigo_ibge", "data_disponibilidade", "evidencia_temporal"}
    required_inst = {"nr_convenio", "codigo_ibge", "data_assinatura"}
    missing = required_capag - set(capag.columns)
    if missing:
        raise ValueError(f"CAPAG sem colunas obrigatórias: {sorted(missing)}")
    missing = required_inst - set(assinaturas.columns)
    if missing:
        raise ValueError(f"Assinaturas sem colunas obrigatórias: {sorted(missing)}")
    source = capag.copy()
    source["codigo_ibge"] = source["codigo_ibge"].astype("string")
    source["_available"] = pd.to_datetime(source["data_disponibilidade"], errors="coerce", utc=True)
    source = source.loc[
        source["evidencia_temporal"].eq("comprovada") & source["_available"].notna()
    ].copy()
    inst = assinaturas.copy()
    inst["codigo_ibge"] = inst["codigo_ibge"].astype("string")
    inst["_signature"] = pd.to_datetime(inst["data_assinatura"], errors="coerce", utc=True)
    if source.empty or inst.empty:
        return inst.iloc[0:0].drop(columns=["_signature"], errors="ignore")
    joined = inst.merge(source, on="codigo_ibge", how="left", suffixes=("", "_capag"))
    joined = joined.loc[joined["_available"].notna() & (joined["_available"] <= joined["_signature"])].copy()
    if joined.empty:
        return inst.iloc[0:0].drop(columns=["_signature"], errors="ignore")
    joined = joined.sort_values(["nr_convenio", "_available", "resource_id"], kind="mergesort")
    joined = joined.drop_duplicates("nr_convenio", keep="last")
    return joined.drop(columns=["_signature", "_available"], errors="ignore").reset_index(drop=True)

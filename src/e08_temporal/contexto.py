"""Junção conservadora de fotografias municipais disponíveis na assinatura."""
import pandas as pd

CONTEXT_FEATURES = ["capag", "endividamento", "poupanca", "liquidez", "populacao"]


def join_context(instruments: pd.DataFrame, snapshots: pd.DataFrame) -> pd.DataFrame:
    """Não confundir ano-base com data de publicação; revisões exigem nova fotografia.

    Uma linha por município/publicação, com indicadores consolidados pela coleta.
    Campos sem evidência histórica devem permanecer ausentes. A data de publicação
    deve vir do documento oficial, nunca ser estimada pelo ano-base.
    """
    required = {"codigo_ibge", "available_at", "ano_base", *CONTEXT_FEATURES}
    if not required.issubset(snapshots.columns):
        raise ValueError(f"Fotografias incompletas: {sorted(required - set(snapshots.columns))}")
    right = snapshots.copy()
    right["available_at"] = pd.to_datetime(right.available_at, errors="raise", utc=True).dt.tz_localize(None)
    if right.available_at.isna().any() or right.duplicated(["codigo_ibge", "available_at"]).any():
        raise ValueError("Publicação ausente ou chave municipal/publicação duplicada")
    base_end = pd.to_datetime(right.ano_base.astype(str) + "-12-31", errors="raise")
    if (right.available_at <= base_end).any():
        raise ValueError("Indicador anual publicado antes do encerramento do ano-base")
    left = instruments.copy()
    left["data_assinatura"] = pd.to_datetime(left.data_assinatura, errors="raise")
    if left.data_assinatura.isna().any():
        raise ValueError("Assinatura ausente")
    left["_row_order"] = range(len(left))
    result = pd.merge_asof(
        left.sort_values("data_assinatura"), right.sort_values("available_at"),
        by="codigo_ibge", left_on="data_assinatura", right_on="available_at",
        direction="backward", tolerance=pd.Timedelta(days=730),
    )
    return result.sort_values("_row_order").drop(columns="_row_order").reset_index(drop=True)

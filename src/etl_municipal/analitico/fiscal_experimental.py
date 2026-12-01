"""Componentes fiscais candidatos; não cria nem substitui escore."""
from __future__ import annotations

import pandas as pd


def _ratio(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    n = pd.to_numeric(numerator, errors="coerce")
    d = pd.to_numeric(denominator, errors="coerce")
    return (n / d).where(n.notna() & d.notna() & d.gt(0))


def derive_fiscal_candidates(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    rcl = out.get("receita_corrente_liquida", pd.Series(index=out.index, dtype=float))
    out["divida_bruta_sobre_rcl"] = _ratio(out.get("divida_consolidada_bruta"), rcl)
    out["divida_liquida_sobre_rcl"] = _ratio(out.get("divida_consolidada_liquida"), rcl)
    out["liquidez_imediata_proxy"] = _ratio(out.get("disponibilidades"), out.get("restos_a_pagar"))
    out["poupanca_corrente_proxy"] = _ratio(out.get("receita_corrente") - out.get("despesa_corrente"), out.get("receita_corrente"))
    out["componente_fonte"] = "calculado_projeto_nao_classificacao_capag"
    return out


def compare_fiscal_capag(fiscal: pd.DataFrame, capag: pd.DataFrame) -> pd.DataFrame:
    left = fiscal.copy()
    right = capag.copy()
    if "ano" in left and "ano_base" in right:
        right = right.rename(columns={"ano_base": "ano"})
    keys = ["codigo_ibge", "ano"]
    right = right[[c for c in (*keys, "capag_classificacao", "endividamento_classificacao", "poupanca_corrente_classificacao", "liquidez_classificacao") if c in right.columns]]
    return left.merge(right, on=keys, how="left", validate="one_to_one")

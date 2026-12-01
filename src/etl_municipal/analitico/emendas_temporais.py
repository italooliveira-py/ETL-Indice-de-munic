"""Indicadores temporais de pagamentos e emendas, aditivos ao pacote temporal."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


CONTRACT_VERSION = "emendas-pagamentos-temporais-v0.1.0"


def _text(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    out = frame.copy()
    for column in columns:
        if column in out:
            out[column] = out[column].astype("string").str.strip()
    return out


def _date(values: Any) -> pd.Series:
    return pd.to_datetime(values, errors="coerce")


def build_payment_history(instruments: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Anexa contagens/valores observados ao corte a cada instrumento-ano."""
    inst = _text(instruments, ["nr_convenio", "codigo_ibge"])
    if inst.empty:
        return inst.copy()
    if inst["nr_convenio"].isna().any():
        raise ValueError("instrumento sem nr_convenio")
    out = inst.copy()
    out["data_corte_indicadores"] = _date(out["data_corte"])
    ev = _text(events, ["nr_convenio", "id_desembolso", "codigo_ibge"])
    ev["data_evento"] = _date(ev["data_evento"])
    ev["valor"] = pd.to_numeric(ev["valor"], errors="coerce")
    if ev["id_desembolso"].duplicated().any():
        raise ValueError("desembolso duplicado")
    counts = []
    for row in out[["nr_convenio", "data_corte_indicadores"]].itertuples(index=False):
        observed = ev[(ev["nr_convenio"] == row.nr_convenio) & ev["data_evento"].le(row.data_corte_indicadores)]
        observed = observed[observed["valor"].gt(0)]
        counts.append({
            "quantidade_desembolsos_observados": int(len(observed)),
            "valor_desembolsos_observados": float(observed["valor"].sum()) if not observed.empty else 0.0,
            "primeiro_desembolso_indicador": observed["data_evento"].min() if not observed.empty else pd.NaT,
            "fonte_pagamento": "Transferegov:eventos_financeiros",
            "natureza_pagamento": "desembolso_federal",
        })
    metrics = pd.DataFrame(counts, index=out.index)
    out = pd.concat([out, metrics], axis=1)
    out["instrumento_maduro"] = _date(out["data_maturidade_365"]).le(out["data_corte_indicadores"])
    out["instrumento_censurado"] = out["estado_maturidade"].eq("censurado_365_incompleto")
    out["ausencia_desembolso_positivo_ate_365"] = out["evento_sem_desembolso_positivo_ate_365d"]
    out["desfecho_365_separado"] = out["desfecho_365"]
    out["versao_contrato_pagamentos"] = CONTRACT_VERSION
    return out


def normalize_emenda_events(raw: pd.DataFrame) -> pd.DataFrame:
    """Consolida eventos da mesma emenda, sem contar linhas de sua cadeia como emendas."""
    required = {"numero_emenda", "codigo_ibge", "tipo_evento", "data_evento"}
    if not required.issubset(raw.columns):
        raise ValueError(f"campos ausentes para emenda: {sorted(required - set(raw.columns))}")
    frame = _text(raw, ["numero_emenda", "codigo_ibge", "tipo_evento", "id_plano_acao", "id_empenho", "id_op_ob"])
    frame["data_evento"] = _date(frame["data_evento"])
    for alternative in ("data_emissao_empenho", "data_emissao_ob"):
        if alternative in frame:
            frame["data_evento"] = frame["data_evento"].fillna(_date(frame[alternative]))
    frame = frame[frame["numero_emenda"].notna() & frame["numero_emenda"].ne("")].copy()
    if frame.empty:
        out = pd.DataFrame(columns=["id_emenda", "codigo_ibge", "ano_emenda"])
        out.attrs["emendas_nao_verificaveis"] = int(len(raw))
        return out
    if frame["codigo_ibge"].isna().any() or ~frame["codigo_ibge"].str.fullmatch(r"25\d{5}").all():
        raise ValueError("emenda com município beneficiário inválido")
    rows = []
    for (emenda, beneficiary), group in frame.groupby(["numero_emenda", "codigo_ibge"], dropna=False, sort=True):
        plans = group["id_plano_acao"].dropna().astype("string").unique() if "id_plano_acao" in group else []
        empenhos = group["id_empenho"].dropna().astype("string").unique() if "id_empenho" in group else []
        payments = group["id_op_ob"].dropna().astype("string").unique() if "id_op_ob" in group else []
        payment_rows = group.drop_duplicates("id_op_ob") if "id_op_ob" in group else group.iloc[0:0]
        empenho_rows = group.drop_duplicates("id_empenho") if "id_empenho" in group else group.iloc[0:0]
        value_paid = pd.to_numeric(payment_rows.get("valor_pago", pd.Series(dtype=float)), errors="coerce").sum(min_count=1)
        value_empenhado = pd.to_numeric(empenho_rows.get("valor_empenho", pd.Series(dtype=float)), errors="coerce").sum(min_count=1)
        rows.append({
            "id_emenda": str(emenda), "codigo_ibge": str(beneficiary), "codigo_ibge_beneficiario": str(beneficiary),
            "codigo_ibge_executor": group["codigo_ibge_executor"].dropna().astype("string").iloc[0] if "codigo_ibge_executor" in group and group["codigo_ibge_executor"].notna().any() else pd.NA,
            "ano_emenda": int(group["ano_plano_acao"].dropna().iloc[0]) if "ano_plano_acao" in group and group["ano_plano_acao"].notna().any() else int(group["data_evento"].min().year),
            "data_disponibilidade": group["data_evento"].min(), "data_disponibilidade_tipo": "proxy_primeiro_evento_publicado",
            "modalidade": "especial", "quantidade_propostas": int(len(plans)), "quantidade_instrumentos": int(len(empenhos)),
            "quantidade_pagamentos": int(len(payments)), "valor_empenho_observado": float(value_empenhado) if pd.notna(value_empenhado) else pd.NA,
            "valor_pago_observado": float(value_paid) if pd.notna(value_paid) else pd.NA, "status_identificacao": "verificavel",
            "fonte_emenda": "Transferegov:especiais", "ids_eventos_origem": ";".join(sorted(group["id_evento"].dropna().astype("string").unique())) if "id_evento" in group else "",
        })
    out = pd.DataFrame(rows)
    out.attrs["emendas_nao_verificaveis"] = int(len(raw) - len(frame))
    return out


def build_emenda_windows(emendas: pd.DataFrame, *, municipalities: list[str], years: list[int], data_corte: str | pd.Timestamp) -> pd.DataFrame:
    """Conta emendas distintas em [t-3,t] e [t-4,t-1], respeitando disponibilidade."""
    muni = pd.DataFrame({"codigo_ibge": pd.Series(municipalities, dtype="string").drop_duplicates()})
    grid = muni.assign(_key=1).merge(pd.DataFrame({"ano": years, "_key": 1}), on="_key").drop(columns="_key")
    frame = _text(emendas, ["id_emenda", "codigo_ibge"])
    frame["data_disponibilidade"] = _date(frame["data_disponibilidade"])
    cutoff = pd.Timestamp(data_corte)
    frame = frame[frame["data_disponibilidade"].le(cutoff) | (frame["data_disponibilidade"].isna() & frame["ano_emenda"].le(cutoff.year))].copy()
    rows = []
    for row in grid.itertuples(index=False):
        relevant = frame[(frame["codigo_ibge"] == row.codigo_ibge) & (frame["data_disponibilidade"].le(cutoff) | (frame["data_disponibilidade"].isna() & frame["ano_emenda"].le(cutoff.year)))]
        current = relevant[relevant["ano_emenda"].between(row.ano - 3, row.ano)]
        previous = relevant[relevant["ano_emenda"].between(row.ano - 4, row.ano - 1)]
        rows.append({
            "codigo_ibge": row.codigo_ibge, "ano": row.ano, "data_corte_indicadores": cutoff,
            "janela_t_3": f"[{row.ano - 3},{row.ano}]", "janela_anterior": f"[{row.ano - 4},{row.ano - 1}]",
            "quantidade_emendas_janela_t_3": int(current["id_emenda"].nunique()), "quantidade_emendas_janela_anterior": int(previous["id_emenda"].nunique()),
            "valor_emendas_janela_t_3": pd.to_numeric(current["valor_empenho_observado"], errors="coerce").sum(min_count=1) if "valor_empenho_observado" in current else pd.NA,
            "valor_emendas_janela_anterior": pd.to_numeric(previous["valor_empenho_observado"], errors="coerce").sum(min_count=1) if "valor_empenho_observado" in previous else pd.NA,
            "sem_vazamento_observado": bool(relevant["data_disponibilidade"].notna().all() and (relevant["data_disponibilidade"] <= cutoff).all()),
        })
    return pd.DataFrame(rows)


def build_delivery2_package(root: str | Path = ".", *, temporal_version: str = "95534890b62018db9922") -> dict[str, pd.DataFrame | dict[str, Any]]:
    root = Path(root)
    source = root / "dados" / "analitico" / "transferegov_temporal" / "versoes" / temporal_version
    instruments = pd.read_parquet(source / "instrumentos.parquet")
    events = pd.read_parquet(source / "eventos_financeiros.parquet")
    specials = pd.read_parquet(source / "especiais.parquet")
    temporal_manifest = json.loads((source / "manifesto.json").read_text(encoding="utf-8"))
    payments = build_payment_history(instruments, events)
    mature = payments[payments["instrumento_maduro"]].copy()
    emendas = normalize_emenda_events(specials)
    years = list(range(int(temporal_manifest["periodo"][0]), int(temporal_manifest["periodo"][1]) + 1))
    municipalities = sorted(instruments["codigo_ibge"].astype("string").dropna().unique())
    windows = build_emenda_windows(emendas, municipalities=municipalities, years=years, data_corte="2024-12-31")
    coverage = windows[["codigo_ibge", "ano", "data_corte_indicadores", "sem_vazamento_observado"]].copy()
    annual = pd.read_parquet(source / "municipio_ano_historico.parquet")
    coverage = coverage.merge(annual[["codigo_ibge", "ano", "instrumentos_elegiveis", "instrumentos_maduros", "censurados_365"]], on=["codigo_ibge", "ano"], how="left", validate="one_to_one")
    coverage["eventos_desembolso_observados"] = coverage.apply(lambda r: int(payments.loc[(payments.codigo_ibge == r.codigo_ibge) & (payments.ano == r.ano), "quantidade_desembolsos_observados"].sum()), axis=1)
    coverage["emendas_identificaveis_janela_t_3"] = windows["quantidade_emendas_janela_t_3"]
    coverage["status_cobertura"] = coverage["sem_vazamento_observado"].map({True: "confirmada_artefato_temporal", False: "parcial_data_disponibilidade_emenda_ausente"})
    return {"pagamentos_historicos": payments, "instrumentos_maduros": mature, "emendas_eventos_normalizados": emendas, "emendas_janela_4anos": windows, "cobertura_execucao": coverage, "temporal_manifest": temporal_manifest}


def write_delivery2_package(package: dict[str, Any], destination: str | Path) -> dict[str, Any]:
    root = Path(destination)
    root.mkdir(parents=True, exist_ok=True)
    names = ["pagamentos_historicos", "instrumentos_maduros", "emendas_eventos_normalizados", "emendas_janela_4anos", "cobertura_execucao"]
    hashes = {}
    for name in names:
        path = root / f"{name}.parquet"
        package[name].sort_index(axis=1).to_parquet(path, index=False)
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    dictionary = pd.DataFrame([{"artefato": name, "colunas": ";".join(package[name].columns)} for name in names])
    dictionary.to_csv(root / "dicionario_variaveis.csv", index=False, encoding="utf-8")
    hashes["dicionario_variaveis"] = hashlib.sha256((root / "dicionario_variaveis.csv").read_bytes()).hexdigest()
    manifest = {
        "versao_contrato": CONTRACT_VERSION,
        "versao_analitica": root.name,
        "versao_temporal_origem": package["temporal_manifest"]["versao_analitica"],
        "periodo": package["temporal_manifest"]["periodo"],
        "corte_pagamentos": "data_corte de cada instrumento-ano",
        "corte_emendas": "2024-12-31",
        "janelas": {"inclui_ano_referencia": "[t-3,t]", "exercicios_completos_anteriores": "[t-4,t-1]"},
        "hashes_saidas": hashes,
        "linhas": {name: int(len(package[name])) for name in names},
        "schemas": {name: list(package[name].columns) for name in names},
        "fontes": {"pagamentos": "Transferegov:eventos_financeiros", "emendas": "Transferegov:especiais"},
        "sem_treinamento_modelos": True,
        "aptidao": "descritiva_temporal; emendas_identificaveis_e_pagamentos_federais",
        "limitacao_emendas_discricionarias": "flags_por_instrumento_sem_chave_emenda_nao_contadas_como_emendas",
        "disponibilidade_emenda": "proxy_primeiro_evento_publicado; pendente validar data de publicação do recurso",
        "validacao_vazamento_emendas": "inconclusiva quando data_disponibilidade estiver ausente; janela anual preserva ano_emenda",
        "caminhos_absolutos": False,
    }
    (root / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return manifest

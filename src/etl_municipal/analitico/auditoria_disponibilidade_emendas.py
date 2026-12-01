"""Auditoria de disponibilidade temporal das emendas sem imputar datas."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd


CONTRACT_VERSION = "auditoria-disponibilidade-emendas-v0.1.0"


def classify_emenda_availability(emendas: pd.DataFrame, *, data_corte: str | pd.Timestamp) -> pd.DataFrame:
    out = emendas.copy()
    for col in ["id_emenda", "codigo_ibge", "data_disponibilidade_tipo"]:
        if col in out:
            out[col] = out[col].astype("string")
    out["data_disponibilidade_comprovada"] = pd.to_datetime(out.get("data_disponibilidade"), errors="coerce")
    out["ano_emenda"] = pd.to_numeric(out.get("ano_emenda"), errors="coerce").astype("Int64")
    valid_id = out["id_emenda"].notna() & out["id_emenda"].ne("")
    valid_municipio = out["codigo_ibge"].fillna("").str.fullmatch(r"25\d{5}")
    valid_ano = out["ano_emenda"].notna()
    cutoff = pd.Timestamp(data_corte)
    date_valid = out["data_disponibilidade_comprovada"].notna() & out["data_disponibilidade_comprovada"].le(cutoff)
    out["classe_elegibilidade"] = "B"
    out.loc[~(valid_id & valid_municipio & valid_ano), "classe_elegibilidade"] = "C"
    out.loc[valid_id & valid_municipio & valid_ano & date_valid, "classe_elegibilidade"] = "A"
    out["motivo"] = "identificada_sem_data_de_disponibilidade_comprovada"
    out.loc[out["classe_elegibilidade"].eq("A"), "motivo"] = "data_de_disponibilidade_ate_o_corte"
    out.loc[out["classe_elegibilidade"].eq("C"), "motivo"] = "identificador_ano_ou_municipio_inconsistente"
    out["evidencia_fonte"] = out.get("fonte_emenda", "Transferegov:especiais")
    out["confianca_reconstrucao"] = out["classe_elegibilidade"].map({"A": "alta", "B": "baixa", "C": "invalida"})
    return out


def normalize_tesouro_csv(path: str | Path) -> pd.DataFrame:
    frame = pd.read_csv(path, sep=";", encoding="latin1", low_memory=False)
    code = next(col for col in frame.columns if "IBGE" in col)
    out = pd.DataFrame({
        "ano": pd.to_numeric(frame["Ano"], errors="coerce").astype("Int64"),
        "codigo_ibge": frame[code].astype("string").str.extract(r"(\d{6,7})", expand=False),
        "id_pagamento": frame["OB"].astype("string"),
        "data_pagamento": pd.to_datetime(pd.to_numeric(frame["Data"], errors="coerce"), unit="D", origin="1899-12-30", errors="coerce"),
        "tipo_emenda": frame["Nome Emenda"].astype("string"),
        "transferencia_especial": frame["Transferência Especial"].astype("string"),
        "fonte_evidencia": "Tesouro Transparente:emendas-parlamentares",
        "data_disponibilidade_recurso": pd.NaT,
    })
    return out[out["codigo_ibge"].fillna("").str.fullmatch(r"25\d{5}")].reset_index(drop=True)


def build_coverage_matrix(emendas: pd.DataFrame, tesouro: pd.DataFrame, *, years: list[int]) -> pd.DataFrame:
    rows = []
    for year in years:
        special = emendas[emendas["ano_emenda"].eq(year)] if not emendas.empty else emendas
        rows.append({
            "modalidade": "transferegov_especial", "ano": year,
            "total_emendas_identificadas": int(special["id_emenda"].nunique()),
            "emendas_com_data": int(special.loc[special["data_disponibilidade"].notna(), "id_emenda"].nunique()),
            "emendas_sem_data": int(special.loc[special["data_disponibilidade"].isna(), "id_emenda"].nunique()),
            "registros_com_data": int(special["data_disponibilidade"].notna().sum()),
            "registros_sem_data": int(special["data_disponibilidade"].isna().sum()),
            "municipios_cobertos": int(special["codigo_ibge"].nunique()),
            "primeira_data_comprovada": special["data_disponibilidade"].min() if not special.empty else pd.NaT,
            "fonte_evidencia": "Transferegov:especiais; data de disponibilidade ausente",
            "confianca_reconstrucao": "baixa_para_point_in_time",
        })
        payments = tesouro[tesouro["ano"].eq(year)] if not tesouro.empty else tesouro
        rows.append({
            "modalidade": "tesouro_pagamentos", "ano": year,
            "total_emendas_identificadas": 0,
            "emendas_com_data": 0, "emendas_sem_data": 0,
            "registros_com_data": int(payments["data_pagamento"].notna().sum()),
            "registros_sem_data": int(payments["data_pagamento"].isna().sum()),
            "municipios_cobertos": int(payments["codigo_ibge"].nunique()),
            "primeira_data_comprovada": payments["data_pagamento"].min() if not payments.empty else pd.NaT,
            "fonte_evidencia": "Tesouro Transparente:emendas-parlamentares; data de pagamento/OB",
            "confianca_reconstrucao": "alta_para_execucao_financeira; nao_prova_disponibilidade_da_emenda",
        })
    return pd.DataFrame(rows)


def build_audit_package(root: str | Path = ".", *, execution_version: str = "d545c0e8c00c957e2763") -> dict[str, pd.DataFrame | dict]:
    root = Path(root)
    execution = root / "dados" / "analitico" / "execucao_emendas" / "versoes" / execution_version
    emendas = pd.read_parquet(execution / "emendas_eventos_normalizados.parquet")
    classified = classify_emenda_availability(emendas, data_corte="2024-12-31")
    tesouro = normalize_tesouro_csv(root / "dados" / "bruto" / "emendas_temporais_auditoria" / "originais" / "emendas-parlamentares.csv")
    matrix = build_coverage_matrix(classified, tesouro, years=[2020, 2021, 2022, 2023, 2024])
    evidence = pd.DataFrame([
        {"fonte": "Transferegov:especiais", "tipo_data": "data_evento/data_emissao", "data_encontrada": False, "uso": "identificacao de emenda e cadeia documental", "limite": "sem data de disponibilidade/publicacao do registro"},
        {"fonte": "Tesouro Transparente:emendas-parlamentares", "tipo_data": "Data da OB/repasse", "data_encontrada": True, "uso": "execucao financeira", "limite": "sem numero_emenda e sem data de conhecimento da emenda"},
        {"fonte": "CKAN Tesouro", "tipo_data": "created/last_modified do recurso", "data_encontrada": True, "uso": "disponibilidade do arquivo", "limite": "nao prova disponibilidade de cada registro"},
    ])
    return {"elegibilidade": classified, "matriz": matrix, "evidencias": evidence, "tesouro": tesouro}


def write_audit_package(package: dict, destination: str | Path, *, source_manifest: dict) -> dict:
    root = Path(destination)
    root.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name, frame in (("emendas_elegibilidade", package["elegibilidade"]), ("matriz_cobertura_temporal", package["matriz"]), ("tesouro_pagamentos_pb", package["tesouro"])):
        path = root / f"{name}.parquet"
        frame.to_parquet(path, index=False)
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    package["evidencias"].to_csv(root / "evidencias_fontes.csv", index=False, encoding="utf-8")
    hashes["evidencias_fontes"] = hashlib.sha256((root / "evidencias_fontes.csv").read_bytes()).hexdigest()
    manifest = {"versao_analitica": root.name, "versao_contrato": CONTRACT_VERSION, "versao_execucao_origem": "d545c0e8c00c957e2763", "hashes_saidas": hashes, "linhas": {key: int(len(value)) for key, value in (("emendas_elegibilidade", package["elegibilidade"]), ("matriz_cobertura_temporal", package["matriz"]), ("tesouro_pagamentos_pb", package["tesouro"]), ("evidencias_fontes", package["evidencias"]))}, "classes": {"A": int(package["elegibilidade"]["classe_elegibilidade"].eq("A").sum()), "B": int(package["elegibilidade"]["classe_elegibilidade"].eq("B").sum()), "C": int(package["elegibilidade"]["classe_elegibilidade"].eq("C").sum())}, "point_in_time": "nao_comprovado_para_emendas; pagamentos_tesouro_sao_execucao_financeira", "caminhos_absolutos": False}
    (root / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return manifest

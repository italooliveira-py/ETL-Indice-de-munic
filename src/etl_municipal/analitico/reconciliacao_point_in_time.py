"""Reconciliação conservadora da disponibilidade temporal dos preditores.

O módulo cria uma visão nova e auditável. Não modifica os contratos temporais
anteriores e não treina modelos.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


OUTCOME_CONTRACT = {
    "y_1": "ausência de primeiro desembolso positivo até 365 dias",
    "y_0": "primeiro desembolso positivo observado em até 365 dias",
    "origin": "data_assinatura",
    "maturity_days": 365,
    "censored": "data_maturidade_365 posterior ao data_corte ou status censurado",
}


def classify_outcome(instruments: pd.DataFrame) -> pd.DataFrame:
    result = instruments.copy()
    result["instrumento_censurado"] = result["desfecho_365"].isna() | result["estado_maturidade"].astype("string").str.startswith("censurado", na=False)
    result["instrumento_maduro"] = ~result["instrumento_censurado"]
    result["y_1_sem_desembolso_365"] = result["desfecho_365"].astype("boolean")
    result.loc[result["instrumento_censurado"], "y_1_sem_desembolso_365"] = pd.NA
    result["definicao_desfecho"] = result["y_1_sem_desembolso_365"].map({True: OUTCOME_CONTRACT["y_1"], False: OUTCOME_CONTRACT["y_0"]})
    return result


def select_capag_for_instrument(capag: pd.DataFrame, codigo_ibge: str, cutoff: pd.Timestamp) -> pd.Series | None:
    if capag.empty:
        return None
    frame = capag.copy()
    frame["codigo_ibge"] = frame["codigo_ibge"].astype("string")
    frame["data_disponibilidade"] = pd.to_datetime(frame["data_disponibilidade"], errors="coerce")
    frame["data_publicacao"] = pd.to_datetime(frame["data_publicacao"], errors="coerce")
    candidates = frame[(frame["codigo_ibge"] == str(codigo_ibge)) & frame["data_disponibilidade"].notna() & (frame["data_disponibilidade"] <= cutoff)]
    if candidates.empty:
        return None
    return candidates.sort_values(["data_disponibilidade", "data_publicacao", "ano_base", "resource_id"], kind="mergesort").iloc[-1]


def build_prior_transferegov_history(instruments: pd.DataFrame, events: pd.DataFrame, codigo_ibge: str,
                                     cutoff: pd.Timestamp, current_instrument: str) -> dict[str, Any]:
    """Calcula histórico estritamente anterior ao corte, excluindo o instrumento atual."""
    code = str(codigo_ibge)
    ins = instruments.copy()
    ins["codigo_ibge"] = ins["codigo_ibge"].astype("string")
    for col in ["data_assinatura", "data_maturidade_365"]:
        ins[col] = pd.to_datetime(ins[col], errors="coerce")
    ins = ins[(ins["codigo_ibge"] == code) & (ins["nr_convenio"].astype("string") != str(current_instrument))]
    ins = ins[ins["data_assinatura"].notna() & (ins["data_assinatura"] < cutoff) & ins["data_maturidade_365"].notna() & (ins["data_maturidade_365"] < cutoff)]
    ins = classify_outcome(ins)
    mature = ins[ins["instrumento_maduro"]]
    ev = events.copy()
    if not ev.empty:
        ev["codigo_ibge"] = ev["codigo_ibge"].astype("string")
        ev["data_evento"] = pd.to_datetime(ev["data_evento"], errors="coerce")
        ev = ev[(ev["codigo_ibge"] == code) & ev["data_evento"].notna() & (ev["data_evento"] < cutoff) & (ev["nr_convenio"].astype("string") != str(current_instrument))]
        ev = ev[ev["nr_convenio"].astype("string").isin(mature["nr_convenio"].astype("string"))]
    return {
        "instrumentos_maduros_anteriores": int(mature["nr_convenio"].nunique()),
        "instrumentos_atrasados_anteriores": int(mature["y_1_sem_desembolso_365"].fillna(False).sum()),
        "eventos_financeiros_anteriores": int(len(ev)),
        "valor_desembolsado_anterior": float(pd.to_numeric(ev.get("valor", pd.Series(dtype=float)), errors="coerce").sum()) if not ev.empty else 0.0,
        "inclui_proprio_instrumento": False,
        "historico_corte": cutoff,
        "historico_status": "observado_pre_corte" if not mature.empty else "sem_observacao_madura_pre_corte",
    }


def build_availability_matrix(index: pd.DataFrame, capag: pd.DataFrame, instruments: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    index_fields = [c for c in index.columns if c not in {"codigo_ibge", "ano", "ano_referencia_indice"}]
    index_valid = bool(index.get("apto_predicao_point_in_time", pd.Series(dtype=bool)).fillna(False).all()) if "apto_predicao_point_in_time" in index else False
    for field in index_fields:
        rows.append({"bloco": "SICONFI_INDICE_FISCAL", "variavel": field, "data_disponibilidade_verificavel": False, "status": "nao_verificavel_point_in_time", "evidencia": "status/apto_predicao_point_in_time do artefato publicado", "cobertura": float(index[field].notna().mean())})
    cap_frame = capag.copy()
    for field in ["capag_classificacao", "endividamento_classificacao", "poupanca_corrente_classificacao", "liquidez_classificacao", "divida_consolidada_bruta", "receita_corrente_liquida", "disponibilidades", "insuficiencia_caixa", "obrigacoes_financeiras"]:
        rows.append({"bloco": "CAPAG_SICONFI", "variavel": field, "data_disponibilidade_verificavel": True, "status": "verificavel_por_data_disponibilidade", "evidencia": "capag_municipios_pb.parquet", "cobertura": float(cap_frame[field].notna().mean())})
    for field, status in [("data_assinatura", "corte_observacao"), ("data_maturidade_365", "derivada_contrato"), ("eventos_financeiros", "corte_evento")]:
        rows.append({"bloco": "TRANSFEREGOV", "variavel": field, "data_disponibilidade_verificavel": True, "status": status, "evidencia": "contrato temporal 95534890b62018db9922", "cobertura": 1.0})
    return pd.DataFrame(rows)


def build_reconciled_view(index: pd.DataFrame, capag: pd.DataFrame, instruments: pd.DataFrame, events: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    frame = instruments.copy()
    for col in ["data_assinatura", "data_maturidade_365", "data_corte"]:
        frame[col] = pd.to_datetime(frame[col], errors="coerce")
    frame = frame.sort_values(["nr_convenio", "data_assinatura", "data_corte"], kind="mergesort").drop_duplicates("nr_convenio", keep="first")
    frame = classify_outcome(frame)
    # O universo é particionado por município para não revarrer 5.601 instrumentos
    # completos a cada linha; a regra temporal continua sendo aplicada no helper.
    instruments_by_municipality = {str(code): group for code, group in instruments.groupby(instruments["codigo_ibge"].astype("string"))}
    events_by_municipality = {str(code): group for code, group in events.groupby(events["codigo_ibge"].astype("string"))} if not events.empty else {}
    rows: list[dict[str, Any]] = []
    for _, row in frame.iterrows():
        cutoff = row["data_assinatura"]
        cap = select_capag_for_instrument(capag, str(row["codigo_ibge"]), cutoff) if pd.notna(cutoff) else None
        code = str(row["codigo_ibge"])
        prior = build_prior_transferegov_history(instruments_by_municipality.get(code, instruments.iloc[0:0]), events_by_municipality.get(code, events.iloc[0:0]), code, cutoff, str(row["nr_convenio"])) if pd.notna(cutoff) else {"historico_status": "data_origem_ausente"}
        item = {
            "nr_convenio": row["nr_convenio"], "codigo_ibge": row["codigo_ibge"], "modalidade": row.get("modalidade"),
            "data_origem": cutoff, "data_previsao": cutoff, "data_maturidade_365": row["data_maturidade_365"],
            "desfecho_365": row["desfecho_365"], "y_1_sem_desembolso_365": row["y_1_sem_desembolso_365"],
            "instrumento_maduro": row["instrumento_maduro"], "instrumento_censurado": row["instrumento_censurado"],
            "motivo_censura": row.get("motivo_censura"), "status_capag": "disponivel_ate_corte" if cap is not None else "ausente_ate_corte",
            "capag_ano_base": cap.get("ano_base") if cap is not None else pd.NA,
            "capag_data_disponibilidade": cap.get("data_disponibilidade") if cap is not None else pd.NaT,
            "capag_data_publicacao": cap.get("data_publicacao") if cap is not None else pd.NaT,
            "capag_resource_id": cap.get("resource_id") if cap is not None else pd.NA,
            "capag_classificacao": cap.get("capag_classificacao") if cap is not None else pd.NA,
            "siconfi_status": "nao_verificavel_point_in_time",
            "historico_status": prior.get("historico_status"), "historico_corte": prior.get("historico_corte", cutoff),
            "historico_instrumentos_maduros": prior.get("instrumentos_maduros_anteriores", 0),
            "historico_atrasados": prior.get("instrumentos_atrasados_anteriores", 0),
            "historico_eventos_financeiros": prior.get("eventos_financeiros_anteriores", 0),
            "historico_valor_desembolsado": prior.get("valor_desembolsado_anterior", 0.0),
            "emendas_no_benchmark": False, "ibge_munic_no_benchmark": False,
        }
        item["elegivel_m0_m1"] = bool(row["instrumento_maduro"] and pd.notna(cutoff))
        item["elegivel_fiscal_point_in_time"] = bool(item["elegivel_m0_m1"] and item["siconfi_status"] != "nao_verificavel_point_in_time")
        item["elegivel_capag_point_in_time"] = bool(item["elegivel_m0_m1"] and cap is not None)
        reasons = []
        if not item["elegivel_m0_m1"]: reasons.append("censurado_ou_data_origem_ausente")
        if cap is None: reasons.append("capag_ausente_ate_corte")
        if item["siconfi_status"] != "verificado": reasons.append("siconfi_indisponibilidade_point_in_time")
        item["motivo_exclusao_benchmark"] = ";".join(reasons) if reasons else pd.NA
        rows.append(item)
    result = pd.DataFrame(rows)
    excluded = result[~result["elegivel_m0_m1"]].copy()
    excluded["motivo_exclusao"] = excluded["motivo_exclusao_benchmark"]
    return result, excluded


def write_reconciliation_package(package: dict[str, Any], destination: str | Path) -> dict[str, Any]:
    root = Path(destination); root.mkdir(parents=True, exist_ok=True)
    package["elegiveis"].to_parquet(root / "instrumentos_point_in_time.parquet", index=False)
    package["excluidos"].to_parquet(root / "observacoes_excluidas.parquet", index=False)
    package["availability"].to_csv(root / "matriz_disponibilidade_temporal.csv", index=False)
    package["coverage"].to_csv(root / "diagnostico_cobertura.csv", index=False)
    (root / "proposta_blocos_modelos.json").write_text(json.dumps(package["blocks"], ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (root / "proposta_splits_temporais.json").write_text(json.dumps(package["splits"], ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (root / "semantica_desfecho.json").write_text(json.dumps(OUTCOME_CONTRACT, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}
    manifest = {"schema": "reconciliacao_point_in_time.v1", "hashes": hashes, "linhas_elegiveis_m0_m1": int(package["elegiveis"]["elegivel_m0_m1"].sum()), "linhas_total": len(package["elegiveis"]), "sem_treinamento": True}
    (root / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return manifest


def build_reconciled_view_fast(index: pd.DataFrame, capag: pd.DataFrame, instruments: pd.DataFrame, events: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Versão vetorizada da visão, usada na materialização do universo real."""
    frame = instruments.copy()
    for col in ["data_assinatura", "data_maturidade_365", "data_corte"]:
        frame[col] = pd.to_datetime(frame[col], errors="coerce")
    frame = frame.sort_values(["nr_convenio", "data_assinatura", "data_corte"], kind="mergesort").drop_duplicates("nr_convenio", keep="first")
    frame = classify_outcome(frame)
    frame["_code"] = frame["codigo_ibge"].astype("string")
    frame["_cutoff"] = frame["data_assinatura"]

    cap = capag.copy()
    cap["_code"] = cap["codigo_ibge"].astype("string")
    cap["data_disponibilidade"] = pd.to_datetime(cap["data_disponibilidade"], errors="coerce")
    cap["data_publicacao"] = pd.to_datetime(cap["data_publicacao"], errors="coerce")
    cap = cap[cap["data_disponibilidade"].notna()].sort_values(["_code", "data_disponibilidade", "data_publicacao", "ano_base"], kind="mergesort")
    left = frame.sort_values(["_cutoff", "_code"], kind="mergesort")
    cap_cols = ["_code", "data_disponibilidade", "data_publicacao", "ano_base", "resource_id", "capag_classificacao"]
    cap_right = cap[cap_cols].rename(columns={"data_disponibilidade":"_capag_disponibilidade", "data_publicacao":"_capag_publicacao", "ano_base":"_capag_ano_base", "resource_id":"_capag_resource_id", "capag_classificacao":"_capag_classificacao"})
    joined = pd.merge_asof(left, cap_right.sort_values(["_capag_disponibilidade", "_code"]), left_on="_cutoff", right_on="_capag_disponibilidade", by="_code", direction="backward")
    joined["elegivel_capag_point_in_time"] = joined["instrumento_maduro"] & joined["_capag_disponibilidade"].notna()

    mature = joined[joined["instrumento_maduro"] & joined["data_maturidade_365"].notna()].copy()
    mature["_y1"] = mature["y_1_sem_desembolso_365"].fillna(False).astype(int)
    mature_by_code = {str(code): group for code, group in mature.groupby("_code")}
    event_frame = events.copy()
    event_frame["_code"] = event_frame["codigo_ibge"].astype("string")
    event_frame["data_evento"] = pd.to_datetime(event_frame["data_evento"], errors="coerce")
    mature_ids = set(mature["nr_convenio"].astype("string"))
    event_frame = event_frame[event_frame["nr_convenio"].astype("string").isin(mature_ids) & event_frame["data_evento"].notna()].copy()
    events_by_code = {str(code): group.sort_values("data_evento") for code, group in event_frame.groupby("_code")}
    hist_mature=[]; hist_late=[]; hist_events=[]; hist_value=[]; hist_status=[]
    for _, row in joined.iterrows():
        code=str(row["_code"]); cut=row["_cutoff"]; mg=mature_by_code.get(code); eg=events_by_code.get(code)
        if pd.isna(cut): hist_mature.append(0); hist_late.append(0); hist_events.append(0); hist_value.append(0.0); hist_status.append("data_origem_ausente"); continue
        if mg is None: hist_mature.append(0); hist_late.append(0); hist_status.append("sem_observacao_madura_pre_corte")
        else:
            valid=mg[mg["data_maturidade_365"] < cut]; hist_mature.append(int(valid["nr_convenio"].nunique())); hist_late.append(int(valid["_y1"].sum())); hist_status.append("observado_pre_corte" if not valid.empty else "sem_observacao_madura_pre_corte")
        if eg is None: hist_events.append(0); hist_value.append(0.0)
        else:
            ve=eg[eg["data_evento"] < cut]; hist_events.append(len(ve)); hist_value.append(float(pd.to_numeric(ve.get("valor", pd.Series(dtype=float)), errors="coerce").sum()))
    joined["historico_instrumentos_maduros"] = hist_mature; joined["historico_atrasados"] = hist_late; joined["historico_eventos_financeiros"] = hist_events; joined["historico_valor_desembolsado"] = hist_value; joined["historico_status"] = hist_status
    joined["data_origem"] = joined["data_assinatura"]; joined["data_previsao"] = joined["_cutoff"]
    joined["siconfi_status"] = "nao_verificavel_point_in_time"; joined["elegivel_m0_m1"] = joined["instrumento_maduro"] & joined["_cutoff"].notna(); joined["elegivel_fiscal_point_in_time"] = False; joined["emendas_no_benchmark"] = False; joined["ibge_munic_no_benchmark"] = False
    joined["status_capag"] = joined["_capag_disponibilidade"].notna().map({True:"disponivel_ate_corte",False:"ausente_ate_corte"}); joined["capag_ano_base"] = joined["_capag_ano_base"]; joined["capag_data_disponibilidade"] = joined["_capag_disponibilidade"]; joined["capag_data_publicacao"] = joined["_capag_publicacao"]; joined["capag_resource_id"] = joined["_capag_resource_id"]; joined["capag_classificacao"] = joined["_capag_classificacao"]
    joined["historico_corte"] = joined["_cutoff"]; joined["motivo_exclusao_benchmark"] = joined.apply(lambda r: "censurado_ou_data_origem_ausente;siconfi_indisponibilidade_point_in_time" if not r["elegivel_m0_m1"] else "siconfi_indisponibilidade_point_in_time", axis=1)
    keep = [c for c in ["nr_convenio","codigo_ibge","modalidade","data_assinatura","data_origem","data_previsao","data_maturidade_365","desfecho_365","y_1_sem_desembolso_365","instrumento_maduro","instrumento_censurado","motivo_censura","status_capag","capag_ano_base","capag_data_disponibilidade","capag_data_publicacao","capag_resource_id","capag_classificacao","siconfi_status","historico_status","historico_corte","historico_instrumentos_maduros","historico_atrasados","historico_eventos_financeiros","historico_valor_desembolsado","emendas_no_benchmark","ibge_munic_no_benchmark","elegivel_m0_m1","elegivel_fiscal_point_in_time","elegivel_capag_point_in_time","motivo_exclusao_benchmark"] if c in joined]
    result=joined[keep].sort_values("nr_convenio").reset_index(drop=True); excluded=result[~result["elegivel_m0_m1"]].copy(); excluded["motivo_exclusao"]=excluded["motivo_exclusao_benchmark"]; return result,excluded

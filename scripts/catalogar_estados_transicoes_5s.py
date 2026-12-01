from __future__ import annotations

import hashlib
import html
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5s1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/catalogo_estados_transicoes_5s/versoes" / VERSION
P5L = ROOT / "dados/analitico/auditoria_populacional_transicoes_5l/versoes/5l1a9e3b7d5f0c2e6a8b"
P5M = ROOT / "dados/analitico/avaliacao_eventos_administrativos_5m/versoes/5m1a9e3b7d5f0c2e6a8b"
P5N = ROOT / "dados/analitico/validacao_temporal_em_execucao_5n/versoes/5n1a9e3b7d5f0c2e6a8b"
P5R = ROOT / "dados/analitico/auditoria_tipologias_municipios_5r/versoes/5r1a9e3b7d5f0c2e6a8b"

MODALITIES = ["CONTRATO DE REPASSE", "CONVENIO", "TERMO DE COMPROMISSO"]
REQUIRED_OUTPUTS = [
    "catalogo_29_estados.csv",
    "matriz_transicoes_efetivas.csv",
    "matriz_estados_modalidades.csv",
    "matriz_transicoes_modalidades.csv",
    "duracoes_por_estado.csv",
    "duracoes_por_modalidade.csv",
    "perfis_municipais_estados.csv",
    "guia_validacao_innovatis.md",
    "ficha_validacao_innovatis.csv",
    "auditoria_reconciliacao_fontes.csv",
    "mapa_estados_transicoes.html",
    "RELATORIO_ETAPA5S_ESTADOS_TRANSICOES.md",
    "CHECKPOINT_CONTINUIDADE_ETAPA5S.md",
    "manifesto.json",
    "checksums.sha256",
]


def _read_parquet(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(path)
    return pd.read_parquet(path).copy()


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(path)
    return pd.read_csv(path, encoding="utf-8")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_sources() -> dict[str, Any]:
    """Load frozen local packages only; no source is modified."""
    events = _read_parquet(P5L / "event_log_populacional.parquet")
    reference = _read_parquet(P5L / "transicoes_observadas.parquet")
    state_inventory = _read_csv(P5M / "inventario_29_estados.csv")
    semantic = _read_csv(P5M / "dicionario_semantico_validado.csv")
    phases = _read_csv(P5M / "classificacao_fases_administrativas.csv")
    n_duration = _read_csv(P5N / "auditoria_duracoes_execucao.csv")
    n_divergence = _read_csv(P5N / "classificacao_divergencias_datas.csv")
    five_r_manifest = json.loads((P5R / "manifesto.json").read_text(encoding="utf-8")) if (P5R / "manifesto.json").exists() else {}

    events["instrument_id"] = events["instrument_id"].astype(str)
    events["state_description"] = events["state_description"].astype(str)
    events["event_date"] = pd.to_datetime(events["event_date"], errors="coerce")
    events["source_row"] = pd.to_numeric(events.get("source_row"), errors="coerce")
    reference["nr_convenio"] = reference["nr_convenio"].astype(str)
    reference["date_before"] = pd.to_datetime(reference["date_before"], errors="coerce")
    reference["date_after"] = pd.to_datetime(reference["date_after"], errors="coerce")
    n_duration["nr_convenio"] = n_duration["nr_convenio"].astype(str)
    n_divergence["nr_convenio"] = n_divergence["nr_convenio"].astype(str)

    for name, frame in (("5M inventory", state_inventory), ("5M semantic", semantic), ("5M phases", phases)):
        key = "descricao_original"
        if frame[key].duplicated().any():
            raise ValueError(f"{name} contains duplicated state keys")

    if events["instrument_id"].nunique() != 5601:
        raise ValueError("5L event population must contain 5601 instruments")
    if events["codigo_ibge"].nunique() != 223:
        raise ValueError("5L event population must contain 223 municipalities")
    if events["state_description"].nunique() != 29:
        raise ValueError("5L event population must contain 29 states")
    if set(events["modalidade"].dropna()) != set(MODALITIES):
        raise ValueError("5L event population must preserve the three modalities")

    source_paths = {
        "event_log_5l": P5L / "event_log_populacional.parquet",
        "transition_reference_5l": P5L / "transicoes_observadas.parquet",
        "inventory_5m": P5M / "inventario_29_estados.csv",
        "semantic_5m": P5M / "dicionario_semantico_validado.csv",
        "phases_5m": P5M / "classificacao_fases_administrativas.csv",
        "durations_5n": P5N / "auditoria_duracoes_execucao.csv",
        "divergences_5n": P5N / "classificacao_divergencias_datas.csv",
    }
    source_integrity = {
        name: {"path": str(path.relative_to(ROOT)), "sha256": _sha256(path), "bytes": path.stat().st_size}
        for name, path in source_paths.items()
    }
    return {
        "events": events,
        "transition_reference": reference,
        "state_inventory": state_inventory,
        "semantic": semantic,
        "phases": phases,
        "n_duration": n_duration,
        "n_divergence": n_divergence,
        "5r_manifest": five_r_manifest,
        "source_integrity": source_integrity,
    }


def group_events_by_date(events: pd.DataFrame) -> pd.DataFrame:
    """Create date groups; source row never orders distinct states within a date."""
    required = {"instrument_id", "event_date", "state_description"}
    missing = required - set(events.columns)
    if missing:
        raise ValueError(f"missing event columns: {sorted(missing)}")
    frame = events.copy()
    frame["event_date"] = pd.to_datetime(frame["event_date"], errors="coerce").dt.normalize()
    if "source_row" not in frame:
        frame["source_row"] = np.arange(len(frame), dtype=float)
    frame["instrument_id"] = frame["instrument_id"].astype(str)
    frame["state_description"] = frame["state_description"].astype(str)
    frame["_row_order"] = np.arange(len(frame), dtype=int)
    frame = frame.sort_values(["instrument_id", "event_date", "source_row", "_row_order"], kind="stable", na_position="last")
    rows: list[dict[str, Any]] = []
    for (instrument_id, event_date), group in frame.groupby(["instrument_id", "event_date"], dropna=False, sort=False):
        states = sorted(set(group["state_description"].dropna().astype(str)))
        invalid = pd.isna(event_date)
        if invalid:
            status = "invalid_or_missing_date"
        elif len(states) > 1:
            status = "same_day_ambiguous"
        elif len(group) > 1:
            status = "same_state_repetition"
        else:
            status = "single_state"
        rows.append({
            "instrument_id": str(instrument_id),
            "event_date": event_date,
            "state_description": states[0] if len(states) == 1 else "|".join(states),
            "state_set": "|".join(states),
            "state_count": len(states),
            "record_count": len(group),
            "same_date_duplicate_records": max(0, len(group) - 1),
            "group_status": status,
            "source_row_min": group["source_row"].min(),
            "source_row_max": group["source_row"].max(),
            "row_order_min": group["_row_order"].min(),
        })
    result = pd.DataFrame(rows)
    if result.empty:
        return result
    result["_date_sort"] = result["event_date"].fillna(pd.Timestamp.max)
    ordered = []
    for instrument_id, group in result.groupby("instrument_id", sort=False):
        if group["group_status"].eq("invalid_or_missing_date").any():
            group = group.sort_values(["row_order_min", "source_row_min"], kind="stable")
            group["ordering_basis"] = "source_row_barrier_only"
        else:
            group = group.sort_values(["_date_sort", "source_row_min"], kind="stable")
            group["ordering_basis"] = "calendar_date"
        ordered.append(group)
    result = pd.concat(ordered, ignore_index=True).drop(columns=["_date_sort"])
    result["group_order"] = result.groupby("instrument_id", sort=False).cumcount() + 1
    return result.reset_index(drop=True)


def classify_event_groups(events: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    groups = group_events_by_date(events)
    if groups.empty:
        return groups, groups.copy()
    observation = groups[["instrument_id", "event_date", "state_description", "group_status", "record_count", "state_set"]].copy()
    observation["same_day_ambiguous"] = observation["group_status"].eq("same_day_ambiguous")
    observation["date_valid"] = observation["event_date"].notna()
    return groups, observation


def derive_effective_transitions(groups: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "instrument_id", "transition_order", "date_before", "state_before", "date_after", "state_after",
        "days_between", "transition_status", "reason", "same_day_ambiguous",
    ]
    rows: list[dict[str, Any]] = []
    if groups.empty:
        return pd.DataFrame(columns=columns)
    for instrument_id, group in groups.groupby("instrument_id", sort=False):
        group = group.sort_values("group_order", kind="stable").reset_index(drop=True)
        internal_order = 0
        for _, current in group.iterrows():
            if current["group_status"] == "same_state_repetition":
                internal_order += 1
                rows.append({
                    "instrument_id": str(instrument_id),
                    "transition_order": f"{current['group_order']}.r{internal_order}",
                    "date_before": current["event_date"],
                    "state_before": str(current["state_description"]),
                    "date_after": current["event_date"],
                    "state_after": str(current["state_description"]),
                    "days_between": 0,
                    "transition_status": "same_state_repetition",
                    "reason": "registros_repetidos_no_mesmo_grupo_de_data",
                    "same_day_ambiguous": False,
                })
        for idx in range(len(group) - 1):
            before = group.iloc[idx]
            after = group.iloc[idx + 1]
            date_before = before["event_date"]
            date_after = after["event_date"]
            states_before = str(before["state_description"])
            states_after = str(after["state_description"])
            same_ambiguous = before["group_status"] == "same_day_ambiguous" or after["group_status"] == "same_day_ambiguous"
            if pd.isna(date_before) or pd.isna(date_after):
                status, reason = "inconsistent", "data_invalida_ou_ausente"
                days = np.nan
            elif same_ambiguous:
                status, reason = "ambiguous", "grupo_com_estados_distintos_na_mesma_data"
                days = int((date_after - date_before).days)
            elif states_before == states_after:
                status, reason = "same_state_repetition", "mesmo_estado_em_grupos_consecutivos"
                days = int((date_after - date_before).days)
            elif date_after <= date_before:
                status, reason = "inconsistent", "ordem_temporal_nao_crescente"
                days = int((date_after - date_before).days)
            else:
                status, reason = "effective", "estados_distintos_em_datas_estritamente_crescentes"
                days = int((date_after - date_before).days)
            rows.append({
                "instrument_id": str(instrument_id),
                "transition_order": idx + 1,
                "date_before": date_before,
                "state_before": states_before,
                "date_after": date_after,
                "state_after": states_after,
                "days_between": days,
                "transition_status": status,
                "reason": reason,
                "same_day_ambiguous": bool(same_ambiguous),
            })
    return pd.DataFrame(rows, columns=columns)


def derive_state_durations(groups: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "instrument_id", "from_state", "entry_date", "exit_date", "to_state", "duration_days", "duration_status", "reason",
    ]
    rows: list[dict[str, Any]] = []
    if groups.empty:
        return pd.DataFrame(columns=columns)
    for instrument_id, group in groups.groupby("instrument_id", sort=False):
        group = group.sort_values("group_order", kind="stable").reset_index(drop=True)
        active_state: str | None = None
        active_date: pd.Timestamp | None = None

        def emit_terminal(reason: str = "ultima_observacao_sem_saida") -> None:
            nonlocal active_state, active_date
            if active_state is not None:
                if "ambig" in reason:
                    duration_status = "interrompido_ambiguidade"
                elif "invalida" in reason:
                    duration_status = "interrompido_data_invalida"
                else:
                    duration_status = "sem_saida_observada"
                rows.append({
                    "instrument_id": str(instrument_id), "from_state": active_state, "entry_date": active_date,
                    "exit_date": pd.NaT, "to_state": "", "duration_days": np.nan,
                    "duration_status": duration_status, "reason": reason,
                })
                active_state, active_date = None, None

        for _, current in group.iterrows():
            status = current["group_status"]
            current_date = current["event_date"]
            if status == "invalid_or_missing_date":
                emit_terminal("data_invalida_interrompe_intervalo")
                continue
            if status == "same_day_ambiguous":
                emit_terminal("grupo_ambiguous_nao_permite_ordem_de_entrada_saida")
                for state in str(current["state_set"]).split("|"):
                    rows.append({
                        "instrument_id": str(instrument_id), "from_state": state, "entry_date": current_date,
                        "exit_date": pd.NaT, "to_state": "", "duration_days": np.nan,
                        "duration_status": "ambiguous", "reason": "mais_de_um_estado_na_mesma_data",
                    })
                continue
            state = str(current["state_description"])
            if active_state is None:
                active_state, active_date = state, current_date
            elif state == active_state:
                continue
            else:
                days = int((current_date - active_date).days)
                status_out = "complete" if days > 0 else "nonpositive_or_invalid"
                rows.append({
                    "instrument_id": str(instrument_id), "from_state": active_state, "entry_date": active_date,
                    "exit_date": current_date, "to_state": state,
                    "duration_days": days if status_out == "complete" else np.nan,
                    "duration_status": status_out,
                    "reason": "mudanca_efetiva" if status_out == "complete" else "duracao_nao_positiva",
                })
                active_state, active_date = state, current_date
        emit_terminal()
    return pd.DataFrame(rows, columns=columns)


def audit_source_reconciliation(sources: dict[str, Any]) -> pd.DataFrame:
    events = sources["events"].sort_values(["instrument_id", "event_date", "source_row"], kind="stable").copy()
    previous = events.groupby("instrument_id", sort=False).shift(1)
    previous_id = events["instrument_id"].groupby(events["instrument_id"], sort=False).shift(1)
    mask = events["instrument_id"].eq(previous_id)
    raw = pd.DataFrame({
        "nr_convenio": events.loc[mask, "instrument_id"].to_numpy(),
        "date_before": pd.to_datetime(previous.loc[mask, "event_date"]).to_numpy(),
        "state_before": previous.loc[mask, "state_description"].to_numpy(),
        "date_after": pd.to_datetime(events.loc[mask, "event_date"]).to_numpy(),
        "state_after": events.loc[mask, "state_description"].to_numpy(),
    })
    raw["transition_order"] = raw.groupby("nr_convenio", sort=False).cumcount() + 1
    reference = sources["transition_reference"][["nr_convenio", "transition_order", "date_before", "state_before", "date_after", "state_after"]].copy()
    reference["transition_order"] = pd.to_numeric(reference["transition_order"], errors="coerce")
    keys = ["nr_convenio", "transition_order", "date_before", "state_before", "date_after", "state_after"]
    merged = reference.merge(raw, on=keys, how="outer", indicator=True)
    exact = int((merged["_merge"] == "both").sum())
    rows = [{
        "auditoria": "5L_transicoes_seis_campos",
        "n_fonte": len(reference), "n_reconstruido": len(raw), "n_correspondencias": exact,
        "n_nao_correspondentes": int((merged["_merge"] != "both").sum()),
        "n_chaves_duplicadas_fonte": int(reference.duplicated(keys).sum()),
        "status": "conferido" if exact == len(reference) == len(raw) else "divergente",
        "observacao": "comparação por instrumento, ordem, datas e estados; source_row não decide estados distintos",
    }]
    for name, frame in (("5M_inventario", sources["state_inventory"]), ("5M_semantica", sources["semantic"]), ("5M_fases", sources["phases"])):
        duplicates = int(frame["descricao_original"].duplicated().sum())
        rows.append({
            "auditoria": name, "n_fonte": len(frame), "n_reconstruido": 29,
            "n_correspondencias": int(frame["descricao_original"].isin(_state_list(sources)).sum()),
            "n_nao_correspondentes": int((~frame["descricao_original"].isin(_state_list(sources))).sum()),
            "n_chaves_duplicadas_fonte": duplicates,
            "status": "conferido" if duplicates == 0 else "duplicidade",
            "observacao": "junção por nome original do estado",
        })
    event_ids = set(events["instrument_id"])
    for name, frame in (("5N_auditoria_duracoes", sources["n_duration"]), ("5N_divergencias_datas", sources["n_divergence"])):
        ids = frame["nr_convenio"].astype(str)
        rows.append({
            "auditoria": name, "n_fonte": len(frame), "n_reconstruido": len(event_ids),
            "n_correspondencias": int(ids.isin(event_ids).sum()),
            "n_nao_correspondentes": int((~ids.isin(event_ids)).sum()),
            "n_chaves_duplicadas_fonte": int(ids.duplicated().sum()),
            "status": "conferido" if int(ids.duplicated().sum()) == 0 else "duplicidade",
            "observacao": "contexto temporal 5N; não define semântica dos estados",
        })
    return pd.DataFrame(rows)


def _state_list(sources: dict[str, Any]) -> list[str]:
    return sorted(sources["events"]["state_description"].dropna().astype(str).unique())


def build_state_catalogue(sources: dict[str, Any], groups: pd.DataFrame, transitions: pd.DataFrame) -> pd.DataFrame:
    events = sources["events"]
    signatures = sources["n_duration"][["nr_convenio", "data_assinatura"]].copy()
    signatures["nr_convenio"] = signatures["nr_convenio"].astype(str)
    signatures["data_assinatura"] = pd.to_datetime(signatures["data_assinatura"], errors="coerce").dt.normalize()
    signatures = signatures.drop_duplicates("nr_convenio", keep="first")
    event_with_signature = events.merge(signatures, left_on="instrument_id", right_on="nr_convenio", how="left")
    states = _state_list(sources)
    inventory = sources["state_inventory"].copy()
    inventory["descricao_original"] = inventory["descricao_original"].astype(str)
    semantic = sources["semantic"].copy()
    semantic["descricao_original"] = semantic["descricao_original"].astype(str)
    phases = sources["phases"].copy()
    phases["descricao_original"] = phases["descricao_original"].astype(str)
    rows = []
    for state in states:
        state_events = events[events["state_description"].eq(state)]
        inv = inventory[inventory["descricao_original"].eq(state)]
        sem = semantic[semantic["descricao_original"].eq(state)]
        phase = phases[phases["descricao_original"].eq(state)]
        out_trans = transitions[transitions["state_before"].eq(state) & transitions["transition_status"].eq("effective")]
        in_trans = transitions[transitions["state_after"].eq(state) & transitions["transition_status"].eq("effective")]
        duration_rows = sources.get("_durations", pd.DataFrame())
        state_durations = duration_rows[duration_rows["from_state"].eq(state)] if not duration_rows.empty else pd.DataFrame()
        previous = in_trans["state_before"].value_counts().head(3)
        following = out_trans["state_after"].value_counts().head(3)
        ambiguous_groups = groups[groups["group_status"].eq("same_day_ambiguous")]
        ambiguous_groups = ambiguous_groups[ambiguous_groups["state_set"].apply(lambda value: state in str(value).split("|"))]
        signed = event_with_signature[event_with_signature["state_description"].eq(state)]
        before_signature = int((signed["data_assinatura"].notna() & signed["event_date"].lt(signed["data_assinatura"])).sum())
        on_signature = int((signed["data_assinatura"].notna() & signed["event_date"].eq(signed["data_assinatura"])).sum())
        after_signature = int((signed["data_assinatura"].notna() & signed["event_date"].gt(signed["data_assinatura"])).sum())
        rows.append({
            "codigo_estado": f"S{states.index(state) + 1:02d}",
            "nome_original": state,
            "codigo_original_5m": inv.iloc[0]["codigo_original"] if len(inv) else "não localizado",
            "descricao_oficial": "Significado oficial não comprovado",
            "referencia_descricao_oficial": str(sem.iloc[0]["evidencia_id"]) if len(sem) else "não localizada",
            "interpretacao_simplificada": str(sem.iloc[0]["interpretacao"]) if len(sem) else "não localizada",
            "significado_documentado": str(sem.iloc[0]["interpretacao"]) if len(sem) else "Significado oficial não comprovado",
            "status_semantico": str(sem.iloc[0]["classe_evidencia"]) if len(sem) else "não localizado",
            "fase_5m": str(phase.iloc[0]["fase_administrativa"]) if len(phase) else "não localizada",
            "evidencia_5m": str(sem.iloc[0]["evidencia_id"]) if len(sem) else "não localizada",
            "n_registros": len(state_events),
            "n_instrumentos": state_events["instrument_id"].nunique(),
            "n_municipios": state_events["codigo_ibge"].nunique(),
            "modalidades": ";".join(sorted(state_events["modalidade"].dropna().unique())),
            "ocorrencias_antes_assinatura": before_signature,
            "ocorrencias_no_dia_assinatura": on_signature,
            "ocorrencias_depois_assinatura": after_signature,
            "primeira_data": state_events["event_date"].min(),
            "ultima_data": state_events["event_date"].max(),
            "situacoes_anteriores_frequentes": ";".join(previous.index.astype(str)),
            "situacoes_posteriores_frequentes": ";".join(following.index.astype(str)),
            "n_transicoes_efetivas_saida": len(out_trans),
            "n_transicoes_efetivas_entrada": len(in_trans),
            "n_repeticoes_saida": int((transitions["state_before"].eq(state) & transitions["transition_status"].eq("same_state_repetition")).sum()),
            "n_ambiguidade_associada": len(ambiguous_groups),
            "n_grupos_ambiguidade_associados": len(ambiguous_groups),
            "status_observabilidade_duracao": "completa e sem saída separadas" if len(state_durations) else "não calculada",
            "pendencias_interpretacao": "validar significado operacional e diferenças por modalidade com especialista",
            "inventario_5m_localizado": bool(len(inv)),
        })
    return pd.DataFrame(rows)


def build_transition_matrices(transitions: pd.DataFrame, states: list[str], events: pd.DataFrame) -> dict[str, pd.DataFrame]:
    effective = transitions[transitions["transition_status"].eq("effective")].copy()
    matrix_wide = pd.DataFrame(0, index=states, columns=states, dtype=int)
    for row in effective.itertuples():
        if row.state_before in matrix_wide.index and row.state_after in matrix_wide.columns:
            matrix_wide.loc[row.state_before, row.state_after] += 1
    matrix_wide.index.name = "state_before"
    matrix_wide = matrix_wide.reset_index()

    event_meta = events[["instrument_id", "codigo_ibge", "modalidade"]].drop_duplicates("instrument_id")
    effective_meta = effective.merge(event_meta, on="instrument_id", how="left")
    ambiguous_meta = transitions[transitions["transition_status"].eq("ambiguous")].merge(event_meta, on="instrument_id", how="left")
    valid_exits = effective.groupby("state_before").size().to_dict()
    durations_for_pairs = effective[["instrument_id", "state_before", "state_after"]].copy()
    pair_duration = sources_duration = None
    full_pairs = pd.MultiIndex.from_product([states, states], names=["state_before", "state_after"]).to_frame(index=False)
    counts = effective_meta.groupby(["state_before", "state_after"], as_index=False).agg(
        n_ocorrencias=("instrument_id", "size"),
        n_instrumentos_distintos=("instrument_id", "nunique"),
        n_municipios_distintos=("codigo_ibge", "nunique"),
        modalidades=("modalidade", lambda values: ";".join(sorted(set(values.dropna().astype(str))))),
    )
    ambiguous_counts = ambiguous_meta.groupby(["state_before", "state_after"], as_index=False).size().rename(columns={"size": "n_ocorrencias_temporalmente_ambiguas"})
    matrix_long = full_pairs.merge(counts, on=["state_before", "state_after"], how="left").merge(ambiguous_counts, on=["state_before", "state_after"], how="left")
    for column in ["n_ocorrencias", "n_instrumentos_distintos", "n_municipios_distintos", "n_ocorrencias_temporalmente_ambiguas"]:
        matrix_long[column] = matrix_long[column].fillna(0).astype(int)
    matrix_long["modalidades"] = matrix_long["modalidades"].fillna("")
    matrix_long["percentual_saidas_validas_origem"] = matrix_long.apply(lambda row: float(row["n_ocorrencias"] / valid_exits.get(row["state_before"], 0) * 100) if valid_exits.get(row["state_before"], 0) else 0.0, axis=1)
    matrix_long["duracao_associada_dias"] = np.nan
    matrix_long["classificacao_evidencia"] = np.where(matrix_long["n_ocorrencias"] > 0, "observada_temporalmente_ordenada", "sem_observacao_efetiva")

    state_mod = events.groupby(["state_description", "modalidade"])["instrument_id"].nunique().unstack(fill_value=0).reindex(index=states, columns=MODALITIES, fill_value=0).astype(int)
    state_mod.index.name = "state_description"
    state_mod = state_mod.reset_index()

    combos = pd.MultiIndex.from_product([states, states, MODALITIES], names=["state_before", "state_after", "modalidade"]).to_frame(index=False)
    if not effective_meta.empty:
        by_mod = effective_meta.groupby(["state_before", "state_after", "modalidade"], as_index=False).agg(
            n_transicoes=("instrument_id", "size"), n_instrumentos_distintos=("instrument_id", "nunique"), n_municipios_distintos=("codigo_ibge", "nunique"),
        )
        amb_mod = ambiguous_meta.groupby(["state_before", "state_after", "modalidade"], as_index=False).size().rename(columns={"size": "n_ambiguous"})
    else:
        by_mod = pd.DataFrame(columns=["state_before", "state_after", "modalidade", "n_transicoes", "n_instrumentos_distintos", "n_municipios_distintos"])
        amb_mod = pd.DataFrame(columns=["state_before", "state_after", "modalidade", "n_ambiguous"])
    trans_mod = combos.merge(by_mod, on=["state_before", "state_after", "modalidade"], how="left").merge(amb_mod, on=["state_before", "state_after", "modalidade"], how="left")
    for column in ["n_transicoes", "n_instrumentos_distintos", "n_municipios_distintos", "n_ambiguous"]:
        trans_mod[column] = trans_mod[column].fillna(0).astype(int)
    valid_mod_exits = effective_meta.groupby(["state_before", "modalidade"]).size().to_dict()
    trans_mod["percentual_saidas_validas_origem_modalidade"] = trans_mod.apply(lambda row: float(row["n_transicoes"] / valid_mod_exits.get((row["state_before"], row["modalidade"]), 0) * 100) if valid_mod_exits.get((row["state_before"], row["modalidade"]), 0) else 0.0, axis=1)
    trans_mod["denominador_instrumentos_modalidade"] = trans_mod["modalidade"].map(events.groupby("modalidade")["instrument_id"].nunique()).fillna(0).astype(int)
    return {
        "transition_matrix": matrix_long,
        "transition_matrix_wide": matrix_wide,
        "state_modality": state_mod,
        "transition_modality": trans_mod,
    }


def build_duration_table(durations: pd.DataFrame, states: list[str], transitions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for state in states:
        group = durations[durations["from_state"].eq(state)]
        complete = pd.to_numeric(group.loc[group["duration_status"].eq("complete"), "duration_days"], errors="coerce").dropna()
        state_transitions = transitions[transitions["state_before"].eq(state)]
        seen_by_instrument: dict[str, set[str]] = {}
        reentries = 0
        for transition in transitions[transitions["transition_status"].eq("effective")].sort_values(["instrument_id", "transition_order"], kind="stable").itertuples():
            seen = seen_by_instrument.setdefault(str(transition.instrument_id), {str(transition.state_before)})
            if str(transition.state_after) == state and str(transition.state_after) in seen:
                reentries += 1
            seen.add(str(transition.state_after))
        rows.append({
            "state_description": state,
            "n_intervalos_completos": len(complete),
            "duracao_media_dias": float(complete.mean()) if len(complete) else np.nan,
            "duracao_mediana_dias": float(complete.median()) if len(complete) else np.nan,
            "duracao_desvio_padrao_dias": float(complete.std()) if len(complete) > 1 else np.nan,
            "duracao_p25_dias": float(complete.quantile(.25)) if len(complete) else np.nan,
            "duracao_p75_dias": float(complete.quantile(.75)) if len(complete) else np.nan,
            "duracao_p10_dias": float(complete.quantile(.10)) if len(complete) else np.nan,
            "duracao_p90_dias": float(complete.quantile(.90)) if len(complete) else np.nan,
            "duracao_minima_dias": float(complete.min()) if len(complete) else np.nan,
            "duracao_maxima_dias": float(complete.max()) if len(complete) else np.nan,
            "n_entradas_repetidas": int((state_transitions["transition_status"] == "same_state_repetition").sum()),
            "n_reentradas": int(reentries),
            "n_sem_saida_observada": int((group["duration_status"] == "sem_saida_observada").sum()),
            "n_interrompidos_ambiguidade": int((group["duration_status"] == "interrompido_ambiguidade").sum()),
            "n_interrompidos_data_invalida": int((group["duration_status"] == "interrompido_data_invalida").sum()),
            "n_ambiguous": int((group["duration_status"] == "ambiguous").sum()),
            "n_nao_positivos": int((group["duration_status"] == "nonpositive_or_invalid").sum()),
            "unidade": "dias corridos entre registros observados",
            "interpretacao": "descritiva; não equivale automaticamente a espera ou inatividade",
        })
    return pd.DataFrame(rows)


def build_municipal_profiles(events: pd.DataFrame, transitions: pd.DataFrame) -> pd.DataFrame:
    effective = transitions[transitions["transition_status"].eq("effective")]
    ambiguous = transitions[transitions["transition_status"].eq("ambiguous")]
    rows = []
    for municipality, group in events.groupby("codigo_ibge", dropna=False, sort=True):
        n = group["instrument_id"].nunique()
        if n == 1:
            density = "1"
        elif n <= 4:
            density = "2-4"
        elif n <= 9:
            density = "5-9"
        elif n <= 19:
            density = "10-19"
        else:
            density = "20+"
        ids = set(group["instrument_id"])
        rows.append({
            "codigo_ibge": municipality,
            "n_instrumentos": n,
            "n_registros_eventos": len(group),
            "n_estados_observados": group["state_description"].nunique(),
            "n_transicoes_efetivas": int(effective["instrument_id"].isin(ids).sum()),
            "n_pares_ambiguous": int(ambiguous["instrument_id"].isin(ids).sum()),
            "estados_observados": ";".join(sorted(group["state_description"].unique())),
            "transicoes_efetivas_observadas": ";".join(sorted((effective[effective["instrument_id"].isin(ids)]["state_before"] + "→" + effective[effective["instrument_id"].isin(ids)]["state_after"]).unique())),
            "modalidades": ";".join(sorted(group["modalidade"].dropna().unique())),
            "n_instrumentos_contrato_repasse": int(group.loc[group["modalidade"].eq("CONTRATO DE REPASSE"), "instrument_id"].nunique()),
            "n_instrumentos_convenio": int(group.loc[group["modalidade"].eq("CONVENIO"), "instrument_id"].nunique()),
            "n_instrumentos_termo_compromisso": int(group.loc[group["modalidade"].eq("TERMO DE COMPROMISSO"), "instrument_id"].nunique()),
            "anos_observados": ";".join(str(x) for x in sorted(group["event_date"].dropna().dt.year.unique())),
            "faixa_densidade": density,
            "interpretacao": "perfil descritivo; não indica representatividade operacional",
        })
    return pd.DataFrame(rows)


def build_duration_modality_table(durations: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    meta = events[["instrument_id", "modalidade"]].drop_duplicates("instrument_id")
    frame = durations.merge(meta, on="instrument_id", how="left")
    rows = []
    for modality in MODALITIES:
        group = frame[(frame["modalidade"] == modality) & (frame["duration_status"] == "complete")]
        values = pd.to_numeric(group["duration_days"], errors="coerce").dropna()
        rows.append({
            "modalidade": modality,
            "n_intervalos_completos": len(values),
            "duracao_media_dias": float(values.mean()) if len(values) else np.nan,
            "duracao_mediana_dias": float(values.median()) if len(values) else np.nan,
            "duracao_p25_dias": float(values.quantile(.25)) if len(values) else np.nan,
            "duracao_p75_dias": float(values.quantile(.75)) if len(values) else np.nan,
            "duracao_p90_dias": float(values.quantile(.90)) if len(values) else np.nan,
            "duracao_minima_dias": float(values.min()) if len(values) else np.nan,
            "duracao_maxima_dias": float(values.max()) if len(values) else np.nan,
            "observacao": "estatística descritiva; suporte não implica comparabilidade causal",
        })
    return pd.DataFrame(rows)


QUESTIONS = [
    "Esse estado aparece em projetos semelhantes aos executados pela Innovatis?",
    "Quando um projeto está nesse estado, a empresa consegue iniciar ou continuar suas atividades?",
    "Esse estado indica uma espera administrativa?",
    "Existe uma condição financeira que impede o avanço?",
    "O impedimento, quando existente, depende principalmente do município, do concedente, da Innovatis ou de terceiros?",
    "Existe alguma providência operacional que possa reduzir o tempo nessa situação?",
    "Essa situação deveria ser considerada na avaliação de espera crítica?",
    "Há observações, exceções ou diferenças relevantes entre modalidades?",
]


def build_validation_ficha(catalogue: pd.DataFrame, durations: pd.DataFrame, transitions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row in catalogue.itertuples():
        state = row.nome_original
        previous = transitions[transitions["state_after"].eq(state) & transitions["transition_status"].eq("effective")]["state_before"].value_counts().head(3)
        following = transitions[transitions["state_before"].eq(state) & transitions["transition_status"].eq("effective")]["state_after"].value_counts().head(3)
        dur = durations[(durations["state_description"].eq(state))].iloc[0]
        for idx, question in enumerate(QUESTIONS, start=1):
            rows.append({
                "codigo_estado": row.codigo_estado,
                "nome_original": state,
                "definicao_disponivel": row.significado_documentado,
                "momento_tipico_observado": f"{row.fase_5m}; interpretação temporal a validar",
                "estados_anteriores_frequentes": ";".join(previous.index.astype(str)),
                "estados_posteriores_frequentes": ";".join(following.index.astype(str)),
                "duracao_historica_mediana_dias": dur.duracao_mediana_dias,
                "numero": idx,
                "questao": question,
                "resposta": "A validar com especialista",
                "comentarios": "",
                "ressalvas": "",
            })
    return pd.DataFrame(rows)


def build_map_html(catalogue: pd.DataFrame, transitions: pd.DataFrame, matrices: dict[str, pd.DataFrame]) -> str:
    effective = transitions[transitions["transition_status"].eq("effective")]
    counts = effective.groupby(["state_before", "state_after"], as_index=False).size().rename(columns={"size": "n"})
    total = max(1, int(len(effective)))
    threshold = max(1, math.ceil(total * 0.01))
    display = counts[counts["n"] >= threshold].sort_values("n", ascending=False).head(40)
    states = catalogue["nome_original"].tolist()
    positions = {state: (80 + (idx % 6) * 180, 70 + (idx // 6) * 95) for idx, state in enumerate(states)}
    edges = []
    for row in display.itertuples():
        x1, y1 = positions[row.state_before]
        x2, y2 = positions[row.state_after]
        edges.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#6b7280" stroke-width="{1 + min(5, row.n / max(1, threshold)):.1f}" opacity="0.55"><title>{html.escape(row.state_before)} → {html.escape(row.state_after)}: {row.n} sucessões observadas</title></line>')
    nodes = []
    for state in states:
        x, y = positions[state]
        nodes.append(f'<g><circle cx="{x}" cy="{y}" r="22" fill="#dbeafe" stroke="#1d4ed8"/><text x="{x}" y="{y + 4}" text-anchor="middle" font-size="9">S{states.index(state) + 1:02d}</text><title>{html.escape(state)}</title></g>')
    matrix = matrices["transition_matrix_wide"].to_html(index=False, border=1)
    relations = "".join(f'<li>{html.escape(row.state_before)} → {html.escape(row.state_after)}: {int(row.n)} sucessões de registros observadas</li>' for row in display.itertuples()) or "<li>Nenhuma aresta ultrapassou o limiar descritivo.</li>"
    return f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>Etapa 5S — Estados e transições</title>
<style>body{{font-family:Arial,sans-serif;margin:2rem;color:#1f2937}}svg{{max-width:100%;height:auto;border:1px solid #d1d5db;background:#f9fafb}}table{{border-collapse:collapse;font-size:11px}}th,td{{padding:3px;border:1px solid #d1d5db}}.note{{background:#fff7ed;padding:1rem;border-left:4px solid #f97316}}</style></head>
<body><h1>Catálogo descritivo dos 29 estados administrativos</h1>
<div class="note"><strong>Uso:</strong> o mapa mostra sucessões de registros observadas. Não representa fluxo obrigatório, espera crítica, impedimento, peso, risco ou seleção de estado. A semântica deve ser validada por especialista.</div>
<p>Mapa simplificado descritivo: exibe arestas com pelo menos {threshold} sucessões, limiar de visualização de 1% das {total} mudanças efetivas reconstruídas, sem denominação de relevância.</p>
<svg viewBox="0 0 1100 {max(600, 70 + ((len(states) - 1) // 6 + 1) * 95)}" role="img" aria-label="Mapa descritivo de sucessões observadas">{''.join(edges)}{''.join(nodes)}</svg>
<h2>Relação textual</h2><ul>{relations}</ul>
<h2>Matriz completa estado × estado</h2>{matrix}
<h2>Limitações</h2><p>Empates temporais entre estados distintos foram excluídos das mudanças efetivas. Durações sem saída observada e intervalos ambíguos permanecem separados. A fonte 5M oferece qualificações documentais, não validação operacional pela Innovatis.</p>
</body></html>'''


def _write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, encoding="utf-8")


def _write_checksums(output: Path) -> None:
    lines = []
    for path in sorted(output.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{_sha256(path)}  {path.relative_to(output).as_posix()}")
    (output / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_sem linhas_"
    columns = [str(column) for column in frame.columns]
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    for row in frame.itertuples(index=False, name=None):
        values = []
        for value in row:
            if pd.isna(value):
                text = ""
            else:
                text = str(value)
            values.append(text.replace("|", "\\|"))
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def build_5s(output_dir: Path | str | None = None) -> dict[str, Any]:
    output = Path(output_dir) if output_dir is not None else OUT
    sources = load_sources()
    events = sources["events"]
    groups, _ = classify_event_groups(events)
    transitions = derive_effective_transitions(groups)
    durations = derive_state_durations(groups)
    sources["_durations"] = durations
    states = _state_list(sources)
    catalogue = build_state_catalogue(sources, groups, transitions)
    matrices = build_transition_matrices(transitions, states, events)
    duration_table = build_duration_table(durations, states, transitions)
    duration_modality = build_duration_modality_table(durations, events)
    profiles = build_municipal_profiles(events, transitions)
    ficha = build_validation_ficha(catalogue, duration_table, transitions)
    source_reconciliation = audit_source_reconciliation(sources)
    output.mkdir(parents=True, exist_ok=True)

    _write_csv(catalogue, output / "catalogo_29_estados.csv")
    _write_csv(matrices["transition_matrix"], output / "matriz_transicoes_efetivas.csv")
    _write_csv(matrices["state_modality"], output / "matriz_estados_modalidades.csv")
    _write_csv(matrices["transition_modality"], output / "matriz_transicoes_modalidades.csv")
    _write_csv(duration_table, output / "duracoes_por_estado.csv")
    _write_csv(duration_modality, output / "duracoes_por_modalidade.csv")
    _write_csv(profiles, output / "perfis_municipais_estados.csv")
    _write_csv(ficha, output / "ficha_validacao_innovatis.csv")
    _write_csv(source_reconciliation, output / "auditoria_reconciliacao_fontes.csv")
    (output / "mapa_estados_transicoes.html").write_text(build_map_html(catalogue, transitions, matrices), encoding="utf-8")

    reference = sources["transition_reference"]
    ref_ambiguous = int(reference["same_day_ambiguous"].fillna(False).astype(bool).sum())
    raw_sorted = events.sort_values(["instrument_id", "event_date", "source_row"], kind="stable")
    previous = raw_sorted.groupby("instrument_id", sort=False).shift(1)
    same_day = raw_sorted["event_date"].notna() & raw_sorted["event_date"].eq(previous["event_date"])
    same_state = raw_sorted["state_description"].eq(previous["state_description"])
    raw_same_state = int((same_day & same_state).sum())
    raw_distinct_state = int((same_day & ~same_state).sum())
    status_counts = transitions["transition_status"].value_counts().to_dict()
    same_state_between_dates = int(((transitions["transition_status"] == "same_state_repetition") & transitions["date_before"].notna() & transitions["date_after"].notna() & transitions["date_after"].gt(transitions["date_before"])).sum())
    duration_status_counts = durations["duration_status"].value_counts().to_dict()
    source_versions = {"5L": "5l1a9e3b7d5f0c2e6a8b", "5M": "5m1a9e3b7d5f0c2e6a8b", "5N": "5n1a9e3b7d5f0c2e6a8b", "5R": "5r1a9e3b7d5f0c2e6a8b"}
    manifest = {
        "stage": "5S", "version": VERSION, "source_versions": source_versions,
        "population_total": int(events["instrument_id"].nunique()),
        "municipalities": int(events["codigo_ibge"].nunique()),
        "state_count": len(states), "states": states, "modalities": MODALITIES,
        "event_records": len(events), "date_groups": len(groups),
        "raw_transition_reference_rows": len(reference),
        "same_day_ambiguous_reference_5l": ref_ambiguous,
        "same_day_distinct_states_reconstructed": raw_distinct_state,
        "same_day_same_state_reconstructed": raw_same_state,
        "same_state_repetitions_between_dates": same_state_between_dates,
        "same_state_repetition_group_rows": int(status_counts.get("same_state_repetition", 0)),
        "reconstructed_transition_counts": {str(k): int(v) for k, v in status_counts.items()},
        "effective_transitions": int((transitions["transition_status"] == "effective").sum()),
        "complete_durations": int((durations["duration_status"] == "complete").sum()),
        "terminal_duration_rows": int((durations["duration_status"] == "sem_saida_observada").sum()),
        "interrupted_ambiguity_duration_rows": int((durations["duration_status"] == "interrompido_ambiguidade").sum()),
        "interrupted_invalid_date_duration_rows": int((durations["duration_status"] == "interrompido_data_invalida").sum()),
        "ambiguous_duration_rows": int((durations["duration_status"] == "ambiguous").sum()),
        "duration_status_counts": {str(k): int(v) for k, v in duration_status_counts.items()},
        "training_executed": False, "new_downloads": False, "new_dependencies": False,
        "git_operations": False, "previous_packages_modified": False,
        "operational_state_selection": False, "risk_indicator_created": False, "target_redefined": False,
        "pit_claim": "não aplicável; histórico administrativo descritivo",
        "source_integrity": sources["source_integrity"],
        "source_reconciliation": source_reconciliation.to_dict(orient="records"),
    }
    (output / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")

    guide = f"""# Guia de validação com a Innovatis — Etapa 5S

## Objetivo

Este pacote descreve os 29 estados administrativos observados no histórico de {manifest['population_total']} instrumentos e as sucessões temporais efetivamente demonstráveis. Ele não afirma que qualquer estado seja espera, impedimento, inatividade ou risco.

## Como revisar

1. Conferir a denominação original e a definição documental da 5M em `catalogo_29_estados.csv`.
2. Para cada estado, responder a ficha em `ficha_validacao_innovatis.csv`; todas as respostas foram deixadas como `A validar com especialista`.
3. Distinguir sucessões observadas de etapas obrigatórias do fluxo.
4. Revisar especialmente os grupos com estados distintos na mesma data. Esses casos permanecem ambíguos e não foram ordenados por `source_row`.
5. Não interpretar durações completas como período de espera da Innovatis sem validação operacional.

## Reconciliação temporal

- Pares de referência 5L: {len(reference)}.
- Empates entre estados distintos na referência 5L: {ref_ambiguous}; reconstrução direta: {raw_distinct_state}.
- Repetições do mesmo estado na mesma data: {raw_same_state}.
- Mudanças efetivas reconstruídas: {manifest['effective_transitions']}.
- Intervalos completos de duração: {manifest['complete_durations']}.

## Restrições de uso

Não selecionar estados relevantes, não atribuir pesos, não construir índice de risco, não redefinir alvo e não treinar modelos com este pacote. A validação semântica e operacional depende do especialista da Innovatis.
"""
    (output / "guia_validacao_innovatis.md").write_text(guide, encoding="utf-8")

    report = f"""# RELATÓRIO ETAPA 5S — ESTADOS E TRANSIÇÕES

## Fontes e população

- Fonte primária: `event_log_populacional.parquet` da 5L.
- Referência independente: `transicoes_observadas.parquet` da 5L.
- Qualificação semântica: inventário, dicionário e fases da 5M.
- Contexto temporal: auditorias da 5N, sem projetar seus campos como semântica dos estados.
- Instrumentos: **{manifest['population_total']}**.
- Municípios: **{manifest['municipalities']}**.
- Registros de eventos: **{manifest['event_records']}**.
- Estados: **{manifest['state_count']}**.
- Modalidades preservadas: {', '.join(MODALITIES)}.

## Reconstrução

Foram agrupados registros por instrumento e data. Estados distintos na mesma data foram mantidos como ambíguos. `source_row` foi preservado apenas para rastreabilidade. Repetições não contam como mudanças. Uma mudança efetiva exige estados distintos em datas estritamente crescentes, sem grupo ambíguo intermediário.

| Classe | Quantidade |
|---|---:|
| Pares consecutivos na referência 5L | {len(reference)} |
| Empates entre estados distintos na referência 5L | {ref_ambiguous} |
| Empates entre estados distintos reconstruídos | {raw_distinct_state} |
| Repetições do mesmo estado na mesma data | {raw_same_state} |
| Repetições entre datas | {same_state_between_dates} |
| Mudanças efetivas | {status_counts.get('effective', 0)} |
| Ambíguos adjacentes a grupo ambíguo | {status_counts.get('ambiguous', 0)} |
| Inconsistentes | {status_counts.get('inconsistent', 0)} |

## Catálogo completo dos estados

{_markdown_table(catalogue[['codigo_estado','nome_original','significado_documentado','status_semantico','n_registros','n_instrumentos','n_transicoes_efetivas_entrada','n_transicoes_efetivas_saida']])}

As denominações acima são as 29 denominações originais observadas. A coluna `significado_documentado` reproduz a evidência disponível da 5M ou indica que ela não foi localizada; nenhuma semântica foi inferida pelo script.

## Durações

As durações completas representam dias corridos entre grupos não ambíguos de estados distintos. O pacote separa `sem_saida_observada`, `interrompido_ambiguidade`, `interrompido_data_invalida` e linhas de participação em grupo ambíguo. Nenhum valor ausente foi convertido em zero. A duração não constitui automaticamente espera, inatividade ou impedimento.

{_markdown_table(duration_table)}

## Municípios e modalidades

Os perfis municipais cobrem {len(profiles)} municípios e mantêm todas as três modalidades. As faixas de densidade são descritivas e não definem representatividade ou seleção de estados. `TERMO DE COMPROMISSO` foi preservado independentemente da elegibilidade anterior da 5P.

## Validação Innovatis

A ficha contém {len(ficha)} linhas, oito perguntas por estado, e todas as respostas permanecem `A validar com especialista`. A escolha de estados que representam espera ou impedimento fica deliberadamente adiada.

## Limitações

- O histórico é retrospectivo; a disponibilidade point-in-time não é demonstrada por este catálogo.
- A 5M documenta semântica administrativa, não a capacidade operacional da Innovatis.
- Empates temporais impedem a determinação da ordem interna.
- Municípios com baixa densidade têm suporte descritivo limitado.
- O mapa simplificado é apenas visualização com limiar de 1% das mudanças efetivas, não seleção substantiva.

## Restrições observadas

Treinamento: não executado. Novas coletas: não realizadas. Dependências: não instaladas. Operações Git: não executadas. Pacotes anteriores: preservados.
"""
    (output / "RELATORIO_ETAPA5S_ESTADOS_TRANSICOES.md").write_text(report, encoding="utf-8")
    checkpoint = f"""# Checkpoint de continuidade — Etapa 5S

- Pacote: `{output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else str(output)}`.
- População: {manifest['population_total']} instrumentos; {manifest['municipalities']} municípios; {manifest['state_count']} estados.
- Modalidades: {', '.join(MODALITIES)}.
- Mudanças efetivas reconstruídas: {manifest['effective_transitions']}.
- Empates entre estados distintos: referência 5L={ref_ambiguous}; reconstrução={raw_distinct_state}.
- Repetições do mesmo estado na mesma data: {raw_same_state}.
- Durações completas: {manifest['complete_durations']}; sem saída observada: {manifest['terminal_duration_rows']}.
- Validação semântica: pendente com especialista Innovatis.
- Seleção operacional/risco/alvo: não executada.
- Treinamento/coleta/Git: não executados.
- Próximo passo: revisar a ficha com especialista antes de qualquer escolha de transição ou indicador.
"""
    (output / "CHECKPOINT_CONTINUIDADE_ETAPA5S.md").write_text(checkpoint, encoding="utf-8")
    _write_checksums(output)
    return {
        "population_total": manifest["population_total"],
        "municipalities": manifest["municipalities"],
        "state_count": manifest["state_count"],
        "effective_transitions": manifest["effective_transitions"],
        "training_executed": False,
        "output": str(output),
    }


if __name__ == "__main__":
    print(json.dumps(build_5s(), ensure_ascii=False, indent=2, default=str))

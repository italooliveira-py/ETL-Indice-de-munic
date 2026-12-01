from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from catalogar_estados_transicoes_5s import group_events_by_date


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5t1a9e3b7d5f0c2e6a8b"
OUT = ROOT / "dados/analitico/auditoria_viabilidade_teae_5t/versoes" / VERSION
P5L = ROOT / "dados/analitico/auditoria_populacional_transicoes_5l/versoes/5l1a9e3b7d5f0c2e6a8b"
P5M = ROOT / "dados/analitico/avaliacao_eventos_administrativos_5m/versoes/5m1a9e3b7d5f0c2e6a8b"
P5N = ROOT / "dados/analitico/validacao_temporal_em_execucao_5n/versoes/5n1a9e3b7d5f0c2e6a8b"
P5R = ROOT / "dados/analitico/auditoria_tipologias_municipios_5r/versoes/5r1a9e3b7d5f0c2e6a8b"
P5S = ROOT / "dados/analitico/catalogo_estados_transicoes_5s/versoes/5s1a9e3b7d5f0c2e6a8b"

CANDIDATE_STATES = {
    "TEAE-P": [
        "PROPOSTA_EM_ANALISE",
        "PROPOSTA_COMPLEMENTADA_EM_ANALISE",
        "PROPOSTA_ENVIADA_ANALISE",
        "PROPOSTA_COMPLEMENTADA_ENVIADA_ANALISE",
    ],
    "TEAE-PT": [
        "PLANO_TRABALHO_EM_ANALISE",
        "PLANO_TRABALHO_COMPLEMENTADO_EM_ANALISE",
        "PLANO_TRABALHO_COMPLEMENTADO_ENVIADO_ANALISE",
    ],
    "TEAE-PC": [
        "PRESTACAO_CONTAS_EM_ANALISE",
        "PRESTACAO_CONTAS_ENVIADA_ANALISE",
        "PRESTACAO_CONTAS_COMPROVADA_EM_ANALISE",
    ],
}
PHASES = {state: phase for phase, states in CANDIDATE_STATES.items() for state in states}
MODALITIES = ["CONTRATO DE REPASSE", "CONVENIO", "TERMO DE COMPROMISSO"]
TERMINAL_STATES = {"CONVENIO_ANULADO", "CONVENIO_RESCINDIDO", "PROPOSTA_REPROVADA"}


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
    events = _read_parquet(P5L / "event_log_populacional.parquet")
    transition_reference = _read_parquet(P5L / "transicoes_observadas.parquet")
    state_catalogue = _read_csv(P5S / "catalogo_29_estados.csv")
    state_durations = _read_csv(P5S / "duracoes_por_estado.csv")
    five_n_duration = _read_csv(P5N / "auditoria_duracoes_execucao.csv")
    five_n_no_event = _read_csv(P5N / "auditoria_895_sem_evento.csv")
    five_n_divergence = _read_csv(P5N / "classificacao_divergencias_datas.csv")
    five_r_modalities = _read_csv(P5R / "inventario_modalidades.csv")

    events["instrument_id"] = events["instrument_id"].astype(str)
    events["event_date"] = pd.to_datetime(events["event_date"], errors="coerce")
    events["state_description"] = events["state_description"].astype(str)
    transition_reference["nr_convenio"] = transition_reference["nr_convenio"].astype(str)
    for frame in (five_n_duration, five_n_no_event, five_n_divergence):
        frame["nr_convenio"] = frame["nr_convenio"].astype(str)
    signature_columns = ["nr_convenio", "codigo_ibge", "modalidade", "data_assinatura"]
    signatures = pd.concat(
        [five_n_duration.reindex(columns=signature_columns), five_n_no_event.reindex(columns=signature_columns)],
        ignore_index=True,
    )
    signatures["nr_convenio"] = signatures["nr_convenio"].astype(str)
    signatures["data_assinatura"] = pd.to_datetime(signatures["data_assinatura"], errors="coerce").dt.normalize()
    signature_duplicates = int(signatures["nr_convenio"].duplicated().sum())
    signature_conflicts = int(signatures.groupby("nr_convenio")["data_assinatura"].nunique(dropna=True).gt(1).sum())
    signatures = signatures.drop_duplicates("nr_convenio", keep="first")

    event_states = set(events["state_description"].dropna())
    catalogue_states = set(state_catalogue["nome_original"].astype(str))
    candidate_states = set(PHASES)
    if candidate_states - event_states or candidate_states - catalogue_states:
        raise ValueError("candidate states are not reconciled to the 5S event/catalogue sources")
    if events["instrument_id"].nunique() != 5601 or events["codigo_ibge"].nunique() != 223 or events["state_description"].nunique() != 29:
        raise ValueError("5L population contract failed")
    if set(events["modalidade"].dropna()) != set(MODALITIES):
        raise ValueError("the three modalities must remain in the source population")
    if signatures["nr_convenio"].nunique() != 5601:
        raise ValueError("5N signature union must cover all 5601 instruments")

    source_paths = {
        "5L_event_log": P5L / "event_log_populacional.parquet",
        "5L_transition_reference": P5L / "transicoes_observadas.parquet",
        "5N_duration_signature": P5N / "auditoria_duracoes_execucao.csv",
        "5N_no_event_signature": P5N / "auditoria_895_sem_evento.csv",
        "5N_date_divergence": P5N / "classificacao_divergencias_datas.csv",
        "5R_modalities": P5R / "inventario_modalidades.csv",
        "5S_catalogue": P5S / "catalogo_29_estados.csv",
        "5S_durations": P5S / "duracoes_por_estado.csv",
    }
    integrity = {name: {"path": str(path.relative_to(ROOT)), "sha256": _sha256(path), "bytes": path.stat().st_size} for name, path in source_paths.items()}
    return {
        "events": events,
        "transition_reference": transition_reference,
        "state_catalogue": state_catalogue,
        "state_durations": state_durations,
        "signatures": signatures,
        "five_n_duration": five_n_duration,
        "five_n_no_event": five_n_no_event,
        "five_n_divergence": five_n_divergence,
        "five_r_modalities": five_r_modalities,
        "signature_duplicates": signature_duplicates,
        "signature_conflicts": signature_conflicts,
        "source_integrity": integrity,
    }


def build_date_groups(events: pd.DataFrame) -> pd.DataFrame:
    groups = group_events_by_date(events)
    metadata = events[[column for column in ["instrument_id", "codigo_ibge", "modalidade"] if column in events.columns]].drop_duplicates("instrument_id")
    for column in ("codigo_ibge", "modalidade"):
        if column not in metadata.columns:
            metadata[column] = np.nan
    groups = groups.merge(metadata, on="instrument_id", how="left", validate="many_to_one")
    return groups.sort_values(["instrument_id", "group_order"], kind="stable").reset_index(drop=True)


EPISODE_COLUMNS = [
    "instrument_id", "codigo_ibge", "modalidade", "definition", "phase", "episode_number", "start_date", "end_date",
    "duration_days", "episode_status", "start_state", "end_state", "states_sequence", "contains_complementation",
]


def _episode_row(instrument_id: str, metadata: pd.DataFrame, definition: str, phase: str, number: int, start_date: Any, end_date: Any, status: str, start_state: str, end_state: str, states: list[str]) -> dict[str, Any]:
    meta = metadata.iloc[0] if len(metadata) else {}
    duration = int((end_date - start_date).days) if status == "complete" and pd.notna(start_date) and pd.notna(end_date) else np.nan
    return {
        "instrument_id": str(instrument_id), "codigo_ibge": meta.get("codigo_ibge", np.nan), "modalidade": meta.get("modalidade", ""),
        "definition": definition, "phase": phase, "episode_number": number, "start_date": start_date, "end_date": end_date,
        "duration_days": duration if pd.isna(duration) or duration > 0 else np.nan,
        "episode_status": status if pd.isna(duration) or duration > 0 else "nonpositive_or_invalid",
        "start_state": start_state, "end_state": end_state, "states_sequence": ";".join(states),
        "contains_complementation": any("COMPLEMENT" in value for value in states),
    }


def _build_episodes(groups: pd.DataFrame, definition: str, continuous: bool) -> pd.DataFrame:
    metadata = groups.drop_duplicates("instrument_id").set_index("instrument_id")
    rows: list[dict[str, Any]] = []
    for instrument_id, instrument_groups in groups.groupby("instrument_id", sort=False):
        active_phase: str | None = None
        active_start: pd.Timestamp | None = None
        active_start_state = ""
        active_states: list[str] = []
        episode_number = {phase: 0 for phase in CANDIDATE_STATES}

        def close(status: str, end_date: Any, end_state: str = "") -> None:
            nonlocal active_phase, active_start, active_start_state, active_states
            if active_phase is not None:
                episode_number[active_phase] += 1
                rows.append(_episode_row(str(instrument_id), metadata.loc[[instrument_id]], definition, active_phase, episode_number[active_phase], active_start, end_date, status, active_start_state, end_state, active_states))
                active_phase, active_start, active_start_state, active_states = None, None, "", []

        for current in instrument_groups.sort_values("group_order", kind="stable").itertuples():
            status = current.group_status
            if status == "same_day_ambiguous":
                close("interrompido_ambiguidade", pd.NaT)
                for state in str(current.state_set).split("|"):
                    phase = PHASES.get(state)
                    if phase:
                        episode_number[phase] += 1
                        rows.append(_episode_row(str(instrument_id), metadata.loc[[instrument_id]], definition, phase, episode_number[phase], current.event_date, pd.NaT, "ambiguous", state, "", [state]))
                continue
            if status == "invalid_or_missing_date":
                close("interrompido_data_invalida", pd.NaT)
                continue
            state = str(current.state_description)
            phase = PHASES.get(state)
            if active_phase is None:
                if phase:
                    active_phase, active_start, active_start_state, active_states = phase, current.event_date, state, [state]
                continue
            if phase and (continuous and phase == active_phase or not continuous and state == active_start_state):
                active_states.append(state)
                continue
            close("complete", current.event_date, state)
            if phase:
                active_phase, active_start, active_start_state, active_states = phase, current.event_date, state, [state]
        close("sem_saida_observada", pd.NaT)
    return pd.DataFrame(rows, columns=EPISODE_COLUMNS)


def build_d1_episodes(groups: pd.DataFrame) -> pd.DataFrame:
    return _build_episodes(groups, "D1", continuous=False)


def build_d2_episodes(groups: pd.DataFrame) -> pd.DataFrame:
    return _build_episodes(groups, "D2", continuous=True)


def classify_signature_position(episodes: pd.DataFrame, signatures: pd.DataFrame) -> pd.DataFrame:
    frame = episodes.copy()
    signature_key = "nr_convenio" if "nr_convenio" in signatures.columns else "instrument_id"
    signature = signatures[[signature_key, "data_assinatura"]].rename(columns={signature_key: "instrument_id"}).copy()
    signature["instrument_id"] = signature["instrument_id"].astype(str)
    frame["instrument_id"] = frame["instrument_id"].astype(str)
    frame = frame.merge(signature, on="instrument_id", how="left")
    frame["days_before_signature"] = np.nan
    frame["days_after_signature"] = np.nan
    positions = []
    for row in frame.itertuples():
        start, end, signature_date = row.start_date, row.end_date, row.data_assinatura
        if pd.isna(signature_date):
            positions.append("assinatura_indisponivel")
            continue
        if pd.isna(end):
            status_to_position = {
                "ambiguous": "ambiguidade_intradiaria",
                "interrompido_ambiguidade": "interrompido_ambiguidade",
                "interrompido_data_invalida": "interrompido_data_invalida",
            }
            positions.append(status_to_position.get(row.episode_status, "sem_saida_observada"))
            continue
        if end < signature_date:
            positions.append("integralmente_antes_assinatura")
            frame.loc[row.Index, "days_before_signature"] = (end - start).days if pd.notna(start) else np.nan
        elif start > signature_date:
            positions.append("integralmente_apos_assinatura")
            frame.loc[row.Index, "days_after_signature"] = (end - start).days if pd.notna(end) else np.nan
        elif start == signature_date or end == signature_date:
            positions.append("mesmo_dia_ordem_indeterminada")
            frame.loc[row.Index, "days_before_signature"] = max(0, (signature_date - start).days) if pd.notna(start) else np.nan
            frame.loc[row.Index, "days_after_signature"] = max(0, (end - signature_date).days) if pd.notna(end) else np.nan
        else:
            positions.append("atravessa_assinatura")
            frame.loc[row.Index, "days_before_signature"] = (signature_date - start).days
            frame.loc[row.Index, "days_after_signature"] = (end - signature_date).days
    frame["signature_position"] = positions
    return frame


def _complete(frame: pd.DataFrame) -> pd.DataFrame:
    return frame[frame["episode_status"].eq("complete") & frame["duration_days"].notna() & (frame["duration_days"] > 0)].copy()


def _indicator_complete(frame: pd.DataFrame) -> pd.DataFrame:
    complete = _complete(frame)
    known_position = complete["signature_position"].isin({
        "integralmente_antes_assinatura",
        "integralmente_apos_assinatura",
        "atravessa_assinatura",
    })
    return complete[known_position].copy()


def _stats(frame: pd.DataFrame, definition: str, unit_column: str, unit_label: str) -> pd.DataFrame:
    rows = []
    for unit, group in frame.groupby(unit_column, dropna=False, sort=True):
        values = pd.to_numeric(group["duration_days"], errors="coerce").dropna()
        instruments = group["instrument_id"].nunique()
        rows.append({
            "definition": definition, "unit_type": unit_label, "unit": str(unit), "n_episodios_completos": len(values), "n_instrumentos": instruments,
            "media_dias": float(values.mean()) if len(values) else np.nan, "mediana_dias": float(values.median()) if len(values) else np.nan,
            "desvio_padrao_dias": float(values.std()) if len(values) > 1 else np.nan, "p10_dias": float(values.quantile(.10)) if len(values) else np.nan,
            "p25_dias": float(values.quantile(.25)) if len(values) else np.nan, "p75_dias": float(values.quantile(.75)) if len(values) else np.nan,
            "p90_dias": float(values.quantile(.90)) if len(values) else np.nan, "p95_dias": float(values.quantile(.95)) if len(values) else np.nan,
            "min_dias": float(values.min()) if len(values) else np.nan, "max_dias": float(values.max()) if len(values) else np.nan,
            "amplitude_interquartil_dias": float(values.quantile(.75) - values.quantile(.25)) if len(values) else np.nan,
            "n_gt_30": int((values > 30).sum()), "n_gt_90": int((values > 90).sum()), "n_gt_180": int((values > 180).sum()), "n_gt_365": int((values > 365).sum()),
        })
    return pd.DataFrame(rows)


def build_inventory(sources: dict[str, Any], d1: pd.DataFrame, d2: pd.DataFrame) -> pd.DataFrame:
    events = sources["events"]
    rows = []
    for phase, states in CANDIDATE_STATES.items():
        for state in states:
            state_events = events[events["state_description"].eq(state)]
            state_d1 = d1[d1["start_state"].eq(state)]
            complete = _complete(state_d1)
            indicator_complete = _indicator_complete(state_d1)
            rows.append({
                "phase": phase, "state_original": state, "codigo_original_5s": sources["state_catalogue"].set_index("nome_original").loc[state, "codigo_original_5m"],
                "n_registros": len(state_events), "n_instrumentos_presenca": state_events["instrument_id"].nunique(), "n_municipios": state_events["codigo_ibge"].nunique(),
                "n_contrato_repasse": int(state_events.loc[state_events["modalidade"].eq(MODALITIES[0]), "instrument_id"].nunique()),
                "n_convenio": int(state_events.loc[state_events["modalidade"].eq(MODALITIES[1]), "instrument_id"].nunique()),
                "n_termo_compromisso": int(state_events.loc[state_events["modalidade"].eq(MODALITIES[2]), "instrument_id"].nunique()),
                "n_episodios_d1": len(state_d1), "n_episodios_d1_completos": len(complete), "n_instrumentos_d1_completos": complete["instrument_id"].nunique(),
                "n_instrumentos_multiplos_d1": int((state_d1.groupby("instrument_id").size() > 1).sum()),
                "cobertura_presenca_percentual": state_events["instrument_id"].nunique() / 5601 * 100,
                "cobertura_duracao_percentual": complete["instrument_id"].nunique() / 5601 * 100,
                "n_instrumentos_indicador_completo": indicator_complete["instrument_id"].nunique(),
                "cobertura_indicador_completo_percentual": indicator_complete["instrument_id"].nunique() / 5601 * 100,
                "denominador_instrumentos": 5601,
                "observacao": "ausência do estado não prova ausência de espera; D1 é alternativa descritiva",
            })
    return pd.DataFrame(rows)


def build_coverage_frequency(sources: dict[str, Any], d1: pd.DataFrame, d2: pd.DataFrame) -> pd.DataFrame:
    events = sources["events"]
    rows = []
    for phase, states in CANDIDATE_STATES.items():
        state_mask = events["state_description"].isin(states)
        for definition, episodes in (("D1", d1), ("D2", d2)):
            phase_episodes = episodes[episodes["phase"].eq(phase)]
            complete = _complete(phase_episodes)
            indicator_complete = _indicator_complete(phase_episodes)
            rows.append({
                "definition": definition, "phase": phase, "n_instrumentos_presenca": events.loc[state_mask, "instrument_id"].nunique(),
                "n_episodios_observados": len(phase_episodes), "n_instrumentos_com_episodio": phase_episodes["instrument_id"].nunique(),
                "n_episodios_completos": len(complete), "n_instrumentos_com_duracao": complete["instrument_id"].nunique(),
                "n_episodios_indicador_completo": len(indicator_complete), "n_instrumentos_indicador_completo": indicator_complete["instrument_id"].nunique(),
                "cobertura_presenca_percentual": events.loc[state_mask, "instrument_id"].nunique() / 5601 * 100,
                "cobertura_duracao_percentual": complete["instrument_id"].nunique() / 5601 * 100,
                "cobertura_indicador_completo_percentual": indicator_complete["instrument_id"].nunique() / 5601 * 100,
                "denominador": 5601,
            })
    return pd.DataFrame(rows)


def build_recurrence(d1: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (instrument_id, phase), group in d1.groupby(["instrument_id", "phase"], sort=True):
        complete = _complete(group)
        verified_states = complete["start_state"].astype(str).tolist()
        states = ";".join(verified_states)
        alternations = sum(left != right for left, right in zip(verified_states, verified_states[1:]))
        rows.append({
            "instrument_id": instrument_id, "phase": phase, "modalidade": group["modalidade"].iloc[0], "codigo_ibge": group["codigo_ibge"].iloc[0],
            "n_episodios_analise": len(group), "n_episodios_completos": len(complete), "n_episodios_ambiguos": int((group["episode_status"] == "ambiguous").sum()), "n_episodios_sem_saida": int((group["episode_status"] == "sem_saida_observada").sum()), "n_retornos_analise": max(0, len(complete) - 1),
            "n_complementacoes_intermediarias": int(group["contains_complementation"].sum()), "n_alternancias_estado": alternations,
            "tempo_acumulado_analise_dias": float(complete["duration_days"].sum()) if len(complete) else np.nan,
            "maior_episodio_dias": float(complete["duration_days"].max()) if len(complete) else np.nan,
            "estados_visitados": states,
            "passagens_categoria": "0" if len(complete) == 0 else ("1" if len(complete) == 1 else ("2" if len(complete) == 2 else "3+")),
        })
    return pd.DataFrame(rows)


def build_temporal_position(d1: pd.DataFrame, d2: pd.DataFrame) -> pd.DataFrame:
    frame = pd.concat([d1, d2], ignore_index=True)
    rows = []
    for (definition, phase, position), group in frame.groupby(["definition", "phase", "signature_position"], dropna=False):
        complete = _complete(group)
        rows.append({
            "definition": definition, "phase": phase, "signature_position": position, "n_episodios": len(group), "n_instrumentos": group["instrument_id"].nunique(),
            "n_episodios_completos": len(complete), "dias_antes_assinatura": float(complete["days_before_signature"].sum()) if len(complete) else 0.0,
            "dias_depois_assinatura": float(complete["days_after_signature"].sum()) if len(complete) else 0.0,
        })
    return pd.DataFrame(rows)


def build_ambiguity_censoring(d1: pd.DataFrame, d2: pd.DataFrame) -> pd.DataFrame:
    frame = pd.concat([d1, d2], ignore_index=True)
    rows = []
    for (definition, phase), group in frame.groupby(["definition", "phase"], sort=True):
        rows.append({
            "definition": definition, "phase": phase, "n_completos_validos": int((group["episode_status"] == "complete").sum()),
            "n_ambiguidade_intradiaria": int((group["episode_status"] == "ambiguous").sum()),
            "n_interrompidos_ambiguidade": int((group["episode_status"] == "interrompido_ambiguidade").sum()),
            "n_sem_saida_observada": int((group["episode_status"] == "sem_saida_observada").sum()),
            "n_datas_inconsistentes": int((group["episode_status"] == "interrompido_data_invalida").sum()),
            "n_termino_administrativo_documentado": int(group["end_state"].isin(TERMINAL_STATES).sum()),
            "n_censura_potencial": np.nan, "n_censura_defensavel": 0,
            "censura_potencial_avaliada": False,
            "classificacao_censura": "não avaliada; ausência de saída não é censura válida por si só",
        })
    return pd.DataFrame(rows)


def build_municipal_modality_coverage(d1: pd.DataFrame, events: pd.DataFrame, d2: pd.DataFrame | None = None) -> pd.DataFrame:
    universe = events[["codigo_ibge", "modalidade", "instrument_id"]].drop_duplicates()
    strata = universe[["codigo_ibge", "modalidade"]].drop_duplicates()
    rows = []
    definitions = [("D1", d1)] if d2 is None else [("D1", d1), ("D2", d2)]
    for definition, episodes in definitions:
        for municipality, modality in strata.itertuples(index=False, name=None):
            stratum_universe = universe[(universe["codigo_ibge"] == municipality) & (universe["modalidade"] == modality)]
            for phase in CANDIDATE_STATES:
                group = episodes[
                    episodes["codigo_ibge"].eq(municipality)
                    & episodes["modalidade"].eq(modality)
                    & episodes["phase"].eq(phase)
                ]
                complete = _complete(group)
                rows.append({
                    "definition": definition,
                    "codigo_ibge": municipality,
                    "modalidade": modality,
                    "phase": phase,
                    "n_instrumentos_universo_estrato": stratum_universe["instrument_id"].nunique(),
                    "n_instrumentos_com_presenca": group["instrument_id"].nunique(),
                    "n_episodios": len(group),
                    "n_episodios_completos": len(complete),
                    "n_instrumentos_com_duracao": complete["instrument_id"].nunique(),
                    "cobertura_presenca_percentual": group["instrument_id"].nunique() / stratum_universe["instrument_id"].nunique() * 100,
                    "cobertura_duracao_percentual": complete["instrument_id"].nunique() / stratum_universe["instrument_id"].nunique() * 100,
                    "denominador_instrumentos": stratum_universe["instrument_id"].nunique(),
                    "densidade_interpretacao": "descritiva; amostra pequena não extrapolada",
                })
    return pd.DataFrame(rows)


def build_d1_d2_comparison(d1: pd.DataFrame, d2: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for phase in CANDIDATE_STATES:
        d1_phase, d2_phase = d1[d1["phase"] == phase], d2[d2["phase"] == phase]
        for metric in ["episodios_identificados", "instrumentos_cobertos", "mediana_duracao", "p90", "tempo_acumulado", "ambiguidades", "casos_sem_saida"]:
            def value(frame: pd.DataFrame) -> float:
                complete = _complete(frame)
                if metric == "episodios_identificados": return len(frame)
                if metric == "instrumentos_cobertos": return frame["instrument_id"].nunique()
                if metric == "mediana_duracao": return float(complete["duration_days"].median()) if len(complete) else np.nan
                if metric == "p90": return float(complete["duration_days"].quantile(.90)) if len(complete) else np.nan
                if metric == "tempo_acumulado": return float(complete["duration_days"].sum()) if len(complete) else 0.0
                if metric == "ambiguidades": return int((frame["episode_status"] == "ambiguous").sum())
                return int((frame["episode_status"] == "sem_saida_observada").sum())
            rows.append({"phase": phase, "metric": metric, "D1": value(d1_phase), "D2": value(d2_phase), "interpretation": "alternatives descriptive; no definitive selection"})
    return pd.DataFrame(rows)


def build_decision(coverage: pd.DataFrame, d1: pd.DataFrame, d2: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for phase in CANDIDATE_STATES:
        complete = len(_complete(d2[d2["phase"] == phase]))
        calc = "V2 — calculável com restrições" if complete else "V3 — não defensável"
        rows.extend([
            {"indicator": phase, "dimension": "viabilidade_de_calculo_descritivo", "classification": calc, "evidence": f"{complete} episódios D2 completos; ambiguidades e saídas ausentes separadas"},
            {"indicator": phase, "dimension": "relevancia_operacional_preliminar", "classification": "V2 — calculável com restrições" if complete else "V3 — não defensável", "evidence": "orientação Innovatis inicial; estados e fases ainda não validados individualmente"},
            {"indicator": phase, "dimension": "futuro_alvo_machine_learning", "classification": "V3 — não defensável", "evidence": "sem data de contratação Innovatis, PIT completo e censura defensável; nenhum modelo treinado"},
        ])
    rows.append({"indicator": "TEAE consolidado", "dimension": "viabilidade_de_calculo_descritivo", "classification": "V3 — não defensável", "evidence": "combina fases operacionalmente distintas sem regra validada ou pesos autorizados"})
    rows.append({"indicator": "TEAE consolidado", "dimension": "relevancia_operacional_preliminar", "classification": "V3 — não defensável", "evidence": "somatório entre proposta, plano e prestação perde interpretação comum"})
    rows.append({"indicator": "TEAE consolidado", "dimension": "futuro_alvo_machine_learning", "classification": "V3 — não defensável", "evidence": "não há justificativa temporal/operacional para um alvo único"})
    return pd.DataFrame(rows)


def _write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, encoding="utf-8")


def _write_checksums(output: Path) -> None:
    lines = []
    for path in sorted(output.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{_sha256(path)}  {path.relative_to(output).as_posix()}")
    (output / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _markdown(frame: pd.DataFrame, columns: list[str] | None = None) -> str:
    if columns is not None:
        frame = frame[[column for column in columns if column in frame.columns]]
    if frame.empty:
        return "_sem linhas_"
    heads = [str(c) for c in frame.columns]
    lines = ["| " + " | ".join(heads) + " |", "| " + " | ".join("---" for _ in heads) + " |"]
    for values in frame.itertuples(index=False, name=None):
        text = ["" if pd.isna(v) else str(v).replace("|", "\\|") for v in values]
        lines.append("| " + " | ".join(text) + " |")
    return "\n".join(lines)


def build_5t(output_dir: Path | str | None = None) -> dict[str, Any]:
    output = Path(output_dir) if output_dir is not None else OUT
    sources = load_sources()
    groups = build_date_groups(sources["events"])
    d1 = classify_signature_position(build_d1_episodes(groups), sources["signatures"])
    d2 = classify_signature_position(build_d2_episodes(groups), sources["signatures"])
    inventory = build_inventory(sources, d1, d2)
    coverage = build_coverage_frequency(sources, d1, d2)
    duration_state = pd.concat([_stats(_complete(d1), "D1", "start_state", "estado"), _stats(_complete(d2), "D2", "start_state", "estado")], ignore_index=True)
    duration_phase = pd.concat([_stats(_complete(d1), "D1", "phase", "fase"), _stats(_complete(d2), "D2", "phase", "fase")], ignore_index=True)
    recurrence = build_recurrence(d1, sources["events"])
    position = build_temporal_position(d1, d2)
    ambiguity = build_ambiguity_censoring(d1, d2)
    municipal = build_municipal_modality_coverage(d1, sources["events"], d2)
    comparison = build_d1_d2_comparison(d1, d2)
    decision = build_decision(coverage, d1, d2)
    year_rows = []
    for phase, states in CANDIDATE_STATES.items():
        subset = sources["events"][sources["events"]["state_description"].isin(states)].copy()
        subset["ano_evento"] = subset["event_date"].dt.year
        for year, group in subset.groupby("ano_evento", dropna=False):
            year_rows.append({"phase": phase, "year_type": "evento", "year": year, "n_registros": len(group), "n_instrumentos": group["instrument_id"].nunique()})
        sig = sources["signatures"][sources["signatures"]["nr_convenio"].isin(subset["instrument_id"])].copy()
        sig["ano_assinatura"] = sig["data_assinatura"].dt.year
        for year, group in sig.groupby("ano_assinatura", dropna=False):
            year_rows.append({"phase": phase, "year_type": "assinatura", "year": year, "n_registros": len(group), "n_instrumentos": group["nr_convenio"].nunique()})
    year_distribution = pd.DataFrame(year_rows)

    output.mkdir(parents=True, exist_ok=True)
    _write_csv(inventory, output / "inventario_estados_teae.csv")
    d1.to_parquet(output / "episodios_d1_por_estado.parquet", index=False)
    d2.to_parquet(output / "episodios_d2_continuos.parquet", index=False)
    _write_csv(coverage, output / "frequencias_cobertura_teae.csv")
    _write_csv(duration_state, output / "duracoes_por_estado_teae.csv")
    _write_csv(duration_phase, output / "duracoes_por_fase_teae.csv")
    _write_csv(recurrence, output / "recorrencia_analises.csv")
    _write_csv(position, output / "posicao_temporal_assinatura.csv")
    _write_csv(ambiguity, output / "auditoria_ambiguidades_censura.csv")
    _write_csv(municipal, output / "cobertura_municipal_modalidade.csv")
    _write_csv(comparison, output / "comparacao_d1_d2.csv")
    _write_csv(year_distribution, output / "distribuicao_anos_teae.csv")

    manifest = {
        "stage": "5T", "version": VERSION, "source_versions": {"5L": "5l1a9e3b7d5f0c2e6a8b", "5M": "5m1a9e3b7d5f0c2e6a8b", "5N": "5n1a9e3b7d5f0c2e6a8b", "5R": "5r1a9e3b7d5f0c2e6a8b", "5S": "5s1a9e3b7d5f0c2e6a8b"},
        "population_total": int(sources["events"]["instrument_id"].nunique()), "municipalities": int(sources["events"]["codigo_ibge"].nunique()),
        "event_records": len(sources["events"]), "candidate_state_count": len(PHASES), "candidate_states": CANDIDATE_STATES, "modalities": MODALITIES,
        "d1_episode_rows": len(d1), "d1_complete": int((_complete(d1)).shape[0]), "d2_episode_rows": len(d2), "d2_complete": int((_complete(d2)).shape[0]),
        "signature_rows": len(sources["signatures"]), "signature_duplicates": sources["signature_duplicates"], "signature_conflicts": sources["signature_conflicts"],
        "decision": decision.to_dict(orient="records"), "training_executed": False, "new_downloads": False, "new_dependencies": False, "git_operations": False, "previous_packages_modified": False,
        "source_integrity": sources["source_integrity"],
    }
    (output / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")

    decision_table = _markdown(decision)
    phase_summary = duration_phase[duration_phase["definition"].eq("D2")]
    report = f"""# RELATÓRIO ETAPA 5T — VIABILIDADE TEAE

## Resumo populacional

- Instrumentos analisados: **{manifest['population_total']}**.
- Municípios: **{manifest['municipalities']}**.
- Registros administrativos: **{manifest['event_records']}**.
- Estados candidatos: **10**, divididos em TEAE-P, TEAE-PT e TEAE-PC.
- Episódios D1: **{manifest['d1_episode_rows']}**, completos: **{manifest['d1_complete']}**.
- Episódios D2: **{manifest['d2_episode_rows']}**, completos: **{manifest['d2_complete']}**.
- Assinaturas 5N reconciliadas: **{manifest['signature_rows']}**; conflitos: **{manifest['signature_conflicts']}**.

## Método

D1 mede intervalos por estado candidato. D2 consolida estados candidatos consecutivos da mesma fase sem atravessar estado não candidato, ambiguidade ou data inválida. Repetições não geram novos episódios. Saídas ausentes não recebem duração zero. As três fases permanecem separadas.

## Cobertura dos estados

{_markdown(inventory[['phase','state_original','n_instrumentos_presenca','n_episodios_d1','n_episodios_d1_completos','cobertura_presenca_percentual','cobertura_duracao_percentual']])}

## Durações por fase — D2

{_markdown(phase_summary)}

## D1 versus D2

{_markdown(comparison)}

## Assinatura, recorrência e censura

A posição temporal usa a união qualificada das tabelas 5N. Episódios no mesmo dia da assinatura permanecem indeterminados quando a ordem não é demonstrável. A ausência de saída foi mantida separada de censura potencial; nenhuma censura foi declarada defensável automaticamente. A recorrência distingue múltiplos episódios de registros repetidos.

## Parecer de viabilidade

{decision_table}

TEAE-P, TEAE-PT e TEAE-PC são **calculáveis com restrições para descrição histórica**, mas a relevância operacional ainda depende de validação individual dos estados. Como futuro alvo supervisionado, os três permanecem **V3 — não defensáveis nesta etapa**, pela ausência da data de contratação da Innovatis, limitações PIT, ambiguidades e censura não demonstrada. Um TEAE consolidado também é V3: somar fases distintas perderia significado e não há pesos autorizados.

## Aplicabilidade futura ao Machine Learning

Os dados permitem investigação futura como alvo somente após nova validação temporal independente, definição do marco de previsão e decisão da Innovatis sobre a semântica operacional. Nesta etapa, a utilidade está limitada à descrição histórica condicionada. Nenhum modelo foi treinado.

## Limitações

- Presença de estado não equivale a duração válida.
- D1 pode fragmentar uma espera operacionalmente contínua; D2 pode combinar estados cuja equivalência ainda não foi validada.
- Empates intradiários impedem ordem confiável.
- Instrumentos sem evento ou sem saída não são tratados como ausência de espera nem como censura válida.
- A assinatura pública não coincide necessariamente com a contratação da Innovatis.
- Diferenças municipais e de modalidade são descritivas, não causais.

## Integridade

Treinamento: não executado. Novas coletas: não realizadas. Dependências: não instaladas. Operações Git: não executadas. Pacotes anteriores: preservados.
"""
    (output / "RELATORIO_ETAPA5T_VIABILIDADE_TEAE.md").write_text(report, encoding="utf-8")
    parecer = f"""# Parecer de viabilidade dos indicadores TEAE

## Decisão

- TEAE-P: **V2 — calculável com restrições descritivas; V3 como alvo futuro de ML**.
- TEAE-PT: **V2 — calculável com restrições descritivas; V3 como alvo futuro de ML**.
- TEAE-PC: **V2 — calculável com restrições descritivas; V3 como alvo futuro de ML**.
- TEAE consolidado: **V3 — não defensável** sem validação semântica, regra de combinação e pesos autorizados.

Essas classificações não autorizam produção, risco, causalidade ou inatividade da Innovatis. D1 e D2 são alternativas auditáveis e não foram selecionadas definitivamente.
"""
    (output / "parecer_viabilidade_indicadores.md").write_text(parecer, encoding="utf-8")
    checkpoint = f"""# Checkpoint de continuidade — Etapa 5T

- Pacote: `{output.relative_to(ROOT).as_posix() if output.is_relative_to(ROOT) else str(output)}`.
- População: {manifest['population_total']} instrumentos; {manifest['municipalities']} municípios; {manifest['event_records']} eventos.
- Candidatos: 10 estados em três fases.
- D1: {manifest['d1_episode_rows']} episódios, {manifest['d1_complete']} completos.
- D2: {manifest['d2_episode_rows']} episódios, {manifest['d2_complete']} completos.
- Assinaturas: {manifest['signature_rows']}; conflitos: {manifest['signature_conflicts']}.
- Parecer: TEAE-P/PT/PC V2 descritivo condicionado; TEAE consolidado V3; futuro ML V3.
- Treinamento, coletas e Git: não executados.
- Próxima ação: validação semântica dos estados e desenho temporal independente antes de qualquer reformulação da 5Q.
"""
    (output / "CHECKPOINT_CONTINUIDADE_ETAPA5T.md").write_text(checkpoint, encoding="utf-8")
    _write_checksums(output)
    return {"output": str(output), "population_total": manifest["population_total"], "candidate_state_count": len(PHASES), "d1_complete": manifest["d1_complete"], "d2_complete": manifest["d2_complete"], "training_executed": False}


if __name__ == "__main__":
    print(json.dumps(build_5t(), ensure_ascii=False, indent=2, default=str))

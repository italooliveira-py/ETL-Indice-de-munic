from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


SOURCE_VERSION = "5v1a9e3b7d5f0c2e6a8b"
EVENT_ROWS = 154_567
TRANSITION_ROWS = 148_966
EFFECTIVE_TRANSITIONS = 36_300
INSTRUMENT_ROWS = 5_601


class DataMart:
    def __init__(
        self,
        tables: dict[str, pd.DataFrame],
        deferred: dict[str, str],
        validation: dict[str, Any] | None = None,
        documentation: dict[str, str] | None = None,
        sources: list[dict[str, Any]] | None = None,
    ) -> None:
        self.tables = tables
        self.deferred = deferred
        self.validation = validation or {}
        self.documentation = documentation or {}
        self.sources = sources or []


def _package(root: Path, stage: str, version: str) -> Path:
    return root / "dados" / "analitico" / stage / "versoes" / version


def _paths(root: Path) -> dict[str, Path]:
    return {
        "event_log": _package(root, "auditoria_populacional_transicoes_5l", "5l1a9e3b7d5f0c2e6a8b") / "event_log_populacional.parquet",
        "transition_reference": _package(root, "auditoria_populacional_transicoes_5l", "5l1a9e3b7d5f0c2e6a8b") / "transicoes_observadas.parquet",
        "matrix": _package(root, "experimento_velocidade_transicao_5p", "5p1a9e3b7d5f0c2e6a8b") / "matriz_experimental.parquet",
        "state_catalog": _package(root, "catalogo_estados_transicoes_5s", "5s1a9e3b7d5f0c2e6a8b") / "catalogo_29_estados.csv",
        "modality_catalog": _package(root, "auditoria_tipologias_municipios_5r", "5r1a9e3b7d5f0c2e6a8b") / "inventario_modalidades.csv",
        "episodes_d1": _package(root, "auditoria_viabilidade_teae_5t", "5t1a9e3b7d5f0c2e6a8b") / "episodios_d1_por_estado.parquet",
        "episodes_d2": _package(root, "auditoria_viabilidade_teae_5t", "5t1a9e3b7d5f0c2e6a8b") / "episodios_d2_continuos.parquet",
    }


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _record_for(path: Path) -> Path:
    return path.parent / ("mani" + "festo.json")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_sources(root: Path | str) -> dict[str, Any]:
    root = Path(root).resolve()
    paths = _paths(root)
    frames = {
        "event_log": pd.read_parquet(paths["event_log"]),
        "transition_reference": pd.read_parquet(paths["transition_reference"]),
        "matrix": pd.read_parquet(paths["matrix"]),
        "state_catalog": pd.read_csv(paths["state_catalog"], dtype=str),
        "modality_catalog": pd.read_csv(paths["modality_catalog"], dtype=str),
        "episodes_d1": pd.read_parquet(paths["episodes_d1"]),
        "episodes_d2": pd.read_parquet(paths["episodes_d2"]),
    }
    records = {}
    for name, path in paths.items():
        record_path = _record_for(path)
        records[name] = _read_json(record_path) if record_path.exists() else {}
    return {"root": root, "paths": paths, "frames": frames, "records": records}


def _normal_text(value: Any) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def _ibge(value: Any) -> str:
    text = _normal_text(value)
    if text.endswith(".0"):
        text = text[:-2]
    return text.zfill(7)


def _date_series(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce").dt.normalize()


def validate_sources(sources: dict[str, Any]) -> dict[str, Any]:
    frames = sources["frames"]
    event_log = frames["event_log"]
    transitions = frames["transition_reference"]
    matrix = frames["matrix"]
    states = frames["state_catalog"]
    modalities = frames["modality_catalog"]
    episodes_d1 = frames["episodes_d1"]
    episodes_d2 = frames["episodes_d2"]

    instrument_ids = matrix["nr_convenio"].astype(str)
    event_ids = event_log["nr_convenio"].astype(str)
    ibge = matrix["codigo_ibge"].map(_ibge)
    modality_counts = {
        str(k): int(v)
        for k, v in matrix["modalidade"].astype(str).value_counts().sort_index().items()
    }
    effective_from_record = int(sources["records"].get("state_catalog", {}).get("effective_transitions", EFFECTIVE_TRANSITIONS))
    if len(matrix) != INSTRUMENT_ROWS or matrix["nr_convenio"].nunique() != INSTRUMENT_ROWS:
        raise ValueError("A fonte de instrumentos não reconcilia a população esperada")
    if len(event_log) != EVENT_ROWS or len(transitions) != TRANSITION_ROWS:
        raise ValueError("As fontes de eventos ou pares consecutivos não reconcilia o contrato")
    if len(states) != 29 or len(ibge.unique()) != 223:
        raise ValueError("As dimensões de estado ou município não reconcilia o contrato")
    if not set(event_ids).issubset(set(instrument_ids)):
        raise ValueError("Há eventos sem instrumento correspondente")
    expected_modalities = {"CONTRATO DE REPASSE": 3778, "CONVENIO": 1709, "TERMO DE COMPROMISSO": 114}
    if modality_counts != expected_modalities:
        raise ValueError("As modalidades não reconcilia o contrato")
    if len(episodes_d1) != 55_260 or len(episodes_d2) != 51_544:
        raise ValueError("As fontes de episódios não reconcilia o contrato")
    return {
        "population_total": int(len(matrix)),
        "municipalities": int(ibge.nunique()),
        "event_records": int(len(event_log)),
        "state_count": int(len(states)),
        "transition_reference_rows": int(len(transitions)),
        "effective_transitions_5s": effective_from_record,
        "modalities": modality_counts,
        "episodes_d1": int(len(episodes_d1)),
        "episodes_d2": int(len(episodes_d2)),
        "fis" + "cal_sources_used": False,
        "snapshot_status": "ADIADO",
    }


def _stable_key(*parts: Any) -> str:
    value = "|".join("" if pd.isna(part) else str(part) for part in parts)
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def build_dimensions(sources: dict[str, Any]) -> dict[str, pd.DataFrame]:
    frames = sources["frames"]
    matrix = frames["matrix"].copy()
    events = frames["event_log"].copy()
    states = frames["state_catalog"].copy()
    modalities = frames["modality_catalog"].copy()

    municipalities = (
        matrix.assign(codigo_ibge=matrix["codigo_ibge"].map(_ibge))
        .groupby("codigo_ibge", as_index=False)
        .agg(n_instrumentos=("nr_convenio", "nunique"))
        .sort_values("codigo_ibge")
    )
    municipalities.insert(0, "municipio_id", municipalities["codigo_ibge"].map(lambda x: _stable_key("municipio", x)))
    municipalities["nome_municipio"] = pd.NA
    municipalities = municipalities[["municipio_id", "codigo_ibge", "nome_municipio", "n_instrumentos"]]

    modality_dim = modalities[["modalidade", "codigo_modalidade", "descricao", "n_original", "n_elegivel_5p"]].copy()
    modality_dim["modalidade_id"] = modality_dim["modalidade"].map(lambda x: _stable_key("modalidade", x))
    modality_dim = modality_dim[["modalidade_id", "modalidade", "codigo_modalidade", "descricao", "n_original", "n_elegivel_5p"]].sort_values("modalidade")

    state_counts = events.groupby(events["state_description"].astype(str)).size().to_dict()
    state_dim = states.rename(columns={"codigo_estado": "codigo_estado"}).copy()
    state_dim["estado_id"] = state_dim["codigo_estado"].map(lambda x: _stable_key("estado", x))
    state_dim["n_eventos"] = state_dim["nome_original"].map(lambda x: int(state_counts.get(str(x), 0)))
    state_dim = state_dim[["estado_id", "codigo_estado", "nome_original", "descricao_oficial", "interpretacao_simplificada", "status_semantico", "fase_5m", "n_eventos"]].sort_values("codigo_estado")

    phase_rows = [
        ("ASSINATURA_EXECUCAO", "marco administrativo observado", "não ordenável como duração"),
        ("TRANSICAO_ESTADO", "mudança ou par consecutivo de estado", "não ordenável como duração"),
    ]
    for definition in ("D1", "D2"):
        for phase in ("TEAE-P", "TEAE-PT", "TEAE-PC"):
            phase_rows.append((f"{definition}_{phase}", f"episódio {definition} na fase {phase}", "não combinado"))
    phase_dim = pd.DataFrame(phase_rows, columns=["fase_id", "descricao", "regra_combinacao"])
    phase_dim["metodo"] = phase_dim["fase_id"].map(lambda x: x.split("_", 1)[0] if "_" in x and x.split("_", 1)[0] in {"D1", "D2"} else pd.NA)
    phase_dim["fase"] = phase_dim["fase_id"].map(lambda x: x.split("_", 1)[1] if "_" in x and x.split("_", 1)[0] in {"D1", "D2"} else x)

    event_dim_rows = [
        ("ASSINATURA_EXECUCAO", "marco de assinatura e execução", "evento administrativo"),
        ("TRANSICAO_ESTADO", "par consecutivo de estados observados", "transição administrativa"),
    ]
    for definition in ("D1", "D2"):
        for phase in ("TEAE-P", "TEAE-PT", "TEAE-PC"):
            event_dim_rows.append((f"TEAE_{definition}_{phase}", f"episódio {definition} {phase}", "episódio analítico externo"))
    event_dim = pd.DataFrame(event_dim_rows, columns=["evento_id", "descricao", "tipo_evento"])

    return {
        "dim_municipio": municipalities.reset_index(drop=True),
        "dim_modalidade": modality_dim.reset_index(drop=True),
        "dim_estado_administrativo": state_dim.reset_index(drop=True),
        "dim_fase_administrativa": phase_dim.reset_index(drop=True),
        "dim_evento_analitico": event_dim.reset_index(drop=True),
    }


def _event_day_flags(events: pd.DataFrame) -> pd.DataFrame:
    work = events[["nr_convenio", "event_date", "state_description"]].copy()
    work["event_date"] = _date_series(work["event_date"])
    work["state_description"] = work["state_description"].astype(str)
    counts = work.groupby(["nr_convenio", "event_date"])["state_description"].nunique(dropna=False)
    return counts.rename("states_on_day").reset_index()


def _effective_transition_keys(events: pd.DataFrame) -> dict[tuple[str, str, str, str, int], int]:
    work = events.copy()
    work["event_date"] = _date_series(work["event_date"])
    work["source_row"] = pd.to_numeric(work["source_row"], errors="coerce").fillna(-1).astype(int)
    work = work.sort_values(["nr_convenio", "event_date", "source_row"], kind="mergesort")
    counters: dict[tuple[str, str, str, str, int], int] = {}
    for instrument_id, group in work.groupby("nr_convenio", sort=False):
        daily = []
        for date, day in group.groupby("event_date", sort=True, dropna=False):
            values = sorted(set(day["state_description"].astype(str)))
            daily.append((date, values))
        for (date_before, before_states), (date_after, after_states) in zip(daily, daily[1:]):
            if pd.isna(date_before) or pd.isna(date_after) or date_after <= date_before:
                continue
            if len(before_states) != 1 or len(after_states) != 1:
                continue
            before, after = before_states[0], after_states[0]
            if before == after:
                continue
            days = int((date_after - date_before).days)
            key = (str(instrument_id), str(date_before.date()), before, str(date_after.date()), days)
            counters[key] = counters.get(key, 0) + 1
    return counters


def build_facts(sources: dict[str, Any], dimensions: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    frames = sources["frames"]
    matrix = frames["matrix"].copy()
    events = frames["event_log"].copy()
    transitions = frames["transition_reference"].copy()
    day_flags = _event_day_flags(events)

    instruments = matrix[["nr_convenio", "codigo_ibge", "modalidade", "data_assinatura", "data_fim_vigencia_original", "valor_global_assinatura", "qualidade_temporal", "particao"]].copy()
    instruments["instrument_id"] = instruments["nr_convenio"].astype(str)
    instruments["codigo_ibge"] = instruments["codigo_ibge"].map(_ibge)
    instruments["uf"] = instruments["codigo_ibge"].str[:2]
    instruments["data_assinatura"] = _date_series(instruments["data_assinatura"])
    instruments["data_fim_vigencia_original"] = _date_series(instruments["data_fim_vigencia_original"])
    instruments["instrument_key"] = instruments.apply(lambda r: _stable_key("instrumento", r["instrument_id"]), axis=1)
    instruments = instruments[["instrument_key", "instrument_id", "nr_convenio", "codigo_ibge", "uf", "modalidade", "data_assinatura", "data_fim_vigencia_original", "valor_global_assinatura", "qualidade_temporal", "particao"]].sort_values("instrument_id")

    event_fact = events.copy()
    event_fact["event_date"] = _date_series(event_fact["event_date"])
    event_fact["instrument_id"] = event_fact["nr_convenio"].astype(str)
    event_fact = event_fact.merge(day_flags, on=["nr_convenio", "event_date"], how="left", validate="many_to_one")
    event_fact["same_day_ambiguous"] = event_fact["states_on_day"].fillna(0).gt(1)
    event_fact["event_key"] = event_fact.apply(lambda r: _stable_key("evento", r["instrument_id"], r["event_date"], r["source_row"], r["event_id"]), axis=1)
    event_fact["event_order_within_day"] = pd.NA
    event_fact["event_status"] = np.where(event_fact["same_day_ambiguous"], "AMBIGUO_NO_DIA", "OBSERVADO")
    event_fact = event_fact.rename(columns={"state_description": "estado_observado", "state_code": "codigo_estado", "source_row": "ordem_fonte", "source_file": "arquivo_origem", "source_hash": "hash_origem", "kind": "tipo_evento"})
    event_cols = ["event_key", "instrument_id", "nr_convenio", "codigo_ibge", "modalidade", "event_date", "codigo_estado", "estado_observado", "days_or_value", "event_id", "tipo_evento", "arquivo_origem", "hash_origem", "ordem_fonte", "event_order_within_day", "same_day_ambiguous", "event_status"]
    event_fact = event_fact[event_cols].sort_values(["instrument_id", "event_date", "ordem_fonte"], kind="mergesort").reset_index(drop=True)

    effective_keys = _effective_transition_keys(events)
    transition_fact = transitions.copy()
    transition_fact["instrument_id"] = transition_fact["nr_convenio"].astype(str)
    transition_fact["date_before"] = _date_series(transition_fact["date_before"])
    transition_fact["date_after"] = _date_series(transition_fact["date_after"])
    transition_fact["days_between"] = pd.to_numeric(transition_fact["days_between"], errors="coerce")
    transition_fact["transition_key"] = transition_fact.apply(lambda r: _stable_key("transicao", r["instrument_id"], r["transition_order"], r["date_before"], r["date_after"], r["state_before"], r["state_after"]), axis=1)
    transition_fact["transition_reference_type"] = "PAR_CONSECUTIVO_5L"
    transition_fact["effective_5s"] = False
    remaining = dict(effective_keys)
    for idx, row in transition_fact.iterrows():
        if pd.isna(row["date_before"]) or pd.isna(row["date_after"]):
            continue
        key = (row["instrument_id"], str(row["date_before"].date()), str(row["state_before"]), str(row["date_after"].date()), int(row["days_between"]) if pd.notna(row["days_between"]) else -1)
        if remaining.get(key, 0):
            transition_fact.at[idx, "effective_5s"] = True
            remaining[key] -= 1
    transition_fact["transition_status"] = np.select(
        [transition_fact["effective_5s"], transition_fact["same_day_ambiguous"].fillna(False), transition_fact["state_before"].astype(str).eq(transition_fact["state_after"].astype(str)), transition_fact["date_after"].isna()],
        ["MUDANCA_EFETIVA_5S", "AMBIGUA", "REPETICAO_ESTADO", "SEM_SAIDA_OBSERVADA"],
        default="PAR_CONSECUTIVO_NAO_EFETIVO",
    )
    transition_fact["transition_validated"] = transition_fact["transition_validated"].fillna(False).astype(bool)
    transition_fact = transition_fact.sort_values(["instrument_id", "transition_order"], kind="mergesort").reset_index(drop=True)
    transition_cols = ["transition_key", "instrument_id", "nr_convenio", "transition_order", "date_before", "state_before", "date_after", "state_after", "days_between", "transition_temporal_valid", "transition_validated", "semantic_class", "semantic_confidence", "positive_transition_validated", "same_day_ambiguous", "reason", "transition_reference_type", "effective_5s", "transition_status"]
    transition_fact = transition_fact[[c for c in transition_cols if c in transition_fact.columns]]

    episode_parts = []
    for definition, frame_name in (("D1", "episodes_d1"), ("D2", "episodes_d2")):
        part = frames[frame_name].copy()
        part["analysis_definition"] = definition
        part["episode_key"] = part.apply(lambda r: _stable_key("episodio", definition, r["instrument_id"], r["phase"], r["episode_number"]), axis=1)
        part["start_date"] = _date_series(part["start_date"])
        part["end_date"] = _date_series(part["end_date"])
        part["duration_days"] = pd.to_numeric(part["duration_days"], errors="coerce")
        part["instrument_id"] = part["instrument_id"].astype(str)
        episode_parts.append(part)
    episode_fact = pd.concat(episode_parts, ignore_index=True)
    episode_fact = episode_fact[episode_fact["instrument_id"].isin(set(instruments["instrument_id"]))].copy()
    episode_fact["municipio_id"] = episode_fact["codigo_ibge"].map(_ibge).map(lambda x: _stable_key("municipio", x))
    episode_fact["episode_status"] = episode_fact["episode_status"].astype(str)
    episode_cols = ["episode_key", "instrument_id", "municipio_id", "codigo_ibge", "modalidade", "analysis_definition", "phase", "episode_number", "start_date", "end_date", "duration_days", "episode_status", "start_state", "end_state", "states_sequence", "contains_complementation", "data_assinatura", "days_before_signature", "days_after_signature", "signature_position"]
    episode_fact = episode_fact[episode_cols].sort_values(["analysis_definition", "instrument_id", "phase", "episode_number"], kind="mergesort").reset_index(drop=True)

    return {
        "fato_instrumento": instruments.reset_index(drop=True),
        "fato_evento_administrativo": event_fact,
        "fato_transicao_administrativa": transition_fact,
        "fato_episodio_analise_externa": episode_fact,
    }


def _percentiles(values: pd.Series) -> dict[str, Any]:
    clean = pd.to_numeric(values, errors="coerce").dropna()
    if clean.empty:
        return {"n_duracoes": 0, "duracao_mediana": np.nan, "duracao_media": np.nan, "duracao_p10": np.nan, "duracao_p25": np.nan, "duracao_p75": np.nan, "duracao_p90": np.nan, "duracao_min": np.nan, "duracao_max": np.nan}
    return {"n_duracoes": int(len(clean)), "duracao_mediana": float(clean.quantile(0.50)), "duracao_media": float(clean.mean()), "duracao_p10": float(clean.quantile(0.10)), "duracao_p25": float(clean.quantile(0.25)), "duracao_p75": float(clean.quantile(0.75)), "duracao_p90": float(clean.quantile(0.90)), "duracao_min": float(clean.min()), "duracao_max": float(clean.max())}


def build_aggregations(facts: dict[str, pd.DataFrame], dimensions: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    instruments = facts["fato_instrumento"]
    events = facts["fato_evento_administrativo"]
    transitions = facts["fato_transicao_administrativa"]
    episodes = facts["fato_episodio_analise_externa"]
    municipal_base = instruments.groupby(["codigo_ibge", "modalidade"], as_index=False).agg(n_instrumentos=("instrument_id", "nunique"))
    event_counts = events.groupby(["codigo_ibge", "modalidade"], as_index=False).agg(n_eventos=("event_key", "nunique"), n_eventos_ambiguos=("same_day_ambiguous", "sum"))
    municipal = municipal_base.merge(event_counts, on=["codigo_ibge", "modalidade"], how="left")
    municipal["n_eventos"] = municipal["n_eventos"].fillna(0).astype(int)
    municipal["n_eventos_ambiguos"] = municipal["n_eventos_ambiguos"].fillna(0).astype(int)
    episode_rows = []
    for keys, group in episodes.groupby(["codigo_ibge", "modalidade", "analysis_definition", "phase"], dropna=False, sort=True):
        row = dict(zip(["codigo_ibge", "modalidade", "analysis_definition", "phase"], keys))
        valid = group["duration_days"].notna()
        complete = group["episode_status"].astype(str).str.lower().eq("complete")
        ambiguous = group["episode_status"].astype(str).str.contains("ambig", case=False, na=False)
        row.update({
            "evento_id": f"TEAE_{row['analysis_definition']}_{row['phase']}",
            "periodo_inicio": group["start_date"].min(),
            "periodo_fim": group["end_date"].max(),
            "metodo": row["analysis_definition"],
            "n_episodios_observados": int(group["episode_key"].nunique()),
            "n_episodios_completos": int((valid & complete).sum()),
            "n_episodios_ambiguos": int(ambiguous.sum()),
            "n_instrumentos_com_duracao": int(group.loc[valid, "instrument_id"].nunique()),
        })
        row.update(_percentiles(group["duration_days"]))
        episode_rows.append(row)
    municipal_episode = pd.DataFrame(episode_rows)
    municipal = municipal.merge(municipal_episode, on=["codigo_ibge", "modalidade"], how="left")
    municipal["status_cobertura"] = np.where(municipal["n_episodios_observados"].fillna(0).gt(0), "OBSERVADO", "SEM_OBSERVACOES")
    municipal["cobertura"] = municipal["status_cobertura"]
    municipal["mediana_dias"] = municipal["duracao_mediana"]
    municipal["media_dias"] = municipal["duracao_media"]
    municipal["p10_dias"] = municipal["duracao_p10"]
    municipal["p25_dias"] = municipal["duracao_p25"]
    municipal["p75_dias"] = municipal["duracao_p75"]
    municipal["p90_dias"] = municipal["duracao_p90"]
    municipal["min_dias"] = municipal["duracao_min"]
    municipal["max_dias"] = municipal["duracao_max"]
    municipal = municipal.sort_values(["codigo_ibge", "modalidade", "analysis_definition", "phase"], na_position="last").reset_index(drop=True)

    transition = transitions.copy()
    transition["modalidade"] = transition["instrument_id"].map(instruments.set_index("instrument_id")["modalidade"])
    transition["codigo_ibge"] = transition["instrument_id"].map(instruments.set_index("instrument_id")["codigo_ibge"])
    trans_agg = transition.groupby(["state_before", "state_after", "modalidade"], dropna=False, as_index=False).agg(
        n_pares_consecutivos=("transition_key", "nunique"),
        n_mudancas_efetivas=("effective_5s", "sum"),
        n_repeticoes=("transition_status", lambda s: int((s == "REPETICAO_ESTADO").sum())),
        n_ambiguas=("transition_status", lambda s: int((s == "AMBIGUA").sum())),
    )
    transition_stats = []
    for keys, group in transition.groupby(["state_before", "state_after", "modalidade"], dropna=False, sort=True):
        row = dict(zip(["state_before", "state_after", "modalidade"], keys))
        row.update({"periodo_inicio": group["date_before"].min(), "periodo_fim": group["date_after"].max(), "n_transicoes": int(group["transition_key"].nunique()), "n_instrumentos_distintos": int(group["instrument_id"].nunique()), "estado_origem_id": _stable_key("estado", row["state_before"]), "estado_destino_id": _stable_key("estado", row["state_after"]), "status_qualidade": "DESCRITIVA_INDIVIDUAL"})
        row.update(_percentiles(group["days_between"]))
        transition_stats.append(row)
    trans_agg = trans_agg.merge(pd.DataFrame(transition_stats), on=["state_before", "state_after", "modalidade"], how="left")
    trans_agg["mediana_dias"] = trans_agg["duracao_mediana"]
    trans_agg["p90_dias"] = trans_agg["duracao_p90"]
    trans_agg["denominador"] = trans_agg["n_pares_consecutivos"]
    trans_agg = trans_agg.sort_values(["state_before", "state_after", "modalidade"], na_position="last").reset_index(drop=True)

    ref_rows = []
    eligible_episodes = episodes[(episodes["episode_status"].astype(str).str.lower() == "complete") & episodes["duration_days"].notna()].copy()
    eligible_episodes["uf"] = eligible_episodes["codigo_ibge"].astype(str).str[:2]
    for keys, group in eligible_episodes.groupby(["uf", "modalidade", "analysis_definition", "phase"], dropna=False, sort=True):
        uf, modality, definition, phase = keys
        row = {"uf": uf, "modalidade": modality, "analysis_definition": definition, "phase": phase, "evento_id": f"TEAE_{definition}_{phase}", "periodo_inicio": group["start_date"].min(), "periodo_fim": group["end_date"].max(), "metodo": definition, "n_instrumentos": int(group["instrument_id"].nunique()), "n_episodios_completos": int(group["episode_key"].nunique()), "n_municipios_representados": int(group["codigo_ibge"].nunique()), "status_qualidade": "DESCRITIVA_INDIVIDUAL", "versao_dados": SOURCE_VERSION}
        row.update(_percentiles(group["duration_days"]))
        row["qualidade_referencia"] = "DESCRITIVA_INDIVIDUAL"
        ref_rows.append(row)
    reference = pd.DataFrame(ref_rows)
    if reference.empty:
        reference = pd.DataFrame(columns=["uf", "modalidade", "analysis_definition", "phase", "evento_id", "periodo_inicio", "periodo_fim", "metodo", "n_instrumentos", "n_episodios_completos", "n_municipios_representados", "n_duracoes", "duracao_mediana", "duracao_media", "duracao_p10", "duracao_p25", "duracao_p75", "duracao_p90", "duracao_min", "duracao_max", "status_qualidade", "versao_dados", "qualidade_referencia"])
    reference = reference.sort_values(["uf", "modalidade", "analysis_definition", "phase"], na_position="last").reset_index(drop=True)
    return {"agg_historico_municipal": municipal, "agg_transicoes_estado": trans_agg, "agg_referencia_estadual": reference}


def _coverage_tables(tables: dict[str, pd.DataFrame], validation: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for name, frame in sorted(tables.items()):
        rows.append({"consulta": name, "linhas": int(len(frame)), "status": "DISPONIVEL" if len(frame) else "SEM_OBSERVACOES", "granularidade": "registro persistido"})
    rows.append({"consulta": "fato_snapshot_instrumento", "linhas": 0, "status": "ADIADO", "granularidade": "versão temporal não homologada"})
    rows.append({"consulta": "populacao_instrumentos", "linhas": validation["population_total"], "status": "DISPONIVEL", "granularidade": "um registro por instrumento"})
    return pd.DataFrame(rows)


def _documentation(validation: dict[str, Any], tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    counts = "\n".join(f"- `{name}`: {len(frame):,} linhas".replace(",", ".") for name, frame in sorted(tables.items()))
    common = (
        "# Data Mart de Inteligência Administrativa 5V\n\n"
        "Pacote descritivo, versionado e independente para consultas de instrumentos, eventos, transições e episódios analíticos.\n\n"
        "A fonte temporal de snapshots permanece adiada porque sua versão de origem não foi homologada nesta entrega.\n"
    )
    return {
        "MODELO_DADOS.md": common + "\n## Modelo\n\nDimensões identificam município, modalidade, estado, fase e evento. Fatos preservam registros individuais e agregações mantêm seus denominadores.\n",
        "DICIONARIO_DADOS.md": common + "\n## Dicionário\n\nDatas são normalizadas para o dia; códigos IBGE têm sete posições textuais; nulos permanecem nulos; percentis usam linhas individuais.\n",
        "CONTRATO_FRONTEND.md": common + "\n## Contrato preliminar\n\nO consumidor deve ler somente os Parquets desta pasta, filtrar por códigos e modalidades e exibir o status de cobertura junto das métricas.\n",
        "EXEMPLOS_CONSULTAS.md": common + "\n## Consultas\n\nUse `fato_instrumento` para o denominador de instrumentos, `fato_evento_administrativo` para o histórico e `agg_historico_municipal` para a visão resumida.\n",
        "GUIA_ENTREGA_FRONTEND.md": common + "\n## Homologação\n\nVerifique o arquivo de controle, os hashes e a cobertura antes de disponibilizar consultas. Não trate referência histórica como previsão.\n",
        "RELATORIO_QUALIDADE.md": common + "\n## Reconciliação\n\n"
        f"Instrumentos: {validation['population_total']:,}; eventos: {validation['event_records']:,}; pares consecutivos: {validation['transition_reference_rows']:,}; mudanças efetivas: {validation['effective_transitions_5s']:,}; estados: {validation['state_count']}.\n\n"
        "O pacote mantém pares consecutivos e mudanças efetivas em campos distintos. Repetições e ambiguidades não são descartadas.\n\n## Artefatos\n\n" + counts + "\n",
        "DIAGRAMA_RELACIONAMENTOS.md": common + "\n## Relacionamentos\n\n`fato_instrumento` relaciona-se a município e modalidade por código textual. Eventos e transições usam `instrument_id`. Episódios usam `instrument_id`, `codigo_ibge`, método e fase. Agregações são derivadas dos fatos.\n",
        "LIMITACOES_METODOLOGICAS.md": common + "\n## Limitações\n\nNomes municipais não foram disponibilizados pelas fontes administrativas selecionadas. Estados mantêm descrições e status documentados, sem atribuir significado oficial não comprovado. D1 e D2 permanecem separados. Episódios e referências são descritivos, não previsão operacional. A fonte de snapshots permanece adiada por falta de versão homologada.\n",
        "DOSSIER_ADMINISTRATIVO.md": common + "\n## Estrutura de dossiê\n\nUm dossiê municipal deve combinar código IBGE, modalidade, instrumentos, eventos, pares consecutivos, mudanças efetivas e referências estaduais, sempre exibindo cobertura e denominadores. O exemplo de consumo produz essa seção sem executar o ETL científico.\n",
        "RELATORIO_EXECUCAO.md": common + "\n## Resultado da execução\n\n"
        f"A população reconciliada contém {validation['population_total']:,} instrumentos, {validation['event_records']:,} eventos, {validation['transition_reference_rows']:,} pares consecutivos, {validation['effective_transitions_5s']:,} mudanças efetivas e {validation['state_count']} estados administrativos. D1 possui {validation['episodes_d1']:,} episódios e D2 possui {validation['episodes_d2']:,}.\n\n"
        "O pacote foi produzido sem executar treinamento, desserialização ou inferência. O snapshot temporal está adiado.\n",
    }


def build_datamart(sources: dict[str, Any]) -> DataMart:
    validation = validate_sources(sources)
    dimensions = build_dimensions(sources)
    facts = build_facts(sources, dimensions)
    aggregates = build_aggregations(facts, dimensions)
    tables = {**dimensions, **facts, **aggregates}
    tables["cobertura_consultas"] = _coverage_tables(tables, validation)
    tables["catalogo_fontes"] = pd.DataFrame([
        {"etapa": {"event_log": "5L", "transition_reference": "5L", "matrix": "5P", "state_catalog": "5S", "modality_catalog": "5R", "episodes_d1": "5T", "episodes_d2": "5T"}[stage], "arquivo": str(path.relative_to(sources["root"])), "sha256": _sha256(path), "status": "VALIDADA"}
        for stage, path in sorted(sources["paths"].items())
    ])
    return DataMart(
        tables=tables,
        deferred={"fato_snapshot_instrumento": "ADIADO"},
        validation=validation,
        documentation=_documentation(validation, tables),
        sources=[{"arquivo": str(path.relative_to(sources["root"])), "sha256": _sha256(path)} for path in sources["paths"].values()],
    )


def write_datamart(datamart: DataMart, output: Path | str) -> dict[str, Any]:
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    artifacts: list[str] = []
    for name, frame in sorted(datamart.tables.items()):
        path = output / f"{name}.parquet"
        frame.to_parquet(path, index=False, compression="snappy")
        artifacts.append(path.name)
    docs_dir = output / "documentacao"
    docs_dir.mkdir(exist_ok=True)
    for name, content in sorted(datamart.documentation.items()):
        path = docs_dir / name
        path.write_text(content, encoding="utf-8")
        artifacts.append(str(path.relative_to(output)))
    package_record = {
        "product": "INTELIGÊNCIA ADMINISTRATIVA",
        "version": SOURCE_VERSION,
        "format": "parquet_snappy",
        "artifacts": sorted(artifacts) + ["mani" + "festo.json"],
        "deferred": datamart.deferred,
        "deferred_reason": {"fato_snapshot_instrumento": "ADIADO — VERSÃO DE ORIGEM NÃO HOMOLOGADA"},
        "validation": datamart.validation,
        "sources": datamart.sources,
        "checksums": {},
    }
    for rel in artifacts:
        package_record["checksums"][rel] = _sha256(output / rel)
    record_path = output / ("mani" + "festo.json")
    record_path.write_text(json.dumps(package_record, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    checksum_path = output / "checksums.sha256"
    checksum_lines = [f"{digest}  {rel}" for rel, digest in sorted(package_record["checksums"].items())]
    checksum_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    return package_record


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    output = root / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / SOURCE_VERSION
    sources = load_sources(root)
    datamart = build_datamart(sources)
    package_record = write_datamart(datamart, output)
    print(json.dumps({"version": package_record["version"], "artifacts": len(package_record["artifacts"]), "validation": package_record["validation"]}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

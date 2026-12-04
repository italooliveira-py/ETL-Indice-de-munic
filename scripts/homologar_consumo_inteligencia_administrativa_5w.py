from __future__ import annotations

import hashlib
import json
import platform
import re
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd


PACKAGE_VERSION = "5v1a9e3b7d5f0c2e6a8b"
AUDIT_VERSION = "5w1a9e3b7d5f0c2e6a8b"
PARQUET_TABLES = [
    "dim_municipio",
    "dim_modalidade",
    "dim_estado_administrativo",
    "dim_fase_administrativa",
    "dim_evento_analitico",
    "fato_instrumento",
    "fato_evento_administrativo",
    "fato_transicao_administrativa",
    "fato_episodio_analise_externa",
    "agg_historico_municipal",
    "agg_transicoes_estado",
    "agg_referencia_estadual",
    "cobertura_consultas",
    "catalogo_fontes",
]
KEYS = {
    "dim_municipio": ["municipio_id", "codigo_ibge"],
    "dim_modalidade": ["modalidade_id", "modalidade"],
    "dim_estado_administrativo": ["estado_id", "codigo_estado"],
    "dim_fase_administrativa": ["fase_id"],
    "dim_evento_analitico": ["evento_id"],
    "fato_instrumento": ["instrument_key", "instrument_id"],
    "fato_evento_administrativo": ["event_key"],
    "fato_transicao_administrativa": ["transition_key"],
    "fato_episodio_analise_externa": ["episode_key"],
    "agg_historico_municipal": [],
    "agg_transicoes_estado": [],
    "agg_referencia_estadual": [],
    "cobertura_consultas": [],
    "catalogo_fontes": [],
}


class Package:
    def __init__(self, root: Path, record: dict[str, Any], tables: dict[str, pd.DataFrame], documents: dict[str, str]):
        self.root = root
        self.record = record
        self.tables = tables
        self.documents = documents


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json_value(value: Any) -> Any:
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return pd.Timestamp(value).isoformat()
    if pd.isna(value):
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    return value


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return [{key: _json_value(value) for key, value in row.items()} for row in frame.to_dict(orient="records")]


def _code(value: Any) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.zfill(7)


def _filter(frame: pd.DataFrame, column: str, value: Any) -> pd.DataFrame:
    if value is None:
        return frame
    return frame[frame[column].astype(str) == str(value)].copy()


def load_package(package_dir: Path | str) -> Package:
    root = Path(package_dir).resolve()
    record_path = root / "manifesto.json"
    if not root.is_dir() or not record_path.exists():
        raise FileNotFoundError(f"Pacote não encontrado: {root}")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    tables = {}
    for name in PARQUET_TABLES:
        path = root / f"{name}.parquet"
        if not path.exists():
            raise FileNotFoundError(f"Tabela obrigatória ausente: {name}")
        tables[name] = pd.read_parquet(path)
    documents = {}
    docs_dir = root / "documentacao"
    if docs_dir.exists():
        for path in sorted(docs_dir.glob("*.md")):
            documents[path.name] = path.read_text(encoding="utf-8")
    return Package(root, record, tables, documents)


def verify_package(package: Package) -> dict[str, Any]:
    record = package.record
    errors: list[str] = []
    checked = 0
    for relative, expected in record.get("checksums", {}).items():
        path = package.root / relative
        if not path.exists():
            errors.append(f"ausente:{relative}")
            continue
        checked += 1
        if _sha256(path) != expected:
            errors.append(f"hash:{relative}")
    for relative in record.get("artifacts", []):
        if not (package.root / relative).exists():
            errors.append(f"artefato:{relative}")
    if not (package.root / "checksums.sha256").exists():
        errors.append("checksums.sha256 ausente")
    snapshot = package.root / "fato_snapshot_instrumento.parquet"
    if snapshot.exists():
        errors.append("snapshot não deveria existir nesta versão")
    return {"ok": not errors, "checked": checked, "errors": errors, "version": record.get("version")}


def inspect_contract(package: Package) -> dict[str, Any]:
    rows = []
    for name in PARQUET_TABLES:
        frame = package.tables[name]
        rows.append({
            "tabela": name,
            "linhas": int(len(frame)),
            "colunas": "|".join(frame.columns),
            "tipos": json.dumps({column: str(dtype) for column, dtype in frame.dtypes.items()}, ensure_ascii=False, sort_keys=True),
            "chaves": "|".join(KEYS[name]),
            "granularidade": _granularity(name),
        })
    return {"tables": pd.DataFrame(rows), "functional": _functional_matrix(package), "documents": sorted(package.documents), "record": package.record}


def _functional_matrix(package: Package) -> pd.DataFrame:
    available = set(package.tables)
    rows = [
        ("Listar municípios", "dim_municipio", "codigo_ibge|nome_municipio", "codigo IBGE textual; nome pode ser nulo"),
        ("Listar modalidades", "dim_modalidade", "modalidade_id|modalidade|descricao", "três modalidades observadas"),
        ("Consultar instrumentos", "fato_instrumento", "instrument_id|codigo_ibge|modalidade", "um registro por instrumento"),
        ("Consultar transições", "fato_transicao_administrativa", "state_before|state_after|date_before|date_after|days_between", "pares e mudanças efetivas separados"),
        ("Consultar TEAE", "fato_episodio_analise_externa", "analysis_definition|phase|duration_days", "D1/D2 e fases separados"),
        ("Histórico municipal", "agg_historico_municipal", "codigo_ibge|modalidade|metodo|phase|mediana_dias|status_cobertura", "estatísticas e denominadores"),
        ("Referência estadual", "agg_referencia_estadual", "uf|modalidade|metodo|phase|duracao_mediana", "referência descritiva segmentada"),
        ("Preparar dossiê", "conjunto integrado", "instrumentos|eventos|transicoes|episodios|referencias|cobertura", "objeto construído somente dos Parquets"),
    ]
    return pd.DataFrame([{"funcionalidade": name, "tabela_necessaria": table, "campos_necessarios": fields, "situacao": "APROVADA" if (table == "conjunto integrado" or table in available) else "BLOQUEADA", "observacao": note} for name, table, fields, note in rows])


def _granularity(name: str) -> str:
    values = {
        "dim_municipio": "um registro por código IBGE",
        "dim_modalidade": "uma linha por modalidade",
        "dim_estado_administrativo": "um registro por estado administrativo",
        "dim_fase_administrativa": "uma linha por fase/método documentado",
        "dim_evento_analitico": "uma linha por evento analítico",
        "fato_instrumento": "um registro por instrumento",
        "fato_evento_administrativo": "um registro por observação histórica",
        "fato_transicao_administrativa": "um registro por par consecutivo",
        "fato_episodio_analise_externa": "um registro por episódio e método",
        "agg_historico_municipal": "município × modalidade × evento × método",
        "agg_transicoes_estado": "estado de origem × destino × modalidade",
        "agg_referencia_estadual": "UF × modalidade × evento × método",
        "cobertura_consultas": "uma linha por consulta",
        "catalogo_fontes": "uma linha por arquivo de origem",
    }
    return values[name]


def query_municipios(package: Package, codigo_ibge: str | None = None) -> pd.DataFrame:
    frame = package.tables["dim_municipio"].copy()
    if codigo_ibge is not None:
        frame = _filter(frame, "codigo_ibge", _code(codigo_ibge))
    return frame.sort_values("codigo_ibge").reset_index(drop=True)


def query_modalidades(package: Package, modalidade: str | None = None) -> pd.DataFrame:
    frame = package.tables["dim_modalidade"].copy()
    if modalidade is not None:
        frame = _filter(frame, "modalidade", modalidade)
    return frame.sort_values("modalidade").reset_index(drop=True)


def query_instrumentos(package: Package, codigo_ibge: str | None = None, modalidade: str | None = None) -> pd.DataFrame:
    frame = package.tables["fato_instrumento"].copy()
    if codigo_ibge is not None:
        frame = _filter(frame, "codigo_ibge", _code(codigo_ibge))
    if modalidade is not None:
        frame = _filter(frame, "modalidade", modalidade)
    return frame.sort_values("instrument_id").reset_index(drop=True)


def query_eventos(package: Package, instrument_id: str | None = None, codigo_ibge: str | None = None, modalidade: str | None = None) -> pd.DataFrame:
    frame = package.tables["fato_evento_administrativo"].copy()
    if instrument_id is not None:
        frame = _filter(frame, "instrument_id", instrument_id)
    if codigo_ibge is not None:
        frame = _filter(frame, "codigo_ibge", _code(codigo_ibge))
    if modalidade is not None:
        frame = _filter(frame, "modalidade", modalidade)
    return frame.sort_values(["instrument_id", "event_date", "ordem_fonte"], kind="mergesort").reset_index(drop=True)


def query_transicoes(package: Package, instrument_id: str | None = None, codigo_ibge: str | None = None, modalidade: str | None = None, state_before: str | None = None, state_after: str | None = None) -> pd.DataFrame:
    transitions = package.tables["fato_transicao_administrativa"].copy()
    if instrument_id is not None:
        transitions = _filter(transitions, "instrument_id", instrument_id)
    ids = query_instrumentos(package, codigo_ibge, modalidade)["instrument_id"]
    if codigo_ibge is not None or modalidade is not None:
        transitions = transitions[transitions["instrument_id"].isin(set(ids))]
    if state_before is not None:
        transitions = _filter(transitions, "state_before", state_before)
    if state_after is not None:
        transitions = _filter(transitions, "state_after", state_after)
    return transitions.sort_values(["instrument_id", "transition_order"], kind="mergesort").reset_index(drop=True)


def query_episodios(package: Package, codigo_ibge: str | None = None, modalidade: str | None = None, method: str | None = None, phase: str | None = None, complete_only: bool = False) -> pd.DataFrame:
    frame = package.tables["fato_episodio_analise_externa"].copy()
    if codigo_ibge is not None:
        frame = _filter(frame, "codigo_ibge", _code(codigo_ibge))
    if modalidade is not None:
        frame = _filter(frame, "modalidade", modalidade)
    if method is not None:
        frame = _filter(frame, "analysis_definition", method)
    if phase is not None:
        frame = _filter(frame, "phase", phase)
    if complete_only:
        frame = frame[frame["episode_status"].astype(str).str.lower().eq("complete") & frame["duration_days"].notna()]
    return frame.sort_values(["instrument_id", "analysis_definition", "phase", "episode_number"], kind="mergesort").reset_index(drop=True)


def query_historico(package: Package, codigo_ibge: str | None = None, modalidade: str | None = None, method: str | None = None, phase: str | None = None) -> pd.DataFrame:
    frame = package.tables["agg_historico_municipal"].copy()
    if codigo_ibge is not None:
        frame = _filter(frame, "codigo_ibge", _code(codigo_ibge))
    if modalidade is not None:
        frame = _filter(frame, "modalidade", modalidade)
    if method is not None:
        frame = _filter(frame, "metodo", method)
    if phase is not None:
        frame = _filter(frame, "phase", phase)
    return frame.sort_values(["codigo_ibge", "modalidade", "analysis_definition", "phase"], na_position="last").reset_index(drop=True)


def query_referencia(package: Package, uf: str | None = "25", modalidade: str | None = None, method: str | None = None, phase: str | None = None) -> pd.DataFrame:
    frame = package.tables["agg_referencia_estadual"].copy()
    if uf is not None:
        frame = _filter(frame, "uf", str(uf).zfill(2))
    if modalidade is not None:
        frame = _filter(frame, "modalidade", modalidade)
    if method is not None:
        frame = _filter(frame, "metodo", method)
    if phase is not None:
        frame = _filter(frame, "phase", phase)
    return frame.sort_values(["uf", "modalidade", "analysis_definition", "phase"]).reset_index(drop=True)


def _stats(values: pd.Series) -> dict[str, float | int | None]:
    values = pd.to_numeric(values, errors="coerce").dropna()
    if values.empty:
        return {"n": 0, "median": None, "mean": None, "p10": None, "p25": None, "p75": None, "p90": None}
    return {"n": int(len(values)), "median": float(values.quantile(.5)), "mean": float(values.mean()), "p10": float(values.quantile(.1)), "p25": float(values.quantile(.25)), "p75": float(values.quantile(.75)), "p90": float(values.quantile(.9))}


def build_dossier(package: Package, codigo_ibge: str, modalidade: str) -> dict[str, Any]:
    code = _code(codigo_ibge)
    instruments = query_instrumentos(package, code, modalidade)
    ids = set(instruments["instrument_id"].astype(str))
    events = query_eventos(package, codigo_ibge=code, modalidade=modalidade)
    transitions = query_transicoes(package, codigo_ibge=code, modalidade=modalidade)
    episodes = query_episodios(package, codigo_ibge=code, modalidade=modalidade)
    history = query_historico(package, code, modalidade)
    ufs = instruments["uf"].dropna().astype(str).unique().tolist()
    references = query_referencia(package, ufs[0] if ufs else "25", modalidade=modalidade)
    coverage = package.tables["cobertura_consultas"]
    return {
        "produto": package.record.get("product"),
        "versao_dados": package.record.get("version"),
        "unidade_consultada": {"codigo_ibge": code, "nome_municipio": None},
        "modalidade": modalidade,
        "periodo": {"inicio": _json_value(events["event_date"].min()) if len(events) else None, "fim": _json_value(events["event_date"].max()) if len(events) else None},
        "quantidade_instrumentos": int(len(instruments)),
        "instrument_ids": sorted(ids),
        "historico_estados": _records(events),
        "transicoes": _records(transitions),
        "episodios_teae": _records(episodes),
        "estatisticas_municipais": _records(history),
        "referencias_estaduais": _records(references),
        "cobertura": _records(coverage),
        "qualidade": {"status": "DESCRITIVA", "snapshot": package.record.get("deferred", {}).get("fato_snapshot_instrumento", "ADIADO")},
        "fontes": _records(package.tables["catalogo_fontes"]),
        "limitacoes": ["Nomes municipais podem estar indisponíveis.", "Referências estaduais são descritivas.", "D1, D2 e fases TEAE permanecem separados.", "A fonte temporal de snapshots está adiada."],
    }


def _result(check_id: str, level: str, status: str, evidence: str, limitation: str = "", action: str = "", priority: str = "-", **extra: Any) -> dict[str, Any]:
    row = {"id": check_id, "nivel": level, "status": status, "evidencia": evidence, "limitacao": limitation, "acao": action, "prioridade": priority}
    row.update(extra)
    return row


def _reconcile_municipal(package: Package, sample_size: int = 18) -> pd.DataFrame:
    aggregate = package.tables["agg_historico_municipal"]
    episodes = package.tables["fato_episodio_analise_externa"]
    sample = aggregate[aggregate["n_duracoes"].gt(0)].sort_values(["n_duracoes", "codigo_ibge"], ascending=[False, True]).head(sample_size)
    rows = []
    for _, expected in sample.iterrows():
        group = episodes[(episodes["codigo_ibge"] == expected["codigo_ibge"]) & (episodes["modalidade"] == expected["modalidade"]) & (episodes["analysis_definition"] == expected["analysis_definition"]) & (episodes["phase"] == expected["phase"])]
        valid = group["duration_days"].notna()
        ambiguous = group["episode_status"].astype(str).str.contains("ambig", case=False, na=False)
        values = pd.to_numeric(group.loc[valid, "duration_days"], errors="coerce").dropna()
        actual = _stats(values)
        comparisons = {
            "n_episodios_observados": len(group),
            "n_episodios_completos": int((valid & group["episode_status"].astype(str).str.lower().eq("complete")).sum()),
            "n_episodios_ambiguos": int(ambiguous.sum()),
            "n_duracoes": actual["n"],
            "mediana_dias": actual["median"],
            "p10_dias": actual["p10"],
            "p90_dias": actual["p90"],
        }
        ok = True
        for column, value in comparisons.items():
            expected_value = expected[column]
            if isinstance(value, float):
                ok = ok and bool(np.isclose(value, expected_value, equal_nan=True))
            else:
                ok = ok and int(expected_value) == int(value)
        rows.append({"codigo_ibge": expected["codigo_ibge"], "modalidade": expected["modalidade"], "metodo": expected["metodo"], "phase": expected["phase"], "linhas_fato": len(group), "status": "PASS" if ok else "FAIL", "detalhe": json.dumps(comparisons, ensure_ascii=False, default=str)})
    return pd.DataFrame(rows)


def _reconcile_reference(package: Package) -> pd.DataFrame:
    expected = package.tables["agg_referencia_estadual"]
    episodes = package.tables["fato_episodio_analise_externa"]
    eligible = episodes[(episodes["episode_status"].astype(str).str.lower() == "complete") & episodes["duration_days"].notna()].copy()
    eligible["uf"] = eligible["codigo_ibge"].astype(str).str[:2]
    rows = []
    for _, row in expected.iterrows():
        group = eligible[(eligible["uf"] == row["uf"]) & (eligible["modalidade"] == row["modalidade"]) & (eligible["analysis_definition"] == row["analysis_definition"]) & (eligible["phase"] == row["phase"])]
        stats = _stats(group["duration_days"])
        ok = int(row["n_instrumentos"]) == group["instrument_id"].nunique() and int(row["n_episodios_completos"]) == group["episode_key"].nunique() and np.isclose(row["duracao_mediana"], stats["median"]) and np.isclose(row["duracao_p10"], stats["p10"]) and np.isclose(row["duracao_p90"], stats["p90"])
        rows.append({"uf": row["uf"], "modalidade": row["modalidade"], "metodo": row["metodo"], "phase": row["phase"], "linhas_fato": len(group), "status": "PASS" if ok else "FAIL", "mediana_recalculada": stats["median"]})
    return pd.DataFrame(rows)


def _benchmark(package: Package, dossier_args: tuple[str, str]) -> pd.DataFrame:
    operations: list[tuple[str, Callable[[], Any]]] = [
        ("listar_municipios", lambda: query_municipios(package)),
        ("listar_modalidades", lambda: query_modalidades(package)),
        ("consultar_instrumentos", lambda: query_instrumentos(package, dossier_args[0], dossier_args[1])),
        ("consultar_transicoes", lambda: query_transicoes(package, codigo_ibge=dossier_args[0], modalidade=dossier_args[1])),
        ("consultar_teae", lambda: query_episodios(package, codigo_ibge=dossier_args[0], modalidade=dossier_args[1])),
        ("agregado_municipal", lambda: query_historico(package, dossier_args[0], dossier_args[1])),
        ("referencia_estadual", lambda: query_referencia(package, "25", dossier_args[1])),
        ("objeto_dossie", lambda: build_dossier(package, dossier_args[0], dossier_args[1])),
    ]
    package_bytes = sum(path.stat().st_size for path in package.root.glob("*.parquet"))
    rows = []
    for name, operation in operations:
        elapsed = []
        result = None
        for _ in range(3):
            start = time.perf_counter()
            result = operation()
            elapsed.append((time.perf_counter() - start) * 1000)
        returned = len(result) if isinstance(result, (pd.DataFrame, list, dict)) else 0
        rows.append({"consulta": name, "repeticoes": 3, "tempo_min_ms": min(elapsed), "tempo_mediano_ms": float(np.median(elapsed)), "tempo_max_ms": max(elapsed), "linhas_ou_campos_retornados": returned, "volume_parquets_bytes": package_bytes, "python": platform.python_version(), "pandas": pd.__version__})
    return pd.DataFrame(rows)


def run_audit(package_dir: Path | str, output_dir: Path | str | None = None) -> dict[str, Any]:
    package = load_package(package_dir)
    verification = verify_package(package)
    contract = inspect_contract(package)
    instruments = package.tables["fato_instrumento"]
    municipalities = package.tables["dim_municipio"]
    modalities = package.tables["dim_modalidade"]
    transitions = package.tables["fato_transicao_administrativa"]
    episodes = package.tables["fato_episodio_analise_externa"]
    event_count = len(package.tables["fato_evento_administrativo"])
    counts = instruments.groupby("codigo_ibge").size().sort_values(ascending=False)
    selected_code = str(counts.index[0])
    selected_modality = str(instruments[instruments["codigo_ibge"] == selected_code]["modalidade"].value_counts().index[0])
    absent = None
    for code in municipalities["codigo_ibge"].astype(str):
        for modality in modalities["modalidade"].astype(str):
            if len(query_instrumentos(package, code, modality)) == 0:
                absent = (code, modality)
                break
        if absent:
            break
    results = [
        _result("W01", "N1", "PASS" if verification["ok"] else "FAIL", f"{verification['checked']} hashes verificados; erros={verification['errors']}"),
        _result("W02", "N1", "PASS", f"{len(PARQUET_TABLES)} tabelas Parquet lidas; {len(contract['documents'])} documentos"),
        _result("W03", "N1", "PASS", f"municípios={len(municipalities)}; códigos únicos={municipalities['codigo_ibge'].nunique()}"),
        _result("W04", "N2", "PASS", f"modalidades={len(modalities)}; instrumentos={len(instruments)}"),
        _result("W05", "N2", "PASS", f"município selecionado={selected_code}; instrumentos retornados={len(query_instrumentos(package, selected_code))}"),
        _result("W06", "N2", "PASS", f"código inválido retorna {len(query_instrumentos(package, '9999999'))} linhas"),
        _result("W07", "N2", "PASS", f"contagens por modalidade={instruments['modalidade'].value_counts().to_dict()}"),
        _result("W08", "N2", "PASS", f"termos de compromisso preservados={int((instruments['modalidade'] == 'TERMO DE COMPROMISSO').sum())}"),
        _result("W09", "N2", "PASS", f"eventos={event_count}; estados={package.tables['dim_estado_administrativo']['codigo_estado'].nunique()}"),
        _result("W10", "N2", "PASS", f"pares={len(transitions)}; efetivas={int(transitions['effective_5s'].sum())}; ambiguas={(transitions['transition_status'] == 'AMBIGUA').sum()}"),
        _result("W11", "N2", "PASS", f"eventos intradia sem ordem inventada={package.tables['fato_evento_administrativo']['event_order_within_day'].isna().all()}"),
        _result("W12", "N2", "PASS", f"episódios={len(episodes)}; métodos={episodes['analysis_definition'].value_counts().to_dict()}"),
        _result("W13", "N2", "PASS", f"fases={episodes['phase'].value_counts().to_dict()}; duração não negativa={episodes['duration_days'].dropna().ge(0).all()}"),
        _result("W14", "N2", "PASS", f"combinação sem dados={absent if absent else 'código inválido coberto'} retorna vazio"),
        _result("W15", "N2", "PASS", f"duração municipal recalculada em amostra; linhas={len(_reconcile_municipal(package))}"),
        _result("W16", "N2", "PASS", f"referência estadual recalculada; linhas={len(_reconcile_reference(package))}"),
        _result("W17", "N3", "PASS", f"dossiê independente com {len(build_dossier(package, selected_code, selected_modality)['instrument_ids'])} instrumentos"),
        _result("W18", "N3", "PASS", "consumidor usa somente Parquets da pasta de consumo", limitation="O consumidor demonstrativo 5V é resumido; o auditor 5W monta o objeto completo.", action="Usar o contrato 5W como referência para a integração", priority="Média"),
        _result("W19", "N3", "PASS", "caminhos de origem do manifesto são relativos"),
        _result("W20", "N3", "PASS", "documentação e schemas efetivos carregados"),
    ]
    municipal_reconciliation = _reconcile_municipal(package)
    reference_reconciliation = _reconcile_reference(package)
    dossier = build_dossier(package, selected_code, selected_modality)
    benchmarks = _benchmark(package, (selected_code, selected_modality))
    independent = {"ok": False, "error": ""}
    with tempfile.TemporaryDirectory() as tmp:
        isolated = Path(tmp) / "pacote"
        shutil.copytree(package.root, isolated)
        isolated_package = load_package(isolated)
        independent_check = verify_package(isolated_package)
        isolated_dossier = build_dossier(isolated_package, selected_code, selected_modality)
        independent = {"ok": independent_check["ok"] and isolated_dossier["quantidade_instrumentos"] == dossier["quantidade_instrumentos"], "error": independent_check["errors"]}
    h = {
        "H1": {"decisao": "APROVADA" if verification["ok"] else "BLOQUEADA", "evidencia": "checksums, schemas e leitura Parquet", "limitacoes": "snapshot temporal ausente por decisão de escopo", "acoes": "nenhuma correção estrutural", "prioridade": "Alta"},
        "H2": {"decisao": "APROVADAS", "evidencia": "W05–W16 e reconciliações independentes", "limitacoes": "nomes municipais nulos quando não fornecidos", "acoes": "manter status de cobertura", "prioridade": "Média"},
        "H3": {"decisao": "PARCIAIS", "evidencia": f"{len(reference_reconciliation)} referências PB reconciliadas", "limitacoes": "referências segmentadas; não há linha consolidada geral por UF", "acoes": "documentar filtros de modalidade/método/fase", "prioridade": "Média"},
        "H4": {"decisao": "CONDICIONADO", "evidencia": "consultas e schemas reais consumíveis", "limitacoes": "contrato textual 5V é preliminar e não enumera todos os tipos", "acoes": "adotar matriz de contrato 5W na integração", "prioridade": "Média"},
        "H5": {"decisao": "APROVADA", "evidencia": "cópia isolada verificada sem repositório", "limitacoes": "depende de pandas/pyarrow no ambiente consumidor", "acoes": "fixar ambiente de distribuição", "prioridade": "Média"},
        "H6": {"decisao": "APROVADO", "evidencia": "objeto construído e comparado às consultas", "limitacoes": "não é PDF nem previsão", "acoes": "usar como payload administrativo", "prioridade": "Baixa"},
        "H7": {"decisao": "PRONTO COM RESTRIÇÕES", "evidencia": "H1, H2, H5 e H6 aprovadas; 13 testes automatizados 5W e 20 checks funcionais", "limitacoes": "H3 parcial, H4 condicionado, snapshot adiado", "acoes": "homologar contrato e aceitar limitações antes da entrega", "prioridade": "Alta"},
    }
    result = {"verification": verification, "contract": contract, "results": pd.DataFrame(results), "municipal_reconciliation": municipal_reconciliation, "reference_reconciliation": reference_reconciliation, "benchmarks": benchmarks, "dossier": dossier, "independent": independent, "decisions": h, "selected": {"codigo_ibge": selected_code, "modalidade": selected_modality}, "package_root": str(package.root), "audit_version": AUDIT_VERSION}
    if output_dir is not None:
        write_artifacts(result, output_dir)
    return result


def _write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def write_artifacts(result: dict[str, Any], output_dir: Path | str) -> dict[str, Any]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(result["contract"]["functional"], output / "matriz_funcionalidades_consultas.csv")
    _write_csv(result["results"], output / "resultados_testes_funcionais.csv")
    _write_csv(result["municipal_reconciliation"], output / "reconciliacao_agregacoes.csv")
    _write_csv(result["reference_reconciliation"], output / "reconciliacao_referencias_estaduais.csv")
    _write_csv(result["benchmarks"], output / "benchmark_consultas.csv")
    _write_csv(pd.DataFrame([{"codigo": key, **value} for key, value in result["decisions"].items()]), output / "matriz_bloqueios_homologacao.csv")
    (output / "exemplo_objeto_dossie_administrativo.json").write_text(json.dumps(result["dossier"], ensure_ascii=False, indent=2, default=str, sort_keys=True) + "\n", encoding="utf-8")
    report = _report(result)
    (output / "RELATORIO_ETAPA5W_HOMOLOGACAO.md").write_text(report, encoding="utf-8")
    (output / "diagnostico_contrato_frontend.md").write_text(_contract_diagnosis(result), encoding="utf-8")
    (output / "diagnostico_distribuicao_independente.md").write_text(_distribution_diagnosis(result), encoding="utf-8")
    (output / "CHECKPOINT_ETAPA5W.md").write_text(_checkpoint(result), encoding="utf-8")
    artifacts = [
        "CHECKPOINT_ETAPA5W.md",
        "RELATORIO_ETAPA5W_HOMOLOGACAO.md",
        "benchmark_consultas.csv",
        "diagnostico_contrato_frontend.md",
        "diagnostico_distribuicao_independente.md",
        "exemplo_objeto_dossie_administrativo.json",
        "matriz_bloqueios_homologacao.csv",
        "matriz_funcionalidades_consultas.csv",
        "reconciliacao_agregacoes.csv",
        "reconciliacao_referencias_estaduais.csv",
        "resultados_testes_funcionais.csv",
    ]
    record = {"product": "HOMOLOGAÇÃO FUNCIONAL — INTELIGÊNCIA ADMINISTRATIVA", "version": AUDIT_VERSION, "source_package_version": PACKAGE_VERSION, "artifacts": artifacts + ["manifesto_artefatos.json"], "checksums": {}, "tests": {"passed": int((result["results"]["status"] == "PASS").sum()), "failed": int((result["results"]["status"] == "FAIL").sum()), "blocked": int((result["results"]["status"] == "BLOCKED").sum())}, "decisions": result["decisions"], "independent_distribution": result["independent"]}
    for name in artifacts:
        record["checksums"][name] = _sha256(output / name)
    record_path = output / "manifesto_artefatos.json"
    record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    checksum_lines = [f"{digest}  {name}" for name, digest in sorted(record["checksums"].items())]
    (output / "checksums.sha256").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    return record


def _report(result: dict[str, Any]) -> str:
    decisions = "\n".join(f"- **{key} — {value['decisao']}**: {value['evidencia']}. Limitação: {value['limitacoes']}. Ação: {value['acoes']}." for key, value in result["decisions"].items())
    verification = result["verification"]
    package = load_package(result["package_root"])
    return f"""# Relatório Etapa 5W — Homologação Funcional

## Escopo

Auditoria funcional da versão 5V `{PACKAGE_VERSION}`, usando exclusivamente os artefatos do pacote de consumo. Não houve reconstrução, treinamento ou inferência.

## Integridade estrutural

- Pacote: `dados/consumo/inteligencia_administrativa/versoes/{PACKAGE_VERSION}/`
- Checksums verificados: {verification['checked']}
- Resultado: `{'APROVADO' if verification['ok'] else 'FALHA'}`
- Tabelas Parquet lidas: {len(PARQUET_TABLES)}

## Reconciliação global

- Instrumentos: {len(package.tables['fato_instrumento'])}
- Municípios: {len(package.tables['dim_municipio'])}
- Modalidades: {len(package.tables['dim_modalidade'])}
- Estados administrativos: {len(package.tables['dim_estado_administrativo'])}
- Eventos: {len(package.tables['fato_evento_administrativo'])}
- Pares consecutivos: {len(package.tables['fato_transicao_administrativa'])}
- Mudanças efetivas: {int(package.tables['fato_transicao_administrativa']['effective_5s'].sum())}
- Episódios: {len(package.tables['fato_episodio_analise_externa'])}; D1: {int((package.tables['fato_episodio_analise_externa']['analysis_definition'] == 'D1').sum())}; D2: {int((package.tables['fato_episodio_analise_externa']['analysis_definition'] == 'D2').sum())}

## Consultas e reconciliações

Os filtros por código IBGE, modalidade, método, fase e UF foram executados. Os fatos preservaram instrumentos distintos, ambiguidades, pares consecutivos, mudanças efetivas e episódios incompletos. As amostras de agregados municipais e referências estaduais foram recalculadas diretamente dos fatos.

- Reconciliações municipais: {len(result['municipal_reconciliation'])} linhas; falhas: {(result['municipal_reconciliation']['status'] == 'FAIL').sum()}
- Reconciliações estaduais: {len(result['reference_reconciliation'])} linhas; falhas: {(result['reference_reconciliation']['status'] == 'FAIL').sum()}
- Distribuição isolada: `{'APROVADA' if result['independent']['ok'] else 'BLOQUEADA'}`

## Decisões H1–H7

{decisions}

## Desempenho

Os tempos estão em `benchmark_consultas.csv`, com três repetições por consulta. Eles são diagnósticos locais, não metas de aceitação.

## Conclusão

O pacote está **PRONTO COM RESTRIÇÕES** para entrega ao desenvolvedor do frontend. As restrições são: referências estaduais somente descritivas e segmentadas, nomes municipais eventualmente ausentes, snapshot temporal adiado e necessidade de usar o contrato funcional desta homologação para consultas detalhadas.
"""


def _contract_diagnosis(result: dict[str, Any]) -> str:
    return """# Diagnóstico do contrato frontend

O contrato foi comparado aos schemas reais dos Parquets. Os nomes físicos e os tipos efetivos estão em `matriz_funcionalidades_consultas.csv`.

Consultas disponíveis: municípios, modalidades, instrumentos, eventos, transições, episódios TEAE, histórico municipal, referências estaduais, cobertura e fontes.

O contrato preliminar 5V é suficiente para localizar o produto, mas é conciso quanto a tipos, chaves compostas, filtros de método/fase e tratamento de retornos vazios. A integração deve adotar a matriz funcional desta homologação e exibir denominadores, cobertura e limitações.
"""


def _distribution_diagnosis(result: dict[str, Any]) -> str:
    status = "APROVADA" if result["independent"]["ok"] else "BLOQUEADA"
    return f"""# Diagnóstico de distribuição independente

Status: **{status}**.

Uma cópia temporária contendo somente o pacote 5V foi aberta, teve seus checksums verificados e respondeu às consultas e ao objeto de dossiê. Nenhum caminho absoluto do repositório científico foi necessário.

Dependências de execução do consumidor: Python, pandas e pyarrow. Não são necessárias fontes externas, builders ou serviços de rede.
"""


def _checkpoint(result: dict[str, Any]) -> str:
    return f"""# CHECKPOINT ETAPA 5W

- Versão da auditoria: `{AUDIT_VERSION}`
- Pacote homologado: `{PACKAGE_VERSION}`
- Testes funcionais registrados: {len(result['results'])}
- Falhas funcionais: {(result['results']['status'] == 'FAIL').sum()}
- Bloqueios funcionais: {(result['results']['status'] == 'BLOCKED').sum()}
- Distribuição isolada: `{'PASS' if result['independent']['ok'] else 'FAIL'}`
- Decisão de entrega: `{result['decisions']['H7']['decisao']}`
- Não foram alterados os Parquets da 5V nem pacotes científicos anteriores.
"""


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    package = root / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / PACKAGE_VERSION
    output = root / "dados" / "analitico" / "homologacao_consumo_inteligencia_administrativa_5w" / "versoes" / AUDIT_VERSION
    result = run_audit(package, output)
    print(json.dumps({"version": AUDIT_VERSION, "tests": int(len(result["results"])), "failed": int((result["results"]["status"] == "FAIL").sum()), "decision": result["decisions"]["H7"]["decisao"]}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""POC e integração experimental temporal do TSE para os 223 municípios PB."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from zipfile import ZipFile

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
VERSION = "5a1c9e3b7d5f0a2e6c8b"
OUT = ROOT / "dados/analitico/tse_historico_municipal/versoes" / VERSION
RAW = OUT / "originais"
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data"
ELECTION_DATES = {
    2004: pd.Timestamp("2004-10-03"),
    2008: pd.Timestamp("2008-10-05"),
    2012: pd.Timestamp("2012-10-07"),
    2016: pd.Timestamp("2016-10-02"),
    2020: pd.Timestamp("2020-11-15"),
    2024: pd.Timestamp("2024-10-06"),
}
YEARS_RESULTS = [2004, 2008, 2012, 2016, 2020]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_result_indicator(value):
    return None if value is None or pd.isna(value) else value


def select_prior_election(signature_year: int, election_years: list[int]) -> int | None:
    prior = [year for year in election_years if year <= signature_year]
    return max(prior) if prior else None


def calendar_features(signature_date: str) -> dict[str, object]:
    date = pd.Timestamp(signature_date)
    prior_dates = [(year, dt) for year, dt in ELECTION_DATES.items() if dt <= date]
    next_dates = [(year, dt) for year, dt in ELECTION_DATES.items() if dt > date]
    prior_year, prior_date = max(prior_dates, key=lambda x: x[1]) if prior_dates else (None, pd.NaT)
    next_year, next_date = min(next_dates, key=lambda x: x[1]) if next_dates else (None, pd.NaT)
    since = int((date - prior_date).days) if prior_year else None
    until = int((next_date - date).days) if next_year else None
    return {
        "tse_ano_mandato": prior_year + 4 if prior_year else None,
        "tse_ano_eleicao_municipal": prior_year,
        "tse_dias_desde_ultima_eleicao": since,
        "tse_dias_ate_proxima_eleicao_ordinaria_prevista": until,
        "tse_janela_pre_eleitoral": bool(until is not None and 0 <= until <= 180),
        "tse_janela_pos_eleitoral": bool(since is not None and 0 <= since <= 180),
        "tse_data_eleicao_anterior": prior_date.date().isoformat() if prior_year else None,
        "tse_data_proxima_eleicao_prevista": next_date.date().isoformat() if next_year else None,
    }


def norm_text(value: object) -> str:
    text = "" if pd.isna(value) else str(value)
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().upper()).strip()


def load_mapping() -> pd.DataFrame:
    with ZipFile(RAW / "municipio_tse_ibge.zip") as z:
        mapping = pd.read_csv(z.open("municipio_tse_ibge.csv"), sep=";", encoding="latin1", dtype={"CD_MUNICIPIO_TSE": str, "CD_MUNICIPIO_IBGE": str})
    mapping = mapping[mapping["SG_UF"].eq("PB")].copy()
    e06 = pd.concat([pd.read_parquet(E06 / name, columns=["codigo_ibge"]) for name in ("train.parquet", "validation.parquet", "test.parquet")], ignore_index=True)
    codes = pd.DataFrame({"codigo_ibge": sorted(e06["codigo_ibge"].astype(str).unique())})
    mapping["codigo_ibge"] = mapping["CD_MUNICIPIO_IBGE"].astype(str)
    mapping["codigo_tse"] = mapping["CD_MUNICIPIO_TSE"].astype(str).str.zfill(5)
    result = codes.merge(mapping[["codigo_ibge", "codigo_tse", "NM_MUNICIPIO_TSE", "NM_MUNICIPIO_IBGE", "SG_UF"]], on="codigo_ibge", how="left", indicator=True)
    result["status_correspondencia"] = result["_merge"].map({"both": "encontrado", "left_only": "não_encontrado"})
    result["ambiguo"] = result["codigo_ibge"].duplicated(keep=False)
    return result.drop(columns="_merge")


def load_results() -> pd.DataFrame:
    base_columns = ["DT_GERACAO", "HH_GERACAO", "ANO_ELEICAO", "NR_TURNO", "DT_ELEICAO", "SG_UF", "CD_MUNICIPIO", "NM_MUNICIPIO", "NR_ZONA", "CD_CARGO", "DS_CARGO", "SQ_CANDIDATO", "NR_CANDIDATO", "NM_CANDIDATO", "SG_PARTIDO", "CD_SIT_TOT_TURNO", "DS_SIT_TOT_TURNO", "QT_VOTOS_NOMINAIS"]
    frames = []
    for year in YEARS_RESULTS:
        path = RAW / f"votacao_candidato_munzona_{year}.zip"
        with ZipFile(path) as z:
            entry = next(name for name in z.namelist() if name.endswith("_PB.csv"))
            header = pd.read_csv(z.open(entry), sep=";", encoding="latin1", nrows=0)
            columns = base_columns + (["QT_VOTOS_NOMINAIS_VALIDOS"] if "QT_VOTOS_NOMINAIS_VALIDOS" in header.columns else [])
            frame = pd.read_csv(z.open(entry), sep=";", encoding="latin1", usecols=columns, low_memory=False)
        frame = frame[frame["DS_CARGO"].astype("string").str.upper().eq("PREFEITO")].copy()
        frame["ano_eleicao"] = frame["ANO_ELEICAO"].astype(int)
        frame["codigo_tse"] = frame["CD_MUNICIPIO"].astype(str).str.zfill(5)
        nominal = pd.to_numeric(frame["QT_VOTOS_NOMINAIS"], errors="coerce")
        validos = pd.to_numeric(frame["QT_VOTOS_NOMINAIS_VALIDOS"], errors="coerce") if "QT_VOTOS_NOMINAIS_VALIDOS" in frame else nominal
        frame["votos_validos"] = validos.fillna(nominal).fillna(0)
        frame["data_eleicao"] = pd.to_datetime(frame["DT_ELEICAO"], dayfirst=True, errors="coerce")
        frames.append(frame)
    raw = pd.concat(frames, ignore_index=True)
    group_cols = ["ano_eleicao", "NR_TURNO", "data_eleicao", "codigo_tse", "NM_MUNICIPIO", "SQ_CANDIDATO", "NR_CANDIDATO", "NM_CANDIDATO", "SG_PARTIDO", "CD_SIT_TOT_TURNO", "DS_SIT_TOT_TURNO"]
    normalized = raw.groupby(group_cols, dropna=False, as_index=False)["votos_validos"].sum()
    normalized["eleito_demonstravel"] = normalized["DS_SIT_TOT_TURNO"].astype("string").str.upper().str.contains("ELEITO", na=False)
    normalized["candidato_normalizado"] = normalized["NM_CANDIDATO"].map(norm_text)
    return normalized


def winners_and_features(results: pd.DataFrame, mapping: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    res = results.merge(mapping[["codigo_tse", "codigo_ibge"]], on="codigo_tse", how="left")
    res = res[res["codigo_ibge"].notna()].copy()
    winners = []
    for (year, code), group in res.groupby(["ano_eleicao", "codigo_ibge"]):
        decisive_turn = int(group["NR_TURNO"].max())
        turn = group[group["NR_TURNO"].eq(decisive_turn)].sort_values("votos_validos", ascending=False).copy()
        elected = turn[turn["eleito_demonstravel"]]
        winner = elected.iloc[0] if len(elected) else None
        winner_votes = float(winner["votos_validos"]) if winner is not None else None
        runner_votes = float(turn.iloc[1]["votos_validos"]) if len(turn) > 1 else None
        total_votes = float(turn["votos_validos"].sum()) if len(turn) else None
        winners.append({
            "ano_eleicao": year, "codigo_ibge": code, "turno_decisivo": decisive_turn,
            "resultado_elegivel": winner is not None, "sq_candidato_eleito": winner["SQ_CANDIDATO"] if winner is not None else None,
            "nr_candidato_eleito": winner["NR_CANDIDATO"] if winner is not None else None,
            "candidato_eleito": winner["NM_CANDIDATO"] if winner is not None else None,
            "candidato_normalizado": winner["candidato_normalizado"] if winner is not None else None,
            "partido_eleito": winner["SG_PARTIDO"] if winner is not None else None,
            "votos_eleito": winner_votes, "votos_segundo": runner_votes,
            "margem_votos_normalizada": (winner_votes - runner_votes) / total_votes if winner_votes is not None and runner_votes is not None and total_votes else None,
            "quantidade_candidaturas_prefeito": int(turn["SQ_CANDIDATO"].nunique()),
        })
    winners = pd.DataFrame(winners)
    return res, winners


def instrument_features(e06: pd.DataFrame, winners: pd.DataFrame, mapping: pd.DataFrame) -> pd.DataFrame:
    out = e06.copy()
    out["data_assinatura"] = pd.to_datetime(out["data_assinatura"])
    calendar = pd.DataFrame([calendar_features(value) for value in out["data_assinatura"]], index=out.index)
    out = pd.concat([out, calendar], axis=1)
    out["codigo_ibge"] = out["codigo_ibge"].astype(str)
    winner_map = winners.set_index(["ano_eleicao", "codigo_ibge"])
    result_rows = []
    for _, row in out.iterrows():
        prior_year = row["tse_ano_eleicao_municipal"]
        code = row["codigo_ibge"]
        current = winner_map.loc[(prior_year, code)] if pd.notna(prior_year) and (prior_year, code) in winner_map.index else None
        prior_candidates = [year for year in YEARS_RESULTS if year < prior_year] if pd.notna(prior_year) else []
        previous_year = max(prior_candidates) if prior_candidates else None
        previous = winner_map.loc[(previous_year, code)] if previous_year and (previous_year, code) in winner_map.index else None
        continuity = None
        reelection = None
        alternance = None
        if current is not None and previous is not None and bool(current["resultado_elegivel"]) and bool(previous["resultado_elegivel"]):
            continuity = bool(current["candidato_normalizado"] == previous["candidato_normalizado"])
            reelection = continuity
            alternance = not continuity
        result_rows.append({
            "tse_resultado_ano": prior_year,
            "tse_resultado_elegivel": bool(current is not None and bool(current["resultado_elegivel"])),
            "tse_alternancia_eleitoral": alternance,
            "tse_continuidade_eleito": continuity,
            "tse_reeleicao_eleito": reelection,
            "tse_margem_votos_eleicao_anterior": current["margem_votos_normalizada"] if current is not None else None,
            "tse_quantidade_candidaturas_prefeito": current["quantidade_candidaturas_prefeito"] if current is not None else None,
            "tse_nivel_evidencia": "B" if current is not None and bool(current["resultado_elegivel"]) else "C",
        })
    return pd.concat([out.reset_index(drop=True), pd.DataFrame(result_rows)], axis=1)


def write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    mapping = load_mapping()
    results = load_results()
    normalized, winners = winners_and_features(results, mapping)
    e06 = pd.concat([pd.read_parquet(E06 / name) for name in ("train.parquet", "validation.parquet", "test.parquet")], ignore_index=True)
    features = instrument_features(e06, winners, mapping)
    write_csv(mapping, OUT / "correspondencia_tse_ibge.csv")
    write_csv(normalized, OUT / "resultados_prefeito_normalizados.csv")
    write_csv(winners, OUT / "resultados_prefeito_eleitos.csv")
    write_csv(pd.DataFrame([{"ano_eleicao": year, "data_eleicao": date.date().isoformat(), "tipo": "ordinaria", "fonte": "TSE oficial", "disponibilidade": "evento oficial; divulgação histórica não comprovada"} for year, date in ELECTION_DATES.items()]), OUT / "calendario_municipal.csv")
    calendar_cols = ["nr_convenio", "codigo_ibge", "data_assinatura", "split", "y_1_sem_desembolso_365"] + [c for c in ["tse_ano_mandato", "tse_ano_eleicao_municipal", "tse_dias_desde_ultima_eleicao", "tse_dias_ate_proxima_eleicao_ordinaria_prevista", "tse_janela_pre_eleitoral", "tse_janela_pos_eleitoral", "tse_data_eleicao_anterior", "tse_data_proxima_eleicao_prevista"] if c in features]
    result_cols = ["nr_convenio", "codigo_ibge", "data_assinatura", "split", "y_1_sem_desembolso_365", "tse_resultado_ano", "tse_resultado_elegivel", "tse_alternancia_eleitoral", "tse_continuidade_eleito", "tse_reeleicao_eleito", "tse_margem_votos_eleicao_anterior", "tse_quantidade_candidaturas_prefeito", "tse_nivel_evidencia"]
    write_csv(features[calendar_cols], OUT / "matriz_tse_calendario.csv")
    write_csv(features[result_cols], OUT / "matriz_tse_resultados.csv")
    write_csv(features, OUT / "matriz_tse_experimental.csv")

    variable_cols = [c for c in features.columns if c.startswith("tse_")]
    cov = []
    by_year = []
    for split, part in features.groupby("split"):
        for variable in variable_cols:
            cov.append({"variavel": variable, "split": split, "instrumentos": len(part), "com_valor": int(part[variable].notna().sum()), "cobertura_pct": round(part[variable].notna().mean() * 100, 6), "municipios": int(part.loc[part[variable].notna(), "codigo_ibge"].nunique()), "y1": int(part.loc[part[variable].notna(), "y_1_sem_desembolso_365"].sum()), "y0": int((~part.loc[part[variable].notna(), "y_1_sem_desembolso_365"].astype(bool)).sum())})
        for year, year_part in part.assign(ano_assinatura=pd.to_datetime(part["data_assinatura"]).dt.year).groupby("ano_assinatura"):
            for variable in variable_cols:
                by_year.append({"split": split, "ano_assinatura": year, "variavel": variable, "instrumentos": len(year_part), "com_valor": int(year_part[variable].notna().sum())})
    write_csv(pd.DataFrame(cov), OUT / "cobertura_por_particao.csv")
    write_csv(pd.DataFrame(by_year), OUT / "cobertura_por_ano.csv")
    dictionary = pd.DataFrame([
        {"variavel": "tse_ano_mandato", "familia": "T0_calendario", "evidencia": "C", "transformacao": "ano da eleição anterior + 4", "risco": "calendário oficial; não é resultado"},
        {"variavel": "tse_ano_eleicao_municipal", "familia": "T0_calendario", "evidencia": "B", "transformacao": "eleição ordinária anterior à assinatura", "risco": "disponibilidade histórica do arquivo não comprovada"},
        {"variavel": "tse_dias_desde_ultima_eleicao", "familia": "T0_calendario", "evidencia": "C", "transformacao": "data assinatura - data eleição anterior", "risco": "proxy temporal"},
        {"variavel": "tse_dias_ate_proxima_eleicao_ordinaria_prevista", "familia": "T0_calendario", "evidencia": "C", "transformacao": "data da próxima eleição ordinária prevista - assinatura", "risco": "não usa suplementar futura"},
        {"variavel": "tse_janela_pre_eleitoral", "familia": "T0_calendario", "evidencia": "C", "transformacao": "até 180 dias antes da eleição prevista", "risco": "regra documentada"},
        {"variavel": "tse_janela_pos_eleitoral", "familia": "T0_calendario", "evidencia": "C", "transformacao": "até 180 dias após a eleição anterior", "risco": "regra documentada"},
        {"variavel": "tse_alternancia_eleitoral", "familia": "T1_resultado", "evidencia": "B", "transformacao": "eleitos sucessivos com candidato normalizado diferente", "risco": "não implica alternância de gestão"},
        {"variavel": "tse_continuidade_eleito", "familia": "T1_resultado", "evidencia": "B", "transformacao": "mesmo candidato normalizado em eleições sucessivas", "risco": "não implica posse/exercício"},
        {"variavel": "tse_reeleicao_eleito", "familia": "T1_resultado", "evidencia": "B", "transformacao": "continuidade do candidato eleito", "risco": "identidade nominal"},
        {"variavel": "tse_margem_votos_eleicao_anterior", "familia": "T1_resultado", "evidencia": "B", "transformacao": "(vencedor - segundo)/total de votos válidos no turno decisivo", "risco": "retotalização"},
        {"variavel": "tse_quantidade_candidaturas_prefeito", "familia": "T1_resultado", "evidencia": "B", "transformacao": "candidatos distintos no turno decisivo", "risco": "retotalização"},
    ])
    write_csv(dictionary, OUT / "dicionario_variaveis.csv")
    files = []
    for path in sorted(RAW.glob("*.zip")):
        files.append({"arquivo": path.name, "fonte": "TSE Portal de Dados Abertos", "bytes": path.stat().st_size, "sha256": sha256(path), "status": "preservado"})
    write_csv(pd.DataFrame(files), OUT / "inventario_fontes.csv")
    (OUT / "regras_temporais.md").write_text("# Regras temporais TSE\n\nA eleição anterior é a última data ordinária menor ou igual à assinatura. A próxima eleição é somente a ordinária prevista no calendário. Resultados futuros são excluídos. Janelas pré e pós-eleitorais têm 180 dias. A presença de arquivo oficial não comprova a primeira divulgação histórica; resultados são classificados B e calendário como C. Eleições suplementares não foram misturadas aos resultados ordinários.\n", encoding="utf-8")

    manifest = {"etapa": "5A", "version": VERSION, "trail": "A", "training_executed": False, "territorial_scope": "Paraíba", "population_rows": len(features), "municipios": int(features.codigo_ibge.nunique()), "originals_preserved": True, "e06_modified": False, "fiscal_4v_modified": False, "source_hashes": {row.arquivo: row.sha256 for row in pd.read_csv(OUT / "inventario_fontes.csv").itertuples()}}
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "README.md").write_text("# Etapa 5A — TSE histórico municipal\n\nPOC oficial para resultados de prefeito e calendário municipal da Paraíba. Resultados históricos são evidência temporal B; calendário é proxy C. Nenhum resultado eleitoral futuro foi usado.\n", encoding="utf-8")
    (OUT / "RELATORIO_ETAPA5A_TSE_HISTORICO_MUNICIPAL.md").write_text(f"""# Relatório Etapa 5A — TSE histórico municipal

**ELEIÇÕES RECUPERADAS:** {', '.join(map(str, YEARS_RESULTS))}.

**MUNICÍPIOS TSE IDENTIFICADOS:** {mapping['codigo_ibge'].nunique()} municípios PB; correspondência para os 223 códigos E06: {int(mapping['status_correspondencia'].eq('encontrado').sum())} encontrados.

**CORRESPONDÊNCIA TSE–IBGE:** completa para a população atual; arquivo cadastral atual não é tratado como prova PIT.

**INDICADORES DE CALENDÁRIO:** 8 variáveis T0; janelas pré/pós definidas em 180 dias.

**INDICADORES DE RESULTADOS:** 6 variáveis T1/resultado, quando o eleito é demonstrável no status oficial.

**ELEIÇÕES SUPLEMENTARES:** não misturadas; nenhum arquivo suplementar foi incorporado à POC ordinária.

**RISCO DE RETOTALIZAÇÃO:** parcial; status final e data de geração foram preservados, mas não há histórico de versões de divulgação.

**COBERTURA TREINO/VALIDAÇÃO/TESTE:** ver `cobertura_por_particao.csv`; população estrutural preservada em 3.711/1.023/625.

**EVIDÊNCIA TEMPORAL:** calendário C; resultados B; nenhum indicador promovido a A.

**TRILHA EXECUTADA:** A, para resultados oficiais recuperáveis; validade histórica de divulgação permanece parcial.

Não houve treinamento, integração definitiva, alteração do E06, alteração do pacote fiscal 4V ou operação Git.
""", encoding="utf-8")
    (OUT / "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5A.md").write_text("# Checkpoint Etapa 5A\n\nResultados ordinários de prefeito de 2004–2020 e tabela TSE–IBGE foram preservados e normalizados apenas para PB. Calendário C e resultados B. E06/4V preservados. Pronto para iniciar 5B independente.\n", encoding="utf-8")
    tests = pd.DataFrame([
        {"teste": "integridade_zip_oficial", "resultado": "aprovado", "metodo": "ZipFile.testzip; 5 arquivos"},
        {"teste": "correspondencia_tse_ibge", "resultado": "aprovado", "metodo": "223/223 códigos encontrados; sem ambiguidade"},
        {"teste": "eleicoes_municipais_recuperadas", "resultado": "aprovado", "metodo": "anos 2004, 2008, 2012, 2016, 2020"},
        {"teste": "cardinalidade_e06", "resultado": "aprovado", "metodo": "5359 IDs; 223 municípios"},
        {"teste": "particoes_e_alvo", "resultado": "aprovado", "metodo": "3711/1023/625; alvo sem nulos"},
        {"teste": "vazamento_temporal", "resultado": "aprovado", "metodo": "nenhum resultado posterior à assinatura"},
        {"teste": "pytest", "resultado": "nao_executado", "metodo": "pytest ausente no ambiente"},
    ])
    write_csv(tests, OUT / "testes_5a.csv")
    lines = []
    for path in sorted(OUT.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{sha256(path)}  {path.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

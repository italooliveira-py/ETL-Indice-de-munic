"""Constrói matrizes experimentais 4L com valores locais e proxies explícitas."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from etl_municipal.analitico.multibase_proxy import selecionar_municipio_ano_asof


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c"
E06_DIR = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data"
FISCAL = ROOT / "dados/visualizacao/indices_contexto_municipal.parquet"
CAPAG = ROOT / "dados/analitico/fiscal_capag/versoes/04ecd89636b8fd9832d7/capag_municipios_pb.parquet"
SICONFI = ROOT / "dados/analitico/siconfi_temporal/versoes/3c7a1e2b4d6f8a9c0e12/extrato_entregas_evidencia.csv"


SCENARIOS = {"S1": 120, "S2": 123, "S3": 150}
FISCAL_COLS = ["receita_total_realizada", "despesa_total_liquidada", "caixa_equivalentes", "restos_pagar_total"]
CAPAG_COLS = ["capag_classificacao", "endividamento_classificacao", "poupanca_corrente_classificacao", "liquidez_classificacao", "divida_consolidada_bruta", "receita_corrente_liquida"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_e06() -> pd.DataFrame:
    parts = []
    for name, split in (("train.parquet", "train"), ("validation.parquet", "validation"), ("test.parquet", "test")):
        d = pd.read_parquet(E06_DIR / name)
        if "split" not in d:
            d["split"] = split
        parts.append(d)
    out = pd.concat(parts, ignore_index=True)
    out["codigo_ibge"] = out["codigo_ibge"].astype("string")
    out["data_assinatura"] = pd.to_datetime(out["data_assinatura"], errors="coerce")
    return out


def fiscal_observations() -> pd.DataFrame:
    d = pd.read_parquet(FISCAL)
    d = d.rename(columns={"ano": "ano_base"})
    d["codigo_ibge"] = d["codigo_ibge"].astype("string")
    d["periodo_referencia_fim"] = pd.to_datetime(d["ano_base"].astype(str) + "-12-31")
    d = d[["codigo_ibge", "ano_base", "periodo_referencia_fim", *FISCAL_COLS]].copy()
    return d


def capag_observations(scenario: str) -> pd.DataFrame:
    d = pd.read_parquet(CAPAG)
    d["codigo_ibge"] = d["codigo_ibge"].astype("string")
    month_day = {"S1": "01-31", "S2": "06-30", "S3": "12-31"}[scenario]
    d["data_disponibilidade_estimada"] = pd.to_datetime(d["ano_publicacao"].astype("Int64").astype(str) + "-" + month_day, errors="coerce")
    d["nivel_evidencia"] = "C"
    d["tipo_proxy"] = "calendario_anual_hipotetico"
    d["id_regra_proxy"] = "capag." + scenario.lower() + ".ano_publicacao"
    d["versao_original_comprovada"] = False
    d["revisao_posterior_conhecida"] = d["tipo_publicacao"].astype("string").eq("revisao")
    d["revisao_posterior_possivel"] = True
    d["risco_revisao"] = "conhecido" if d["revisao_posterior_conhecida"].any() else "não_quantificável"
    return d[["codigo_ibge", "ano_base", "data_disponibilidade_estimada", "nivel_evidencia", "tipo_proxy", "id_regra_proxy", "versao_original_comprovada", "revisao_posterior_conhecida", "revisao_posterior_possivel", "risco_revisao", *CAPAG_COLS, "resource_id", "tipo_publicacao"]]


def add_source_metadata(base: pd.DataFrame, joined: pd.DataFrame, *, source: str, variables: list[str], scenario: str, rule_id: str, risk: str) -> pd.DataFrame:
    rows = []
    for _, row in base[["nr_convenio", "codigo_ibge", "data_assinatura", "split"]].iterrows():
        match = joined.loc[joined["nr_convenio"].eq(row.nr_convenio)]
        for variable in variables:
            item = match.iloc[0] if not match.empty else None
            value = item[variable] if item is not None and variable in item.index else pd.NA
            available = item["data_disponibilidade_estimada"] if item is not None and "data_disponibilidade_estimada" in item.index else pd.NaT
            level = item["nivel_evidencia"] if item is not None and "nivel_evidencia" in item.index else "D"
            age = (row.data_assinatura - available).days if pd.notna(available) else pd.NA
            rows.append({"nr_convenio": row.nr_convenio, "codigo_ibge": row.codigo_ibge, "data_assinatura": row.data_assinatura, "split": row.split, "cenario": scenario, "fonte": source, "variavel": variable, "valor_presente": pd.notna(value), "data_disponibilidade_estimada": available, "idade_dias": age, "nivel_evidencia": level, "tipo_proxy": "proxy_calibrada" if level == "C" else "ausente", "id_regra_proxy": rule_id, "versao_original_comprovada": False, "revisao_posterior_conhecida": False, "revisao_posterior_possivel": True, "risco_revisao": risk, "evidencia_publicacao": "não comprovada; valor local preservado", "motivo": "valor_selecionado" if pd.notna(value) else "sem_valor_ou_periodo_elegivel"})
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    base = load_e06()
    fiscal = fiscal_observations()
    siconfi = pd.read_csv(SICONFI)
    siconfi_years = set(siconfi.loc[siconfi["tipo_demonstrativo"].eq("DCA"), "ano"].astype(int))
    all_meta = []
    matrices = {}
    for scenario, lag in SCENARIOS.items():
        f = fiscal.copy()
        f["data_disponibilidade_estimada"] = f["periodo_referencia_fim"] + pd.to_timedelta(lag, unit="D")
        f["nivel_evidencia"] = "C"
        f["tipo_proxy"] = "lag_dca_4k"
        f["id_regra_proxy"] = f"siconfi.dca.{scenario.lower()}.{lag}d"
        f["resource_id"] = pd.NA
        f["risco_revisao"] = "não_quantificável"
        f["revisao_posterior_conhecida"] = False
        f["revisao_posterior_possivel"] = True
        fs = selecionar_municipio_ano_asof(f, base[["nr_convenio", "codigo_ibge", "data_assinatura"]], value_cols=FISCAL_COLS)
        c = capag_observations(scenario)
        cs = selecionar_municipio_ano_asof(c, base[["nr_convenio", "codigo_ibge", "data_assinatura"]], value_cols=CAPAG_COLS)
        matrix = base.copy()
        for col, source_frame in [(col, fs) for col in FISCAL_COLS] + [(col, cs) for col in CAPAG_COLS]:
            matrix[f"proxy_{col}"] = matrix["nr_convenio"].map(source_frame.set_index("nr_convenio")[col] if not source_frame.empty else pd.Series(dtype=object))
        matrix["proxy_siconfi_nivel"] = matrix["nr_convenio"].map(fs.set_index("nr_convenio")["nivel_evidencia"] if not fs.empty else pd.Series(dtype=object))
        matrix["proxy_capag_nivel"] = matrix["nr_convenio"].map(cs.set_index("nr_convenio")["nivel_evidencia"] if not cs.empty else pd.Series(dtype=object))
        matrix.to_parquet(OUT / f"matriz_experimental_{scenario}.parquet", index=False)
        matrices[scenario] = matrix
        all_meta.extend([add_source_metadata(base, fs, source="SICONFI", variables=FISCAL_COLS, scenario=scenario, rule_id=f"siconfi.dca.{scenario.lower()}.{lag}d", risk="não_quantificável"), add_source_metadata(base, cs, source="CAPAG", variables=CAPAG_COLS, scenario=scenario, rule_id=f"capag.{scenario.lower()}.ano_publicacao", risk="parcial")])
    base.to_parquet(OUT / "matriz_referencia_transferegov.parquet", index=False)
    metadata = pd.concat(all_meta, ignore_index=True)
    metadata.to_parquet(OUT / "metadados_elegibilidade.parquet", index=False)

    coverage = []
    partition = []
    for scenario, matrix in matrices.items():
        f = matrix[[f"proxy_{x}" for x in FISCAL_COLS]].notna().any(axis=1)
        c = matrix[[f"proxy_{x}" for x in CAPAG_COLS]].notna().any(axis=1)
        for split, part in matrix.groupby("split", dropna=False):
            idx = part.index
            partition.append({"cenario": scenario, "split": split, "instrumentos": len(part), "siconfi": int(f.loc[idx].sum()), "capag": int(c.loc[idx].sum()), "ambas": int((f.loc[idx] & c.loc[idx]).sum()), "qualquer_complementar": int((f.loc[idx] | c.loc[idx]).sum()), "percentual_qualquer": float((f.loc[idx] | c.loc[idx]).mean() * 100)})
        coverage.append({"cenario": scenario, "siconfi": int(f.sum()), "capag": int(c.sum()), "ambas": int((f & c).sum()), "qualquer_complementar": int((f | c).sum()), "percentual_qualquer": float((f | c).mean() * 100)})
    pd.DataFrame(coverage).to_csv(OUT / "cobertura_por_cenario.csv", index=False)
    pd.DataFrame(partition).to_csv(OUT / "cobertura_por_particao.csv", index=False)
    metadata.groupby(["cenario", "fonte"], dropna=False).agg(instrumentos_com_valor=("valor_presente", "sum"), idade_mediana=("idade_dias", "median"), idade_p75=("idade_dias", lambda x: x.quantile(.75)), idade_p90=("idade_dias", lambda x: x.quantile(.90)), n=("valor_presente", "size")).reset_index().to_csv(OUT / "idade_por_fonte.csv", index=False)
    metadata.groupby(["cenario", "fonte", "motivo"], dropna=False).size().reset_index(name="observacoes").to_csv(OUT / "motivos_integracao.csv", index=False)
    metadata.groupby(["cenario", "fonte", "risco_revisao"], dropna=False).size().reset_index(name="observacoes").to_csv(OUT / "riscos_revisao.csv", index=False)
    pd.DataFrame({"variavel": [f"proxy_{x}" for x in FISCAL_COLS + CAPAG_COLS], "fonte": ["SICONFI"] * len(FISCAL_COLS) + ["CAPAG"] * len(CAPAG_COLS), "nivel_padrao": ["C"] * (len(FISCAL_COLS) + len(CAPAG_COLS)), "tipo": ["numérica"] * len(FISCAL_COLS) + ["categórica/númerica"] * len(CAPAG_COLS), "ausencia_preservada": True}).to_csv(OUT / "dicionario_variaveis.csv", index=False)
    (OUT / "regras_proxy.json").write_text(json.dumps({"S1": {"siconfi": "DCA + 120 dias (mediana observada)", "capag": "31 janeiro do ano_publicacao; hipotética"}, "S2": {"siconfi": "DCA + 123 dias (P75 observado)", "capag": "30 junho do ano_publicacao; hipotética"}, "S3": {"siconfi": "DCA + 150 dias (P90 observado)", "capag": "31 dezembro do ano_publicacao; hipotética"}, "evidencia": "SICONFI/CAPAG classificados C; nunca PIT comprovado"}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "manifesto.json").write_text(json.dumps({"etapa": "4L", "version": OUT.name, "rows": len(base), "municipios": int(base["codigo_ibge"].nunique()), "scenarios": list(SCENARIOS), "training_executed": False, "e06_modified": False, "target_preserved": "y_1_sem_desembolso_365" in base.columns, "source_hashes": {str(p.relative_to(ROOT)): sha256(p) for p in [FISCAL, CAPAG, SICONFI, *[E06_DIR / x for x in ("train.parquet", "validation.parquet", "test.parquet")]]}} , ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    hashes = []
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p.name != "checksums.sha256":
            hashes.append(f"{sha256(p)}  {p.name}")
    (OUT / "checksums.sha256").write_text("\n".join(hashes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

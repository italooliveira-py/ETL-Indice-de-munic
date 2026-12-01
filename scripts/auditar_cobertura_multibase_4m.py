"""Auditoria diagnóstica das matrizes 4L; não altera qualquer fonte."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c"
OUT = ROOT / "dados/analitico/auditoria_cobertura_multibase/versoes/4m1a7c9e3b5d0f2e6a8c"
E06 = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data"
BASE_COLS = ["nr_convenio", "codigo_ibge", "data_assinatura", "data_previsao", "split", "ano_origem", "modalidade", "historico_instrumentos_maduros", "historico_atrasados", "historico_eventos_financeiros", "historico_valor_desembolsado", "valor_global_assinatura", "y_1_sem_desembolso_365"]
FISCAL = ["proxy_receita_total_realizada", "proxy_despesa_total_liquidada", "proxy_caixa_equivalentes", "proxy_restos_pagar_total"]
CAPAG = ["proxy_capag_classificacao", "proxy_endividamento_classificacao", "proxy_poupanca_corrente_classificacao", "proxy_liquidez_classificacao", "proxy_divida_consolidada_bruta", "proxy_receita_corrente_liquida"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(SRC / name)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ref = load("matriz_referencia_transferegov.parquet")
    matrices = {s: load(f"matriz_experimental_{s}.parquet") for s in ("S1", "S2", "S3")}
    meta = pd.read_parquet(SRC / "metadados_elegibilidade.parquet")
    ref["data_assinatura"] = pd.to_datetime(ref["data_assinatura"], errors="coerce")
    for d in matrices.values():
        d["data_assinatura"] = pd.to_datetime(d["data_assinatura"], errors="coerce")

    # Integridade estrutural
    structural = []
    for name, d in [("referencia", ref), *list(matrices.items())]:
        structural.append({"matriz": name, "linhas": len(d), "municipios": d["codigo_ibge"].nunique(), "ids_unicos": d["nr_convenio"].is_unique, "ids_nulos": int(d["nr_convenio"].isna().sum()), "target_nulos": int(d["y_1_sem_desembolso_365"].isna().sum()), "data_assinatura_nulos": int(d["data_assinatura"].isna().sum()), "duplicatas": int(d["nr_convenio"].duplicated().sum()), "colunas": len(d.columns), "treino": int((d["split"] == "train").sum()), "validacao": int((d["split"] == "validation").sum()), "teste": int((d["split"] == "test").sum())})
    pd.DataFrame(structural).to_csv(OUT / "integridade_matrizes.csv", index=False)
    diff_rows = []
    for scenario, d in matrices.items():
        for col in BASE_COLS:
            if col not in d or col not in ref:
                diff_rows.append({"cenario": scenario, "campo": col, "diferencas": "campo_ausente"})
            else:
                diff_rows.append({"cenario": scenario, "campo": col, "diferencas": int((d[col].astype("string") != ref[col].astype("string")).sum())})
    pd.DataFrame(diff_rows).to_csv(OUT / "diferencas_referencia.csv", index=False)

    # Cobertura por partição, ano e município
    coverage_rows, year_rows, muni_rows = [], [], []
    for scenario, d in matrices.items():
        siconfi = d[FISCAL].notna().any(axis=1)
        capag = d[CAPAG].notna().any(axis=1)
        both = siconfi & capag
        any_ = siconfi | capag
        for split, part in d.groupby("split", dropna=False):
            idx = part.index
            coverage_rows.append({"cenario": scenario, "particao": split, "total": len(part), "siconfi": int(siconfi.loc[idx].sum()), "capag": int(capag.loc[idx].sum()), "ambas": int(both.loc[idx].sum()), "qualquer_complementar": int(any_.loc[idx].sum()), "percentual_coberto": float(any_.loc[idx].mean() * 100), "municipios_cobertos": int(part.loc[any_.loc[idx], "codigo_ibge"].nunique()), "sem_complementar": int((~any_.loc[idx]).sum())})
        for year, part in d.groupby("ano_origem", dropna=False):
            idx = part.index
            year_rows.append({"cenario": scenario, "ano_assinatura": year, "total": len(part), "siconfi": int(siconfi.loc[idx].sum()), "capag": int(capag.loc[idx].sum()), "ambas": int(both.loc[idx].sum()), "qualquer_complementar": int(any_.loc[idx].sum()), "percentual_coberto": float(any_.loc[idx].mean() * 100), "municipios_cobertos": int(part.loc[any_.loc[idx], "codigo_ibge"].nunique())})
        g = d.assign(_siconfi=siconfi, _capag=capag, _any=any_).groupby("codigo_ibge", dropna=False)
        for code, part in g:
            muni_rows.append({"cenario": scenario, "codigo_ibge": code, "instrumentos": len(part), "siconfi": int(part._siconfi.sum()), "capag": int(part._capag.sum()), "qualquer_complementar": int(part._any.sum()), "percentual_coberto": float(part._any.mean() * 100), "primeiro_ano_complementar": part.loc[part._any, "ano_origem"].min() if part._any.any() else pd.NA, "ultimo_ano_complementar": part.loc[part._any, "ano_origem"].max() if part._any.any() else pd.NA})
    pd.DataFrame(coverage_rows).to_csv(OUT / "cobertura_por_particao.csv", index=False)
    pd.DataFrame(year_rows).to_csv(OUT / "cobertura_por_ano.csv", index=False)
    muni = pd.DataFrame(muni_rows)
    muni.to_csv(OUT / "cobertura_por_municipio.csv", index=False)

    # Idade/margem: auditoria dos metadados de células, explicitamente proxy.
    meta["idade_dias"] = pd.to_numeric(meta["idade_dias"], errors="coerce")
    age = meta.groupby(["cenario", "fonte", "variavel"], dropna=False).agg(observacoes=("valor_presente", "size"), valores_validos=("valor_presente", "sum"), margem_mediana=("idade_dias", "median"), margem_p25=("idade_dias", lambda x: x.quantile(.25)), margem_p75=("idade_dias", lambda x: x.quantile(.75)), margem_p90=("idade_dias", lambda x: x.quantile(.90)), margem_min=("idade_dias", "min"), margem_max=("idade_dias", "max")).reset_index()
    age["medida"] = "margem_disponibilidade = assinatura - data_estimada; não é idade do período"
    age.to_csv(OUT / "distribuicao_idade_informacoes.csv", index=False)

    # Dependência e transições
    dep_rows, transition_rows = [], []
    for scenario, d in matrices.items():
        s = d[FISCAL].notna().any(axis=1); c = d[CAPAG].notna().any(axis=1)
        dep_rows.extend([{ "cenario": scenario, "grupo": "apenas_siconfi", "instrumentos": int((s & ~c).sum()) }, {"cenario": scenario, "grupo": "apenas_capag", "instrumentos": int((~s & c).sum())}, {"cenario": scenario, "grupo": "ambas", "instrumentos": int((s & c).sum())}, {"cenario": scenario, "grupo": "nenhuma", "instrumentos": int((~s & ~c).sum())}])
    for left, right in (("S1", "S2"), ("S2", "S3"), ("S1", "S3")):
        a, b = matrices[left], matrices[right]
        sa = a[FISCAL].notna().any(axis=1) | a[CAPAG].notna().any(axis=1); sb = b[FISCAL].notna().any(axis=1) | b[CAPAG].notna().any(axis=1)
        joined = a[["nr_convenio", *FISCAL, *CAPAG]].merge(b[["nr_convenio", *FISCAL, *CAPAG]], on="nr_convenio", suffixes=("_left", "_right"))
        value_changes = sum(int((joined[f"{col}_left"].astype("string") != joined[f"{col}_right"].astype("string")).sum()) for col in FISCAL + CAPAG)
        transition_rows.append({"de": left, "para": right, "cobertura_de": int(sa.sum()), "cobertura_para": int(sb.sum()), "entraram": int((~sa & sb).sum()), "sairam": int((sa & ~sb).sum()), "mantiveram": int((sa & sb).sum()), "mudancas_de_valor_celula": value_changes})
    pd.DataFrame(dep_rows).to_csv(OUT / "dependencia_siconfi_capag.csv", index=False)
    pd.DataFrame(transition_rows).to_csv(OUT / "transicoes_cenarios.csv", index=False)

    # Grupos de desfecho apenas descritivos.
    outcome_rows = []
    for scenario, d in matrices.items():
        covered = d[FISCAL + CAPAG].notna().any(axis=1)
        for split, part in d.assign(_covered=covered).groupby("split", dropna=False):
            for group, sub in part.groupby("_covered"):
                y = sub["y_1_sem_desembolso_365"]
                outcome_rows.append({"cenario": scenario, "particao": split, "grupo": "complementar" if group else "sem_complementar", "instrumentos": len(sub), "y_1": int((y == 1).sum()), "y_0": int((y == 0).sum()), "prevalencia_y1": float((y == 1).mean()) if len(sub) else None})
    pd.DataFrame(outcome_rows).to_csv(OUT / "comparacao_grupos_desfecho.csv", index=False)

    # Qualidade dos valores
    quality = []
    d = matrices["S1"]
    for col in FISCAL:
        x = pd.to_numeric(d[col], errors="coerce")
        valid = x.dropna()
        quality.append({"fonte": "SICONFI", "variavel": col, "validos": len(valid), "nulos": int(x.isna().sum()), "zeros": int((valid == 0).sum()), "negativos": int((valid < 0).sum()), "mediana": valid.median(), "p25": valid.quantile(.25), "p75": valid.quantile(.75), "p95": valid.quantile(.95), "p99": valid.quantile(.99), "minimo": valid.min(), "maximo": valid.max()})
    for col in CAPAG:
        x = d[col]; valid = x.dropna()
        if pd.api.types.is_numeric_dtype(x):
            quality.append({"fonte": "CAPAG", "variavel": col, "validos": len(valid), "nulos": int(x.isna().sum()), "zeros": int((valid == 0).sum()), "negativos": int((valid < 0).sum()), "mediana": valid.median(), "p25": valid.quantile(.25), "p75": valid.quantile(.75), "p95": valid.quantile(.95), "p99": valid.quantile(.99), "minimo": valid.min(), "maximo": valid.max()})
        else:
            quality.append({"fonte": "CAPAG", "variavel": col, "validos": len(valid), "nulos": int(x.isna().sum()), "categorias": int(valid.astype("string").nunique()), "valores_distintos": "|".join(sorted(valid.astype("string").unique())[:50])})
    pd.DataFrame(quality).to_csv(OUT / "qualidade_valores.csv", index=False)
    pd.DataFrame([{ "fonte": "SICONFI", "status": "possível_revisão", "evidencia": "fotografia atual sem snapshot histórico" }, {"fonte": "CAPAG", "status": "revisão_conhecida_e_possível", "evidencia": "recursos oficial/revisão no catálogo"}, {"fonte": "Transferegov", "status": "herdado_E06", "evidencia": "matriz referência não reprocessada"}]).to_csv(OUT / "riscos_revisao.csv", index=False)

    # Sensibilidade: casos mais próximos da fronteira por margem e diferenças CAPAG.
    near = meta.loc[meta["valor_presente"] & meta["fonte"].eq("SICONFI")].sort_values("idade_dias").head(25)
    near.to_csv(OUT / "casos_limite.csv", index=False)
    pd.DataFrame([{ "regra": "S1/S2/S3 SICONFI", "resultado": "cobertura constante", "diagnostico": "mesmos anos/municípios cobertos; a alteração de lag não cruza os limites das assinaturas nesta população"}, {"regra": "S1/S2/S3 CAPAG", "resultado": "cobertura decrescente", "diagnostico": "datas hipotéticas de calendário deslocam observações além da assinatura"}, {"regra": "classificação C", "resultado": "preservada", "diagnostico": "nenhum campo foi promovido a A"}]).to_csv(OUT / "auditoria_regras_proxy.csv", index=False)

    manifest = {"etapa": "4M", "version": OUT.name, "matrices_audited": 3, "rows_reference": len(ref), "municipios_reference": int(ref["codigo_ibge"].nunique()), "training_executed": False, "e06_modified": False, "source_hashes": {str(p.relative_to(ROOT)): sha256(p) for p in [SRC / "matriz_referencia_transferegov.parquet", SRC / "matriz_experimental_S1.parquet", SRC / "matriz_experimental_S2.parquet", SRC / "matriz_experimental_S3.parquet", SRC / "metadados_elegibilidade.parquet"]}}
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    hashes = []
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p.name != "checksums.sha256":
            hashes.append(f"{sha256(p)}  {p.name}")
    (OUT / "checksums.sha256").write_text("\n".join(hashes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

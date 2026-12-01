"""Diagnóstico da capacidade de aprendizado e contratos Trilha B, sem treino."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "dados/analitico/multibase_proxy/versoes/4l1a7c9e3b5d0f2e6a8c"
OUT = ROOT / "dados/analitico/qualificacao_multibase_modelagem/versoes/4n1a7c9e3b5d0f2e6a8c"
FISCAL = ["proxy_receita_total_realizada", "proxy_despesa_total_liquidada", "proxy_caixa_equivalentes", "proxy_restos_pagar_total"]
CAPAG = ["proxy_capag_classificacao", "proxy_endividamento_classificacao", "proxy_poupanca_corrente_classificacao", "proxy_liquidez_classificacao", "proxy_divida_consolidada_bruta", "proxy_receita_corrente_liquida"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "data/ids").mkdir(parents=True, exist_ok=True)
    mats = {s: pd.read_parquet(SRC / f"matriz_experimental_{s}.parquet") for s in ("S1", "S2", "S3")}
    ref = pd.read_parquet(SRC / "matriz_referencia_transferegov.parquet")
    predictors = FISCAL + CAPAG
    diag, coverage, years, classes, municipalities, comparability = [], [], [], [], [], []
    for scenario, d in mats.items():
        any_cov = d[predictors].notna().any(axis=1)
        cap_cov = d[CAPAG].notna().any(axis=1)
        sic_cov = d[FISCAL].notna().any(axis=1)
        joint = cap_cov & sic_cov
        for variable in predictors:
            numeric = pd.api.types.is_numeric_dtype(d[variable])
            vals = d.loc[d[variable].notna(), variable]
            train = d.loc[d.split.eq("train") & d[variable].notna(), variable]
            if len(train) == 0:
                classification = "apenas_descritiva" if variable in FISCAL else "utilizavel_subamostra" if variable in CAPAG[:4] else "nao_informativa"
            elif variable in CAPAG[4:]:
                classification = "nao_informativa"
            elif variable in FISCAL:
                classification = "utilizavel_subamostra"
            else:
                classification = "utilizavel_subamostra"
            diag.append({"cenario": scenario, "variavel": variable, "fonte": "SICONFI" if variable in FISCAL else "CAPAG", "treino_n": len(train), "treino_percentual": len(train) / (d.split.eq("train").sum()) * 100, "validacao_percentual": d.loc[d.split.eq("validation"), variable].notna().mean() * 100, "teste_percentual": d.loc[d.split.eq("test"), variable].notna().mean() * 100, "valores_distintos_treino": train.astype("string").nunique(), "valores_distintos_total": vals.astype("string").nunique(), "desvio_treino": float(train.std()) if numeric and len(train) > 1 else None, "nulos_total": int(d[variable].isna().sum()), "classificacao": classification, "motivo": "sem suporte no treino completo" if len(train) == 0 else "componente numérico CAPAG totalmente nulo" if variable in CAPAG[4:] else "proxy C; uso restrito a subamostra temporal"})
            for split, part in d.groupby("split", dropna=False):
                coverage.append({"cenario": scenario, "variavel": variable, "particao": split, "total": len(part), "cobertos": int(part[variable].notna().sum()), "percentual": float(part[variable].notna().mean() * 100)})
        for year in range(2008, 2020):
            part = d.loc[d.ano_origem.eq(year)]
            s = part[FISCAL].notna().any(axis=1); c = part[CAPAG].notna().any(axis=1)
            years.append({"cenario": scenario, "ano": year, "instrumentos": len(part), "siconfi": int(s.sum()), "capag": int(c.sum()), "ambas": int((s & c).sum()), "qualquer": int((s | c).sum()), "y1": int((part.y_1_sem_desembolso_365 == 1).sum()), "y0": int((part.y_1_sem_desembolso_365 == 0).sum()), "municipios": int(part.loc[s | c, "codigo_ibge"].nunique())})
        subsets = {"full": pd.Series(True, index=d.index), "capag": cap_cov, "siconfi": sic_cov, "joint": joint}
        for subset, mask in subsets.items():
            part = d.loc[mask]
            classes.append({"cenario": scenario, "coorte": subset, "instrumentos": len(part), "y1": int((part.y_1_sem_desembolso_365 == 1).sum()), "y0": int((part.y_1_sem_desembolso_365 == 0).sum()), "prevalencia": float((part.y_1_sem_desembolso_365 == 1).mean()) if len(part) else None, "municipios": int(part.codigo_ibge.nunique())})
            for split, q in part.groupby("split", dropna=False):
                classes.append({"cenario": scenario, "coorte": f"{subset}_{split}", "instrumentos": len(q), "y1": int((q.y_1_sem_desembolso_365 == 1).sum()), "y0": int((q.y_1_sem_desembolso_365 == 0).sum()), "prevalencia": float((q.y_1_sem_desembolso_365 == 1).mean()) if len(q) else None, "municipios": int(q.codigo_ibge.nunique())})
        for code, q in d.groupby("codigo_ibge"):
            yvals = q.y_1_sem_desembolso_365
            municipalities.append({"cenario": scenario, "codigo_ibge": code, "instrumentos": len(q), "y1": int((yvals == 1).sum()), "y0": int((yvals == 0).sum()), "classes": int(yvals.nunique()), "capag": int(cap_cov.loc[q.index].sum()), "siconfi": int(sic_cov.loc[q.index].sum()), "qualquer": int(any_cov.loc[q.index].sum()), "participa_treino": bool((q.split == "train").any()), "participa_teste": bool((q.split == "test").any())})
        for split, q in d.groupby("split"):
            for variable in predictors:
                x = q[variable].dropna()
                comparability.append({"cenario": scenario, "particao": split, "variavel": variable, "n": len(x), "percentual": len(x) / len(q) * 100, "distintos": x.astype("string").nunique(), "media": float(x.mean()) if pd.api.types.is_numeric_dtype(x) and len(x) else None, "mediana": float(x.median()) if pd.api.types.is_numeric_dtype(x) and len(x) else None, "desvio": float(x.std()) if pd.api.types.is_numeric_dtype(x) and len(x) > 1 else None})
    pd.DataFrame(diag).to_csv(OUT / "diagnostico_variaveis.csv", index=False)
    pd.DataFrame(coverage).to_csv(OUT / "cobertura_treinamento.csv", index=False)
    pd.DataFrame(years).to_csv(OUT / "cobertura_por_ano.csv", index=False)
    pd.DataFrame(classes).to_csv(OUT / "distribuicao_classes.csv", index=False)
    pd.DataFrame(municipalities).to_csv(OUT / "distribuicao_municipal.csv", index=False)
    pd.DataFrame(comparability).to_csv(OUT / "comparabilidade_temporal.csv", index=False)

    trans = pd.read_csv(ROOT / "dados/analitico/auditoria_cobertura_multibase/versoes/4m1a7c9e3b5d0f2e6a8c/transicoes_cenarios.csv")
    trans.to_csv(OUT / "diferencas_cenarios.csv", index=False)
    pd.DataFrame([{ "cenario": s, "avaliacao": "C", "motivo": "proxy temporal e risco de revisão retrospectiva" } for s in mats]).to_csv(OUT / "avaliacao_proxies.csv", index=False)

    # Trilha B: contratos de IDs, sem duplicar as matrizes.
    contracts = {"B1_transferegov_full": [], "B2_transferegov_siconfi": [], "B3_transferegov_capag": [], "B4_transferegov_siconfi_capag": []}
    for scenario, d in mats.items():
        s = d[FISCAL].notna().any(axis=1); c = d[CAPAG].notna().any(axis=1)
        sets = {"B1_transferegov_full": pd.Series(True, index=d.index), "B2_transferegov_siconfi": s, "B3_transferegov_capag": c, "B4_transferegov_siconfi_capag": s & c}
        for name, mask in sets.items():
            path = OUT / "data/ids" / f"{name}_{scenario}.csv"
            d.loc[mask, ["nr_convenio", "codigo_ibge", "split", "ano_origem", "y_1_sem_desembolso_365"]].to_csv(path, index=False)
            contracts[name].append({"cenario": scenario, "ids": str(path.relative_to(OUT)), "n": int(mask.sum()), "matriz_fonte": str((SRC / f"matriz_experimental_{scenario}.parquet").relative_to(ROOT)), "preditores_complementares": FISCAL if name.startswith("B2") else CAPAG if name.startswith("B3") else FISCAL + CAPAG if name.startswith("B4") else []})
    (OUT / "contratos_modelagem.json").write_text(json.dumps({"trilha": "B", "contratos": contracts, "politica_ausencias": "preservar nulos; nenhum zero imputado", "mesmas_particoes": True, "treinamento_executado": False}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "decisao_viabilidade.json").write_text(json.dumps({"decisao": "B", "justificativa": "SICONFI sem suporte no treino completo; CAPAG possui duas classes e 720/647/349 instrumentos no treino, permitindo comparação apenas em subamostras", "trilha_executada": "B", "cenario_recomendado": "S1 para CAPAG, com S2/S3 como sensibilidade", "siconfi_modelavel_no_treino": False, "capag_modelavel_em_subamostra": True}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "protocolo_experimentos.md").write_text("""# Protocolo E0–E4\n\n- E0: Transferegov completo, usando a referência E06.\n- E1/E2/E3: Transferegov + CAPAG S1/S2/S3, somente nos IDs do contrato B3 correspondente; SICONFI é diagnóstico, pois não há suporte no treino.\n- E4: comparação conjunta somente nos IDs B4; o treino conjunto é vazio e não deve ser tratado como experimento supervisionado.\n\nAs comparações devem usar os mesmos IDs dentro de cada contrato, preservar nulos e ajustar qualquer pré-processamento somente no treino. Nenhum modelo foi treinado nesta etapa.\n""", encoding="utf-8")
    (OUT / "README.md").write_text("""# Qualificação multibase 4N\n\nResultado: Trilha B — viável apenas em subamostra. SICONFI não tem observações no treino completo; CAPAG permite contratos de subamostra com duas classes. As matrizes 4L são referenciadas, não copiadas.\n""", encoding="utf-8")
    manifest = {"etapa": "4N", "version": OUT.name, "decision": "B", "training_executed": False, "e06_modified": False, "source_hashes": {str(p.relative_to(ROOT)): sha256(p) for p in [SRC / f"matriz_experimental_{s}.parquet" for s in ("S1", "S2", "S3")] + [SRC / "matriz_referencia_transferegov.parquet", SRC / "metadados_elegibilidade.parquet"]}}
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    hashes = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name != "checksums.sha256":
            hashes.append(f"{sha256(p)}  {p.relative_to(OUT).as_posix()}")
    (OUT / "checksums.sha256").write_text("\n".join(hashes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

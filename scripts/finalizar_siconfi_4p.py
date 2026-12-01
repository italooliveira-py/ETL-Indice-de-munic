"""Fecha os artefatos e o relatório da Etapa 4P a partir do cache materializado."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from etl_municipal.analitico.ampliacao_historica_siconfi import INDICATOR_COLUMNS

VERSION = "4p1a7c9e3b5d0f2e6a8c"
ROOT = Path("dados/analitico/ampliacao_historica_siconfi/versoes") / VERSION


def main() -> None:
    siconfi = ROOT / "siconfi"
    fiscal = pd.read_parquet(siconfi / "valores_fiscais_normalizados.parquet")
    queries = pd.read_csv(siconfi / "manifesto_consultas.csv")
    inventory = queries.groupby("ano", dropna=False).agg(municipios_consultados=("codigo_ibge", "nunique"), respostas=("arquivo", "count"), http_200=("status_http", lambda s: int((s == 200).sum()))).reset_index()
    values = fiscal.groupby("ano_consulta").agg(municipios_com_valores=("codigo_ibge", "nunique"), observacoes=("codigo_ibge", "count")).reset_index().rename(columns={"ano_consulta": "ano"})
    inventory = inventory.merge(values, on="ano", how="left").fillna({"municipios_com_valores": 0, "observacoes": 0})
    inventory.to_csv(ROOT / "inventario_exercicios_municipios.csv", index=False)
    pd.DataFrame([
        {"indicador": c, "conceito": "DCA conta-raiz; sem soma de contas-filhas", "unidade": "valor informado pela API", "comparabilidade": "condicionada; verificar leiaute por exercício"}
        for c in INDICATOR_COLUMNS
    ]).to_csv(ROOT / "dicionario_fiscal.csv", index=False)
    (ROOT / "regras_temporais.json").write_text(json.dumps({"S1": {"dias": 120, "interpretacao": "conservadora"}, "S2": {"dias": 123, "interpretacao": "intermediaria"}, "S3": {"dias": 150, "interpretacao": "minima"}, "sem_data_status_publica": True, "sem_treinamento": True}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for scenario in ["S1", "S2", "S3"]:
        matrix = pd.read_parquet(ROOT / f"matriz_experimental_{scenario}.parquet")
        rows = []
        for split, frame in matrix.groupby("split", dropna=False):
            for col in INDICATOR_COLUMNS:
                valid = frame[col].notna()
                rows.append({"cenario": scenario, "split": split, "indicador": col, "instrumentos": len(frame), "com_valor": int(valid.sum()), "percentual": round(float(valid.mean() * 100), 4), "municipios": int(frame.loc[valid, "codigo_ibge"].nunique()), "y1": int(frame.loc[valid, "y_1_sem_desembolso_365"].eq(True).sum()), "y0": int(frame.loc[valid, "y_1_sem_desembolso_365"].eq(False).sum()), "capag_conjunto": int((valid & matrix["proxy_capag_classificacao"].notna()).sum())})
        pd.DataFrame(rows).to_csv(ROOT / f"cobertura_particao_{scenario}.csv", index=False)
        annual = []
        for year, frame in matrix.groupby("ano_origem", dropna=False):
            valid = frame[INDICATOR_COLUMNS].notna().any(axis=1)
            annual.append({"cenario": scenario, "ano_assinatura": year, "instrumentos": len(frame), "qualquer_indicador": int(valid.sum()), "municipios": int(frame.loc[valid, "codigo_ibge"].nunique())})
        pd.DataFrame(annual).to_csv(ROOT / f"cobertura_anual_{scenario}.csv", index=False)
        municipal = matrix.assign(qualquer_indicador=matrix[INDICATOR_COLUMNS].notna().any(axis=1)).groupby("codigo_ibge").agg(instrumentos=("nr_convenio", "count"), qualquer_indicador=("qualquer_indicador", "sum")).reset_index()
        municipal.insert(0, "cenario", scenario); municipal.to_csv(ROOT / f"cobertura_municipal_{scenario}.csv", index=False)
    classes = []
    for scenario in ["S1", "S2", "S3"]:
        m = pd.read_parquet(ROOT / f"matriz_experimental_{scenario}.parquet")
        m = m[m[INDICATOR_COLUMNS].notna().any(axis=1) & m["split"].eq("train")]
        classes.extend([{"cenario": scenario, "classe": "Y=1", "quantidade": int(m["y_1_sem_desembolso_365"].eq(True).sum())}, {"cenario": scenario, "classe": "Y=0", "quantidade": int(m["y_1_sem_desembolso_365"].eq(False).sum())}, {"cenario": scenario, "classe": "municipios", "quantidade": int(m["codigo_ibge"].nunique())}])
    pd.DataFrame(classes).to_csv(ROOT / "distribuicao_classes_treinamento.csv", index=False)
    pd.DataFrame([{"cenario": s, "revisao": "possível; data_status pública não disponível na resposta DCA", "mensurada": False} for s in ["S1", "S2", "S3"]]).to_csv(ROOT / "diagnostico_revisoes.csv", index=False)
    hashes = {}
    for path in ROOT.rglob("*"):
        if path.is_file() and path.name != "checksums.sha256": hashes[str(path.relative_to(ROOT)).replace("\\", "/")] = hashlib.sha256(path.read_bytes()).hexdigest()
    (ROOT / "checksums.sha256").write_text("\n".join(f"{h}  {p}" for p, h in sorted(hashes.items())) + "\n", encoding="utf-8")
    (ROOT / "README.md").write_text("""# Etapa 4P — Ampliação Histórica do SICONFI\n\nPacote experimental, sem treinamento, construído a partir da API oficial DCA. As respostas brutas, hashes, manifesto de consultas, rubricas e matrizes S1/S2/S3 são autocontidas neste namespace. As datas de disponibilidade são proxies por encerramento do exercício mais o atraso definido em `regras_temporais.json`; não são data de publicação certificada. Ausências permanecem nulas.\n\nReprodução: `set PYTHONPATH=src` e `python scripts/ampliar_siconfi_4p.py`, seguido de `python scripts/finalizar_siconfi_4p.py`.\n""", encoding="utf-8")
    hashes = {str(path.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(path.read_bytes()).hexdigest() for path in ROOT.rglob("*") if path.is_file() and path.name != "checksums.sha256"}
    (ROOT / "checksums.sha256").write_text("\n".join(f"{h}  {p}" for p, h in sorted(hashes.items())) + "\n", encoding="utf-8")
    print(json.dumps({"version": VERSION, "raw_queries": len(queries), "normalized_rows": len(fiscal), "matrices": 3, "training_executed": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()

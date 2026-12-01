"""Gera diagnósticos 4K sem alterar artefatos anteriores ou treinar modelos."""
from __future__ import annotations

import hashlib
import json
from calendar import monthrange
from pathlib import Path

import pandas as pd

from etl_municipal.analitico.calibracao_defasagens import quantis_lag


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dados/analitico/calibracao_defasagens/versoes/4k1a7c9e3b5d0f2e6a8c"
SICONFI = ROOT / "dados/analitico/siconfi_temporal/versoes/3c7a1e2b4d6f8a9c0e12/extrato_entregas_evidencia.csv"
CAPAG = ROOT / "dados/analitico/fiscal_capag/versoes/04ecd89636b8fd9832d7/capag_municipios_pb.parquet"
CAPAG_EVID = ROOT / "dados/analitico/recuperacao_historica/versoes/4j1a7c9e3b5d0f2e6a8c/capag_evidencia.csv"
E06_DIR = ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/data"


def period_end(row: pd.Series) -> pd.Timestamp:
    year, period, kind = int(row.ano), int(row.periodo), str(row.tipo_demonstrativo)
    if kind == "DCA":
        month = 12
    elif kind == "RGF" and str(row.periodicidade) == "Q":
        month = {1: 4, 2: 8, 3: 12}.get(period)
    elif kind == "RGF" and str(row.periodicidade) == "S":
        month = {1: 6, 2: 12}.get(period)
    else:
        month = None
    if month is None:
        return pd.NaT
    return pd.Timestamp(year=year, month=month, day=monthrange(year, month)[1])


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    s = pd.read_csv(SICONFI)
    s["periodo_referencia_fim"] = s.apply(period_end, axis=1)
    s["data_status"] = pd.to_datetime(s["data_status"], errors="coerce")
    s["lag_status_evento_dias"] = (s["data_status"] - s["periodo_referencia_fim"]).dt.days
    s["data_entrega"] = pd.NaT
    s["data_homologacao"] = pd.NaT
    s["data_publicacao"] = pd.NaT
    s["data_geracao_arquivo"] = pd.NaT
    s["data_atualizacao"] = pd.NaT
    s["data_extracao"] = pd.NaT
    s["id_versao"] = pd.NA
    s["valor"] = pd.NA
    s["evidencia_data"] = "data_status"
    s["evidencia_conteudo"] = "status do extrato; não comprovado como entrega, homologação ou publicação"
    s["risco_revisao"] = s["status_relatorio"].ne("HO").map({True: "presente_ou_indeterminado", False: "não_observado"})
    s["classificacao_original"] = "evento_status_nao_publicacao"
    cols = ["codigo_ibge", "tipo_demonstrativo", "ano", "periodo", "periodicidade", "periodo_referencia_fim", "data_evento", "data_entrega", "data_homologacao", "data_publicacao", "data_geracao_arquivo", "data_atualizacao", "data_extracao", "id_versao", "valor", "evidencia_data", "evidencia_conteudo", "risco_revisao", "classificacao_original", "data_status", "lag_status_evento_dias", "status_relatorio"]
    s["data_evento"] = s["data_status"]
    s[cols].to_parquet(OUT / "defasagens_observadas.parquet", index=False)
    summary = quantis_lag(s, lag_col="lag_status_evento_dias", group_cols=["tipo_demonstrativo", "ano"])
    summary["semantica"] = "lag de data_status; não é lag de publicação"
    summary.to_csv(OUT / "siconfi_distribuicoes.csv", index=False, encoding="utf-8")

    inventory = pd.DataFrame([
        {"fonte": "SICONFI", "tabela": "extrato_entregas_evidencia", "variavel": "data_status", "tipo_indicador": "evento de status", "municipio": "codigo_ibge", "periodo_referencia_inicio": pd.NaT, "periodo_referencia_fim": "derivado do tipo/período", "data_evento": "data_status", "data_entrega": pd.NaT, "data_homologacao": pd.NaT, "data_publicacao": pd.NaT, "data_geracao_arquivo": pd.NaT, "data_atualizacao": pd.NaT, "data_extracao": pd.NaT, "id_versao": pd.NA, "valor": pd.NA, "evidencia_data": "local:data_status", "evidencia_conteudo": "extrato de entrega sem valor fiscal", "risco_revisao": "presente_ou_indeterminado", "classificacao_original": "evento_status_nao_publicacao"},
        {"fonte": "CAPAG", "tabela": "capag_municipios_pb", "variavel": "capag_classificacao", "tipo_indicador": "classificação oficial", "municipio": "codigo_ibge", "periodo_referencia_inicio": pd.NaT, "periodo_referencia_fim": "ano_base", "data_evento": pd.NaT, "data_entrega": pd.NaT, "data_homologacao": pd.NaT, "data_publicacao": pd.NaT, "data_geracao_arquivo": pd.NaT, "data_atualizacao": "atualizado_no_ckan", "data_extracao": pd.NaT, "id_versao": "resource_id", "valor": "capag_classificacao", "evidencia_data": "catalog_created", "evidencia_conteudo": "arquivo preservado; data pública original não comprovada", "risco_revisao": "revisões presentes", "classificacao_original": "indeterminado"},
        {"fonte": "TSE", "tabela": "resultados municipais", "variavel": "calendario/resultado", "tipo_indicador": "eleitoral", "municipio": "codigo_ibge/codigo_tse", "periodo_referencia_inicio": pd.NaT, "periodo_referencia_fim": pd.NaT, "data_evento": pd.NaT, "data_entrega": pd.NaT, "data_homologacao": pd.NaT, "data_publicacao": pd.NaT, "data_geracao_arquivo": pd.NaT, "data_atualizacao": pd.NaT, "data_extracao": pd.NaT, "id_versao": pd.NA, "valor": pd.NA, "evidencia_data": "não recuperada", "evidencia_conteudo": "sem resultados municipais completos locais", "risco_revisao": "não mensurado", "classificacao_original": "bloqueado"},
        {"fonte": "PNCP", "tabela": "historico compras/contratos", "variavel": "publicacao/atualizacao", "tipo_indicador": "contratação", "municipio": "órgão", "periodo_referencia_inicio": pd.NaT, "periodo_referencia_fim": pd.NaT, "data_evento": pd.NaT, "data_entrega": pd.NaT, "data_homologacao": pd.NaT, "data_publicacao": pd.NaT, "data_geracao_arquivo": pd.NaT, "data_atualizacao": pd.NaT, "data_extracao": pd.NaT, "id_versao": pd.NA, "valor": pd.NA, "evidencia_data": "não recuperada", "evidencia_conteudo": "sem amostra local", "risco_revisao": "não mensurado", "classificacao_original": "bloqueado"},
    ])
    inventory.to_csv(OUT / "inventario_relogios.csv", index=False, encoding="utf-8")

    capag = pd.read_parquet(CAPAG)
    capag_cal = capag.groupby("resource_id", dropna=False).agg(
        registros=("codigo_ibge", "size"), municipios=("codigo_ibge", "nunique"), ano_base=("ano_base", "first"),
        ano_publicacao=("ano_publicacao", "first"), data_catalogo=("data_disponibilidade", "first"),
        tipo_publicacao=("tipo_publicacao", "first"), recurso_url=("recurso_url", "first"),
    ).reset_index()
    capag_cal["publicacao_comprovada"] = False
    capag_cal["observacao"] = "data de catálogo preservada; não é disponibilidade pública comprovada"
    capag_cal.to_csv(OUT / "calendario_capag.csv", index=False, encoding="utf-8")

    e06_parts = [pd.read_parquet(E06_DIR / name) for name in ("train.parquet", "validation.parquet", "test.parquet")]
    e06 = pd.concat(e06_parts, ignore_index=True)
    splits = e06["split"].value_counts().to_dict() if "split" in e06 else {}
    scenarios = []
    for source, variable, values, evidence in [("CAPAG", "capag_classificacao", 0, "A=0;B/C não calculados sem valor as-of"), ("SICONFI", "valores_fiscais", 0, "sem valores fiscais históricos"), ("TSE", "resultado_municipal", 0, "fonte não recuperada"), ("PNCP", "contratacoes", 0, "fonte não recuperada")]:
        for scenario in ["S0_estrito", "S1_conservador", "S2_intermediario", "S3_minimo"]:
            scenarios.append({"fonte": source, "variavel": variable, "cenario": scenario, "instrumentos_cobertos": values, "municipios_cobertos": 0, "cobertura_percentual": 0.0, "cobertura_treino": 0.0, "cobertura_validacao": 0.0, "cobertura_teste": 0.0, "evidencia": evidence, "risco_antecipacao": "não verificável"})
    pd.DataFrame(scenarios).to_csv(OUT / "comparacao_cenarios.csv", index=False, encoding="utf-8")
    pd.DataFrame([{"fonte": r["fonte"], "cenario": r["cenario"], "instrumentos": r["instrumentos_cobertos"], "percentual": r["cobertura_percentual"]} for r in scenarios]).to_csv(OUT / "cobertura_por_fonte.csv", index=False)
    pd.DataFrame([{"particao": k, "instrumentos": v, "cobertura_calibrada": 0, "observacao": "nenhuma fonte complementar apresentou valor histórico elegível"} for k, v in splits.items()]).to_csv(OUT / "cobertura_por_particao.csv", index=False)
    pd.DataFrame([{"fonte": "CAPAG", "variavel": "capag_classificacao", "observacoes_comparaveis": 0, "validacao": "inconclusiva", "antecipacao_indevida": pd.NA}, {"fonte": "SICONFI", "variavel": "valores_fiscais", "observacoes_comparaveis": 0, "validacao": "inconclusiva", "antecipacao_indevida": pd.NA}]).to_csv(OUT / "validacao_proxy.csv", index=False)
    pd.DataFrame([{"fonte": "CAPAG", "risco": "revisão posterior", "status": "parcial", "evidencia": "16 recursos e tipos oficial/revisão preservados"}, {"fonte": "SICONFI", "risco": "retificação", "status": "parcial", "evidencia": "status_relatorio local; valores/versionamento ausentes"}, {"fonte": "TSE/PNCP", "risco": "revisão", "status": "não mensurado", "evidencia": "dados não recuperados"}]).to_csv(OUT / "riscos_revisao.csv", index=False)
    (OUT / "regras_proxy.json").write_text(json.dumps({"S0": "somente A", "S1": "proxy conservadora, não calibrada por rótulo", "S2": "percentil intermediário somente quando distribuição observável", "S3": "proxy mínima explicitamente hipotética", "status_4k": "sem regras promovidas para uso estatístico"}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    manifest = {"etapa": "4K", "version": OUT.name, "siconfi_rows": len(s), "capag_rows": len(capag), "e06_rows": len(e06), "training_executed": False, "e06_modified": False, "source_hashes": {str(p.relative_to(ROOT)): sha256(p) for p in [SICONFI, CAPAG, CAPAG_EVID, *[E06_DIR / name for name in ("train.parquet", "validation.parquet", "test.parquet")]] if p.exists()}}
    (OUT / "manifesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    hashes = []
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p.name != "checksums.sha256":
            hashes.append(f"{sha256(p)}  {p.name}")
    (OUT / "checksums.sha256").write_text("\n".join(hashes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

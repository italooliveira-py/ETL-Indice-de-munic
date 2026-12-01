"""Diagnóstico isolado de integração multibase para a Etapa 4G."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

TARGET = "y_1_sem_desembolso_365"
PREDICTORS_4E = ["ano_origem", "modalidade", "historico_instrumentos_maduros", "historico_atrasados", "historico_eventos_financeiros", "historico_valor_desembolsado"]
IDENTIFIERS = ["nr_convenio", "codigo_ibge"]
FUTURE = {TARGET, "data_observacao_desfecho", "instrumento_censurado", "desfecho_365", "data_maturidade_365"}


def build_candidate_matrix(base: pd.DataFrame, extra: pd.DataFrame) -> pd.DataFrame:
    if extra["nr_convenio"].duplicated().any():
        raise ValueError("fonte adicional multiplica instrumentos")
    result = base.merge(extra, on="nr_convenio", how="left", validate="one_to_one", suffixes=("", "_extra"))
    result.attrs["predictor_columns"] = [c for c in result.columns if c not in set(IDENTIFIERS) | {"split"} | FUTURE]
    return result


def validate_left_join(base: pd.DataFrame, result: pd.DataFrame) -> bool:
    return len(base) == len(result) and set(base["nr_convenio"]) == set(result["nr_convenio"]) and not result["nr_convenio"].duplicated().any()


def _hash_manifest(root: Path, metadata: dict) -> None:
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file() and p.name not in {"manifesto.json", "checksums.sha256"}}
    (root / "manifesto.json").write_text(json.dumps({"schema": "integracao_multibase.v1", "metadata": metadata, "hashes": hashes, "training_executed": False, "relative_paths_only": True}, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (root / "checksums.sha256").write_text("\n".join(f"{v}  {k}" for k, v in sorted(hashes.items())) + "\n", encoding="utf-8")


def build_multibase_artifacts(base_path: str | Path, snapshot_path: str | Path, capag_path: str | Path, destination: str | Path, *, version: str) -> dict:
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    base = pd.read_parquet(base_path).copy()
    snapshot = pd.read_parquet(snapshot_path)
    capag = pd.read_parquet(capag_path)[["nr_convenio", "capag_classificacao"]].drop_duplicates("nr_convenio")
    if base["nr_convenio"].duplicated().any():
        raise ValueError("base 4E contém instrumentos duplicados")
    extra = snapshot[["nr_convenio", "valor_global_assinatura", "valor_repasse", "valor_contrapartida", "orgao", "orgao_superior", "origem_emenda", "emenda_individual", "emenda_impositiva"]].drop_duplicates("nr_convenio")
    candidate = build_candidate_matrix(base, extra)
    candidate.to_parquet(destination / "matriz_multibase_candidata.parquet", index=False)

    inventory = pd.DataFrame([
        {"variavel":"ano_origem","fonte":"Transferegov 4E","classe":"A","status":"existente","cobertura":1.0,"regra":"ano da assinatura"},
        {"variavel":"modalidade","fonte":"Transferegov 4E","classe":"A","status":"existente","cobertura":1.0,"regra":"registro de origem"},
        *[{"variavel":v,"fonte":"Transferegov histórico","classe":"A","status":"existente","cobertura":float(base[v].notna().mean()),"regra":"histórico estritamente anterior"} for v in PREDICTORS_4E[2:]],
        {"variavel":"valor_global_assinatura","fonte":"Transferegov snapshot 4C","classe":"A","status":"novo_elegivel","cobertura":float(candidate.valor_global_assinatura.notna().mean()),"regra":"valor original registrado na assinatura"},
        {"variavel":"valor_repasse","fonte":"Transferegov snapshot 4C","classe":"B","status":"sensibilidade","cobertura":float(candidate.valor_repasse.notna().mean()),"regra":"disponibilidade histórica independente não comprovada"},
        {"variavel":"valor_contrapartida","fonte":"Transferegov snapshot 4C","classe":"B","status":"sensibilidade","cobertura":float(candidate.valor_contrapartida.notna().mean()),"regra":"disponibilidade histórica independente não comprovada"},
        {"variavel":"orgao","fonte":"Transferegov snapshot 4C","classe":"B","status":"sensibilidade","cobertura":float(candidate.orgao.notna().mean()),"regra":"campo atual sem snapshot independente"},
        {"variavel":"capag_classificacao","fonte":"CAPAG 16 recursos","classe":"B","status":"restrita","cobertura":float(base.nr_convenio.isin(set(capag.nr_convenio)).mean()),"regra":"publicação anterior à previsão no subconjunto 4C"},
        {"variavel":"TSE","fonte":"referências locais בלבד","classe":"bloqueada","status":"ausente","cobertura":0.0,"regra":"sem tabela eleitoral municipal persistida"},
        {"variavel":"PNCP","fonte":"repositório local","classe":"bloqueada","status":"ausente","cobertura":0.0,"regra":"sem artefato PNCP local verificável"},
    ])
    inventory.to_csv(destination / "inventario_variaveis.csv", index=False, encoding="utf-8")
    pd.DataFrame([
        {"fonte":"TSE","arquivos":"data/reference/tse_eleitoral/esquemas_tse.json; evidencias_posse.csv","status":"referencia_sem_base","evidencia_temporal":"insuficiente"},
        {"fonte":"Transferegov","arquivos":"benchmark_ampliado/versoes/4c.../instrumentos_snapshot_corrigido.parquet","status":"disponível","evidencia_temporal":"assinatura e histórico"},
        {"fonte":"PNCP","arquivos":"nenhum artefato PNCP persistido","status":"ausente","evidencia_temporal":"inexistente"},
        {"fonte":"CAPAG","arquivos":"fiscal_capag/versoes/04.../capag_municipios_pb.parquet; 16 recursos","status":"parcial","evidencia_temporal":"metadados e hashes"},
        {"fonte":"SICONFI","arquivos":"siconfi_temporal/versoes/3c.../extrato_entregas_evidencia.csv","status":"descritivo","evidencia_temporal":"entrega, não valor histórico"},
    ]).to_csv(destination / "inventario_fontes.csv", index=False, encoding="utf-8")

    split_rows = []
    for split, group in candidate.groupby("split"):
        split_rows.append({"split":split,"instrumentos":len(group),"municipios":group.codigo_ibge.nunique(),"y1":int(group[TARGET].sum()),"y0":int((~group[TARGET].astype(bool)).sum()),"valor_global_assinatura_cobertura":float(group.valor_global_assinatura.notna().mean()),"capag_cobertura":float(group.nr_convenio.isin(set(capag.nr_convenio)).mean()),"tse_cobertura":0.0,"pncp_cobertura":0.0})
    pd.DataFrame(split_rows).to_csv(destination / "cobertura_por_particao.csv", index=False, encoding="utf-8")
    pd.DataFrame([{"ano_origem":int(y),"instrumentos_maduros":int(g.shape[0]),"capag_elegivel":int(g.nr_convenio.isin(set(capag.nr_convenio)).sum()),"capag_ausente":int(g.shape[0]-g.nr_convenio.isin(set(capag.nr_convenio)).sum()),"principal_causa":"publicação/corte temporal ou ausência de correspondência no subconjunto 4C"} for y,g in base.groupby("ano_origem")]).to_csv(destination / "diagnostico_capag.csv", index=False, encoding="utf-8")
    pd.DataFrame([{"fonte":"TSE","instrumentos_preservados":len(base),"informacao_valida":0,"variaveis_A":0},{"fonte":"Transferegov_ampliado","instrumentos_preservados":len(base),"informacao_valida":int(candidate.valor_global_assinatura.notna().sum()),"variaveis_A":1},{"fonte":"PNCP","instrumentos_preservados":len(base),"informacao_valida":0,"variaveis_A":0},{"fonte":"CAPAG","instrumentos_preservados":len(base),"informacao_valida":int(candidate.nr_convenio.isin(set(capag.nr_convenio)).sum()),"variaveis_A":0}]).to_csv(destination / "comparacao_cenarios.csv", index=False, encoding="utf-8")
    inventory.loc[inventory["classe"].eq("A") & inventory["status"].eq("novo_elegivel")].to_csv(destination / "preditores_adicionais_elegiveis.csv", index=False, encoding="utf-8")
    inventory.loc[inventory["classe"].isin(["B","bloqueada"])].to_csv(destination / "preditores_bloqueados.csv", index=False, encoding="utf-8")
    prev = candidate.groupby("split")[TARGET].mean().reset_index(name="prevalencia_y1")
    prev["observacao"] = "diferença de composição temporal; não alterar rótulo nem selecionar por desempenho"
    prev.to_csv(destination / "diagnostico_prevalencia.csv", index=False, encoding="utf-8")
    quality = {"version":version,"base_rows":len(base),"base_municipios":int(base.codigo_ibge.nunique()),"candidate_rows":len(candidate),"candidate_duplicates":int(candidate.nr_convenio.duplicated().sum()),"new_A_predictors":1,"total_A_predictors":7,"TSE_coverage":0,"PNCP_coverage":0,"CAPAG_coverage":int(candidate.nr_convenio.isin(set(capag.nr_convenio)).sum()),"label_column":TARGET,"strict_leakage_columns":sorted((set(candidate.columns)-{TARGET})&FUTURE),"training_executed":False,"matrix_status":"partial"}
    (destination / "diagnostico_qualidade.json").write_text(json.dumps(quality,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    _hash_manifest(destination,{"version":version,"source_4e":"4e1b7d9a3c5f0e2d6a8b","source_4c":"4c5e7a1b3d9f0c2e6a8b","base_rows":len(base),"training_executed":False})
    return quality

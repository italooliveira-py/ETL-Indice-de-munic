"""Build the isolated E06 modelling hand-off package from the 4C matrices."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.etl_municipal.analitico.pacote_modelagem_e06 import MAIN_FEATURES, TARGET, build_feature_eligibility, validate_package_frames, write_manifest

SOURCE = ROOT / "dados/analitico/benchmark_ampliado/versoes/4c5e7a1b3d9f0c2e6a8b"
VERSION = "4d1a7c3e9f0b2d6a8c5e"
DEST = ROOT / f"dados/analitico/pacote_modelagem_e06/versoes/{VERSION}"

SOURCE_VERSIONS = {
    "transferegov": "95534890b62018db9922", "capag_siconfi": "04ecd89636b8fd9832d7",
    "execucao_emendas": "d545c0e8c00c957e2763", "auditoria_emendas": "9e2b93537bfd713d51f6",
    "experimento": "f8a9894666b48088ba77", "reconciliacao": "3b9f4c1e7d2a6b8c9f10",
    "auditoria_siconfi": "3c7a1e2b4d6f8a9c0e12", "benchmark_4a": "4a7c2e9f1b6d8a0c3e5f",
    "auditoria_4b": "4b8d1e2f6a9c0b3e5d7f", "benchmark_4c": "4c5e7a1b3d9f0c2e6a8b",
}

def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    m1 = pd.read_parquet(SOURCE / "matriz_m1.parquet")
    m2 = pd.read_parquet(SOURCE / "matriz_m2_capag.parquet")
    censored = pd.read_parquet(SOURCE / "instrumentos_censurados.parquet")
    metadata = ["nr_convenio", "codigo_ibge", "data_assinatura", "data_previsao", "split"]
    main_columns = metadata + MAIN_FEATURES + [TARGET]
    partitions = {name: m1.loc[m1["split"].eq(name), main_columns].copy() for name in ("train", "validation", "test")}
    validate_package_frames(*partitions.values())
    for name, frame in partitions.items(): frame.to_parquet(DEST / f"{name}.parquet", index=False)
    m2.loc[:, metadata + MAIN_FEATURES + [TARGET, "capag_classificacao"]].to_parquet(DEST / "capag_subset.parquet", index=False)
    censored.to_parquet(DEST / "excluded_censored.parquet", index=False)
    eligibility = build_feature_eligibility()
    eligibility.to_csv(DEST / "feature_eligibility.csv", index=False, encoding="utf-8")
    descriptions = {"nr_convenio":"Identificador do instrumento.","codigo_ibge":"Código IBGE do município.","data_assinatura":"Data de assinatura/origem.","data_previsao":"Data de referência da previsão.","split":"Partição temporal fixa.","ano_origem":"Ano da assinatura.","modalidade":"Modalidade categórica.","historico_instrumentos_maduros":"Contagem histórica de instrumentos maduros anteriores.","historico_atrasados":"Contagem histórica de instrumentos atrasados anteriores.","historico_eventos_financeiros":"Contagem de eventos financeiros anteriores.","historico_valor_desembolsado":"Valor desembolsado em eventos anteriores.",TARGET:"Ausência de desembolso positivo em até 365 dias.","capag_classificacao":"Classificação CAPAG textual restrita."}
    lookup = eligibility.set_index("variavel")
    rows = []
    for column in main_columns + ["capag_classificacao"]:
        row = lookup.loc[column] if column in lookup.index else None
        rows.append({"variavel":column,"descricao":descriptions.get(column,"Campo preservado."),"papel":"alvo" if column == TARGET else ("identificador" if column in metadata else "preditor principal"),"elegibilidade":row["elegibilidade"] if row is not None else "metadata","fonte":row["fonte"] if row is not None else "4C","data_referencia":row["data_referencia"] if row is not None else "n/a","proibido_como_preditor":column in {TARGET,"data_assinatura","data_previsao","split","nr_convenio","codigo_ibge"}})
    pd.DataFrame(rows).to_csv(DEST / "data_dictionary.csv", index=False, encoding="utf-8")
    split_rows = []
    for name, frame in partitions.items():
        split_rows.append({"artefato":name,"split":name,"ano_min":int(frame.ano_origem.min()),"ano_max":int(frame.ano_origem.max()),"n":len(frame),"municipios":frame.codigo_ibge.nunique(),"y_1":int(frame[TARGET].sum()),"y_0":int((~frame[TARGET].astype(bool)).sum()),"observabilidade":"maduros","source_version":VERSION})
    split_rows.append({"artefato":"capag_subset","split":"train_only","ano_min":int(m2.ano_origem.min()),"ano_max":int(m2.ano_origem.max()),"n":len(m2),"municipios":m2.codigo_ibge.nunique(),"y_1":int(m2[TARGET].sum()),"y_0":int((~m2[TARGET].astype(bool)).sum()),"observabilidade":"CAPAG restrita","source_version":VERSION})
    pd.DataFrame(split_rows).to_csv(DEST / "split_manifest.csv", index=False, encoding="utf-8")
    counts = {name: len(frame) for name, frame in partitions.items()} | {"capag_subset":len(m2),"excluded_censored":len(censored)}
    metadata_out = {"package_version":VERSION,"source_package":"benchmark_ampliado/versoes/4c5e7a1b3d9f0c2e6a8b","counts":counts,"main_features":MAIN_FEATURES,"target":TARGET,"training_executed":False,"publication_status":"partial_point_in_time_gate"}
    report = {"package_metadata":metadata_out,"source_versions":SOURCE_VERSIONS,"validation":{"partition_validation":"passed","target_nulls":0,"duplicate_ids":0,"overlap_ids":0,"censored_excluded_from_partitions":len(censored),"point_in_time_status":"partial"}}
    (DEST / "quality_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    write_manifest(DEST, source_versions=SOURCE_VERSIONS, metadata=metadata_out)
    print(json.dumps({"destination":str(DEST),"counts":counts},ensure_ascii=False))

if __name__ == "__main__": main()

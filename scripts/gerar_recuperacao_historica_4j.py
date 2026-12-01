"""Gera artefatos isolados da auditoria 4J sem tocar em bases publicadas."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from etl_municipal.analitico.recuperacao_historica import selecionar_capag_asof


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dados/analitico/recuperacao_historica/versoes/4j1a7c9e3b5d0f2e6a8c"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = [
        ROOT / "dados/bruto/capag_historica/originais/catalogo_recursos.csv",
        ROOT / "dados/analitico/fiscal_capag/versoes/04ecd89636b8fd9832d7/capag_municipios_pb.parquet",
        ROOT / "dados/analitico/benchmark_ampliado/versoes/4c5e7a1b3d9f0c2e6a8b/instrumentos_maduros.parquet",
        ROOT / "dados/analitico/integracao_multibase/versoes/4g1c7e9a2b5d0f3e6a8c/matriz_candidata.parquet",
        ROOT / "dados/analitico/pacote_final_modelagem_e06/versoes/4h1a7c9e3b5d0f2e6a8c/manifesto.json",
        ROOT / "data/reference/tse_eleitoral/esquemas_tse.json",
        ROOT / "data/reference/tse_eleitoral/evidencias_posse.csv",
        ROOT / "data/reference/tse_eleitoral/situacao_totalizacao.json",
    ]
    hashes = [{"path": str(p.relative_to(ROOT)), "exists": p.exists(), "sha256": sha256(p) if p.exists() else ""} for p in files]
    pd.DataFrame(hashes).to_csv(OUT / "hashes_fontes.csv", index=False)

    catalog = pd.read_csv(files[0])
    evidence = catalog[["resource_id", "nome_recurso", "formato", "url", "sha256_original", "criado_no_ckan", "atualizado_no_ckan", "grupo_recurso"]].copy()
    evidence["valid_time_basis"] = "ano_base declarado no recurso/catalogação CAPAG"
    evidence["availability_time"] = evidence["criado_no_ckan"]
    evidence["evidencia_data"] = "catalog_created"
    evidence["evidencia_temporal"] = "indeterminado"
    evidence["observacao"] = "created CKAN preservado como metadado de catálogo; não prova primeira disponibilidade histórica"
    evidence.to_csv(OUT / "capag_evidencia.csv", index=False, encoding="utf-8")

    capag = pd.read_parquet(files[1])
    capag["evidencia_temporal"] = "indeterminado"
    instruments = pd.read_parquet(files[2], columns=["nr_convenio", "codigo_ibge", "data_assinatura"])
    asof = selecionar_capag_asof(capag, assinaturas=instruments)
    asof.to_parquet(OUT / "capag_asof_poc.parquet", index=False)

    pendencias = pd.DataFrame([
        {"fonte": "CAPAG", "status": "parcialmente_recuperada", "cobertura_local": f"{len(capag)} linhas / {capag['resource_id'].nunique()} recursos", "limite": "metadados CKAN não comprovam primeira disponibilidade; POC as-of conservadora vazia", "proximo_passo": "obter evidência arquivada/publicação datada ou histórico de arquivos"},
        {"fonte": "TSE", "status": "bloqueada_localmente", "cobertura_local": "3 artefatos de esquema/posse/totalização; sem resultados municipais completos", "limite": "não materializar dados pessoais nem inferir resultado", "proximo_passo": "coletar datasets oficiais 2004/2008/2012/2016/2020 com hashes e datas"},
        {"fonte": "Transferegov", "status": "parcialmente_recuperada", "cobertura_local": "históricos e matriz 4G existentes", "limite": "valor_global_assinatura ainda precisa de prova de série histórica original", "proximo_passo": "rastrear atributo nos downloads/alterações oficiais"},
        {"fonte": "PNCP", "status": "bloqueada_localmente", "cobertura_local": "nenhuma base PNCP persistida encontrada", "limite": "endpoint histórico precisa de POC oficial e evidência de conteúdo", "proximo_passo": "testar histórico de compras/contratos com identificadores públicos"},
        {"fonte": "SICONFI", "status": "parcialmente_recuperada", "cobertura_local": "extratos de entrega auditados; valores históricos não comprovados", "limite": "metadado de entrega não equivale ao valor publicado point-in-time", "proximo_passo": "recuperar snapshots/arquivos oficiais por ano-base"},
    ])
    pendencias.to_csv(OUT / "fontes_pendencias.csv", index=False, encoding="utf-8")
    manifest = {"etapa": "4J", "version": OUT.name, "training_executed": False, "e06_modified": False, "source_hashes": hashes, "capag_rows": len(capag), "capag_asof_rows": len(asof)}
    (OUT / "manifesto_inventario.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

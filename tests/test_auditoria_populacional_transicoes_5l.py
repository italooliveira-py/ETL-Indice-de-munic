from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dados" / "analitico" / "auditoria_populacional_transicoes_5l" / "versoes" / "5l1a9e3b7d5f0c2e6a8b"


def test_required_5l_artifacts_exist() -> None:
    required = {
        "matriz_populacional_5l.csv", "cobertura_historico_por_ano.csv", "cobertura_historico_por_modalidade.csv",
        "cobertura_historico_por_municipio.csv", "cobertura_historico_por_particao.csv",
        "catalogo_estados_observados.csv", "catalogo_pares_transicoes.csv", "dicionario_semantico_estados.csv",
        "evidencias_documentais_semantica.csv", "event_log_populacional.parquet", "transicoes_observadas.parquet",
        "auditoria_duracoes.csv", "classificacao_qualidade_trajetorias.csv", "auditoria_timestamps.csv", "auditoria_pit.csv",
        "eventos_financeiros_populacionais.parquet", "reconciliacao_financeira.csv", "auditoria_cobertura_financeira.csv",
        "classificacao_acompanhamento.csv", "cronogramas_populacionais.parquet", "auditoria_versoes_cronograma.csv",
        "classificacao_cronogramas.csv", "matriz_viabilidade_alvos.csv", "RELATORIO_ETAPA5L_AUDITORIA_POPULACIONAL.md",
        "PARECER_DECISAO_CIENTIFICA_POS_5L.md", "CHECKPOINT_CONTINUIDADE_ETAPA5L.md", "README.md", "manifesto.json", "checksums.sha256",
    }
    assert PACKAGE.exists()
    assert required.issubset({p.name for p in PACKAGE.iterdir()})


def test_population_and_scientific_contract() -> None:
    manifest = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
    assert manifest["population_total"] == 5601
    assert manifest["e06_mature"] == 5359
    assert manifest["cohort_2024"] == 242
    assert manifest["training"] is False
    assert manifest["predictive_metrics"] is False
    assert manifest["git_operations"] is False
    assert manifest["previous_packages_modified"] is False


def test_checksums_are_valid() -> None:
    for line in (PACKAGE / "checksums.sha256").read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        assert hashlib.sha256((PACKAGE / relative).read_bytes()).hexdigest() == digest

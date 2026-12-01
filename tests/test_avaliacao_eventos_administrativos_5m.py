from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dados" / "analitico" / "avaliacao_eventos_administrativos_5m" / "versoes" / "5m1a9e3b7d5f0c2e6a8b"


def test_required_5m_artifacts_exist() -> None:
    required = {
        "inventario_29_estados.csv", "classificacao_fases_administrativas.csv", "dicionario_semantico_validado.csv", "evidencias_documentais.csv",
        "auditoria_marcos_inicio_proposta.csv", "auditoria_marcos_celebracao.csv", "diagnostico_intervalos_proposta_celebracao.csv", "parecer_alvo_A.md",
        "candidatos_estados_alvo_B.csv", "auditoria_primeira_ocorrencia_estados.csv", "auditoria_acompanhamento_alvo_B.csv", "parecer_alvo_B.md",
        "matriz_comparacao_alvos.csv", "matriz_requisitos_pit.csv", "matriz_riscos_vazamento.csv", "especificacao_baselines_futuros.md",
        "RELATORIO_ETAPA5M_AVALIACAO_EVENTOS.md", "PARECER_CIENTIFICO_POS_5M.md", "CHECKPOINT_CONTINUIDADE_ETAPA5M.md", "README.md", "manifesto.json", "checksums.sha256",
    }
    assert PACKAGE.exists()
    assert required.issubset({p.name for p in PACKAGE.iterdir()})


def test_population_and_no_training_contract() -> None:
    manifest = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
    assert manifest["population_total"] == 5601
    assert manifest["municipalities"] == 223
    assert manifest["state_count"] == 29
    assert manifest["training"] is False
    assert manifest["predictive_metrics"] is False
    assert manifest["new_downloads"] is False
    assert manifest["git_operations"] is False
    assert manifest["previous_packages_modified"] is False


def test_checksums_are_valid() -> None:
    for line in (PACKAGE / "checksums.sha256").read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        assert hashlib.sha256((PACKAGE / relative).read_bytes()).hexdigest() == digest

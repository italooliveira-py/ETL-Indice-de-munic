from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dados" / "analitico" / "decisao_viabilidade_em_execucao_5o" / "versoes" / "5o1a9e3b7d5f0c2e6a8b"


def test_required_5o_artifacts_exist() -> None:
    required = {
        "auditoria_895_casos.csv", "classificacao_estados_terminais.csv", "matriz_evidencias_acompanhamento.csv", "diagnostico_horizontes.csv", "auditoria_H0_minima.csv", "cobertura_por_particao.csv",
        "MATRIZ_GATES_5O.csv", "PARECER_DECISAO_GO_NO_GO.md", "ESPECIFICACAO_EXPERIMENTO_SE_VIAVEL.md", "CHECKPOINT_ETAPA5O.md", "README.md", "manifesto.json", "checksums.sha256",
    }
    assert PACKAGE.exists()
    assert required.issubset({p.name for p in PACKAGE.iterdir()})


def test_decision_and_no_training_contract() -> None:
    manifest = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
    assert manifest["population_total"] == 5601
    assert manifest["no_event_instruments"] == 895
    assert manifest["decision"] in {"GO", "GO RESTRITO", "NO-GO"}
    assert manifest["decision"] == "NO-GO"
    assert manifest["training"] is False
    assert manifest["predictive_metrics"] is False
    assert manifest["git_operations"] is False
    assert manifest["previous_packages_modified"] is False


def test_checksums_are_valid() -> None:
    for line in (PACKAGE / "checksums.sha256").read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        assert hashlib.sha256((PACKAGE / relative).read_bytes()).hexdigest() == digest

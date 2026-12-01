from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dados" / "analitico" / "validacao_temporal_em_execucao_5n" / "versoes" / "5n1a9e3b7d5f0c2e6a8b"


def test_required_5n_artifacts_exist() -> None:
    required = {
        "auditoria_554_datas_assinatura.csv", "classificacao_divergencias_datas.csv", "auditoria_primeira_entrada_execucao.csv", "auditoria_duracoes_execucao.csv",
        "auditoria_895_sem_evento.csv", "catalogo_eventos_concorrentes.csv", "auditoria_cobertura_historica.csv", "classificacao_acompanhamento.csv",
        "contrato_variaveis_H0.csv", "matriz_elegibilidade_pit.csv", "matriz_riscos_vazamento.csv",
        "cobertura_por_particao.csv", "diagnostico_horizontes.csv", "matriz_gates_5n.csv", "especificacao_experimento_futuro.md",
        "RELATORIO_ETAPA5N_VALIDACAO_TEMPORAL.md", "PARECER_CIENTIFICO_POS_5N.md", "CHECKPOINT_CONTINUIDADE_ETAPA5N.md", "README.md", "manifesto.json", "checksums.sha256",
    }
    assert PACKAGE.exists()
    assert required.issubset({p.name for p in PACKAGE.iterdir()})


def test_population_and_no_training_contract() -> None:
    manifest = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
    assert manifest["population_total"] == 5601
    assert manifest["municipalities"] == 223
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

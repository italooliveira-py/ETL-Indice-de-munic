from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dados" / "analitico" / "vinculacao_historicos_5j" / "versoes" / "5j1a9e3b7d5f0c2e6a8b"


def read_csv(name: str) -> list[dict[str, str]]:
    with (PACKAGE / name).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_required_artifacts_and_checksums() -> None:
    required = {
        "inventario_identificadores.csv", "dicionario_chaves_modulos.csv", "grafo_vinculos.csv",
        "relacoes_comprovadas.csv", "relacoes_candidatas.csv", "relacoes_rejeitadas.csv",
        "auditoria_cardinalidade.csv", "catalogo_rotas_historicas.csv", "auditoria_openapi.csv",
        "diagnostico_compatibilidade_modulos.csv", "log_consultas.csv", "manifesto_fontes.json",
        "amostra_piloto.csv", "resultado_vinculacao_piloto.csv", "evidencias_piloto.csv",
        "parecer_gate_ampliacao.md", "eventos_administrativos_validados.csv",
        "eventos_financeiros_vinculados.csv", "catalogo_estados.csv", "transicoes_positivas_observadas.csv",
        "auditoria_timestamps.csv", "auditoria_qualidade_event_log.csv", "auditoria_cobertura_financeira.csv",
        "instrumentos_sem_evento.csv", "evidencias_censura.csv", "PACOTE_DELEGACAO_EQUIPE_5J.md",
        "MATRIZ_EVIDENCIAS_EQUIPE_5J.csv", "RELATORIO_ETAPA5J_VINCULACAO_HISTORICOS.md",
        "PARECER_VIABILIDADE_POS_5J.md", "PLANO_PROXIMA_ETAPA.md",
        "CHECKPOINT_CONTINUIDADE_ETL_INDICE_MUNICIPAL_ETAPA5J.md", "README.md", "manifesto.json", "checksums.sha256",
    }
    assert required.issubset({p.name for p in PACKAGE.iterdir()})
    for line in (PACKAGE / "checksums.sha256").read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        assert sha256(PACKAGE / relative) == digest


def test_pilot_and_gate_contracts() -> None:
    manifest = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
    assert manifest["pilot_instruments"] == 20
    assert manifest["new_directed_queries"] == 15
    assert manifest["partnership_records_recovered"] == 0
    assert manifest["historical_admin_events_validated"] == 0
    assert manifest["valid_censoring"] == 0
    assert manifest["gates"] == {"J1": "C", "J2": "C", "J3": "C", "J4": {"A": "V2", "B": "V2", "C": "V3", "D": "V3", "E": "V3"}}
    pilot = read_csv("resultado_vinculacao_piloto.csv")
    counts = {row["pilot_result"]: sum(1 for item in pilot if item["pilot_result"] == row["pilot_result"]) for row in pilot}
    assert counts == {"P-D": 5, "P-C": 15}
    assert len(read_csv("eventos_administrativos_validados.csv")) == 0
    assert len(read_csv("transicoes_positivas_observadas.csv")) == 0
    assert len(read_csv("eventos_financeiros_vinculados.csv")) == 202


def test_directed_log_and_no_mass_collection() -> None:
    manifest = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
    source_manifest = json.loads((PACKAGE / "manifesto_fontes.json").read_text(encoding="utf-8"))
    assert manifest["mass_collection"] is False
    assert source_manifest["new_query_count"] == 15
    logs = read_csv("log_consultas.csv")
    assert len(logs) == 20
    assert sum(row["status"] != "skipped_no_id_proposta" for row in logs) == 15
    assert all(row["http_code"] == "200" for row in logs if row["status"] != "skipped_no_id_proposta")
    assert all(row["records_returned"] == "0" for row in logs if row["status"] != "skipped_no_id_proposta")

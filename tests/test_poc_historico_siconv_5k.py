from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dados" / "analitico" / "poc_historico_siconv_5k" / "versoes" / "5k1a9e3b7d5f0c2e6a8b"


def rows(name: str) -> list[dict[str, str]]:
    with (PACKAGE / name).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def test_poc_package_contract_exists() -> None:
    required = {
        "RELATORIO_ETAPA5K_POC_HISTORICO_SICONV.md",
        "INVENTARIO_FONTES_E_ACESSOS.csv",
        "RESULTADO_PILOTO_20_INSTRUMENTOS.csv",
        "AUDITORIA_TRANSICOES.csv",
        "AUDITORIA_DESEMBOLSOS_E_CENSURA.csv",
        "AUDITORIA_CRONOGRAMAS.csv",
        "PARECER_DECISAO_CIENTIFICA_POS_5K.md",
        "CHECKPOINT_CONTINUIDADE_ETAPA5K.md",
        "manifesto.json",
        "checksums.sha256",
    }
    assert PACKAGE.exists()
    assert required.issubset({p.name for p in PACKAGE.iterdir()})


def test_pilot_preserves_twenty_instruments_and_no_predictive_work() -> None:
    manifest = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
    assert manifest["pilot_instruments"] == 20
    assert manifest["training"] is False
    assert manifest["predictive_metrics"] is False
    assert manifest["git_operations"] is False
    assert len(rows("RESULTADO_PILOTO_20_INSTRUMENTOS.csv")) == 20


def test_checksums_are_valid() -> None:
    for line in (PACKAGE / "checksums.sha256").read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        assert hashlib.sha256((PACKAGE / relative).read_bytes()).hexdigest() == digest


def test_historical_poc_has_real_pilot_coverage_and_preserves_uncertainty() -> None:
    manifest = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
    assert manifest["history_rows_read"] > 0
    assert manifest["history_instruments_found"] == 20
    assert manifest["history_multi_dated"] == 20
    assert manifest["history_transitions"] == 329
    assert manifest["official_financial_pilot_rows"] == 26
    assert manifest["valid_censoring"] == 0
    assert manifest["schedule_pilot_rows"] == 115
    assert manifest["valid_schedule_comparisons"] == 0
    assert manifest["transition_rows_emitted"] == 406
    pilot = rows("RESULTADO_PILOTO_20_INSTRUMENTOS.csv")
    assert all(row["historical_resource_found"] == "True" for row in pilot)
    assert all(row["valid_dates"] != "0" for row in pilot)

import pandas as pd

from scripts.reconciliar_emendas_5b1 import (
    classify_relation_strict,
    is_temporally_eligible,
    reconcile_period_status,
)


def test_year_outside_manifest_is_flagged():
    assert reconcile_period_status(2025, (2020, 2024)) == "fora_do_periodo_declarado"


def test_beneficiary_only_is_not_application_r1():
    assert classify_relation_strict({"codigo_ibge_beneficiario": "2500106", "codigo_ibge_executor": None, "quantidade_instrumentos": 0}) == "R4"


def test_future_event_is_not_temporally_eligible():
    assert not is_temporally_eligible(pd.Timestamp("2020-02-01"), pd.Timestamp("2020-01-01"), False)


def test_missing_availability_is_not_temporally_eligible():
    assert not is_temporally_eligible(pd.NaT, pd.Timestamp("2020-01-01"), True)

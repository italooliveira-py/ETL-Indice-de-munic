from scripts.revisar_temporal_5d1 import (
    classify_d_reason,
    experiment_category,
    reconcile_fiscal_counts,
)


def test_missing_historical_proof_is_not_future_evidence():
    assert classify_d_reason(
        future_event_proven=False,
        provenance_sufficient=False,
        contradiction=False,
    ) == "D-SEM-PROVA"


def test_fiscal_union_identity_is_checked_on_same_population():
    result = reconcile_fiscal_counts(capag=720, siconfi=1574, intersection=718)
    assert result["union"] == 1576
    assert result["identity_holds"] is True


def test_siconfi_is_sensitivity_category_not_main_protocol():
    assert experiment_category("sensitivity_non_pit") == "C"

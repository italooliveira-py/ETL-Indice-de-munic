from scripts.integrar_multibase_5c import (
    CAPAG_COLS,
    SICONFI_COLS,
    TSE_COLS,
    contract_predictors,
    validate_population,
)


def test_contract_columns_exclude_emendas():
    for contract in ["M0", "M1", "M2", "M3", "M4", "M5", "M6", "M7"]:
        assert not any("emenda" in col.lower() for col in contract_predictors(contract))


def test_fiscal_columns_are_preserved():
    assert contract_predictors("M2") == CAPAG_COLS
    assert contract_predictors("M3") == SICONFI_COLS
    assert set(contract_predictors("M4")) == set(CAPAG_COLS + SICONFI_COLS)


def test_tse_columns_are_explicit():
    assert len(TSE_COLS) == 14
    assert "tse_nivel_evidencia" not in TSE_COLS


def test_population_validation_rejects_duplicate_ids():
    import pandas as pd

    frame = pd.DataFrame({"nr_convenio": [1, 1], "split": ["train", "train"], "y_1_sem_desembolso_365": [True, True]})
    assert validate_population(frame)["ids_unicos"] is False

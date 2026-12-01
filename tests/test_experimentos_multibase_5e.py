from scripts.executar_experimentos_5e import (
    eligible_features,
    experiment_category,
    metric_value,
    paired_delta,
)


def test_brier_delta_uses_lower_is_better_direction():
    assert abs(paired_delta("brier", complementary=0.20, baseline=0.25) - 0.05) < 1e-12


def test_metadata_and_target_are_not_predictors():
    columns = ["ano_origem", "nr_convenio", "codigo_ibge", "split", "y_1_sem_desembolso_365", "modalidade"]
    assert eligible_features(columns) == ["ano_origem", "modalidade"]


def test_siconfi_is_separate_sensitivity_category():
    assert experiment_category("S-E1") == "sensitivity_non_pit"

from scripts.auditar_estatistica_5d import (
    classify_coverage,
    classify_decision,
    label_maturity_status,
)


def test_structural_coverage_is_distinct_from_complementary():
    assert classify_coverage(3711, 0, 0) == "estrutural_sem_complementar"
    assert classify_coverage(3711, 1574, 273) == "complementar_parcial_casos_completos"


def test_d_temporal_predictor_is_not_apt():
    assert classify_decision("D", 1574, 3711) == "EXPLORATORIO"


def test_label_maturity_requires_observable_cutoff():
    assert label_maturity_status(
        logical_mature=True,
        historical_availability_proved=False,
    ) == "nao_verificavel_historicamente"

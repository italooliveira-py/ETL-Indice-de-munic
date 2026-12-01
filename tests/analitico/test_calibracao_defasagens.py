import pandas as pd

from etl_municipal.analitico.calibracao_defasagens import (
    calcular_metricas_proxy,
    estimar_disponibilidade,
)


def test_regra_proxy_respeita_data_de_previsao_e_mantem_nivel_c():
    out = estimar_disponibilidade(
        fonte="siconfi",
        variavel="rreo",
        periodo_referencia_fim="2020-06-30",
        regra={"tipo": "lag_dias", "dias": 45, "id": "siconfi.p45"},
        data_previsao="2020-08-01",
        nivel_evidencia="C",
    )
    assert out["data_disponibilidade_estimada"] == pd.Timestamp("2020-08-14")
    assert out["nivel_evidencia"] == "C"
    assert out["elegivel_presumida"] is False


def test_data_observada_posterior_a_previsao_e_d():
    out = estimar_disponibilidade(
        fonte="capag",
        variavel="classificacao",
        periodo_referencia_fim="2021-12-31",
        regra={"tipo": "observada", "id": "capag.observada"},
        data_observada="2022-03-01",
        data_previsao="2022-02-01",
        nivel_evidencia="A",
    )
    assert out["nivel_evidencia"] == "D"
    assert out["elegivel_presumida"] is False


def test_metricas_nao_chamam_data_proxy_de_validada_sem_observacao():
    frame = pd.DataFrame(
        {
            "data_estimada": ["2020-01-01", "2020-03-01"],
            "data_observada": [None, "2020-02-15"],
        }
    )
    out = calcular_metricas_proxy(frame, data_estimada="data_estimada", data_observada="data_observada")
    assert out["observacoes_comparaveis"] == 1
    assert out["validacao"] == "parcial"

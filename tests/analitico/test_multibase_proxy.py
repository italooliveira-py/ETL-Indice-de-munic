import pandas as pd

from etl_municipal.analitico.multibase_proxy import (
    classificar_elegibilidade,
    selecionar_municipio_ano_asof,
)


def test_proxy_com_valor_anterior_a_assinatura_e_classificada_c():
    out = classificar_elegibilidade(
        data_disponibilidade="2020-06-30",
        data_assinatura="2020-08-01",
        valor_presente=True,
        evidencia="proxy_calibrada",
    )
    assert out["nivel_evidencia"] == "C"
    assert out["elegivel"] is True


def test_valor_posterior_ou_ausente_nao_entra_na_selecao():
    obs = pd.DataFrame(
        {
            "codigo_ibge": ["2500001", "2500001"],
            "periodo_referencia_fim": ["2019-12-31", "2020-12-31"],
            "data_disponibilidade_estimada": ["2020-02-01", "2021-02-01"],
            "valor": [10.0, 20.0],
            "nivel_evidencia": ["C", "C"],
        }
    )
    inst = pd.DataFrame(
        {
            "nr_convenio": ["i1"],
            "codigo_ibge": ["2500001"],
            "data_assinatura": ["2020-06-01"],
        }
    )
    out = selecionar_municipio_ano_asof(obs, inst, value_cols=["valor"])
    assert out.loc[0, "valor"] == 10.0
    assert out.loc[0, "nivel_evidencia"] == "C"
    assert len(out) == 1

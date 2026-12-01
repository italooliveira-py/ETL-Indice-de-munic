import pandas as pd

from etl_municipal.analitico.recuperacao_historica import (
    classificar_evidencia_temporal,
    selecionar_capag_asof,
)


def test_timestamp_de_catalogo_sem_prova_e_classificado_como_indeterminado():
    row = {
        "ano_base": 2019,
        "ano_publicacao": 2020,
        "data_disponibilidade": "2018-03-10",
        "evidencia_data": "catalog_created",
        "descricao_oficial": "CAPAG ano base 2019",
    }
    assert classificar_evidencia_temporal(row) == "indeterminado"


def test_selecao_asof_exclui_publicacao_posterior_e_preserva_proveniencia():
    frame = pd.DataFrame(
        {
            "codigo_ibge": ["2500001", "2500001"],
            "ano_base": [2019, 2019],
            "data_disponibilidade": ["2019-06-01", "2021-06-01"],
            "evidencia_temporal": ["comprovada", "comprovada"],
            "resource_id": ["r2019", "r2021"],
            "capag_classificacao": ["B", "A"],
        }
    )
    out = selecionar_capag_asof(
        frame,
        assinaturas=pd.DataFrame(
            {
                "nr_convenio": ["i1"],
                "codigo_ibge": ["2500001"],
                "data_assinatura": ["2020-01-01"],
            }
        ),
    )
    assert out.loc[0, "resource_id"] == "r2019"
    assert out.loc[0, "capag_classificacao"] == "B"

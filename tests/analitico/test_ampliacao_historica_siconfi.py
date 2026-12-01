import pandas as pd
import pytest

from etl_municipal.analitico.ampliacao_historica_siconfi import (
    build_experimental_matrix,
    normalize_dca_items,
    select_asof_observations,
)


def payload():
    return {"items": [
        {"exercicio": 2018, "cod_ibge": 2500106, "anexo": "DCA-Anexo I-C", "cod_conta": "RO1.0.0.0.00.0.0", "coluna": "Receitas Brutas Realizadas", "valor": 10},
        {"exercicio": 2018, "cod_ibge": 2500106, "anexo": "DCA-Anexo I-D", "cod_conta": "DO3.0.00.00.00.00", "coluna": "Despesas Liquidadas", "valor": 8},
        {"exercicio": 2018, "cod_ibge": 2500106, "anexo": "DCA-Anexo I-D", "cod_conta": "DO3.0.00.00.00.00", "coluna": "Restos a Pagar Processados", "valor": 2},
        {"exercicio": 2018, "cod_ibge": 2500106, "anexo": "DCA-Anexo I-D", "cod_conta": "DO3.0.00.00.00.00", "coluna": "Restos a Pagar N.o Processados", "valor": 3},
        {"exercicio": 2018, "cod_ibge": 2500106, "anexo": "DCA-Anexo I-AB", "cod_conta": "P1.1.1.0.0.00.00", "coluna": "31/12/2018", "valor": 4},
    ]}


def test_keeps_payable_types_separate():
    result, _ = normalize_dca_items(payload())
    assert result.loc[0, "restos_pagar_processados_inscritos"] == 2
    assert result.loc[0, "restos_pagar_nao_processados_inscritos"] == 3


def test_asof_never_uses_future_observation():
    observations, _ = normalize_dca_items(payload())
    instruments = pd.DataFrame({"nr_convenio": ["x"], "codigo_ibge": ["2500106"], "data_assinatura": ["2019-02-01"]})
    selected = select_asof_observations(observations, instruments, scenario_days=120)
    assert selected.empty


def test_missing_values_remain_null_and_cardinality_is_preserved():
    observations, _ = normalize_dca_items(payload())
    instruments = pd.DataFrame({"nr_convenio": ["x"], "codigo_ibge": ["2500106"], "data_assinatura": ["2020-06-01"]})
    selected = select_asof_observations(observations, instruments, scenario_days=120)
    e06 = pd.DataFrame({"nr_convenio": ["x", "y"], "codigo_ibge": ["2500106", "2500205"], "split": ["train", "train"], "y_1_sem_desembolso_365": [True, False]})
    matrix = build_experimental_matrix(e06, selected, scenario="S1")
    assert len(matrix) == 2
    assert pd.isna(matrix.loc[1, "receita_corrente_bruta_realizada"])

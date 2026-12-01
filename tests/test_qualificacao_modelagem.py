import unittest

import pandas as pd

from src.etl_municipal.analitico.qualificacao_modelagem import (
    build_exploratory_matrix,
    build_strict_matrix,
    classify_columns,
    validate_temporal_contract,
)


class QualificacaoModelagemTest(unittest.TestCase):
    def test_classifica_alvo_e_historico_sem_promover_fiscal(self):
        result = classify_columns(pd.DataFrame({
            "ano_origem": [2020],
            "historico_atrasados": [1],
            "y_1_sem_desembolso_365": [True],
            "data_observacao_desfecho": [pd.Timestamp("2022-01-01")],
            "capag_classificacao": ["C"],
        }))
        self.assertEqual(result.loc[result.variavel.eq("historico_atrasados"), "classe"].iloc[0], "A")
        self.assertEqual(result.loc[result.variavel.eq("y_1_sem_desembolso_365"), "classe"].iloc[0], "C")
        self.assertEqual(result.loc[result.variavel.eq("capag_classificacao"), "classe"].iloc[0], "B")

    def test_temporal_contract_rejeita_rotulo_nulo_e_sobreposicao(self):
        frame = pd.DataFrame({
            "nr_convenio": ["a", "b"],
            "data_previsao": pd.to_datetime(["2019-01-01", "2021-01-01"]),
            "data_observacao_desfecho": pd.to_datetime(["2020-01-01", "2022-01-01"]),
            "instrumento_censurado": [False, False],
            "y_1_sem_desembolso_365": [True, False],
        })
        self.assertTrue(validate_temporal_contract(frame))

    def test_temporal_contract_aceita_particao_madura_sem_coluna_de_censura(self):
        frame = pd.DataFrame({
            "nr_convenio": ["a"],
            "data_previsao": pd.to_datetime(["2019-01-01"]),
            "data_observacao_desfecho": pd.to_datetime(["2020-01-01"]),
            "y_1_sem_desembolso_365": [True],
        })
        self.assertTrue(validate_temporal_contract(frame))

    def test_temporal_contract_aceita_hand_off_sem_data_de_observacao(self):
        frame = pd.DataFrame({
            "nr_convenio": ["a"],
            "data_previsao": pd.to_datetime(["2019-01-01"]),
            "y_1_sem_desembolso_365": [True],
        })
        self.assertTrue(validate_temporal_contract(frame))

    def test_matriz_estrita_exclui_campos_futuros_e_exploratoria_marca_capag(self):
        source = pd.DataFrame({
            "nr_convenio": ["a"], "codigo_ibge": [2500106], "ano_origem": [2019],
            "historico_atrasados": [0], "y_1_sem_desembolso_365": [True],
            "data_observacao_desfecho": pd.to_datetime(["2020-01-01"]),
            "instrumento_censurado": [False], "capag_classificacao": ["C"],
        })
        strict = build_strict_matrix(source)
        exploratory = build_exploratory_matrix(source)
        self.assertNotIn("y_1_sem_desembolso_365", strict.columns)
        self.assertNotIn("data_observacao_desfecho", strict.columns)
        self.assertIn("capag_classificacao", exploratory.columns)
        self.assertEqual(exploratory.attrs["status_capag"], "B_restrita")


if __name__ == "__main__":
    unittest.main()

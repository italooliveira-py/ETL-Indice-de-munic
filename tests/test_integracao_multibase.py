import unittest

import pandas as pd

from src.etl_municipal.analitico.integracao_multibase import (
    build_candidate_matrix,
    validate_left_join,
)


class IntegracaoMultibaseTest(unittest.TestCase):
    def test_left_join_preserva_instrumentos_sem_multiplicar_linhas(self):
        base = pd.DataFrame({"nr_convenio": ["a", "b"], "codigo_ibge": [1, 2], "y_1_sem_desembolso_365": [True, False]})
        extra = pd.DataFrame({"nr_convenio": ["a"], "valor_global_assinatura": [10.0]})
        result = build_candidate_matrix(base, extra)
        self.assertTrue(validate_left_join(base, result))
        self.assertEqual(len(result), 2)
        self.assertTrue(pd.isna(result.loc[result.nr_convenio.eq("b"), "valor_global_assinatura"]).all())

    def test_target_and_dados_futuros_nao_sao_preditores(self):
        base = pd.DataFrame({"nr_convenio": ["a"], "y_1_sem_desembolso_365": [True], "data_observacao_desfecho": ["2020-01-01"]})
        result = build_candidate_matrix(base, pd.DataFrame({"nr_convenio": ["a"], "valor_global_assinatura": [10.0]}))
        self.assertNotIn("y_1_sem_desembolso_365", result.attrs["predictor_columns"])
        self.assertNotIn("data_observacao_desfecho", result.attrs["predictor_columns"])


if __name__ == "__main__":
    unittest.main()

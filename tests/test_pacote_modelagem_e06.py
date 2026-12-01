import unittest

import pandas as pd

from src.etl_municipal.analitico.pacote_modelagem_e06 import (
    build_feature_eligibility,
    validate_package_frames,
)


class PacoteModelagemE06Test(unittest.TestCase):
    def test_particoes_sao_unicas_e_sem_censurados(self):
        train = pd.DataFrame({"nr_convenio": ["a"], "y_1_sem_desembolso_365": [True], "split": ["train"]})
        validation = pd.DataFrame({"nr_convenio": ["b"], "y_1_sem_desembolso_365": [False], "split": ["validation"]})
        test = pd.DataFrame({"nr_convenio": ["c"], "y_1_sem_desembolso_365": [True], "split": ["test"]})
        self.assertTrue(validate_package_frames(train, validation, test))

    def test_dicionario_marca_variaveis_futuras_fora_da_matriz_principal(self):
        result = build_feature_eligibility()
        self.assertEqual(result.loc[result.variavel.eq("y_1_sem_desembolso_365"), "elegibilidade"].iloc[0], "C")
        self.assertEqual(result.loc[result.variavel.eq("historico_atrasados"), "elegibilidade"].iloc[0], "A")
        self.assertEqual(result.loc[result.variavel.eq("capag_classificacao"), "elegibilidade"].iloc[0], "A_restrita")


if __name__ == "__main__":
    unittest.main()

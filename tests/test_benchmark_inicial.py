import unittest

import pandas as pd

from src.etl_municipal.analitico.benchmark_inicial import (
    build_temporal_partitions,
    forbidden_predictors,
    prevalence_predictor,
)


class BenchmarkInicialTest(unittest.TestCase):
    def test_particoes_temporais_nao_se_sobrepoem(self):
        frame = pd.DataFrame({"nr_convenio": ["a", "b", "c"], "ano_origem": [2017, 2018, 2019], "y": [0, 1, 0]})
        parts = build_temporal_partitions(frame, train_years=[2017], validation_years=[2018], test_years=[2019])
        self.assertEqual(set(parts["train"]["nr_convenio"]), {"a"})
        self.assertEqual(set(parts["validation"]["nr_convenio"]), {"b"})
        self.assertEqual(set(parts["test"]["nr_convenio"]), {"c"})

    def test_variaveis_proibidas_ficam_fora(self):
        cols = ["modalidade", "historico_atrasados", "y_1_sem_desembolso_365", "data_maturidade_365", "instrumento_maduro"]
        self.assertEqual(forbidden_predictors(cols), {"y_1_sem_desembolso_365", "data_maturidade_365", "instrumento_maduro"})

    def test_referencia_de_prevalencia_tem_probabilidade_constante(self):
        train = pd.Series([True, True, False], dtype="boolean")
        pred = prevalence_predictor(train, 2)
        self.assertEqual(pred.tolist(), [2 / 3, 2 / 3])


if __name__ == "__main__":
    unittest.main()

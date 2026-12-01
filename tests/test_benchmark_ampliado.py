import unittest

import pandas as pd

from src.etl_municipal.analitico.benchmark_ampliado import (
    assign_temporal_split,
    select_last_observation_snapshot,
)


class BenchmarkAmpliadoTest(unittest.TestCase):
    def test_seleciona_ultimo_snapshot_sem_mudar_origem(self):
        frame = pd.DataFrame({
            "nr_convenio": ["x", "x"], "data_assinatura": pd.to_datetime(["2020-01-01"] * 2),
            "data_corte": pd.to_datetime(["2020-12-31", "2021-12-31"]), "desfecho_365": [pd.NA, True],
        })
        result = select_last_observation_snapshot(frame, pd.Timestamp("2021-12-31"))
        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0]["desfecho_365"], True)
        self.assertEqual(result.iloc[0]["data_assinatura"], pd.Timestamp("2020-01-01"))

    def test_snapshot_posterior_ao_limite_e_ignorado(self):
        frame = pd.DataFrame({"nr_convenio": ["x", "x"], "data_assinatura": pd.to_datetime(["2020-01-01"] * 2), "data_corte": pd.to_datetime(["2021-12-31", "2022-12-31"]), "desfecho_365": [True, False]})
        result = select_last_observation_snapshot(frame, pd.Timestamp("2021-12-31"))
        self.assertEqual(result.iloc[0]["desfecho_365"], True)

    def test_split_2024_censurado(self):
        frame = pd.DataFrame({"ano_origem": [2019, 2020, 2024], "instrumento_maduro": [True, True, False]})
        result = assign_temporal_split(frame)
        self.assertEqual(result["split"].tolist(), ["train", "validation", "censurado_fora_classificacao"])


if __name__ == "__main__":
    unittest.main()

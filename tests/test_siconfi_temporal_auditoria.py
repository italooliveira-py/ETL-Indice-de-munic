import unittest

import pandas as pd

from src.etl_municipal.analitico.siconfi_temporal_auditoria import (
    classify_siconfi_evidence,
    make_benchmark_matrices,
)


class SiconfiTemporalAuditoriaTest(unittest.TestCase):
    def test_declaracao_disponivel_antes_do_corte_e_nivel_b(self):
        extrato = pd.DataFrame({
            "cod_ibge": ["2500106", "2500106"], "exercicio": [2020, 2020],
            "entregavel": ["Balanço Anual (DCA)", "Relatório de Gestão Fiscal"],
            "periodo": [1, 3], "periodicidade": ["A", "Q"], "status_relatorio": ["HO", "RE"],
            "data_status": pd.to_datetime(["2021-04-01", "2021-02-01"]),
        })
        instruments = pd.DataFrame({"nr_convenio": ["x", "y"], "codigo_ibge": ["2500106", "2500106"], "data_previsao": pd.to_datetime(["2021-05-01", "2020-12-31"])})
        result = classify_siconfi_evidence(extrato, instruments)
        self.assertEqual(result.loc[result.nr_convenio.eq("x"), "nivel_siconfi"].iloc[0], "B")
        self.assertEqual(result.loc[result.nr_convenio.eq("y"), "nivel_siconfi"].iloc[0], "C")
        self.assertFalse(result["valor_historico_comprovado"].any())

    def test_matriz_m3_exige_nivel_a(self):
        base = pd.DataFrame({
            "nr_convenio": ["a", "b"], "codigo_ibge": ["2500106", "2500205"],
            "instrumento_maduro": [True, True], "elegivel_m0_m1": [True, True],
            "elegivel_capag_point_in_time": [True, False], "nivel_siconfi": ["B", "A"],
            "y_1_sem_desembolso_365": pd.array([True, False], dtype="boolean"),
        })
        matrices = make_benchmark_matrices(base)
        self.assertEqual(len(matrices["M0"]), 2)
        self.assertEqual(len(matrices["M2"]), 1)
        self.assertEqual(len(matrices["M3"]), 1)
        self.assertEqual(len(matrices["M4"]), 1)
        self.assertEqual(len(matrices["M5"]), 1)


if __name__ == "__main__":
    unittest.main()

import unittest

import pandas as pd

from src.etl_municipal.analitico.auditoria_benchmark import (
    audit_snapshot_cohorts,
    build_temporal_scenarios,
)


class AuditoriaBenchmarkTest(unittest.TestCase):
    def test_ultimo_snapshot_expande_coorte_sem_mudar_maturidade(self):
        raw = pd.DataFrame({
            "nr_convenio": ["x", "x", "y"], "data_assinatura": pd.to_datetime(["2020-01-01"] * 3),
            "data_corte": pd.to_datetime(["2020-12-31", "2021-12-31", "2020-12-31"]),
            "desfecho_365": pd.array([pd.NA, True, pd.NA], dtype="boolean"),
            "estado_maturidade": ["censurado_365_incompleto", "atrasado_apos_365", "censurado_365_incompleto"],
        })
        result = audit_snapshot_cohorts(raw)
        self.assertEqual(result.loc[result.ano_origem.eq(2020), "maduros_benchmark_4a"].iloc[0], 0)
        self.assertEqual(result.loc[result.ano_origem.eq(2020), "maduros_ultimo_snapshot"].iloc[0], 1)

    def test_cenarios_temporais_informam_classes(self):
        frame = pd.DataFrame({"ano_origem": [2018, 2019, 2020, 2021], "y_1_sem_desembolso_365": [True, False, True, False], "nr_convenio": list("abcd"), "codigo_ibge": [1, 1, 2, 2]})
        result = build_temporal_scenarios(frame, [{"nome": "s", "train": [2018], "validation": [2019], "test": [2020, 2021]}])
        self.assertEqual(result.loc[0, "n_train"], 1)
        self.assertEqual(result.loc[0, "n_test"], 2)
        self.assertEqual(result.loc[0, "y0_test"], 1)


if __name__ == "__main__":
    unittest.main()

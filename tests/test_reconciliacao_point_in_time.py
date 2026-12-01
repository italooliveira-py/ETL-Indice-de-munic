import unittest

import pandas as pd

from src.etl_municipal.analitico.reconciliacao_point_in_time import (
    build_prior_transferegov_history,
    classify_outcome,
    select_capag_for_instrument,
)


class ReconciliacaoPointInTimeTest(unittest.TestCase):
    def test_semantica_do_desfecho_e_censura(self):
        frame = pd.DataFrame({
            "estado_maturidade": ["no_prazo_365", "atrasado_apos_365", "censurado_365_incompleto"],
            "desfecho_365": pd.array([False, True, pd.NA], dtype="boolean"),
        })
        result = classify_outcome(frame)
        self.assertEqual(result["y_1_sem_desembolso_365"].tolist(), [False, True, pd.NA])
        self.assertEqual(result["instrumento_censurado"].tolist(), [False, False, True])

    def test_capag_nao_usa_publicacao_posterior_ao_corte(self):
        capag = pd.DataFrame({
            "codigo_ibge": ["2500106", "2500106"],
            "ano_base": [2019, 2020],
            "data_disponibilidade": pd.to_datetime(["2020-01-01", "2022-01-01"]),
            "data_publicacao": pd.to_datetime(["2020-01-01", "2022-01-01"]),
            "resource_id": ["old", "future"],
            "capag_classificacao": ["B", "A"],
        })
        result = select_capag_for_instrument(capag, "2500106", pd.Timestamp("2021-01-01"))
        self.assertEqual(result["resource_id"], "old")
        self.assertLessEqual(result["data_disponibilidade"], pd.Timestamp("2021-01-01"))

    def test_historico_exclui_eventos_do_mesmo_instrumento_e_futuros(self):
        instruments = pd.DataFrame({
            "nr_convenio": ["prior", "current", "future"],
            "codigo_ibge": ["2500106"] * 3,
            "data_assinatura": pd.to_datetime(["2018-01-01", "2020-01-01", "2019-01-01"]),
            "data_maturidade_365": pd.to_datetime(["2019-01-01", "2021-01-01", "2020-01-01"]),
            "estado_maturidade": ["atrasado_apos_365", "censurado_365_incompleto", "no_prazo_365"],
            "desfecho_365": pd.array([True, pd.NA, False], dtype="boolean"),
        })
        events = pd.DataFrame({
            "nr_convenio": ["prior", "current", "future"],
            "codigo_ibge": ["2500106"] * 3,
            "data_evento": pd.to_datetime(["2018-06-01", "2020-06-02", "2019-06-02"]),
            "valor": [10.0, 20.0, 30.0],
        })
        result = build_prior_transferegov_history(instruments, events, "2500106", pd.Timestamp("2020-01-01"), "current")
        self.assertEqual(result["instrumentos_maduros_anteriores"], 1)
        self.assertEqual(result["eventos_financeiros_anteriores"], 1)
        self.assertEqual(result["inclui_proprio_instrumento"], False)


if __name__ == "__main__":
    unittest.main()

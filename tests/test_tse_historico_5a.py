import unittest


class TseHistorico5ATests(unittest.TestCase):
    def test_future_election_is_excluded_for_signature(self):
        from scripts.auditar_tse_historico_5a import select_prior_election

        result = select_prior_election(signature_year=2018, election_years=[2016, 2020])
        self.assertEqual(result, 2016)

    def test_calendar_indicator_does_not_require_result_content(self):
        from scripts.auditar_tse_historico_5a import calendar_features

        features = calendar_features("2018-06-01")
        self.assertEqual(features["tse_ano_eleicao_municipal"], 2016)
        self.assertEqual(features["tse_janela_pre_eleitoral"], False)

    def test_no_result_is_not_converted_to_zero(self):
        from scripts.auditar_tse_historico_5a import safe_result_indicator

        self.assertIsNone(safe_result_indicator(None))


if __name__ == "__main__":
    unittest.main()

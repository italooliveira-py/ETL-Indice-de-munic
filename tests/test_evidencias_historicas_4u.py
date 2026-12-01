import unittest


class EvidenciasHistoricas4UTests(unittest.TestCase):
    def test_re_status_is_not_promoted_without_explicit_documentation(self):
        from scripts.auditar_evidencias_historicas_4u import classify_re_status

        self.assertEqual(classify_re_status("RE", documented_as_retification=False), "inconclusivo")

    def test_sample_reconciliation_reports_exact_key_overlap(self):
        from scripts.auditar_evidencias_historicas_4u import reconcile_sample

        result = reconcile_sample(
            sample_keys={("1", 2020, "DCA", 1, "A")},
            universe_keys={("1", 2020, "DCA", 1, "A"), ("2", 2020, "RGF", 1, "Q")},
        )
        self.assertEqual(result["sample_comparable"], 1)
        self.assertEqual(result["coincident"], 1)
        self.assertEqual(result["not_in_universe"], 0)

    def test_insufficient_history_closes_on_trail_c(self):
        from scripts.auditar_evidencias_historicas_4u import decide_trail

        self.assertEqual(decide_trail(first_dates=False, versioned_values=False), "C")


if __name__ == "__main__":
    unittest.main()

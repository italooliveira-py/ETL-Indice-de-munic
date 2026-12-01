import unittest


class AuditoriaTemporal4TTests(unittest.TestCase):
    def test_reconcile_completeness_uses_training_population(self):
        from scripts.auditar_temporal_4t import reconcile_completeness

        result = reconcile_completeness(
            [None, 1, None, 0],
            split="train",
            expected_total=4,
        )
        self.assertEqual(result["n_any"], 2)
        self.assertEqual(result["n_zero"], 2)
        self.assertEqual(result["n_all"], 0)

    def test_temporal_classification_does_not_promote_data_status(self):
        from scripts.auditar_temporal_4t import classify_temporal_evidence

        self.assertEqual(
            classify_temporal_evidence("data_status", "status do extrato; não comprovado"),
            "D",
        )

    def test_recalibration_requires_observed_first_homologation(self):
        from scripts.auditar_temporal_4t import recalibration_status

        self.assertEqual(recalibration_status(first_homologation_recovered=False), "not_supported")


if __name__ == "__main__":
    unittest.main()

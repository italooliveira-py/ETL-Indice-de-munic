import unittest


class PacoteFiscalExperimental4VTests(unittest.TestCase):
    def test_homologation_requires_technical_integrity_and_partial_temporal_status(self):
        from scripts.consolidar_pacote_fiscal_4v import homologation_decision

        self.assertEqual(homologation_decision(technical_integrity="aprovada", temporal_validity="parcial"), "homologado_condicionalmente")

    def test_contract_counts_preserve_the_three_training_scenarios(self):
        from scripts.consolidar_pacote_fiscal_4v import expected_training_counts

        self.assertEqual(expected_training_counts()["S1"], {"any": 1574, "five": 273, "joint": 718})
        self.assertEqual(expected_training_counts()["S3"], {"any": 1554, "five": 273, "joint": 718})

    def test_full_temporal_validity_cannot_be_claimed(self):
        from scripts.consolidar_pacote_fiscal_4v import temporal_status

        self.assertEqual(temporal_status(first_homologation=False, versioned_values=False), "parcial")


if __name__ == "__main__":
    unittest.main()

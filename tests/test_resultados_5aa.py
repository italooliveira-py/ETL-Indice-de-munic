from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
Y_ROOT = ROOT / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / "5y1a9e3b7d5f0c2e6a8b"

from scripts.gerar_resultados_5aa import generate_results  # noqa: E402


class Resultados5AATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name) / "5aa_resultados"
        cls.paths = generate_results(ROOT, Y_ROOT, cls.output)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_reproduces_all_persisted_5x_rows_with_m1(self):
        frame = pd.read_parquet(self.paths["reproduction"])
        self.assertEqual(len(frame), 1542)
        self.assertEqual(set(frame["modelo_id"]), {"M1_RandomForest_log1p_com_ibge"})
        self.assertLessEqual(float(frame["diferenca_absoluta_dias"].max()), 1e-9)
        self.assertTrue(frame["reproduzida"].all())

    def test_replay_keeps_validation_and_reused_test_denominators(self):
        frame = pd.read_parquet(self.paths["replay"])
        self.assertEqual(len(frame), 1542)
        self.assertEqual(frame["particao"].value_counts().to_dict(), {"validation": 947, "test": 595})
        self.assertEqual(set(frame["modelo_id"]), {"M2_RandomForest_log1p_sem_ibge"})
        self.assertEqual(set(frame["papel_cientifico"]), {"SELECAO_VALIDACAO_5Y", "TESTE_REUTILIZADO_DESCRITIVO"})

    def test_metrics_have_denominators_and_do_not_claim_independence(self):
        metrics = json.loads(self.paths["metrics"].read_text(encoding="utf-8"))
        self.assertEqual(metrics["validation"]["n_observacoes"], 947)
        self.assertEqual(metrics["test"]["n_observacoes"], 595)
        self.assertEqual(metrics["test"]["status"], "TESTE_REUTILIZADO_DESCRITIVO")
        self.assertIn("mae_dias", metrics["validation"])

    def test_pit_and_censor_audits_are_explicit(self):
        pit = pd.read_parquet(self.paths["pit"])
        self.assertEqual(set(pit["classificacao_pit"]), {"PIT-A"})
        self.assertTrue(pit["status_5aa"].eq("ADMISSIVEL").all())
        censor = json.loads(self.paths["censor"].read_text(encoding="utf-8"))
        self.assertEqual(censor["elegiveis"], 4242)
        self.assertGreater(censor["excluidos_ou_censurados"], 0)
        self.assertEqual(censor["status"], "ANALISE_DESCRITIVA_SEM_SUBSTITUIR_REGRESSAO")

    def test_demonstration_distinguishes_replay_from_synthetic_errors(self):
        examples = json.loads(self.paths["demonstration"].read_text(encoding="utf-8"))
        self.assertTrue(any(item["tipo_entrada"] == "REAL_HISTORICA_REPLAY" for item in examples))
        self.assertTrue(any(item["tipo_entrada"] == "SINTETICA_TESTE_CONTRATO" for item in examples))
        self.assertTrue(all(item["resultado"]["previsao"]["status_calibracao"] == "NAO_VALIDADO" for item in examples if item["resultado"]["status"] == "EXPERIMENTAL"))


if __name__ == "__main__":
    unittest.main()

import importlib.util
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "exemplo_consumo_preditivo_inteligencia_administrativa_5x.py"
PACKAGE = ROOT / "dados" / "consumo" / "inteligencia_administrativa" / "preditivo" / "versoes" / "5x1a9e3b7d5f0c2e6a8b"


def load_module():
    spec = importlib.util.spec_from_file_location("consumer_5x", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Consumer5XTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()
        cls.package = cls.module.load_predictive_package(PACKAGE)

    def test_consumer_is_parquet_only(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotRegex(source, re.compile(r"(?i)joblib\.load|\bfit\s*\(|requests|urllib|httpx|git\s+(commit|push|reset|checkout)"))

    def test_existing_prediction_returns_prediction_result(self):
        instrument_id = str(self.package.tables["predictions"].iloc[0]["id_instrumento"])
        result = self.module.query_prediction(self.package, instrument_id)
        self.assertEqual(result["status_disponibilidade"], "DISPONIVEL")
        self.assertEqual(result["modo_execucao"], "PRECALCULADO")
        self.assertEqual(result["tipo_resultado"], "PREDICAO_RETROSPECTIVA")
        self.assertIsNotNone(result["valor_previsto_dias"])

    def test_missing_prediction_is_explicit(self):
        result = self.module.query_prediction(self.package, "999999999")
        self.assertEqual(result["status_disponibilidade"], "PREDICAO_PRECALCULADA_INDISPONIVEL")
        self.assertIsNone(result["valor_previsto_dias"])

    def test_dossier_contains_prediction_and_metrics(self):
        instrument_id = str(self.package.tables["predictions"].iloc[0]["id_instrumento"])
        dossier = self.module.build_predictive_dossier(self.package, instrument_id)
        self.assertEqual(dossier["secao"], "PREDITIVA_ADMINISTRATIVA")
        self.assertEqual(len(dossier["metricas_modelo"]), 2)
        self.assertIn("prediction_result", dossier)
        self.assertIn("cobertura", dossier)


if __name__ == "__main__":
    unittest.main()

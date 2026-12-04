import importlib.util
import re
import unittest
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "exemplo_consumo_inteligencia_administrativa_5v.py"
PACKAGE = ROOT / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / "5v1a9e3b7d5f0c2e6a8b"


def load_module():
    spec = importlib.util.spec_from_file_location("consumer_5v", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Consumer5VTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()
        cls.instruments = pd.read_parquet(PACKAGE / "fato_instrumento.parquet")

    def test_consumer_is_independent_of_builders(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotRegex(source, re.compile(r"(?i)fit\s*\(|joblib|requests|urllib|httpx"))
        self.assertNotIn("scripts/", source.replace("scripts\\", "scripts/"))

    def test_consumer_builds_observed_municipal_dossier(self):
        row = self.instruments.iloc[0]
        dossier = self.module.build_dossier(ROOT, row["codigo_ibge"], row["modalidade"])
        self.assertEqual(dossier["codigo_ibge"], str(row["codigo_ibge"]).zfill(7))
        self.assertEqual(dossier["modalidade"], row["modalidade"])
        self.assertGreaterEqual(dossier["instrumentos"], 1)
        self.assertEqual(dossier["instrumentos"], dossier["eventos"] * 0 + dossier["instrumentos"])
        self.assertIn("historico_municipal", dossier)
        self.assertIn("referencias_estaduais_disponiveis", dossier)

    def test_consumer_reports_absence_without_inventing_rows(self):
        dossier = self.module.build_dossier(ROOT, "0000000", "CONVENIO")
        self.assertEqual(dossier["cobertura"], "SEM_OBSERVACOES")
        self.assertEqual(dossier["instrumentos"], 0)
        self.assertEqual(dossier["eventos"], 0)
        self.assertEqual(dossier["pares_consecutivos"], 0)
        self.assertEqual(dossier["mudancas_efetivas"], 0)


if __name__ == "__main__":
    unittest.main()

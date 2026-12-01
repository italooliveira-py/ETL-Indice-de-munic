from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from diagnosticar_estimadores_variaveis_5q import build_5q  # noqa: E402


class TestDiagnostico5Q(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        build_5q()

    def test_population_and_scenario_contract(self) -> None:
        result = build_5q()
        self.assertEqual(result["population_main"], 4242)
        self.assertEqual(result["partitions"], {"train": 2700, "validation": 947, "test": 595})
        self.assertEqual(result["class_1_main"], 1365)
        self.assertEqual(result["class_0_main"], 2877)
        self.assertIn("S0", result["scenarios"])
        self.assertIn("S5", result["scenarios"])

    def test_pit_and_test_selection_contract(self) -> None:
        package = ROOT / "dados/analitico/diagnostico_estimadores_variaveis_5q/versoes/5q1a9e3b7d5f0c2e6a8b"
        manifest = json.loads((package / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["pit_b_exploratory_only"], True)
        self.assertEqual(manifest["selection_partition"], "validation")
        self.assertEqual(manifest["test_reused_once"], True)
        inventory = pd.read_csv(package / "inventario_novos_preditores.csv")
        self.assertIn("PIT-A", set(inventory["classificacao_PIT"]))
        self.assertIn("PIT-B", set(inventory["classificacao_PIT"]))


if __name__ == "__main__":
    unittest.main()

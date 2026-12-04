import hashlib
import importlib.util
import json
import re
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "preparar_mvp_preditivo_inteligencia_administrativa_5x.py"
PACKAGE_5V = ROOT / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / "5v1a9e3b7d5f0c2e6a8b"
PACKAGE_5X = ROOT / "dados" / "consumo" / "inteligencia_administrativa" / "preditivo" / "versoes" / "5x1a9e3b7d5f0c2e6a8b"


def load_module():
    spec = importlib.util.spec_from_file_location("mvp_5x", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MvpPreditivo5XTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()
        cls.sources = cls.module.load_sources(ROOT)
        cls.validation = cls.module.validate_prediction_sources(cls.sources)
        cls.tables = cls.module.build_predictive_tables(cls.sources)
        cls.manifest = cls.module.write_predictive_package(cls.tables, cls.sources, PACKAGE_5X)

    def test_script_does_not_train_or_deserialize(self):
        source = SCRIPT.read_text(encoding="utf-8") if SCRIPT.exists() else ""
        self.assertNotRegex(source, re.compile(r"(?i)joblib\.load|\bfit\s*\(|requests|urllib|httpx|git\s+(commit|push|reset|checkout)"))

    def test_gate_reconciles_persisted_predictions(self):
        self.assertEqual(self.validation["winner_predictions"], 1542)
        self.assertEqual(self.validation["validation_predictions"], 947)
        self.assertEqual(self.validation["test_predictions"], 595)
        self.assertEqual(self.validation["train_predictions"], 0)
        self.assertEqual(self.validation["winner_duplicate_keys"], 0)

    def test_required_tables_and_no_term_predictions(self):
        self.assertEqual(set(self.tables), {"dim_modelo_preditivo", "fato_predicao_historica", "fato_metrica_modelo", "agg_predicoes_retrospectivas_pb", "cobertura_preditiva"})
        predictions = self.tables["fato_predicao_historica"]
        self.assertEqual(len(predictions), 1542)
        self.assertEqual(int((predictions["modalidade"] == "TERMO DE COMPROMISSO").sum()), 0)

    def test_metrics_reproduce_global_and_modality_results(self):
        metrics = self.tables["fato_metrica_modelo"]
        winner = metrics[(metrics["modelo_id"] == "S4_RandomForest_log1p") & (metrics["modalidade"] == "GERAL")].set_index("particao")
        self.assertAlmostEqual(float(winner.loc["validation", "mae_dias"]), 171.30266667735745, places=9)
        self.assertAlmostEqual(float(winner.loc["test", "mae_dias"]), 227.91439813763233, places=9)
        test_modalities = metrics[(metrics["modelo_id"] == "S4_RandomForest_log1p") & (metrics["particao"] == "test") & (metrics["modalidade"] != "GERAL")]
        self.assertEqual(test_modalities.set_index("modalidade")["n_observacoes"].to_dict(), {"CONTRATO DE REPASSE": 455, "CONVENIO": 140})
        self.assertFalse((test_modalities["modalidade"] == "TERMO DE COMPROMISSO").any())

    def test_prediction_values_and_retro_aggregate_are_consistent(self):
        predictions = self.tables["fato_predicao_historica"]
        self.assertTrue(predictions["y_real_dias"].notna().all())
        self.assertTrue(predictions["y_previsto_dias"].notna().all())
        self.assertTrue(np.isfinite(predictions["y_previsto_dias"]).all())
        self.assertTrue(np.allclose(predictions["erro_dias"], predictions["y_previsto_dias"] - predictions["y_real_dias"]))
        aggregate = self.tables["agg_predicoes_retrospectivas_pb"]
        self.assertEqual(aggregate["n_predicoes"].sum(), 1542)
        self.assertEqual(aggregate[aggregate["particao"] == "test"]["n_predicoes"].sum(), 595)
        self.assertTrue(aggregate["status_qualidade"].eq("REFERENCIA_RETROSPECTIVA_MODELO").all())

    def test_predictive_coverage_separates_model_and_history(self):
        coverage = self.tables["cobertura_preditiva"]
        self.assertGreaterEqual(len(coverage), 1000)
        self.assertTrue(coverage["n_instrumentos_historicos"].gt(0).all())
        self.assertGreater(int((coverage["status_disponibilidade"] == "PREDICAO_PRECALCULADA_INDISPONIVEL").sum()), 0)
        test = coverage[coverage["particao"] == "test"]
        municipality_counts = test.groupby("codigo_ibge")["n_predicoes"].sum()
        self.assertEqual(int((municipality_counts > 0).sum()), 194)
        self.assertEqual(int((municipality_counts == 0).sum()), 29)

    def test_write_package_manifest_and_checksums(self):
        manifest = self.manifest
        self.assertEqual(manifest["version"], "5x1a9e3b7d5f0c2e6a8b")
        self.assertTrue((PACKAGE_5X / "checksums.sha256").exists())
        artifact_names = {str(name).replace("\\", "/") for name in manifest["artifacts"]}
        self.assertIn("documentacao/RELATORIO_ETAPA5X_MVP_PREDITIVO.md", artifact_names)
        self.assertIn("documentacao/exemplo_objeto_dossie_preditivo.json", artifact_names)
        report = (PACKAGE_5X / "documentacao" / "RELATORIO_ETAPA5X_MVP_PREDITIVO.md").read_text(encoding="utf-8")
        self.assertIn("P1 - integridade", report)
        self.assertIn("227.914398137632", report)
        payload = json.loads((PACKAGE_5X / "documentacao" / "exemplo_objeto_dossie_preditivo.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["prediction_result"]["modo_execucao"], "PRECALCULADO")
        for relative, expected in manifest["checksums"].items():
            self.assertEqual(hashlib.sha256((PACKAGE_5X / relative).read_bytes()).hexdigest(), expected)


if __name__ == "__main__":
    unittest.main()

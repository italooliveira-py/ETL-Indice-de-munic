import importlib.util
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "scripts" / "experimentar_modelo_geral_5y.py"
ENGINE = ROOT / "scripts" / "motor_inferencia_inteligencia_administrativa_5y.py"
PACKAGE = ROOT / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / "5y1a9e3b7d5f0c2e6a8b"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class Modelagem5YTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.experiment = load_module(EXPERIMENT, "experiment_5y")
        cls.engine = load_module(ENGINE, "engine_5y")
        cls.sources = cls.experiment.load_sources(ROOT)
        cls.coverage = cls.experiment.build_coverage_matrix(cls.sources)
        cls.audit = cls.experiment.audit_predictors(cls.sources)

    def test_coverage_denominators_resolve_29_vs_171(self):
        self.assertEqual(self.coverage["municipios_universo_5v"].iloc[0], 223)
        self.assertEqual(self.coverage["municipios_predicao_validacao"].iloc[0], 217)
        self.assertEqual(self.coverage["municipios_predicao_teste"].iloc[0], 194)
        self.assertEqual(self.coverage["municipios_predicao_qualquer_particao"].iloc[0], 223)
        self.assertEqual(self.coverage["municipios_sem_predicao_teste"].iloc[0], 29)
        self.assertEqual(self.coverage["linhas_municipio_modalidade_sem_predicao_teste"].iloc[0], 241)

    def test_predictor_audit_has_point_in_time_classifications(self):
        self.assertEqual(set(self.audit["variavel"]), {"modalidade", "codigo_ibge", "ano_assinatura"})
        self.assertTrue(self.audit["disponivel_na_assinatura"].all())
        self.assertTrue(self.audit["pode_ser_preditor_prospectivo"].all())
        self.assertTrue(self.audit["pipeline_reconstruivel"].all())

    def test_experiment_uses_same_features_except_ibge(self):
        self.assertEqual(self.experiment.M1_FEATURES, ["modalidade", "codigo_ibge", "ano_assinatura"])
        self.assertEqual(self.experiment.M2_FEATURES, ["modalidade", "ano_assinatura"])
        self.assertNotIn("codigo_ibge", self.experiment.M2_FEATURES)

    def test_scripts_do_not_touch_previous_packages_or_run_git(self):
        for path in (EXPERIMENT, ENGINE):
            source = path.read_text(encoding="utf-8") if path.exists() else ""
            self.assertNotRegex(source, re.compile(r"(?i)git\s+(commit|push|reset|checkout)|requests|urllib|httpx"))

    def test_metric_package_contains_paired_and_uncertainty_tables(self):
        self.assertTrue(PACKAGE.exists())
        self.assertTrue((PACKAGE / "comparacao" / "fato_comparacao_modelos.parquet").exists())
        self.assertTrue((PACKAGE / "metricas" / "fato_metricas_modelos.parquet").exists())
        self.assertTrue((PACKAGE / "incerteza" / "matriz_incerteza_municipal.parquet").exists())

    def test_m1_reproduces_historical_validation_metric(self):
        metrics = pd.read_parquet(PACKAGE / "metricas" / "fato_metricas_modelos.parquet")
        row = metrics[(metrics.modelo_id == "M1_RandomForest_log1p_com_ibge") & (metrics.particao == "validation") & (metrics.escopo == "GERAL")].iloc[0]
        self.assertAlmostEqual(float(row.mae_dias), 171.30266667735745, places=9)

    def test_paired_population_and_partitions_are_identical(self):
        paired = pd.read_parquet(PACKAGE / "comparacao" / "fato_comparacao_modelos.parquet")
        self.assertEqual(len(paired), 1542)
        self.assertEqual(paired[["id_instrumento", "particao"]].duplicated().sum(), 0)
        self.assertEqual(set(paired.particao), {"validation", "test"})
        self.assertEqual(int((paired.particao == "validation").sum()), 947)
        self.assertEqual(int((paired.particao == "test").sum()), 595)

    def test_test_metrics_are_descriptive_and_not_selection_input(self):
        metrics = pd.read_parquet(PACKAGE / "metricas" / "fato_metricas_modelos.parquet")
        test_rows = metrics[metrics.particao == "test"]
        self.assertTrue(test_rows.status_particao.eq("TESTE_REUTILIZADO_DESCRITIVO").all())
        record = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
        self.assertTrue(record["test_reused"])
        self.assertFalse(record["test_used_for_selection"])

    def test_modality_year_and_municipal_band_metrics_exist(self):
        metrics = pd.read_parquet(PACKAGE / "metricas" / "fato_metricas_modelos.parquet")
        self.assertTrue({"MODALIDADE", "ANO", "FAIXA_MUNICIPAL"}.issubset(set(metrics.escopo)))
        self.assertNotIn("TERMO DE COMPROMISSO", set(metrics.get("modalidade", pd.Series(dtype=str)).dropna()))

    def test_uncertainty_is_clustered_and_inconclusive(self):
        uncertainty = pd.read_parquet(PACKAGE / "incerteza" / "matriz_incerteza_municipal.parquet")
        row = uncertainty[uncertainty.escopo == "GERAL"].iloc[0]
        self.assertEqual(int(row.n_municipios), 217)
        self.assertEqual(int(row.n_bootstrap), 2000)
        self.assertTrue(bool(row.ic_inclui_zero))

    def test_scenarios_are_not_fabricated_and_manifest_is_integral(self):
        scenarios = pd.read_parquet(PACKAGE / "incerteza" / "diagnostico_cenarios.parquet")
        self.assertFalse(bool(scenarios.iloc[0].cenarios_calibrados))
        record = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
        self.assertNotIn("manifesto.json", record["checksums"])
        for relative, expected in record["checksums"].items():
            self.assertEqual(hashlib.sha256((PACKAGE / relative).read_bytes()).hexdigest(), expected)


class Motor5YTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = load_module(ENGINE, "engine_5y_motor")
        cls.package = cls.engine.load_engine(PACKAGE)

    def test_engine_contract_and_known_reproduction(self):
        request = self.engine.PredictionRequest(modalidade="CONTRATO DE REPASSE", ano_assinatura=2022, codigo_ibge="2512077")
        result = self.engine.predict(self.package, request)
        self.assertEqual(result["modo_execucao"], "INFERENCIA_ONLINE_EXPERIMENTAL")
        self.assertEqual(result["status_disponibilidade"], "DISPONIVEL")
        self.assertGreater(result["valor_previsto_dias"], 0)
        self.assertEqual(result["modelo_id"], self.package.record["selected_model"])

    def test_unknown_category_and_unsupported_modality_are_rejected(self):
        with self.assertRaises(self.engine.InputValidationError):
            self.engine.predict(self.package, self.engine.PredictionRequest(modalidade="DESCONHECIDA", ano_assinatura=2022, codigo_ibge="2512077"))
        with self.assertRaises(self.engine.InputValidationError):
            self.engine.predict(self.package, self.engine.PredictionRequest(modalidade="TERMO DE COMPROMISSO", ano_assinatura=2022, codigo_ibge="2512077"))

    def test_m1_unknown_ibge_is_rejected(self):
        package = self.engine.load_engine(PACKAGE, model_id="M1_RandomForest_log1p_com_ibge")
        with self.assertRaises(self.engine.InputValidationError):
            self.engine.predict(package, self.engine.PredictionRequest(modalidade="CONVENIO", ano_assinatura=2020, codigo_ibge="9999999"))

    def test_m1_reproduces_known_persisted_prediction_with_expm1(self):
        package = self.engine.load_engine(PACKAGE, model_id="M1_RandomForest_log1p_com_ibge")
        result = self.engine.predict(package, self.engine.PredictionRequest(modalidade="CONTRATO DE REPASSE", ano_assinatura=2022, codigo_ibge="2512077"))
        self.assertAlmostEqual(result["valor_previsto_dias"], 467.5089558452951, places=9)

    def test_prediction_result_contract_has_limitations(self):
        request = self.engine.PredictionRequest(modalidade="CONTRATO DE REPASSE", ano_assinatura=2022, codigo_ibge="2512077")
        result = self.engine.predict(self.package, request)
        self.assertEqual(set(["request_id", "modelo_id", "versao_modelo", "modo_execucao", "tipo_resultado", "evento_previsto", "valor_previsto_dias", "unidade", "modalidade", "codigo_ibge_contexto", "escopo_validacao", "status_disponibilidade", "metricas_referencia", "versao_dados", "limitacoes", "avisos"]), set(result))
        self.assertTrue(result["limitacoes"])

    def test_serialized_models_have_hash_and_environment_contract(self):
        record = json.loads((PACKAGE / "manifesto.json").read_text(encoding="utf-8"))
        environment = json.loads((PACKAGE / "metadados" / "ambiente_execucao.json").read_text(encoding="utf-8"))
        self.assertEqual(set(record["model_hashes"]), {"M1_RandomForest_log1p_com_ibge", "M2_RandomForest_log1p_sem_ibge"})
        self.assertTrue(environment["python"])

    def test_model_without_municipality_does_not_require_ibge(self):
        package = self.engine.load_engine(PACKAGE, model_id="M2_RandomForest_log1p_sem_ibge")
        result = self.engine.predict(package, self.engine.PredictionRequest(modalidade="CONVENIO", ano_assinatura=2020))
        self.assertEqual(result["modelo_id"], "M2_RandomForest_log1p_sem_ibge")
        self.assertIsNone(result["codigo_ibge_contexto"])


if __name__ == "__main__":
    unittest.main()

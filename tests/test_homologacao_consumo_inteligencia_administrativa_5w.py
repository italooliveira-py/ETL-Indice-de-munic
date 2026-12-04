import hashlib
import importlib.util
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dados" / "consumo" / "inteligencia_administrativa" / "versoes" / "5v1a9e3b7d5f0c2e6a8b"
OUTPUT = ROOT / "dados" / "analitico" / "homologacao_consumo_inteligencia_administrativa_5w" / "versoes" / "5w1a9e3b7d5f0c2e6a8b"
SCRIPT = ROOT / "scripts" / "homologar_consumo_inteligencia_administrativa_5w.py"


def load_module():
    spec = importlib.util.spec_from_file_location("homologacao_5w", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Homologacao5WTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()
        cls.package = cls.module.load_package(PACKAGE)
        cls.audit = cls.module.run_audit(PACKAGE, OUTPUT) if not (OUTPUT / "manifesto_artefatos.json").exists() else cls.module.run_audit(PACKAGE)

    def test_script_has_no_prohibited_execution_operations(self):
        source = SCRIPT.read_text(encoding="utf-8")
        prohibited = ["job" + "lib.load", "fit" + "(", "req" + "uests", "url" + "lib", "http" + "x", "git " + "commit", "git " + "push"]
        for term in prohibited:
            self.assertNotIn(term.lower(), source.lower())

    def test_package_integrity_and_real_contract(self):
        verification = self.module.verify_package(self.package)
        self.assertTrue(verification["ok"], verification["errors"])
        self.assertEqual(len(self.package.tables), 14)
        self.assertNotIn("fato_snapshot_instrumento", self.package.tables)
        self.assertEqual(self.package.record["version"], "5v1a9e3b7d5f0c2e6a8b")

    def test_global_cardinalities(self):
        tables = self.package.tables
        self.assertEqual(len(tables["dim_municipio"]), 223)
        self.assertEqual(len(tables["dim_modalidade"]), 3)
        self.assertEqual(len(tables["dim_estado_administrativo"]), 29)
        self.assertEqual(len(tables["fato_instrumento"]), 5601)
        self.assertEqual(len(tables["fato_evento_administrativo"]), 154567)
        self.assertEqual(len(tables["fato_transicao_administrativa"]), 148966)
        self.assertEqual(int(tables["fato_transicao_administrativa"]["effective_5s"].sum()), 36300)
        self.assertEqual(len(tables["fato_episodio_analise_externa"]), 106804)

    def test_municipality_filters_and_empty_cases(self):
        municipalities = self.module.query_municipios(self.package)
        self.assertEqual(municipalities["codigo_ibge"].nunique(), 223)
        selected = municipalities.iloc[0]["codigo_ibge"]
        instruments = self.module.query_instrumentos(self.package, selected)
        self.assertGreater(len(instruments), 0)
        self.assertEqual(instruments["codigo_ibge"].nunique(), 1)
        self.assertEqual(len(self.module.query_instrumentos(self.package, "9999999")), 0)
        self.assertEqual(len(self.module.query_municipios(self.package, None)), 223)

    def test_modalities_and_combined_filters(self):
        instruments = self.package.tables["fato_instrumento"]
        self.assertEqual(instruments["modalidade"].value_counts().to_dict(), {"CONTRATO DE REPASSE": 3778, "CONVENIO": 1709, "TERMO DE COMPROMISSO": 114})
        for modality in instruments["modalidade"].unique():
            result = self.module.query_instrumentos(self.package, modalidade=modality)
            self.assertTrue(result["modalidade"].eq(modality).all())
        term = self.module.query_instrumentos(self.package, modalidade="TERMO DE COMPROMISSO")
        self.assertEqual(len(term), 114)
        self.assertTrue(self.module.query_instrumentos(self.package, "9999999", "CONVENIO").empty)

    def test_events_transitions_and_ambiguity(self):
        instrument_id = str(self.package.tables["fato_instrumento"].iloc[0]["instrument_id"])
        events = self.module.query_eventos(self.package, instrument_id)
        transitions = self.module.query_transicoes(self.package, instrument_id)
        self.assertGreater(len(events), 0)
        self.assertTrue(events["event_date"].is_monotonic_increasing)
        self.assertTrue(events["event_order_within_day"].isna().all())
        self.assertTrue(transitions["transition_order"].is_monotonic_increasing)
        self.assertIn("AMBIGUA", set(self.package.tables["fato_transicao_administrativa"]["transition_status"]))
        self.assertIn("REPETICAO_ESTADO", set(self.package.tables["fato_transicao_administrativa"]["transition_status"]))
        self.assertTrue(self.package.tables["fato_transicao_administrativa"]["days_between"].dropna().ge(0).all())

    def test_teae_methods_phases_and_valid_durations(self):
        episodes = self.package.tables["fato_episodio_analise_externa"]
        self.assertEqual(episodes["analysis_definition"].value_counts().to_dict(), {"D1": 55260, "D2": 51544})
        self.assertEqual(set(episodes["phase"]), {"TEAE-P", "TEAE-PT", "TEAE-PC"})
        self.assertTrue(episodes["duration_days"].dropna().ge(0).all())
        complete = self.module.query_episodios(self.package, method="D1", phase="TEAE-P", complete_only=True)
        self.assertTrue(complete["analysis_definition"].eq("D1").all())
        self.assertTrue(complete["phase"].eq("TEAE-P").all())
        self.assertTrue(complete["duration_days"].notna().all())

    def test_aggregate_reconciliations_are_independent(self):
        municipal = self.audit["municipal_reconciliation"]
        references = self.audit["reference_reconciliation"]
        self.assertGreaterEqual(len(municipal), 1)
        self.assertGreaterEqual(len(references), 1)
        self.assertTrue(municipal["status"].eq("PASS").all(), municipal.to_string())
        self.assertTrue(references["status"].eq("PASS").all(), references.to_string())

    def test_reference_filters_are_segmented_and_descriptive(self):
        reference = self.module.query_referencia(self.package, "25")
        self.assertEqual(len(reference), 18)
        self.assertTrue(reference["uf"].eq("25").all())
        self.assertEqual(set(reference["analysis_definition"]), {"D1", "D2"})
        self.assertEqual(set(reference["phase"]), {"TEAE-P", "TEAE-PT", "TEAE-PC"})
        self.assertTrue(reference["status_qualidade"].eq("DESCRITIVA_INDIVIDUAL").all())

    def test_dossier_matches_component_queries(self):
        instruments = self.package.tables["fato_instrumento"]
        code = str(instruments["codigo_ibge"].value_counts().index[0])
        modality = str(instruments[instruments["codigo_ibge"] == code]["modalidade"].value_counts().index[0])
        dossier = self.module.build_dossier(self.package, code, modality)
        self.assertEqual(dossier["quantidade_instrumentos"], len(self.module.query_instrumentos(self.package, code, modality)))
        self.assertEqual(len(dossier["historico_estados"]), len(self.module.query_eventos(self.package, codigo_ibge=code, modalidade=modality)))
        self.assertEqual(len(dossier["transicoes"]), len(self.module.query_transicoes(self.package, codigo_ibge=code, modalidade=modality)))
        self.assertIn("fontes", dossier)
        self.assertIn("limitacoes", dossier)

    def test_isolated_distribution(self):
        self.assertTrue(self.audit["independent"]["ok"], self.audit["independent"])

    def test_benchmarks_and_decisions_exist(self):
        self.assertEqual(len(self.audit["benchmarks"]), 8)
        self.assertTrue(self.audit["benchmarks"]["tempo_mediano_ms"].ge(0).all())
        self.assertEqual(set(self.audit["decisions"]), {"H1", "H2", "H3", "H4", "H5", "H6", "H7"})
        self.assertEqual(self.audit["decisions"]["H7"]["decisao"], "PRONTO COM RESTRIÇÕES")

    def test_generated_artifacts_and_hashes(self):
        record_path = OUTPUT / "manifesto_artefatos.json"
        self.assertTrue(record_path.exists())
        record = json.loads(record_path.read_text(encoding="utf-8"))
        self.assertEqual(record["version"], "5w1a9e3b7d5f0c2e6a8b")
        self.assertTrue((OUTPUT / "checksums.sha256").exists())
        for relative, expected in record["checksums"].items():
            self.assertEqual(hashlib.sha256((OUTPUT / relative).read_bytes()).hexdigest(), expected)
        self.assertFalse((OUTPUT / "fato_snapshot_instrumento.parquet").exists())
        report = (OUTPUT / "RELATORIO_ETAPA5W_HOMOLOGACAO.md").read_text(encoding="utf-8")
        self.assertNotRegex(report, re.compile(r"[A-Za-z]:\\|^/", re.MULTILINE))
        self.assertNotIn("checksums.sha256", record["artifacts"])


if __name__ == "__main__":
    unittest.main()

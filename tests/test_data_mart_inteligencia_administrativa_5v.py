import hashlib
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "preparar_data_mart_inteligencia_administrativa_5v.py"
SOURCE_VERSION = "5v1a9e3b7d5f0c2e6a8b"


def load_module():
    spec = importlib.util.spec_from_file_location("data_mart_5v", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DataMart5VContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()
        cls.sources = cls.module.load_sources(ROOT)
        cls.validation = cls.module.validate_sources(cls.sources)
        cls.datamart = cls.module.build_datamart(cls.sources)

    def test_generator_is_independent_and_excludes_forbidden_operations(self):
        source = SCRIPT.read_text(encoding="utf-8") if SCRIPT.exists() else ""
        self.assertNotIn("joblib.load", source)
        self.assertNotRegex(source, re.compile(r"\bfit\s*\("))
        self.assertNotRegex(source, re.compile(r"(?i)requests|urllib|httpx"))
        self.assertNotRegex(source, re.compile(r"(?i)git\s+(commit|push|reset|checkout)"))
        self.assertNotRegex(source, re.compile(r"(?i)capag|siconfi|fiscal"))
        self.assertNotRegex(source, re.compile(r"(?i)gov|ifes"))

    def test_source_contract_reconciles_population_without_fiscal_sources(self):
        validation = self.validation
        self.assertEqual(validation["population_total"], 5601)
        self.assertEqual(validation["municipalities"], 223)
        self.assertEqual(validation["event_records"], 154567)
        self.assertEqual(validation["state_count"], 29)
        self.assertEqual(validation["transition_reference_rows"], 148966)
        self.assertEqual(validation["effective_transitions_5s"], 36300)
        self.assertEqual(validation["modalities"], {
            "CONTRATO DE REPASSE": 3778,
            "CONVENIO": 1709,
            "TERMO DE COMPROMISSO": 114,
        })
        self.assertFalse(validation["fiscal_sources_used"])

    def test_build_contains_required_tables_and_defers_snapshots(self):
        datamart = self.datamart
        expected = {
            "dim_municipio",
            "dim_modalidade",
            "dim_estado_administrativo",
            "dim_fase_administrativa",
            "dim_evento_analitico",
            "fato_instrumento",
            "fato_evento_administrativo",
            "fato_transicao_administrativa",
            "fato_episodio_analise_externa",
            "agg_historico_municipal",
            "agg_transicoes_estado",
            "agg_referencia_estadual",
            "cobertura_consultas",
            "catalogo_fontes",
        }
        self.assertTrue(expected.issubset(datamart.tables))
        self.assertNotIn("fato_snapshot_instrumento", datamart.tables)
        self.assertEqual(datamart.deferred["fato_snapshot_instrumento"], "ADIADO")

    def test_write_manifest_has_no_circular_checksum_and_no_fiscal_outputs(self):
        module = self.module
        datamart = self.datamart
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "versao"
            manifest = module.write_datamart(datamart, output)
            self.assertEqual(manifest["version"], SOURCE_VERSION)
            self.assertNotIn("fato_snapshot_instrumento.parquet", manifest["artifacts"])
            self.assertFalse(any("fiscal" in p.lower() for p in manifest["artifacts"]))
            checksums = output / "checksums.sha256"
            self.assertTrue(checksums.exists())
            self.assertNotIn("checksums.sha256", checksums.read_text(encoding="utf-8"))
            for rel, expected_hash in manifest["checksums"].items():
                data = (output / rel).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), expected_hash)

    def test_dimensions_have_stable_administrative_granularity(self):
        dims = self.datamart.tables
        municipalities = dims["dim_municipio"]
        self.assertEqual(len(municipalities), 223)
        self.assertTrue(municipalities["codigo_ibge"].astype(str).str.fullmatch(r"\d{7}").all())
        self.assertTrue(municipalities["codigo_ibge"].is_unique)
        self.assertTrue(municipalities["nome_municipio"].isna().all())
        self.assertEqual(set(dims["dim_modalidade"]["modalidade"]), set(self.validation["modalities"]))
        self.assertEqual(len(dims["dim_estado_administrativo"]), 29)
        self.assertEqual(len(dims["dim_evento_analitico"]), 8)
        self.assertEqual(set(dims["dim_fase_administrativa"]["metodo"].dropna()), {"D1", "D2"})

    def test_facts_preserve_cardinalities_and_keys(self):
        facts = self.datamart.tables
        instruments = facts["fato_instrumento"]
        events = facts["fato_evento_administrativo"]
        transitions = facts["fato_transicao_administrativa"]
        episodes = facts["fato_episodio_analise_externa"]
        self.assertEqual(len(instruments), 5601)
        self.assertEqual(instruments["instrument_id"].nunique(), 5601)
        self.assertEqual(len(events), 154567)
        self.assertEqual(events["event_key"].nunique(), 154567)
        self.assertTrue(events["event_order_within_day"].isna().all())
        self.assertEqual(len(transitions), 148966)
        self.assertEqual(transitions["transition_key"].nunique(), 148966)
        self.assertEqual(int(transitions["effective_5s"].sum()), 36300)
        self.assertGreater(int((transitions["transition_status"] == "REPETICAO_ESTADO").sum()), 0)
        self.assertGreater(int((transitions["transition_status"] == "AMBIGUA").sum()), 0)
        self.assertEqual(len(episodes), 106804)
        self.assertEqual(episodes["episode_key"].nunique(), 106804)
        self.assertEqual(episodes["analysis_definition"].value_counts().to_dict(), {"D1": 55260, "D2": 51544})
        self.assertTrue(episodes["duration_days"].dropna().ge(0).all())

    def test_aggregates_use_explicit_denominators_and_individual_durations(self):
        facts = self.datamart.tables
        transition_agg = facts["agg_transicoes_estado"]
        reference = facts["agg_referencia_estadual"]
        municipal = facts["agg_historico_municipal"]
        self.assertEqual(int(transition_agg["n_pares_consecutivos"].sum()), 148966)
        self.assertEqual(int(transition_agg["n_mudancas_efetivas"].sum()), 36300)
        self.assertTrue((transition_agg["denominador"] == transition_agg["n_pares_consecutivos"]).all())
        self.assertEqual(set(reference["analysis_definition"]), {"D1", "D2"})
        self.assertEqual(set(reference["phase"]), {"TEAE-P", "TEAE-PT", "TEAE-PC"})
        self.assertTrue(reference["qualidade_referencia"].eq("DESCRITIVA_INDIVIDUAL").all())
        self.assertTrue(municipal["modalidade"].isin(self.validation["modalities"]).all())
        self.assertTrue(municipal["cobertura"].isin({"OBSERVADO", "SEM_OBSERVACOES"}).all())

    def test_aggregate_schemas_expose_contractual_statistics(self):
        municipal = self.datamart.tables["agg_historico_municipal"]
        reference = self.datamart.tables["agg_referencia_estadual"]
        for column in {"evento_id", "periodo_inicio", "periodo_fim", "metodo", "n_episodios_observados", "n_episodios_completos", "n_episodios_ambiguos", "n_instrumentos_com_duracao", "mediana_dias", "media_dias", "p10_dias", "p25_dias", "p75_dias", "p90_dias", "min_dias", "max_dias", "status_cobertura"}:
            self.assertIn(column, municipal.columns)
        for column in {"uf", "evento_id", "periodo_inicio", "periodo_fim", "metodo", "n_instrumentos", "n_episodios_completos", "n_municipios_representados", "duracao_mediana", "duracao_p10", "duracao_p90", "status_qualidade", "versao_dados"}:
            self.assertIn(column, reference.columns)
        self.assertTrue(reference["uf"].astype(str).str.fullmatch(r"\d{2}").all())

    def test_catalogo_and_metadata_are_relative_and_complete(self):
        catalog = self.datamart.tables["catalogo_fontes"]
        self.assertEqual(len(catalog), 7)
        self.assertTrue(~catalog["arquivo"].astype(str).str.contains(r"^[A-Za-z]:|^/", regex=True).any())
        self.assertTrue(catalog["sha256"].astype(str).str.fullmatch(r"[0-9a-f]{64}").all())
        coverage = self.datamart.tables["cobertura_consultas"]
        snapshot = coverage[coverage["consulta"] == "fato_snapshot_instrumento"].iloc[0]
        self.assertEqual(snapshot["status"], "ADIADO")
        self.assertEqual(self.datamart.deferred["fato_snapshot_instrumento"], "ADIADO")


if __name__ == "__main__":
    unittest.main()

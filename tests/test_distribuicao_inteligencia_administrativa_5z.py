from __future__ import annotations

import re
import sys
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from consumir_inteligencia_administrativa_5z import (  # noqa: E402
    consultar_cobertura_preditiva,
    consultar_historico_instrumento,
    consultar_indicadores_administrativos,
    consultar_predicao_historica,
    consultar_referencia_estadual,
    gerar_dossie_administrativo,
    listar_instrumentos,
    listar_modalidades,
    listar_municipios,
    load_bundle,
    prever_tempo_administrativo,
)
from empacotar_distribuicao_inteligencia_administrativa_5z import (  # noqa: E402
    build_distribution,
)


class Distribuicao5ZConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load_bundle(ROOT)
        cls.instruments = cls.bundle.tables["instruments"]
        cls.predictions = cls.bundle.tables["predictions"]
        cls.sample_instrument = str(cls.instruments.iloc[0]["instrument_id"])
        cls.sample_municipality = str(cls.instruments.iloc[0]["codigo_ibge"])
        cls.sample_modality = str(cls.instruments.iloc[0]["modalidade"])
        cls.predicted_instrument = str(cls.predictions.iloc[0]["id_instrumento"])
        predicted_row = cls.instruments[cls.instruments["instrument_id"].astype(str) == cls.predicted_instrument].iloc[0]
        cls.predicted_municipality = str(predicted_row["codigo_ibge"])
        cls.predicted_modality = str(predicted_row["modalidade"])
        cls.term_municipality = str(cls.instruments[cls.instruments["modalidade"] == "TERMO DE COMPROMISSO"].iloc[0]["codigo_ibge"])

    def test_load_bundle_exposes_all_nineteen_parquets(self):
        self.assertEqual(len(self.bundle.tables), 19)
        self.assertEqual(self.bundle.metadata["source_versions"], {"5V": "5v1a9e3b7d5f0c2e6a8b", "5X": "5x1a9e3b7d5f0c2e6a8b"})
        self.assertTrue(self.bundle.tables["instruments"].index.is_unique)

    def test_lists_municipalities_and_modalities_with_stable_identifiers(self):
        municipalities = listar_municipios(self.bundle)
        modalities = listar_modalidades(self.bundle)
        self.assertEqual(len(municipalities), 223)
        self.assertEqual(len({row["codigo_ibge"] for row in municipalities}), 223)
        self.assertEqual({row["modalidade"] for row in modalities}, {"CONTRATO DE REPASSE", "CONVENIO", "TERMO DE COMPROMISSO"})

    def test_filters_instruments_without_duplicate_logical_rows(self):
        rows = listar_instrumentos(self.bundle, self.sample_municipality, self.sample_modality)
        self.assertGreater(len(rows), 0)
        self.assertEqual({row["codigo_ibge"] for row in rows}, {self.sample_municipality})
        self.assertEqual({row["modalidade"] for row in rows}, {self.sample_modality})
        self.assertEqual(len({row["instrument_id"] for row in rows}), len(rows))
        self.assertEqual(listar_instrumentos(self.bundle, "9999999"), [])

    def test_historic_instrument_query_keeps_one_to_many_children_nested(self):
        result = consultar_historico_instrumento(self.bundle, self.sample_instrument)
        self.assertEqual(result["status"], "DISPONIVEL")
        self.assertEqual(result["instrumento"]["instrument_id"], self.sample_instrument)
        self.assertIsInstance(result["eventos"], list)
        self.assertIsInstance(result["transicoes"], list)
        self.assertIsInstance(result["episodios"], list)
        self.assertNotIn("instrument_id", {key for row in result["eventos"] for key in row if key == "instrument_id"} if not result["eventos"] else set())

    def test_indicators_and_state_reference_use_explicit_filters(self):
        indicators = consultar_indicadores_administrativos(self.bundle, self.sample_municipality, self.sample_modality)
        reference = consultar_referencia_estadual(self.bundle, modalidade=self.sample_modality)
        self.assertGreater(len(indicators), 0)
        self.assertTrue(all(row["codigo_ibge"] == self.sample_municipality for row in indicators))
        self.assertGreater(len(reference), 0)
        self.assertTrue(all(row["modalidade"] == self.sample_modality for row in reference))

    def test_retrospective_prediction_and_coverage_are_explicit(self):
        prediction = consultar_predicao_historica(self.bundle, self.predicted_instrument)
        coverage = consultar_cobertura_preditiva(self.bundle, self.predicted_municipality, self.predicted_modality)
        missing = consultar_predicao_historica(self.bundle, "999999999")
        self.assertEqual(prediction["status"], "RETROSPECTIVO")
        self.assertEqual(prediction["status_disponibilidade"], "DISPONIVEL")
        self.assertEqual(prediction["modo_execucao"], "PRECALCULADO")
        self.assertGreater(len(coverage), 0)
        self.assertEqual(missing["status_disponibilidade"], "INDISPONIVEL")
        self.assertIsNone(missing["valor_previsto_dias"])

    def test_unmodeled_modality_is_explicit(self):
        term_rows = listar_instrumentos(self.bundle, self.term_municipality, "TERMO DE COMPROMISSO", limit=1)
        result = consultar_predicao_historica(self.bundle, term_rows[0]["instrument_id"])
        self.assertEqual(result["status_disponibilidade"], "INDISPONIVEL")
        self.assertTrue(any("TERMO DE COMPROMISSO" in limitation for limitation in result["limitacoes"]))

    def test_experimental_inference_is_blocked_without_joblib(self):
        source = (ROOT / "scripts" / "consumir_inteligencia_administrativa_5z.py").read_text(encoding="utf-8")
        self.assertNotRegex(source, re.compile(r"(?i)joblib\s*\.|pickle\.load|requests|urllib"))
        result = prever_tempo_administrativo(self.bundle, {"modalidade": self.sample_modality, "ano_assinatura": 2022})
        self.assertEqual(result["status"], "BLOQUEADO")
        self.assertEqual(result["modo_execucao"], "INFERENCIA_EXPERIMENTAL")

    def test_dossier_separates_observed_reference_retro_and_experimental_sections(self):
        dossier = gerar_dossie_administrativo(self.bundle, self.predicted_municipality, self.predicted_modality, self.predicted_instrument)
        self.assertEqual(dossier["status"], "DISPONIVEL")
        self.assertEqual(dossier["produto"], "INTELIGÊNCIA ADMINISTRATIVA")
        self.assertIn("historico_observado", dossier)
        self.assertIn("referencia_estadual", dossier)
        self.assertIn("predicao_retrospectiva", dossier)
        self.assertIn("inferencia_experimental", dossier)
        self.assertEqual(dossier["predicao_retrospectiva"]["status"], "RETROSPECTIVO")
        self.assertEqual(dossier["inferencia_experimental"]["status"], "BLOQUEADO")


class Distribuicao5ZPackagingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output_root = Path(cls.temp.name)
        cls.package = build_distribution(ROOT, cls.output_root, version="5z_test")
        cls.manifest = json.loads((cls.package / "manifestos" / "manifesto_5z.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_package_has_nineteen_parquets_and_no_serialized_model(self):
        self.assertEqual(len(list((self.package / "administrativo").glob("*.parquet"))), 14)
        self.assertEqual(len(list((self.package / "preditivo").rglob("*.parquet"))), 5)
        self.assertEqual(list(self.package.rglob("*.joblib")), [])
        self.assertEqual(self.manifest["parquet_count"], 19)
        self.assertEqual(self.manifest["source_versions"], {"5V": "5v1a9e3b7d5f0c2e6a8b", "5X": "5x1a9e3b7d5f0c2e6a8b"})

    def test_manifest_checksums_and_row_counts_are_complete(self):
        checksums = self.package / "manifestos" / "checksums.sha256"
        self.assertTrue(checksums.exists())
        self.assertEqual(len(self.manifest["parquet_rows"]), 19)
        for relative, expected in self.manifest["checksums"].items():
            path = self.package / relative
            self.assertTrue(path.exists(), relative)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected)

    def test_package_can_be_loaded_by_consumer(self):
        bundle = load_bundle(self.package)
        self.assertEqual(len(bundle.tables), 19)
        self.assertEqual(len(listar_municipios(bundle)), 223)

    def test_package_manifest_and_zip_integrity(self):
        zip_path = self.package.parent / self.manifest["zip_file"]
        self.assertTrue(zip_path.exists())
        with ZipFile(zip_path) as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn("manifestos/manifesto_5z.json", archive.namelist())
        sidecar = zip_path.with_name(zip_path.name + ".sha256")
        self.assertEqual(sidecar.read_text(encoding="utf-8").split()[0], hashlib.sha256(zip_path.read_bytes()).hexdigest())

    def test_existing_version_is_not_overwritten(self):
        with self.assertRaises(FileExistsError):
            build_distribution(ROOT, self.output_root, version="5z_test")


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.empacotar_mvp_preditivo_inteligencia_administrativa_5aa import build_distribution
from scripts.gerar_resultados_5aa import generate_results
from scripts.servico_inferencia_inteligencia_administrativa_5aa import M2_ID, load_service, prever_instrumento


ROOT = Path(__file__).resolve().parents[1]
Y_ROOT = ROOT / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / "5y1a9e3b7d5f0c2e6a8b"


class Empacotamento5AATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.results = cls.root / "results"
        generate_results(ROOT, Y_ROOT, cls.results)
        cls.restricted = build_distribution(ROOT, cls.root / "dist", "5aa_test_restrito", restricted=True, results_dir=cls.results)
        cls.public = build_distribution(ROOT, cls.root / "dist", "5aa_test_publico", restricted=False, results_dir=cls.results)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_restricted_package_has_authenticated_models_and_loads(self):
        models = list((self.restricted / "modelos").glob("*.joblib"))
        self.assertEqual(len(models), 2)
        self.assertTrue((self.restricted / "motor" / "consumir_inteligencia_administrativa_5z.py").exists())
        service = load_service(self.restricted, model_id=M2_ID)
        result = prever_instrumento(service, {"modalidade": "CONVENIO", "ano_assinatura": 2022})
        self.assertEqual(result["status"], "EXPERIMENTAL")

    def test_public_package_has_no_models_and_both_have_manifest_checksums(self):
        self.assertEqual(list(self.public.rglob("*.joblib")), [])
        for package in (self.restricted, self.public):
            manifest = json.loads((package / "manifestos" / "manifesto_5aa.json").read_text(encoding="utf-8"))
            self.assertGreater(len(manifest["checksums"]), 0)
            for relative, expected in manifest["checksums"].items():
                self.assertEqual(hashlib.sha256((package / relative).read_bytes()).hexdigest(), expected)

    def test_zip_integrity_and_5z_hash_are_preserved(self):
        original_zip = ROOT / "dados" / "distribuicao" / "inteligencia_administrativa" / "versoes" / "5z_20261204_r2.zip"
        original_hash = hashlib.sha256(original_zip.read_bytes()).hexdigest()
        for package in (self.restricted, self.public):
            manifest = json.loads((package / "manifestos" / "manifesto_5aa.json").read_text(encoding="utf-8"))
            zip_path = package.parent / manifest["zip_file"]
            with ZipFile(zip_path) as archive:
                self.assertIsNone(archive.testzip())
                self.assertIn("manifestos/manifesto_5aa.json", archive.namelist())
        self.assertEqual(hashlib.sha256(original_zip.read_bytes()).hexdigest(), original_hash)

    def test_existing_distribution_version_is_not_overwritten(self):
        with self.assertRaises(FileExistsError):
            build_distribution(ROOT, self.root / "dist", "5aa_test_restrito", restricted=True, results_dir=self.results)


if __name__ == "__main__":
    unittest.main()

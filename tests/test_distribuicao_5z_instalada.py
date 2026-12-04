from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE / "scripts"))

from consumir_inteligencia_administrativa_5z import (  # noqa: E402
    consultar_predicao_historica,
    listar_instrumentos,
    listar_municipios,
    load_bundle,
    prever_tempo_administrativo,
)


@unittest.skipUnless(
    (PACKAGE / "manifestos" / "manifesto_5z.json").exists(),
    "teste executável somente dentro do pacote 5Z instalado",
)
class Distribuicao5ZInstaladaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = PACKAGE
        cls.bundle = load_bundle(cls.package)
        cls.manifest = json.loads(
            (cls.package / "manifestos" / "manifesto_5z.json").read_text(encoding="utf-8")
        )

    def test_contains_nineteen_parquets_and_no_model(self):
        self.assertEqual(len(list((self.package / "administrativo").glob("*.parquet"))), 14)
        self.assertEqual(len(list((self.package / "preditivo").rglob("*.parquet"))), 5)
        self.assertEqual(list(self.package.rglob("*.joblib")), [])
        self.assertEqual(len(self.bundle.tables), 19)

    def test_manifest_checksums_and_row_counts(self):
        self.assertEqual(len(self.manifest["parquet_rows"]), 19)
        for relative, expected in self.manifest["checksums"].items():
            path = self.package / relative
            self.assertTrue(path.exists(), relative)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected)

    def test_consumer_supports_functional_and_empty_queries(self):
        self.assertEqual(len(listar_municipios(self.bundle)), 223)
        municipality = listar_municipios(self.bundle)[0]["codigo_ibge"]
        self.assertGreater(len(listar_instrumentos(self.bundle, municipality)), 0)
        self.assertEqual(listar_instrumentos(self.bundle, "9999999"), [])

    def test_retrospective_prediction_and_disabled_inference_are_distinct(self):
        instrument_id = str(self.bundle.tables["predictions"].iloc[0]["id_instrumento"])
        prediction = consultar_predicao_historica(self.bundle, instrument_id)
        self.assertEqual(prediction["status"], "RETROSPECTIVO")
        blocked = prever_tempo_administrativo(self.bundle, {"modalidade": "CONVENIO"})
        self.assertEqual(blocked["status"], "BLOQUEADO")


if __name__ == "__main__":
    unittest.main()

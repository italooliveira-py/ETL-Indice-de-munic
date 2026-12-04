from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE / "motor"))

from servico_inferencia_inteligencia_administrativa_5aa import M2_ID, load_service, prever_instrumento  # noqa: E402


@unittest.skipUnless((PACKAGE / "manifestos" / "manifesto_5aa.json").exists(), "teste executável somente no pacote 5AA")
class Pacote5AAInstaladoTests(unittest.TestCase):
    @unittest.skipUnless((PACKAGE / "modelos").exists(), "edição pública não contém modelos")
    def test_restricted_bundle_loads_authenticated_model(self):
        service = load_service(PACKAGE, model_id=M2_ID)
        result = prever_instrumento(service, {"modalidade": "CONVENIO", "ano_assinatura": 2022})
        self.assertEqual(result["status"], "EXPERIMENTAL")

    def test_manifest_payload_checksums_and_model_policy(self):
        manifest = json.loads((PACKAGE / "manifestos" / "manifesto_5aa.json").read_text(encoding="utf-8"))
        for relative, expected in manifest["checksums"].items():
            self.assertEqual(hashlib.sha256((PACKAGE / relative).read_bytes()).hexdigest(), expected)
        if manifest["restricted"]:
            self.assertEqual(len(list((PACKAGE / "modelos").glob("*.joblib"))), 2)
        else:
            self.assertEqual(list(PACKAGE.rglob("*.joblib")), [])


if __name__ == "__main__":
    unittest.main()

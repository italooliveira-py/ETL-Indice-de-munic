from __future__ import annotations

import json
import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
Y_ROOT = ROOT / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / "5y1a9e3b7d5f0c2e6a8b"

from scripts.servico_inferencia_inteligencia_administrativa_5aa import (  # noqa: E402
    M1_ID,
    M2_ID,
    ModelLoadError,
    load_service,
    listar_modelos_disponiveis,
    prever_instrumento,
    prever_lote,
    validar_entrada_preditiva,
)


class ServicoInferencia5AATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m2 = load_service(Y_ROOT, model_id=M2_ID)
        cls.m1 = load_service(Y_ROOT, model_id=M1_ID)

    def test_loads_both_authenticated_models(self):
        self.assertEqual({item["modelo_id"] for item in listar_modelos_disponiveis(self.m2)}, {M1_ID, M2_ID})
        self.assertEqual(self.m1.model_id, M1_ID)
        self.assertEqual(self.m2.model_id, M2_ID)

    def test_hash_mismatch_blocks_deserialization(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / Y_ROOT.name
            shutil.copytree(Y_ROOT, root)
            model = root / "modelos" / "M2_RandomForest_log1p_sem_ibge.joblib"
            model.write_bytes(model.read_bytes() + b"tampered")
            with self.assertRaises(ModelLoadError):
                load_service(root, model_id=M2_ID)

    def test_manifest_cannot_reauthorize_replaced_model(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / Y_ROOT.name
            shutil.copytree(Y_ROOT, root)
            model = root / "modelos" / "M2_RandomForest_log1p_sem_ibge.joblib"
            model.write_bytes(model.read_bytes() + b"tampered")
            manifest_path = root / "manifesto.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["model_hashes"][M2_ID] = hashlib.sha256(model.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ModelLoadError):
                load_service(root, model_id=M2_ID)

    def test_valid_m2_prediction_is_experimental_finite_and_nonnegative(self):
        result = prever_instrumento(self.m2, {"modalidade": "CONTRATO DE REPASSE", "ano_assinatura": 2022})
        self.assertEqual(result["status"], "EXPERIMENTAL")
        self.assertEqual(result["modelo"]["id"], M2_ID)
        self.assertAlmostEqual(result["previsao"]["dias_estimados"], 463.3196982256531, places=9)
        self.assertGreaterEqual(result["previsao"]["dias_estimados"], 0.0)
        self.assertEqual(result["previsao"]["status_calibracao"], "NAO_VALIDADO")
        self.assertTrue(all(result["previsao"][key] is None for key in ("cenario_otimista_dias", "cenario_neutro_dias", "cenario_pessimista_dias")))

    def test_m1_requires_known_ibge(self):
        missing = validar_entrada_preditiva(self.m1, {"modalidade": "CONVENIO", "ano_assinatura": 2022})
        unknown = validar_entrada_preditiva(self.m1, {"modalidade": "CONVENIO", "ano_assinatura": 2022, "codigo_ibge": "9999999"})
        self.assertEqual(missing["codigo_erro"], "CODIGO_IBGE_OBRIGATORIO")
        self.assertEqual(unknown["codigo_erro"], "CATEGORIA_IBGE_DESCONHECIDA")
        self.assertEqual(prever_instrumento(self.m1, {"modalidade": "CONVENIO", "ano_assinatura": 2022})["status"], "INVALIDO")

    def test_posterior_fields_and_unsupported_modality_are_rejected(self):
        posterior = validar_entrada_preditiva(self.m2, {"modalidade": "CONVENIO", "ano_assinatura": 2022, "primeira_em_execucao": "2023-01-01"})
        unsupported = validar_entrada_preditiva(self.m2, {"modalidade": "TERMO DE COMPROMISSO", "ano_assinatura": 2022})
        self.assertEqual(posterior["codigo_erro"], "CAMPO_POSTERIOR_A_ASSINATURA")
        self.assertEqual(unsupported["codigo_erro"], "MODALIDADE_NAO_SUPORTADA")

    def test_unknown_fields_are_rejected_by_closed_input_contract(self):
        result = validar_entrada_preditiva(self.m2, {"modalidade": "CONVENIO", "ano_assinatura": 2022, "surpresa": 1})
        self.assertEqual(result["codigo_erro"], "CAMPOS_DESCONHECIDOS")

    def test_nonfinite_model_output_is_rejected(self):
        class NonFiniteModel:
            def predict(self, frame):
                return [float("nan")]

        service = self.m2.__class__(**{**self.m2.__dict__, "model": NonFiniteModel()})
        result = prever_instrumento(service, {"modalidade": "CONVENIO", "ano_assinatura": 2022})
        self.assertEqual(result["status"], "INVALIDO")
        self.assertEqual(result["codigo_erro"], "PREDICAO_NAO_FINITA")

    def test_batch_isolates_model_runtime_error(self):
        class FailingModel:
            def predict(self, frame):
                raise RuntimeError("synthetic model failure")

        service = self.m2.__class__(**{**self.m2.__dict__, "model": FailingModel()})
        results = prever_lote(service, [{"modalidade": "CONVENIO", "ano_assinatura": 2022}])
        self.assertEqual(results[0]["status"], "INVALIDO")
        self.assertEqual(results[0]["codigo_erro"], "INFERENCIA_FALHOU")

    def test_batch_keeps_valid_records_when_one_record_fails(self):
        results = prever_lote(self.m2, [
            {"id_instrumento": "ok-1", "modalidade": "CONVENIO", "ano_assinatura": 2022},
            {"id_instrumento": "bad-1", "modalidade": "TERMO DE COMPROMISSO", "ano_assinatura": 2022},
        ])
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["status"], "EXPERIMENTAL")
        self.assertEqual(results[1]["status"], "INVALIDO")
        self.assertEqual(results[1]["codigo_erro"], "MODALIDADE_NAO_SUPORTADA")
        json.dumps(results, ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()

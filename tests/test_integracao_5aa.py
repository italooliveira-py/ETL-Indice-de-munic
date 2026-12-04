from __future__ import annotations

import json
import unittest
from pathlib import Path

from scripts.consumir_inteligencia_administrativa_5z import load_bundle
from scripts.servico_inferencia_inteligencia_administrativa_5aa import (
    M2_ID,
    gerar_dossie_com_previsao,
    load_service,
    consultar_cobertura_preditiva,
    consultar_metricas_modelo,
    consultar_predicao_historica,
)


ROOT = Path(__file__).resolve().parents[1]
Y_ROOT = ROOT / "dados" / "analitico" / "modelagem_inferencia_inteligencia_administrativa_5y" / "versoes" / "5y1a9e3b7d5f0c2e6a8b"


class Integracao5AATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load_bundle(ROOT)
        cls.service = load_service(Y_ROOT, model_id=M2_ID)
        row = cls.bundle.tables["instruments"].iloc[0]
        cls.municipality = str(row["codigo_ibge"])
        cls.modality = str(row["modalidade"])
        cls.instrument_id = str(row["instrument_id"])

    def test_reads_5x_prediction_and_5z_coverage_without_retraining(self):
        historical = consultar_predicao_historica(self.bundle, self.instrument_id)
        coverage = consultar_cobertura_preditiva(self.bundle, self.municipality, self.modality)
        metrics = consultar_metricas_modelo(self.service)
        self.assertIn(historical["status"], {"RETROSPECTIVO", "INDISPONIVEL"})
        self.assertIsInstance(coverage, list)
        self.assertEqual(metrics["modelo_id"], M2_ID)

    def test_dossier_separates_retrospective_replay_and_experimental_inference(self):
        dossier = gerar_dossie_com_previsao(self.bundle, self.service, self.municipality, self.modality, self.instrument_id)
        self.assertEqual(dossier["predicao_retrospectiva"]["status"], "RETROSPECTIVO")
        self.assertEqual(dossier["inferencia_experimental_5aa"]["status"], "EXPERIMENTAL")
        self.assertEqual(dossier["replay_temporal_5aa"]["tipo_resultado"], "REPLAY_TEMPORAL_5AA")
        self.assertEqual(dossier["previsao_operacional"]["status"], "NAO_VALIDADO")
        json.dumps(dossier, ensure_ascii=False)

    def test_missing_municipality_is_explicit_and_serializable(self):
        dossier = gerar_dossie_com_previsao(self.bundle, self.service, "9999999", self.modality)
        self.assertEqual(dossier["status"], "INDISPONIVEL")
        self.assertEqual(dossier["inferencia_experimental_5aa"]["status"], "INVALIDO")
        json.dumps(dossier, ensure_ascii=False)

    def test_unknown_instrument_does_not_fallback_to_another_instrument(self):
        dossier = gerar_dossie_com_previsao(self.bundle, self.service, self.municipality, self.modality, "instrumento-inexistente")
        self.assertEqual(dossier["status"], "INDISPONIVEL")
        self.assertEqual(dossier["codigo_erro"], "INSTRUMENTO_NAO_ENCONTRADO")


if __name__ == "__main__":
    unittest.main()

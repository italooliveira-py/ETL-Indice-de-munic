from __future__ import annotations

import sys
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import experimento_velocidade_transicao_5p as experiment  # noqa: E402
from experimento_velocidade_transicao_5p import build_phase1, phase2_allowed, reconcile_target, run_phase2_if_approved  # noqa: E402


class TestReconcileTarget(unittest.TestCase):
    def test_strict_post_event_excludes_prior_simultaneous_and_no_event(self) -> None:
        events = pd.DataFrame(
            [
                {"nr_convenio": "A", "classificacao_evento": "E-A", "data_assinatura": "2020-01-01", "primeira_em_execucao": "2020-02-01", "tempo_ate_execucao_dias": "31", "particao_5n": "validation", "evento_anterior_assinatura": "False", "evento_simultaneo_assinatura": "False"},
                {"nr_convenio": "B", "classificacao_evento": "E-B", "data_assinatura": "2020-01-01", "primeira_em_execucao": "2020-01-01", "tempo_ate_execucao_dias": "0", "particao_5n": "validation", "evento_anterior_assinatura": "False", "evento_simultaneo_assinatura": "True"},
                {"nr_convenio": "C", "classificacao_evento": "E-C", "data_assinatura": "2020-01-01", "primeira_em_execucao": "2019-12-31", "tempo_ate_execucao_dias": "-1", "particao_5n": "validation", "evento_anterior_assinatura": "True", "evento_simultaneo_assinatura": "False"},
                {"nr_convenio": "D", "classificacao_evento": "E-E", "data_assinatura": "2020-01-01", "primeira_em_execucao": "", "tempo_ate_execucao_dias": "", "particao_5n": "validation", "evento_anterior_assinatura": "False", "evento_simultaneo_assinatura": "False"},
            ]
        )
        result = reconcile_target(events)
        self.assertEqual(result["nr_convenio"].tolist(), ["A"])
        self.assertEqual(result["duracao_dias"].tolist(), [31])
        self.assertEqual(result["y_rapido_365"].tolist(), [1])
        self.assertEqual(result["elegivel_principal"].tolist(), [True])

    def test_date_mismatch_is_not_eligible(self) -> None:
        events = pd.DataFrame([{"nr_convenio": "X", "classificacao_evento": "E-A", "data_assinatura": "2020-01-01", "primeira_em_execucao": "2020-02-01", "tempo_ate_execucao_dias": "30", "particao_5n": "train", "evento_anterior_assinatura": "False", "evento_simultaneo_assinatura": "False"}])
        self.assertTrue(reconcile_target(events).empty)

    def test_phase1_real_population_contract(self) -> None:
        summary = build_phase1()
        self.assertEqual(summary["population_original"], 5601)
        self.assertEqual(summary["observed_event_candidates"], 4473)
        self.assertEqual(summary["main_model_population"], 4242)
        self.assertEqual(summary["simultaneous_sensitivity"], 15)
        self.assertEqual(summary["previous_event_excluded"], 218)
        self.assertTrue(all(summary["gates"][gate] == "PASS" for gate in ("P1", "P2", "P3")))

    def test_phase2_is_blocked_when_any_pretraining_gate_fails(self) -> None:
        self.assertFalse(phase2_allowed({"P1": "PASS", "P2": "FAIL", "P3": "PASS"}))

    def test_phase2_real_run_is_conditioned_on_approved_gates(self) -> None:
        build_phase1()
        result = run_phase2_if_approved()
        self.assertTrue(result["training_executed"])
        self.assertIn(result["scientific_decision"], {"MVP EXPERIMENTAL DEMONSTRADO", "MVP EXPERIMENTAL SEM GANHO", "NO-GO"})
        self.assertGreater(result["regression_rows"], 0)
        self.assertGreater(result["classification_rows"], 0)

    def test_phase2_reads_persisted_failed_gate_and_does_not_train(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            (output / "fase1_manifesto.json").write_text(json.dumps({"gates": {"P1": "PASS", "P2": "FAIL", "P3": "PASS"}}), encoding="utf-8")
            pd.DataFrame().to_parquet(output / "matriz_experimental.parquet")
            with patch.object(experiment, "OUT", output):
                result = run_phase2_if_approved()
            self.assertFalse(result["training_executed"])
            self.assertFalse((output / "metricas_regressao.csv").exists())


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import math
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from auditar_granularidade_municipal_5u import (  # noqa: E402
    build_test_coverage_bands,
    build_frontend_contract,
    build_granularity_decision,
    build_coverage_municipality_modality,
    build_metrics_by_modality,
    build_metrics_by_municipality,
    diagnose_municipal_variable,
    load_municipal_importance,
    OUT,
    generate_outputs,
    reconstruct_audit_frame,
    reproduce_global_metrics,
    validate_source_contracts,
)


class TestAuditoriaGranularidadeMunicipal5U(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.contract = validate_source_contracts()
        cls.audit = reconstruct_audit_frame()

    def test_inspected_schema_has_individual_predictions_and_required_fields(self) -> None:
        self.assertTrue(self.contract["predictions_individual"])
        self.assertTrue(self.contract["stable_instrument_key"])
        self.assertTrue(self.contract["municipality_code_available"])
        self.assertTrue(self.contract["modality_available"])
        self.assertTrue(self.contract["partitions_available"])
        self.assertEqual(self.contract["population_main"], 4242)
        self.assertEqual(self.contract["partitions"], {"train": 2700, "validation": 947, "test": 595})

    def test_reconstructed_evaluation_frame_is_unique_and_partitioned(self) -> None:
        self.assertEqual(len(self.audit), 1542)
        self.assertEqual(self.audit["id_instrumento"].nunique(), 1542)
        self.assertEqual(self.audit.groupby("particao").size().to_dict(), {"test": 595, "validation": 947})
        self.assertFalse(self.audit["id_instrumento"].duplicated().any())
        self.assertTrue((self.audit["erro_absoluto_dias"] >= 0).all())
        self.assertTrue((self.audit["y_previsto_dias"] >= 0).all())
        self.assertTrue(self.audit["codigo_ibge"].notna().all())
        self.assertTrue(self.audit["modalidade"].notna().all())

    def test_global_metrics_match_persisted_5q_and_published_rounding(self) -> None:
        metrics = reproduce_global_metrics(self.audit)
        self.assertAlmostEqual(metrics["test_mae_calculated"], 227.91439813763233, places=12)
        self.assertAlmostEqual(metrics["test_mae_persisted"], metrics["test_mae_calculated"], places=12)
        self.assertLessEqual(abs(metrics["test_mae_calculated"] - 227.914), 0.0005)
        self.assertTrue(metrics["test_mae_reconciled"])
        self.assertFalse(metrics["negative_predictions"])

    def test_municipality_metrics_include_all_codes_and_test_coverage_bands(self) -> None:
        result = build_metrics_by_municipality(self.audit)
        self.assertEqual(len(result), 223)
        self.assertEqual(result["codigo_ibge"].nunique(), 223)
        self.assertTrue(set(result["faixa_n_teste"]).issubset({"0", "1-4", "5-9", "10-19", "20+"}))
        bands = build_test_coverage_bands(result)
        self.assertEqual(set(bands["faixa_n_teste"]), {"0", "1-4", "5-9", "10-19", "20+"})
        self.assertEqual(int(bands["n_municipios"].sum()), 223)
        self.assertEqual(result["n_teste"].sum(), 595)
        self.assertTrue((result["n_treino"] >= 0).all())
        self.assertTrue((result["n_validacao"] >= 0).all())
        self.assertTrue(result.loc[result["n_teste"] == 0, "mae_teste"].isna().all())

    def test_modality_metrics_exclude_unmodelled_term_of_commitment(self) -> None:
        result = build_metrics_by_modality(self.audit)
        self.assertEqual(set(result["modalidade"]), {"CONTRATO DE REPASSE", "CONVENIO"})
        self.assertEqual(result["n_teste"].sum(), 595)
        self.assertTrue((result["n_validacao"] > 0).all())

    def test_municipality_modality_coverage_preserves_historical_zero_support(self) -> None:
        result = build_coverage_municipality_modality(self.audit)
        self.assertTrue((result["modalidade"] == "TERMO DE COMPROMISSO").any())
        term = result[result["modalidade"] == "TERMO DE COMPROMISSO"]
        self.assertTrue((term["n_modelado_5p"] == 0).all())
        self.assertEqual(result["n_teste"].sum(), 595)

    def test_weighted_municipality_mae_matches_aggregate(self) -> None:
        result = build_metrics_by_municipality(self.audit)
        observed = result[result["n_teste"] > 0]
        weighted = (observed["mae_teste"] * observed["n_teste"]).sum() / observed["n_teste"].sum()
        self.assertAlmostEqual(weighted, 227.91439813763233, places=12)

    def test_ibge_importance_is_recovered_from_original_source(self) -> None:
        source = load_municipal_importance()
        row = source[source["variavel"].eq("codigo_ibge")].iloc[0]
        diagnosis = diagnose_municipal_variable(self.audit)
        self.assertEqual(diagnosis["importance"]["modelo"], row["modelo"])
        self.assertEqual(diagnosis["importance"]["particao"], row["particao"])
        self.assertAlmostEqual(diagnosis["importance"]["media"], float(row["importancia_media_neg_mae"]), places=15)
        self.assertAlmostEqual(diagnosis["importance"]["desvio_padrao"], float(row["desvio_padrao"]), places=15)
        self.assertEqual(diagnosis["importance"]["metodo"], "sklearn.inspection.permutation_importance")
        self.assertEqual(diagnosis["importance"]["n_repeticoes"], 5)
        self.assertEqual(diagnosis["importance"]["escala"], "neg_mean_absolute_error")
        self.assertEqual(diagnosis["importance"]["escala_alvo"], "dias")
        self.assertEqual(diagnosis["importance"]["escala_saida_estimador"], "log1p(dias)")
        self.assertFalse(diagnosis["importance"]["comparavel_ao_mae_publicado_em_dias"])

    def test_ibge_diagnosis_does_not_claim_incremental_gain(self) -> None:
        diagnosis = diagnose_municipal_variable(self.audit)
        self.assertTrue(diagnosis["codigo_ibge_no_modelo"])
        self.assertGreaterEqual(diagnosis["prediction_variation"]["n_valores_unicos"], 1)
        self.assertEqual(
            diagnosis["ganho_incremental"],
            "GANHO INCREMENTAL DA VARIÁVEL MUNICIPAL: NÃO IDENTIFICADO",
        )
        self.assertFalse(diagnosis["ganho_incremental_demonstrado"])

    def test_granularity_decisions_and_frontend_states_are_explicit(self) -> None:
        decisions = build_granularity_decision(self.audit)
        self.assertEqual(set(decisions["criterio"]), {"D1", "D2", "D3", "D4", "D5"})
        self.assertEqual(decisions.set_index("criterio").loc["D3", "classificacao"], "INCONCLUSIVA")
        self.assertIn(decisions.set_index("criterio").loc["D1", "classificacao"], {"VIÁVEL", "PARCIAL"})
        contract = build_frontend_contract()
        for state in (
            "Histórico municipal disponível",
            "Histórico municipal insuficiente",
            "Estimativa experimental tecnicamente disponível",
            "Estimativa personalizada não validada",
            "Modalidade não suportada",
            "Modelo indisponível",
            "Dados insuficientes",
        ):
            self.assertIn(state, contract)

    def test_generated_namespace_has_all_products_and_consistent_hashes(self) -> None:
        result = generate_outputs()
        expected = {
            "base_auditoria.csv",
            "RELATORIO_ETAPA5U_GRANULARIDADE.md",
            "metricas_por_municipio.csv",
            "metricas_por_modalidade.csv",
            "cobertura_municipio_modalidade.csv",
            "diagnostico_variavel_municipal.md",
            "matriz_decisao_granularidade.csv",
            "contrato_consulta_frontend.md",
            "manifesto_artefatos.json",
            "checksums.sha256",
            "CHECKPOINT_ETAPA5U.md",
        }
        self.assertEqual(set(result["artifacts"]), expected)
        self.assertTrue(all((OUT / name).exists() for name in expected))
        manifest = json.loads((OUT / "manifesto_artefatos.json").read_text(encoding="utf-8"))
        self.assertTrue(manifest["test_reutilizado"])
        self.assertEqual(len(manifest["hashed_artifacts"]), len(set(manifest["hashed_artifacts"])))
        self.assertNotIn("checksums.sha256", manifest["hashed_artifacts"])
        checksum_lines = (OUT / "checksums.sha256").read_text(encoding="utf-8").splitlines()
        for line in checksum_lines:
            digest, relative = line.split("  ", 1)
            actual = hashlib.sha256((OUT / relative).read_bytes()).hexdigest()
            self.assertEqual(digest, actual)

    def test_report_declares_decisions_and_restrictions(self) -> None:
        generate_outputs()
        report = (OUT / "RELATORIO_ETAPA5U_GRANULARIDADE.md").read_text(encoding="utf-8")
        for token in ("D1", "D2", "D3", "D4", "D5", "test_reutilizado", "não desserializa", "não treinou"):
            self.assertIn(token, report)

    def test_generation_blocks_when_global_metric_reconciliation_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with patch("auditar_granularidade_municipal_5u.OUT", Path(temporary)):
                with patch(
                    "auditar_granularidade_municipal_5u.reproduce_global_metrics",
                    return_value={"test_mae_reconciled": False, "validation_mae_reconciled": True},
                ):
                    with self.assertRaisesRegex(ValueError, "global metric reconciliation"):
                        generate_outputs()
            self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_source_validation_rejects_partition_overlap_and_target_drift(self) -> None:
        import auditar_granularidade_municipal_5u as audit_module

        original = audit_module._read_sources()
        overlap = {key: value.copy(deep=True) if isinstance(value, pd.DataFrame) else value for key, value in original.items()}
        overlap["partitions"] = {key: value.copy(deep=True) for key, value in original["partitions"].items()}
        overlap["partitions"]["test"].loc[0, "nr_convenio"] = overlap["partitions"]["validation"].iloc[0]["nr_convenio"]
        with patch("auditar_granularidade_municipal_5u._read_sources", return_value=overlap):
            with self.assertRaises(ValueError):
                validate_source_contracts()

        drift = {key: value.copy(deep=True) if isinstance(value, pd.DataFrame) else value for key, value in original.items()}
        drift["predictions"] = original["predictions"].copy(deep=True)
        selected = drift["predictions"].index[
            drift["predictions"]["cenario"].eq("S4")
            & drift["predictions"]["modelo"].eq("RandomForest")
            & drift["predictions"]["transformacao"].eq("log1p")
            & drift["predictions"]["particao"].eq("test_reutilizado")
        ][0]
        drift["predictions"].loc[selected, "duracao_observada"] += 1
        with patch("auditar_granularidade_municipal_5u._read_sources", return_value=drift):
            with self.assertRaises(ValueError):
                validate_source_contracts()

    def test_source_validation_rejects_missing_checksums(self) -> None:
        missing = {"exists": False, "checked": 0, "mismatches": [], "missing": []}
        with patch("auditar_granularidade_municipal_5u._verify_checksums", return_value=missing):
            with self.assertRaisesRegex(ValueError, "checksum evidence"):
                validate_source_contracts()

    def test_municipality_table_labels_historical_and_modeled_universes(self) -> None:
        result = build_metrics_by_municipality(self.audit)
        self.assertIn("n_original_historico", result.columns)
        self.assertIn("n_original_5p", result.columns)
        self.assertIn("modalidades_historicas", result.columns)
        self.assertIn("modalidades_modeladas_5p", result.columns)
        self.assertTrue((result["n_original_historico"] >= result["n_original_5p"]).all())


if __name__ == "__main__":
    unittest.main()

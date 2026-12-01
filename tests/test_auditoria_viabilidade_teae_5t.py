from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from auditar_viabilidade_teae_5t import (  # noqa: E402
    CANDIDATE_STATES,
    PHASES,
    build_d1_episodes,
    build_d2_episodes,
    build_date_groups,
    build_5t,
    build_municipal_modality_coverage,
    build_recurrence,
    classify_signature_position,
    load_sources,
)


def events(rows: list[dict[str, object]]) -> pd.DataFrame:
    return pd.DataFrame(rows)


class TestAuditoriaViabilidadeTEAE5T(unittest.TestCase):
    def test_candidate_contract_contains_exactly_ten_original_states(self) -> None:
        self.assertEqual(sum(len(states) for states in CANDIDATE_STATES.values()), 10)
        self.assertEqual(set(CANDIDATE_STATES), {"TEAE-P", "TEAE-PT", "TEAE-PC"})
        self.assertIn("PROPOSTA_EM_ANALISE", CANDIDATE_STATES["TEAE-P"])
        self.assertIn("PRESTACAO_CONTAS_COMPROVADA_EM_ANALISE", CANDIDATE_STATES["TEAE-PC"])
        self.assertEqual(PHASES["PROPOSTA_EM_ANALISE"], "TEAE-P")

    def test_d1_counts_each_state_interval_without_duplicate_records(self) -> None:
        frame = events([
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "PROPOSTA_EM_ANALISE", "source_row": 1},
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "PROPOSTA_EM_ANALISE", "source_row": 2},
            {"instrument_id": "1", "event_date": "2020-01-05", "state_description": "PROPOSTA_ENVIADA_ANALISE", "source_row": 3},
            {"instrument_id": "1", "event_date": "2020-01-10", "state_description": "ASSINADA", "source_row": 4},
        ])
        episodes = build_d1_episodes(build_date_groups(frame))
        complete = episodes[episodes["episode_status"] == "complete"]
        self.assertEqual(len(complete), 2)
        self.assertEqual(sorted(complete["duration_days"].astype(int)), [4, 5])

    def test_d2_consolidates_same_phase_without_double_counting_days(self) -> None:
        frame = events([
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "PROPOSTA_ENVIADA_ANALISE", "source_row": 1},
            {"instrument_id": "1", "event_date": "2020-01-05", "state_description": "PROPOSTA_EM_ANALISE", "source_row": 2},
            {"instrument_id": "1", "event_date": "2020-01-10", "state_description": "ASSINADA", "source_row": 3},
        ])
        episodes = build_d2_episodes(build_date_groups(frame))
        complete = episodes[episodes["episode_status"] == "complete"]
        self.assertEqual(len(complete), 1)
        self.assertEqual(int(complete.iloc[0]["duration_days"]), 9)
        self.assertIn("PROPOSTA_ENVIADA_ANALISE", complete.iloc[0]["states_sequence"])
        self.assertIn("PROPOSTA_EM_ANALISE", complete.iloc[0]["states_sequence"])

    def test_same_day_ambiguity_does_not_create_episode(self) -> None:
        frame = events([
            {"instrument_id": "1", "event_date": "2020-01-01T08:00:00", "state_description": "PROPOSTA_EM_ANALISE", "source_row": 1},
            {"instrument_id": "1", "event_date": "2020-01-01T10:00:00", "state_description": "PROPOSTA_ENVIADA_ANALISE", "source_row": 2},
            {"instrument_id": "1", "event_date": "2020-01-03", "state_description": "ASSINADA", "source_row": 3},
        ])
        d1 = build_d1_episodes(build_date_groups(frame))
        self.assertFalse((d1["episode_status"] == "complete").any())

    def test_missing_exit_is_not_complete_or_zero(self) -> None:
        frame = events([
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "PLANO_TRABALHO_EM_ANALISE", "source_row": 1},
        ])
        episodes = build_d1_episodes(build_date_groups(frame))
        self.assertEqual(len(episodes), 1)
        self.assertEqual(episodes.iloc[0]["episode_status"], "sem_saida_observada")
        self.assertTrue(pd.isna(episodes.iloc[0]["duration_days"]))

    def test_signature_position_splits_days_before_and_after(self) -> None:
        episodes = pd.DataFrame([{
            "instrument_id": "1", "start_date": pd.Timestamp("2020-01-01"), "end_date": pd.Timestamp("2020-01-10"),
            "episode_status": "complete",
        }])
        signatures = pd.DataFrame([{"instrument_id": "1", "data_assinatura": pd.Timestamp("2020-01-05")}])
        result = classify_signature_position(episodes, signatures)
        self.assertEqual(result.iloc[0]["signature_position"], "atravessa_assinatura")
        self.assertEqual(int(result.iloc[0]["days_before_signature"]), 4)
        self.assertEqual(int(result.iloc[0]["days_after_signature"]), 5)

    def test_signature_position_does_not_extend_episode_to_signature(self) -> None:
        episodes = pd.DataFrame([
            {"instrument_id": "1", "start_date": pd.Timestamp("2020-01-01"), "end_date": pd.Timestamp("2020-01-03"), "episode_status": "complete"},
            {"instrument_id": "2", "start_date": pd.Timestamp("2020-01-07"), "end_date": pd.Timestamp("2020-01-10"), "episode_status": "complete"},
        ])
        signatures = pd.DataFrame([
            {"instrument_id": "1", "data_assinatura": pd.Timestamp("2020-01-05")},
            {"instrument_id": "2", "data_assinatura": pd.Timestamp("2020-01-05")},
        ])
        result = classify_signature_position(episodes, signatures).set_index("instrument_id")
        self.assertEqual(int(result.loc["1", "days_before_signature"]), 2)
        self.assertEqual(int(result.loc["2", "days_after_signature"]), 3)

    def test_d2_preserves_revisits_in_state_sequence(self) -> None:
        frame = events([
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "PROPOSTA_EM_ANALISE", "source_row": 1},
            {"instrument_id": "1", "event_date": "2020-01-02", "state_description": "PROPOSTA_ENVIADA_ANALISE", "source_row": 2},
            {"instrument_id": "1", "event_date": "2020-01-03", "state_description": "PROPOSTA_EM_ANALISE", "source_row": 3},
            {"instrument_id": "1", "event_date": "2020-01-04", "state_description": "ASSINADA", "source_row": 4},
        ])
        episode = build_d2_episodes(build_date_groups(frame)).iloc[0]
        self.assertEqual(episode["states_sequence"], "PROPOSTA_EM_ANALISE;PROPOSTA_ENVIADA_ANALISE;PROPOSTA_EM_ANALISE")

    def test_recurrence_does_not_count_ambiguous_rows_or_unknown_time_as_zero(self) -> None:
        frame = pd.DataFrame([
            {"instrument_id": "1", "phase": "TEAE-PC", "modalidade": "CONVENIO", "codigo_ibge": 1, "episode_status": "ambiguous", "contains_complementation": False, "duration_days": None, "start_state": "PRESTACAO_CONTAS_EM_ANALISE"},
            {"instrument_id": "1", "phase": "TEAE-PC", "modalidade": "CONVENIO", "codigo_ibge": 1, "episode_status": "interrompido_ambiguidade", "contains_complementation": False, "duration_days": None, "start_state": "PRESTACAO_CONTAS_ENVIADA_ANALISE"},
        ])
        result = build_recurrence(frame, pd.DataFrame())
        self.assertEqual(int(result.iloc[0]["n_retornos_analise"]), 0)
        self.assertTrue(pd.isna(result.iloc[0]["tempo_acumulado_analise_dias"]))

    def test_municipal_modality_coverage_keeps_zero_presence_cells_and_denominator(self) -> None:
        events_frame = pd.DataFrame([
            {"instrument_id": "1", "codigo_ibge": 1, "modalidade": "CONVENIO"},
            {"instrument_id": "2", "codigo_ibge": 1, "modalidade": "TERMO DE COMPROMISSO"},
        ])
        d1 = pd.DataFrame([{
            "instrument_id": "1", "codigo_ibge": 1, "modalidade": "CONVENIO", "phase": "TEAE-P",
            "episode_status": "complete", "duration_days": 4,
        }])
        result = build_municipal_modality_coverage(d1, events_frame)
        self.assertEqual(len(result), 6)
        absent = result[(result["modalidade"] == "TERMO DE COMPROMISSO") & (result["phase"] == "TEAE-PT")].iloc[0]
        self.assertEqual(int(absent["n_instrumentos_universo_estrato"]), 1)
        self.assertEqual(int(absent["n_instrumentos_com_presenca"]), 0)
        self.assertEqual(float(absent["cobertura_presenca_percentual"]), 0.0)

    @classmethod
    def setUpClass(cls) -> None:
        cls.sources = load_sources()

    def test_real_population_and_modalities_are_preserved(self) -> None:
        events_frame = self.sources["events"]
        self.assertEqual(events_frame["instrument_id"].nunique(), 5601)
        self.assertEqual(events_frame["codigo_ibge"].nunique(), 223)
        self.assertEqual(events_frame["state_description"].nunique(), 29)
        self.assertEqual(events_frame["modalidade"].nunique(), 3)
        self.assertEqual(len(self.sources["signatures"]), 5601)

    def test_build_isolated_package_has_no_training(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = build_5t(Path(tmp) / "package")
            package = Path(result["output"])
            manifest = json.loads((package / "manifesto.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["population_total"], 5601)
            self.assertEqual(manifest["candidate_state_count"], 10)
            self.assertFalse(manifest["training_executed"])
            self.assertFalse(manifest["git_operations"])
            self.assertTrue((package / "episodios_d1_por_estado.parquet").exists())
            self.assertTrue((package / "episodios_d2_continuos.parquet").exists())
            self.assertTrue((package / "checksums.sha256").exists())
            d1 = pd.read_parquet(package / "episodios_d1_por_estado.parquet")
            self.assertTrue(d1["codigo_ibge"].notna().all())
            self.assertTrue(d1["modalidade"].notna().all())
            self.assertTrue(set(d1["start_state"]).issubset(set(PHASES)))


if __name__ == "__main__":
    unittest.main()

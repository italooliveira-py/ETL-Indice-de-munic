from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from catalogar_estados_transicoes_5s import (  # noqa: E402
    MODALITIES,
    build_5s,
    classify_event_groups,
    derive_effective_transitions,
    derive_state_durations,
    group_events_by_date,
    load_sources,
)


def synthetic_events(rows: list[dict[str, object]]) -> pd.DataFrame:
    return pd.DataFrame(rows)


class TestCatalogoEstadosTransicoes5S(unittest.TestCase):
    def test_same_day_distinct_states_are_ambiguous(self) -> None:
        events = synthetic_events([
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "A", "source_row": 1},
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "B", "source_row": 2},
            {"instrument_id": "1", "event_date": "2020-01-02", "state_description": "C", "source_row": 3},
        ])
        groups = group_events_by_date(events)
        classified, _ = classify_event_groups(events)
        transitions = derive_effective_transitions(groups)
        self.assertIn("same_day_ambiguous", set(classified["group_status"]))
        self.assertEqual(len(transitions[transitions["transition_status"] == "effective"]), 0)

    def test_same_day_same_state_is_repetition(self) -> None:
        events = synthetic_events([
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "A", "source_row": 1},
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "A", "source_row": 2},
            {"instrument_id": "1", "event_date": "2020-01-02", "state_description": "B", "source_row": 3},
        ])
        groups = group_events_by_date(events)
        transitions = derive_effective_transitions(groups)
        self.assertEqual(int((transitions["transition_status"] == "same_state_repetition").sum()), 1)
        self.assertEqual(int((transitions["transition_status"] == "effective").sum()), 1)

    def test_ambiguous_group_blocks_transition_and_duration(self) -> None:
        events = synthetic_events([
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "A", "source_row": 1},
            {"instrument_id": "1", "event_date": "2020-01-02", "state_description": "B", "source_row": 2},
            {"instrument_id": "1", "event_date": "2020-01-02", "state_description": "C", "source_row": 3},
            {"instrument_id": "1", "event_date": "2020-01-03", "state_description": "D", "source_row": 4},
            {"instrument_id": "1", "event_date": "2020-01-04", "state_description": "E", "source_row": 5},
        ])
        groups = group_events_by_date(events)
        transitions = derive_effective_transitions(groups)
        durations = derive_state_durations(groups)
        self.assertEqual(int((transitions["transition_status"] == "effective").sum()), 1)
        self.assertFalse(((durations["from_state"] == "A") & durations["duration_days"].notna()).any())
        self.assertTrue(((durations["from_state"] == "D") & durations["duration_status"].eq("complete")).any())

    def test_last_state_has_no_exit_duration(self) -> None:
        events = synthetic_events([
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "A", "source_row": 1},
            {"instrument_id": "1", "event_date": "2020-01-03", "state_description": "B", "source_row": 2},
        ])
        durations = derive_state_durations(group_events_by_date(events))
        last = durations[durations["from_state"] == "B"].iloc[0]
        self.assertEqual(last["duration_status"], "sem_saida_observada")
        self.assertTrue(pd.isna(last["duration_days"]))

    def test_invalid_date_is_a_barrier_not_a_sortable_endpoint(self) -> None:
        events = synthetic_events([
            {"instrument_id": "1", "event_date": "2020-01-01", "state_description": "A", "source_row": 1},
            {"instrument_id": "1", "event_date": None, "state_description": "B", "source_row": 2},
            {"instrument_id": "1", "event_date": "2020-01-03", "state_description": "C", "source_row": 3},
        ])
        transitions = derive_effective_transitions(group_events_by_date(events))
        self.assertFalse(((transitions["state_before"] == "A") & (transitions["state_after"] == "C")).any())

    def test_timestamps_on_same_calendar_day_are_ambiguous(self) -> None:
        events = synthetic_events([
            {"instrument_id": "1", "event_date": "2020-01-01T08:00:00", "state_description": "A", "source_row": 1},
            {"instrument_id": "1", "event_date": "2020-01-01T10:00:00", "state_description": "B", "source_row": 2},
        ])
        groups = group_events_by_date(events)
        transitions = derive_effective_transitions(groups)
        self.assertEqual(set(groups["group_status"]), {"same_day_ambiguous"})
        self.assertEqual(int((transitions["transition_status"] == "effective").sum()), 0)

    @classmethod
    def setUpClass(cls) -> None:
        cls.data = load_sources()

    def test_real_source_population_contract(self) -> None:
        events = self.data["events"]
        self.assertEqual(events["instrument_id"].nunique(), 5601)
        self.assertEqual(events["codigo_ibge"].nunique(), 223)
        self.assertEqual(events["state_description"].nunique(), 29)
        self.assertEqual(set(events["modalidade"].dropna()), {"CONTRATO DE REPASSE", "CONVENIO", "TERMO DE COMPROMISSO"})

    def test_real_source_same_day_reconciliation(self) -> None:
        audit = self.data["transition_reference"]
        self.assertEqual(int(audit["same_day_ambiguous"].fillna(False).astype(bool).sum()), 35018)
        events = self.data["events"].sort_values(["instrument_id", "event_date", "source_row"], kind="stable")
        previous = events.groupby("instrument_id", sort=False).shift(1)
        same_day = events["event_date"].eq(previous["event_date"])
        same_state = events["state_description"].eq(previous["state_description"])
        self.assertEqual(int((same_day & same_state).sum()), 14473)

    def test_all_modalities_are_preserved(self) -> None:
        self.assertEqual(set(self.data["events"]["modalidade"].dropna()), {"CONTRATO DE REPASSE", "CONVENIO", "TERMO DE COMPROMISSO"})

    def test_build_emits_required_namespace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = build_5s(Path(tmp) / "package")
            self.assertEqual(result["population_total"], 5601)
            self.assertFalse(result["training_executed"])
            package = Path(result["output"])
            required = {
                "catalogo_29_estados.csv", "matriz_transicoes_efetivas.csv", "matriz_estados_modalidades.csv",
                "matriz_transicoes_modalidades.csv", "duracoes_por_estado.csv", "perfis_municipais_estados.csv",
                "guia_validacao_innovatis.md", "ficha_validacao_innovatis.csv", "mapa_estados_transicoes.html",
                "RELATORIO_ETAPA5S_ESTADOS_TRANSICOES.md", "CHECKPOINT_CONTINUIDADE_ETAPA5S.md",
                "manifesto.json", "checksums.sha256", "auditoria_reconciliacao_fontes.csv",
            }
            self.assertTrue(required.issubset({p.name for p in package.iterdir()}))
            manifest = json.loads((package / "manifesto.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["state_count"], 29)
            self.assertEqual(manifest["population_total"], 5601)
            self.assertFalse(manifest["training_executed"])
            self.assertFalse(manifest["git_operations"])

            catalogue = pd.read_csv(package / "catalogo_29_estados.csv")
            state_modality = pd.read_csv(package / "matriz_estados_modalidades.csv")
            transition_modality = pd.read_csv(package / "matriz_transicoes_modalidades.csv")
            ficha = pd.read_csv(package / "ficha_validacao_innovatis.csv")
            self.assertEqual(len(catalogue), 29)
            self.assertIn("codigo_original_5m", catalogue.columns)
            self.assertEqual(len(state_modality), 29)
            self.assertTrue(set(MODALITIES).issubset(state_modality.columns))
            self.assertEqual(len(transition_modality), 29 * 29 * 3)
            self.assertEqual(len(ficha), 29 * 8)
            self.assertEqual(set(ficha["resposta"]), {"A validar com especialista"})
            self.assertIn("source_reconciliation", manifest)


if __name__ == "__main__":
    unittest.main()

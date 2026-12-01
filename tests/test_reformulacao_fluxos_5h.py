import importlib.util
from pathlib import Path


MODULE_PATH = Path(__file__).parents[1] / "scripts" / "reformular_fluxos_5h.py"
spec = importlib.util.spec_from_file_location("reformular_fluxos_5h", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(module)


def test_empty_event_source_remains_pending_not_valid_censoring():
    assert module.classify_documentary_status(
        first_event=None,
        has_complete_followup=False,
        source_complete=True,
    ) == "PENDENTE_L2"


def test_event_after_horizon_is_conditional_l1():
    assert module.classify_documentary_status(
        first_event="after_365",
        has_complete_followup=True,
        source_complete=True,
    ) == "L1_CONDICIONAL"


def test_snapshot_without_entry_and_exit_timestamps_is_not_transition():
    assert module.transition_reconstructible(None, None) is False


def test_reconciliation_keeps_original_5f1_classification_separate():
    inventory, events, snapshot, manifest = module.load_core()
    reconciliation, _, _, _ = module.build_reconciliation(inventory, events, snapshot, manifest)
    assert "classificacao_5f1_preservada" in reconciliation.columns
    assert reconciliation["classificacao_5f1_preservada"].notna().any()
    assert "classificacao_5f1_preservada.1" not in reconciliation.columns


def test_event_log_preserves_all_local_financial_events():
    inventory, events, snapshot, manifest = module.load_core()
    _, event_log, duplicates, _ = module.build_reconciliation(inventory, events, snapshot, manifest)
    assert len(event_log) == len(events)
    assert duplicates.empty

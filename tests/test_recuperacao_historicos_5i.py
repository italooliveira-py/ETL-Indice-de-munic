import importlib.util
from pathlib import Path


MODULE_PATH = Path(__file__).parents[1] / "scripts" / "recuperar_historicos_5i.py"
spec = importlib.util.spec_from_file_location("recuperar_historicos_5i", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(module)


def test_source_classification_requires_content_and_history():
    assert module.classify_source(accessible=True, content_recovered=True, historical=True) == "F1"
    assert module.classify_source(accessible=True, content_recovered=True, historical=False) == "F2"
    assert module.classify_source(accessible=True, content_recovered=False, historical=True) == "F3"
    assert module.classify_source(accessible=False, content_recovered=False, historical=False) == "F4"


def test_empty_financial_response_is_incomplete_followup():
    assert module.classify_followup(has_positive_event=False, verified_coverage=False, concurrent=False) == "C2"


def test_verified_no_event_is_c1_only_with_documented_coverage():
    assert module.classify_followup(has_positive_event=False, verified_coverage=True, concurrent=False) == "C1"


def test_concurrent_event_has_priority_over_empty_followup():
    assert module.classify_followup(has_positive_event=False, verified_coverage=True, concurrent=True) == "C4"

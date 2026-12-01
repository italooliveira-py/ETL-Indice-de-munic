from pathlib import Path

from scripts.ampliar_siconfi_4p import VERSION


def test_namespace_is_isolated():
    assert VERSION == "4p1a7c9e3b5d0f2e6a8c"


def test_official_api_is_used():
    text = Path("scripts/ampliar_siconfi_4p.py").read_text(encoding="utf-8")
    assert "apidatalake.tesouro.gov.br" in text
    assert "time.sleep(1.05)" in text

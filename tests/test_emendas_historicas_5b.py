import pandas as pd

from scripts.auditar_emendas_historicas_5b import (
    classify_territorial_relation,
    exclude_future_events,
    historical_window,
)


def test_explicit_beneficiary_is_r1():
    assert classify_territorial_relation("2500106", None, 0) == "R1"


def test_missing_territory_is_r4():
    assert classify_territorial_relation(None, None, 0) == "R4"


def test_future_events_are_excluded():
    events = pd.DataFrame({"data_evento": pd.to_datetime(["2020-01-01", "2020-02-01"]), "valor": [1, 2]})
    out = exclude_future_events(events, pd.Timestamp("2020-01-15"))
    assert len(out) == 1
    assert out.iloc[0].valor == 1


def test_historical_window_is_four_years_before_reference():
    assert historical_window(2020) == (2017, 2020)

import numpy as np
import pandas as pd
import pytest

from e08_temporal.contexto import join_context
from e08_temporal.experimento import observable_training, paired_gain


def snapshot(date="2023-04-01"):
    return pd.DataFrame([{"codigo_ibge": "2507507", "available_at": date, "ano_base": 2022,
                          "capag": "A", "endividamento": .3, "poupanca": .8,
                          "liquidez": .2, "populacao": 800000}])


def test_current_fiscal_snapshot_cannot_reach_historical_instrument():
    instruments = pd.DataFrame({"codigo_ibge": ["2507507"] * 3,
                                "data_assinatura": pd.to_datetime(["2023-05-01", "2022-12-31", "2026-05-01"])})
    result = join_context(instruments, snapshot())
    assert result.capag.iloc[0] == "A"
    assert pd.isna(result.capag.iloc[1])
    assert pd.isna(result.capag.iloc[2])  # fotografia expirada


def test_future_event_is_purged_even_when_signature_is_in_training_year():
    frame = pd.DataFrame({"data_assinatura": pd.to_datetime(["2018-01-01"] * 2),
                          "data_primeiro_EM_EXECUCAO": pd.to_datetime(["2019-12-31", "2020-01-01"])})
    assert observable_training(frame, "2020-01-01").index.tolist() == [0]


@pytest.mark.parametrize("date", [None, "2022-12-01"])
def test_unproven_publication_is_rejected(date):
    instruments = pd.DataFrame({"codigo_ibge": ["2507507"], "data_assinatura": pd.to_datetime(["2023-05-01"])})
    with pytest.raises(ValueError):
        join_context(instruments, snapshot(date))


def test_paired_bootstrap_reports_days_saved_with_correct_sign():
    result = paired_gain(np.array([10., 20.]), np.array([10., 20.]), np.array([15., 25.]), ["a", "b"])
    assert result["days"] == result["lower"] == result["upper"] == 5

import numpy as np
import pandas as pd
import pytest

from primeiro_recurso.dados import expand, prepare
from primeiro_recurso.modelos import at_date, conditional, from_hazards


def tables(paid="15/03/2020", value="100,00", declared="100,00", status="Em execução", terminal=None):
    proposals = pd.DataFrame([{"ID_PROPOSTA": "p1", "COD_MUNIC_IBGE": "2507507", "MUNIC_PROPONENTE": "João Pessoa", "MODALIDADE": "CONVENIO"}])
    agreements = pd.DataFrame([{"NR_CONVENIO": "1", "ID_PROPOSTA": "p1", "DIA_ASSIN_CONV": "01/01/2020", "SIT_CONVENIO": status, "VL_DESEMBOLSADO_CONV": declared}])
    payments = pd.DataFrame([{"ID_DESEMBOLSO": "d1", "NR_CONVENIO": "1", "DATA_DESEMBOLSO": paid, "VL_DESEMBOLSADO": value}] if paid else [],
                            columns=["ID_DESEMBOLSO", "NR_CONVENIO", "DATA_DESEMBOLSO", "VL_DESEMBOLSADO"])
    history = pd.DataFrame([{"ID_PROPOSTA": "p1", "NR_CONVENIO": "1", "DIA_HISTORICO_SIT": terminal, "HISTORICO_SIT": "CONVENIO_ANULADO"}] if terminal else [],
                           columns=["ID_PROPOSTA", "NR_CONVENIO", "DIA_HISTORICO_SIT", "HISTORICO_SIT"])
    return proposals, agreements, payments, history


def prepared(**kwargs):
    return prepare(*tables(**kwargs), pd.Timestamp("2021-01-01"), complete_registry=True)


def test_absence_requires_complete_financial_registry_not_just_missing_rows():
    data = tables(paid=None, declared="")
    not_proven = prepare(*data, pd.Timestamp("2021-01-01"))
    assert not_proven.reason.iloc[0] == "cobertura_financeira_nao_comprovada"
    proven = prepare(*data, pd.Timestamp("2021-01-01"), complete_registry=True)
    assert proven.reason.iloc[0] == ""
    assert pd.isna(proven.declared_cents.iloc[0])  # Não inventa valor contábil zero.
    assert pd.isna(proven.first_paid.iloc[0])


def test_positive_declared_total_without_matching_transaction_is_rejected():
    result = prepared(paid=None)
    assert result.reason.iloc[0] == "total_nao_conciliado"


def test_pre_signature_payment_is_not_clipped_to_zero_days():
    result = prepared(paid="31/12/2019")
    assert result.reason.iloc[0] == "evento_financeiro_inconsistente"
    assert pd.isna(result.first_paid.iloc[0])


def test_terminal_without_date_is_not_censored_as_an_ordinary_pending():
    result = prepared(paid=None, declared="", status="Convênio Anulado")
    assert result.reason.iloc[0] == "terminal_sem_data"


def test_terminal_timestamp_is_a_competing_event_and_stops_person_periods():
    result = prepared(paid=None, declared="", status="Convênio Anulado", terminal="15/03/2020 10:20:30")
    assert result.reason.iloc[0] == ""
    periods = expand(result, "2021-01-01")
    assert periods.y.tolist() == [0, 0, 2]


def test_future_payment_is_not_visible_at_training_origin():
    result = prepared(paid="15/03/2020")
    periods = expand(result, "2020-03-01")
    assert periods.y.tolist() == [0, 0]
    assert periods.period.max() == 2


@pytest.mark.parametrize("paid", [None, "15/01/2020"])
def test_partial_month_is_excluded_equally_for_events_and_non_events(paid):
    result = prepared(paid=paid, declared="100,00" if paid else "")
    assert expand(result, "2020-01-20").empty


def test_same_day_terminal_and_payout_does_not_guess_event_order():
    result = prepared(status="Convênio Anulado", terminal="15/03/2020 16:00:00")
    assert result.reason.iloc[0] == "eventos_simultaneos"


def test_competing_curves_conserve_probability_and_are_monotone():
    hazards = np.tile([.7, .1, .2], (1, 36, 1))
    paid, terminal, waiting = from_hazards(hazards)
    assert np.allclose(paid + terminal + waiting, 1)
    assert np.all(np.diff(paid[0]) >= 0)
    assert np.all(np.diff(terminal[0]) >= 0)
    assert np.all(np.diff(waiting[0]) <= 0)
    assert paid[0, -1] < .5  # Não pressupõe que todos receberão.


def test_conditional_probability_conditions_on_neither_event():
    curves = tuple(array[0] for array in from_hazards(np.tile([.7, .1, .2], (1, 36, 1))))
    result = conditional(curves, "2020-01-01", "2020-07-01", 6)
    assert result == pytest.approx((.1 / .3) * (1 - .7 ** 6))
    assert at_date(curves, "2020-01-01", "2023-02-01") is None
    assert conditional(curves, "2020-01-01", "2022-12-01", 6) is None


def test_history_includes_only_payments_observed_before_signature():
    p, a, d, h = tables()
    p = pd.concat([p, p.assign(ID_PROPOSTA="p2")], ignore_index=True)
    a = pd.concat([a, a.assign(NR_CONVENIO="2", ID_PROPOSTA="p2", DIA_ASSIN_CONV="01/02/2020", VL_DESEMBOLSADO_CONV="")], ignore_index=True)
    result = prepare(p, a, d, h, pd.Timestamp("2021-01-01"), complete_registry=True)
    assert result.loc[result.id.eq("2"), "prior_payments"].iloc[0] == 0


def test_duplicate_disbursements_are_quarantined_instead_of_double_counted():
    p, a, d, h = tables()
    d = pd.concat([d, d], ignore_index=True)
    result = prepare(p, a, d, h, pd.Timestamp("2021-01-01"), complete_registry=True)
    assert result.reason.iloc[0] != ""
    assert pd.isna(result.first_paid.iloc[0])

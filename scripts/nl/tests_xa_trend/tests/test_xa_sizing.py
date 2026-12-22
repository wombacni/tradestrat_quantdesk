"""Availability, volatility, class budgets, tranches and the first fill."""

import dataclasses

import numpy as np
import pandas as pd
import pytest
from made_up import REAL, nyse_days, universe, walks
from tests_xa_trend import rule, sessions

PARAMS = REAL.rule


def test_available_needs_the_given_number_of_returns():
    returns = pd.DataFrame({"SYN": [np.nan, np.nan, 0.01, 0.0, -0.02, 0.01]})
    assert rule.available(returns, 3)["SYN"].tolist() == [False] * 4 + [True] * 2


def test_ewma_vol_by_hand():
    returns = pd.DataFrame({"SYN": [np.nan, 0.01, -0.02]})
    decay = 60 / 61                                     # com = 60: alpha = 1 / 61
    expected = np.sqrt((0.02**2 + decay * 0.01**2) / (1 + decay))
    vol = rule.ewma_vol(returns, 60)["SYN"]
    assert np.isnan(vol.iloc[0])
    assert vol.iloc[1] == pytest.approx(0.01)
    assert vol.iloc[2] == pytest.approx(expected)


def test_class_budgets_by_hand():
    swing = np.array([1.0, -1.0, 1.0, -1.0])
    window = np.column_stack([0.01 * swing, 0.02 * swing, 0.03 * swing])
    vol = np.array([0.01, 0.02, 0.03])
    classes = np.array(["equity", "equity", "rates"])
    # inside equity b = (2/3, 1/3): basket +-0.04/3; rates basket +-0.03
    # budgets ~ 1/sd: 75 : 100/3, so 9/13 and 4/13
    assert rule.risk_weights(window, vol, classes) == pytest.approx([6 / 13, 3 / 13, 4 / 13])


def test_one_class_alone_takes_the_whole_budget():
    swing = np.array([1.0, -1.0, 1.0, -1.0])
    window = np.column_stack([0.01 * swing, 0.02 * swing])
    got = rule.risk_weights(window, np.array([0.01, 0.02]), np.array(["rates", "rates"]))
    assert got == pytest.approx([2 / 3, 1 / 3])


def test_zero_volatility_is_refused():
    window = np.zeros((4, 1))
    with pytest.raises(ValueError, match="zero volatility"):
        rule.risk_weights(window, np.array([0.0]), np.array(["rates"]))
    with pytest.raises(ValueError, match="basket"):
        rule.risk_weights(window, np.array([0.01]), np.array(["rates"]))


def test_tranches_replace_the_oldest_and_the_first_row_sets_all():
    targets = np.array([[4.0], [8], [0], [0], [0], [12]])
    assert rule.tranche_average(targets, 4)[:, 0].tolist() == [4, 5, 4, 3, 2, 3]


# --------------------------------------------------------------------------------- the book
SMALL = dataclasses.replace(PARAMS, min_markets=2, min_returns=30, basket_window=20,
                            lookbacks={"fast": (5, 10), "slow": (15, 20)})
TOY = universe("toy", "etf", {"equity": 2, "rates": 1}, ["SYNA", "SYNB", "SYNC"])


def toy_data():
    days = nyse_days("2018-01-02", "2018-08-31")
    prices = walks(days, TOY.markets, seed=3, late={"SYNC": 60})
    rf = pd.Series(0.0, index=days)
    return days, prices, rf, sessions.calendar_for(days, "etf", REAL.nyse)


def test_the_book_starts_at_the_first_fill_day_with_enough_markets():
    days, prices, rf, calendar = toy_data()
    book = rule.book_weights(prices, rf, calendar, TOY, SMALL, version="static")
    rows = days[sessions.fill_row_mask(days, calendar, SMALL.fill_sessions)]
    # SYNA and SYNB have 30 returns from row 30 on; SYNC only from row 90 on
    assert book.index[0] == rows[rows >= days[30]][0]
    assert (book.loc[book.index < days[90], "SYNC"] == 0).all()
    assert book.index.isin(rows).all() and len(book) == (rows >= book.index[0]).sum()


def test_the_first_row_is_the_target_of_that_day_and_static_weights_sum_to_one():
    days, prices, rf, calendar = toy_data()
    book = rule.book_weights(prices, rf, calendar, TOY, SMALL, version="static")
    returns = rule.daily_returns(prices)
    at = days.get_loc(book.index[0])
    vol = rule.ewma_vol(returns, SMALL.vol_com).iloc[at].to_numpy()[:2]
    b = (1 / vol) / (1 / vol).sum()
    # equity is the only class with available markets: its budget is 1
    assert book.iloc[0].to_numpy() == pytest.approx([b[0], b[1], 0.0])
    assert book.sum(axis=1).to_numpy() == pytest.approx(np.ones(len(book)))


def test_a_trend_book_is_the_target_times_s_and_the_rest_is_cash():
    days, prices, rf, calendar = toy_data()
    kwargs = {"rule": "moving_average", "speed": "fast"}
    book = rule.book_weights(prices, rf, calendar, TOY, SMALL, version="long", **kwargs)
    static = rule.book_weights(prices, rf, calendar, TOY, SMALL, version="static")
    both = rule.book_weights(prices, rf, calendar, TOY, SMALL, version="long_short", **kwargs)
    assert (book >= 0).all().all() and (book <= static + 1e-15).all().all()
    # s(long-short) = 2 s(long) - 1 market by market, on every tranche
    assert both.to_numpy() == pytest.approx((2 * book - static).to_numpy())


def test_no_rows_without_enough_markets():
    days, prices, rf, calendar = toy_data()
    params = dataclasses.replace(SMALL, min_markets=4)
    assert rule.book_weights(prices, rf, calendar, TOY, params, version="static").empty


def test_versions_and_parameters_must_fit():
    days, prices, rf, calendar = toy_data()
    with pytest.raises(ValueError, match="static takes no rule"):
        rule.book_weights(prices, rf, calendar, TOY, SMALL, version="static", rule="breakout",
                          speed="fast")
    with pytest.raises(ValueError, match="version"):
        rule.book_weights(prices, rf, calendar, TOY, SMALL, version="short")


def test_fixed_mix_starts_when_all_its_markets_have_a_price():
    days, prices, _, calendar = toy_data()
    mix = rule.fixed_weights(prices, calendar, {"SYNA": 0.6, "SYNC": 0.4}, PARAMS)
    assert mix.index[0] >= days[60] and (mix == [0.6, 0.4]).all().all()

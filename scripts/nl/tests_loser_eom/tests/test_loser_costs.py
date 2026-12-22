"""One full month through the bench engine, computed again by hand, and a delisted short."""

import functools

import loser_rule as rule
import numpy as np
import pandas as pd
import pytest
from bench import engine
from loser_toy import HEDGE, sessions, toy_data, toy_panel

COSTS = engine.Costs(bps={HEDGE: 2, "*": 5}, borrow_bps=50, financing_spread=0.025)
RF = 0.0001


def run(data, delisting=0.0, cell=("decile", "equal", "w9_4")):
    panel = toy_panel(data, eval_start=pd.Timestamp("2005-02-01"))
    w = rule.weights(panel, *cell, hedge=HEDGE)
    return engine.run_weights(panel, w, COSTS, cash="tbill", info=None, lag=1, missing="hold",
                              delisting={"*": delisting})


def test_one_month_by_hand():
    """February 2005, flat prices, T-bill 1 bp a day. Entry fills on the 11th, the window earns
    14, 15, 16, 17, 18 and 22 February (the 21st is a holiday), the exit fills on the 22nd."""
    days = sessions("2004-01-02", "2005-02-28")
    result = run(toy_data(days, rf=RF))
    daily = result.daily
    borrow_day, spread_day = 0.005 / 252, 0.025 / 252
    window = ["2005-02-14", "2005-02-15", "2005-02-16", "2005-02-17", "2005-02-18",
              "2005-02-22"]
    size = 0.0  # long weight and short weight (equal here: nothing moves)
    for d, row in daily.iterrows():
        text = str(d.date())
        inside = text in window
        if inside:
            assert size >= 1.0
            cash = 0.0                                   # long 1.0 leaves no cash
            financing = (size - 1.0) * (RF + spread_day)  # drift only
            borrow = size * borrow_day                   # short proceeds earn nothing
        else:
            cash, financing, borrow = RF, 0.0, 0.0
        pre = cash - financing - borrow
        size = size / (1 + pre)
        cost = 0.0
        if text == "2005-02-11":
            cost, size = 1.0 * 2e-4 + 1.0 * 5e-4, 1.0    # buy 1.0 SPY, short 1.0 losers
        if text == "2005-02-22":
            cost, size = size * 2e-4 + size * 5e-4, 0.0  # close both at the drifted size
        net = (1 + pre) * (1 - cost) - 1
        assert row["cash_income"] == pytest.approx(cash, abs=1e-15), text
        assert row["financing"] == pytest.approx(financing, abs=1e-15), text
        assert row["borrow"] == pytest.approx(borrow, abs=1e-15), text
        assert row["cost"] == pytest.approx(cost, abs=1e-12), text
        assert row["net"] == pytest.approx(net, abs=1e-12), text
        assert row["excess"] == pytest.approx(net - RF, abs=1e-12), text
    # what the month costs against T-bills: 14 bp of trading, borrow, and six days of T-bill
    total = daily["excess"].sum()
    assert total == pytest.approx(-(14e-4 + 6 * borrow_day + 6 * RF), rel=2e-3)


@pytest.mark.parametrize(("delisting", "gain"), [(0.0, 0.0), (-0.3, 0.15)])
def test_a_delisted_short(delisting, gain):
    """SYN00 has its last price on 15 February: the next day the delisting return applies to a
    short of 0.5 of NAV (-30 % of the price is a gain for the short), then the name is gone."""
    days = sessions("2004-01-02", "2005-03-31")
    data = toy_data(days, rf=0.0)
    data["prices"].loc["2005-02-16":, "SYN00"] = np.nan
    result = run(data, delisting=delisting)
    day = pd.Timestamp("2005-02-16")
    held = result.held.loc[day, "SYN00"]
    assert held == pytest.approx(-0.5, abs=1e-4)
    assert result.daily.loc[day, "gross"] == pytest.approx(-held * -delisting, abs=1e-12)
    assert result.daily.loc[day, "gross"] == pytest.approx(gain, abs=1e-4)
    assert result.held.loc["2005-02-17", "SYN00"] == 0
    # the hedge stays at 1.0 of NAV while one short is gone
    assert result.held.loc["2005-02-17", HEDGE] > -result.held.loc["2005-02-17", "SYN01"] + 0.3
    assert result.diagnostics["n_delistings"] == 1


def test_turnover_of_a_month_is_four_times_the_capital():
    days = sessions("2004-01-02", "2005-02-28")
    panel = toy_panel(toy_data(days), eval_start=pd.Timestamp("2005-02-01"))
    signal = functools.partial(rule.weights, hedge=HEDGE)
    result = engine.run_weights(panel, signal(panel, "quintile", "equal", "w9_4"), COSTS,
                                cash="tbill", info=None, lag=1, missing="hold")
    assert result.daily["turnover"].sum() == pytest.approx(4.0, abs=1e-3)
    assert (result.daily["turnover"] > 0).sum() == 2

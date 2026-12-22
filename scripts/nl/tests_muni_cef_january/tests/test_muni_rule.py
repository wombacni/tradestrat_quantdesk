"""Eligibility edges, the choice of losers, and the money path of one window, by hand."""

import numpy as np
import pandas as pd
import pytest
from bench import engine

from tests_muni_cef_january import rule
from tests_muni_cef_january.tests import toy

DAYS = toy.sessions("2005-01-03", "2008-03-31")
DATA_DAY = toy.day("2007-12-28")   # F_in - 1 of the last_session window of January 2008
F_IN = toy.day("2007-12-31")


def _plan(panel, selection="all", entry="last_session", year=2008):
    return next(p for p in rule.plan(panel, selection, entry) if p.year == year)


def _at(day=DATA_DAY) -> int:
    return DAYS.get_loc(day)


# ------------------------------------------------------------------------------ eligibility
@pytest.mark.parametrize("prices_before, eligible", [(250, False), (251, True)])
def test_needs_250_returns_through_the_data_day(prices_before, eligible):
    """250 prices through F_in-1 are 249 returns, 251 prices are 250."""
    prices = toy.flat(DAYS, ["SYNA", "SYNB"])
    prices.iloc[: _at() + 1 - prices_before, 1] = np.nan
    p = _plan(toy.panel(prices))
    assert prices["SYNB"].loc[:DATA_DAY].count() == prices_before
    assert ("SYNB" in p.eligible) is eligible and "SYNA" in p.eligible


@pytest.mark.parametrize("close_raw, eligible", [(4.99, False), (5.00, True)])
def test_raw_close_of_at_least_five(close_raw, eligible):
    prices = toy.flat(DAYS, ["SYNA"])
    raw = toy.flat(DAYS, ["SYNA"])
    raw.loc[DATA_DAY, "SYNA"] = close_raw
    assert ("SYNA" in _plan(toy.panel(prices, close_raw=raw)).eligible) is eligible


def test_later_prices_do_not_matter():
    prices = toy.flat(DAYS, ["SYNA"])
    raw, volume = toy.flat(DAYS, ["SYNA"]), toy.flat(DAYS, ["SYNA"], 100_000.0)
    raw.loc[F_IN:, "SYNA"] = 1.0
    volume.loc[F_IN:, "SYNA"] = 0.0
    assert _plan(toy.panel(prices, close_raw=raw, volume=volume)).eligible == ("SYNA",)


def _median_case(dollars_in_window, dollars_before):
    """``dollars_in_window``: 60 daily dollar volumes, oldest first (price 10 throughout)."""
    prices = toy.flat(DAYS, ["SYNA"])
    volume = toy.flat(DAYS, ["SYNA"], dollars_before / 10.0)
    volume.iloc[_at() - 59 : _at() + 1, 0] = np.asarray(dollars_in_window) / 10.0
    return toy.panel(prices, volume=volume)


def test_median_dollar_volume_over_exactly_60_sessions():
    half = [400_000] * 30 + [600_000] * 30
    # median of 60 = mean of the two middle values = 500,000: eligible (at least). A window of 61
    # sessions would take in the 1 USD day before and give 400,000.
    assert _plan(_median_case(half, 1.0)).eligible == ("SYNA",)
    assert _plan(_median_case([400_000] * 31 + [600_000] * 29, 1.0)).eligible == ()
    # one dollar short
    assert _plan(_median_case([499_999] * 60, 1e9)).eligible == ()
    assert _plan(_median_case([500_000] * 60, 1.0)).eligible == ("SYNA",)


def test_zero_volume_counts_as_zero_and_a_missing_day_is_left_out():
    assert _plan(_median_case([0] * 31 + [9_000_000] * 29, 1e9)).eligible == ()
    p = _median_case([600_000] * 60, 0.0)
    prices = p.prices.copy()
    prices.iloc[_at() - 40 : _at() - 9, 0] = np.nan       # 31 of the 60 sessions without a price
    panel = toy.panel(prices, volume=p.extra["volume"])
    assert _plan(panel).eligible == ("SYNA",)             # median of the 29 days left: 600,000


def test_a_fund_without_a_price_on_the_data_day_is_not_eligible():
    prices = toy.flat(DAYS, ["SYNA", "SYNB"])
    prices.loc[DATA_DAY, "SYNB"] = np.nan
    assert _plan(toy.panel(prices)).eligible == ("SYNA",)


# -------------------------------------------------------------------------------- selection
BASE = toy.day("2006-12-29")   # last session of 2006: the base of January 2008


def _losers(changes: dict, drop_base=()):
    """Funds whose raw close moves from 20 at the base to 20 x (1 + change) on the data day."""
    names = sorted(changes)
    prices = toy.flat(DAYS, names)
    raw = toy.flat(DAYS, names, 20.0)
    for name, change in changes.items():
        raw.loc[BASE + pd.Timedelta(days=1) :, name] = 20.0 * (1.0 + change)
    for name in drop_base:
        prices.loc[BASE, name] = np.nan
        raw.loc[BASE, name] = np.nan
    return toy.panel(prices, close_raw=raw)


def test_floor_half_of_an_odd_number_takes_the_lowest_returns():
    panel = _losers({"SYNA": 0.10, "SYNB": -0.05, "SYNC": 0.0, "SYND": -0.10, "SYNE": 0.05})
    p = _plan(panel, "ytd_losers")
    assert p.selected == ("SYND", "SYNB")               # floor(5 / 2) = 2, lowest first
    assert len(p.eligible) == 5 and p.without_base == ()
    assert _plan(panel, "all").selected == ("SYNA", "SYNB", "SYNC", "SYND", "SYNE")


def test_ties_go_by_ticker():
    p = _plan(_losers({"SYNA": 0.05, "SYNB": -0.10, "SYNC": -0.10, "SYND": -0.10}),
              "ytd_losers")
    assert p.selected == ("SYNB", "SYNC")


def test_a_fund_without_the_base_price_counts_in_n_but_cannot_be_chosen():
    panel = _losers({"SYNA": 0.10, "SYNB": -0.05, "SYNC": 0.0, "SYND": -0.50, "SYNE": 0.05,
                     "SYNF": -0.01}, drop_base=["SYND"])
    p = _plan(panel, "ytd_losers")
    assert p.without_base == ("SYND",) and len(p.eligible) == 6
    # floor(6 / 2) = 3 of the five with a base; n = funds with a base would give only 2
    assert p.selected == ("SYNB", "SYNF", "SYNC")
    assert "SYND" in _plan(panel, "all").selected


def test_the_base_is_the_last_session_of_the_year_two_before():
    panel = _losers({"SYNA": 0.0, "SYNB": 0.0})
    raw = panel.extra["close_raw"].copy()
    raw.loc[BASE, "SYNB"] = 40.0                        # only the base day differs
    p = _plan(toy.panel(panel.prices, close_raw=raw), "ytd_losers")
    assert p.selected == ("SYNB",)


def test_equal_weights_hedge_and_full_book():
    days = DAYS
    names = ["SYNA", "SYNB", "SYNC", toy.HEDGE]
    w = rule.signal(toy.panel(toy.flat(days, names)), "all", "last_session", 1.0)
    row = w.loc[DATA_DAY]
    assert list(w.columns) == names
    assert row[["SYNA", "SYNB", "SYNC"]].tolist() == [1 / 3] * 3 and row[toy.HEDGE] == -1.0
    unhedged = rule.signal(toy.panel(toy.flat(days, names)), "all", "last_session", 0.0)
    assert unhedged.loc[DATA_DAY, toy.HEDGE] == 0.0


def test_hedge_without_a_hedge_instrument_is_refused():
    panel = toy.panel(toy.flat(DAYS, ["SYNA"]))
    with pytest.raises(ValueError, match="no SYNMUB"):
        rule.signal(panel, "all", "last_session", 1.0)
    assert rule.signal(panel, "all", "last_session", 0.0).loc[DATA_DAY, "SYNA"] == 1.0


def test_nothing_eligible_means_no_trade():
    names = ["SYNA", toy.HEDGE]
    panel = toy.panel(toy.flat(DAYS, names), volume=toy.flat(DAYS, names, 10.0))
    assert rule.signal(panel, "all", "last_session", 1.0).empty
    p = _plan(panel)
    assert p.eligible == p.selected == ()
    result = engine.run_weights(panel, rule.signal(panel, "all", "last_session", 1.0),
                                engine.Costs(15.0), cash="tbill", info=None)
    assert (result.daily["net"] == 0).all() and (result.held == 0).all().all()


# ------------------------------------------------------------- drift, the short hedge, costs
def _window_panel():
    """Two funds and the hedge, flat except two days inside the window of January 2008."""
    names = ["SYNA", "SYNB", toy.HEDGE]
    returns = pd.DataFrame(0.0, index=DAYS, columns=names)
    returns.loc["2008-01-02"] = [0.10, -0.10, 0.02]
    returns.loc["2008-01-03"] = [0.10, 0.0, 0.0]
    return toy.panel(toy.returns_to_prices(returns, 10.0))


def test_drift_short_hedge_financing_borrow_and_costs():
    panel = _window_panel()
    costs = engine.Costs(bps=15.0, borrow_bps=50.0, financing_spread=0.025)
    weights = rule.signal(panel, "all", "last_session", 1.0)
    d = engine.run_weights(panel, weights, costs, cash="tbill", info=None).daily
    borrow, spread = 0.005 / 252, 0.025 / 252
    # entry at the close of 31 December: |0.5| + |0.5| + |-1.0| traded at 15 bp
    assert d.loc["2007-12-31", "net"] == pytest.approx(-2.0 * 0.0015, abs=1e-12)
    # first day: both funds cancel, the short hedge loses 2%, borrow on 1.0
    pre1 = 0.5 * 0.10 - 0.5 * 0.10 - 1.0 * 0.02 - borrow
    assert d.loc["2008-01-02", "net"] == pytest.approx(pre1, abs=1e-12)
    # second day, no rebalancing: the weights have drifted
    a, b, m = 0.55 / (1 + pre1), 0.45 / (1 + pre1), -1.02 / (1 + pre1)
    financing = (a + b - 1.0) * spread          # long above 1 after the loss of the hedge
    pre2 = a * 0.10 - financing - (-m) * borrow
    assert d.loc["2008-01-03", "net"] == pytest.approx(pre2, abs=1e-12)
    assert d.loc["2008-01-03", "long"] == pytest.approx(a + b, abs=1e-12)
    # exit at the close of 31 January: all positions sold, 15 bp on the drifted weights
    held = engine.run_weights(panel, weights, costs, cash="tbill", info=None).held
    out = held.loc["2008-01-31"].abs().sum()      # weights going into the exit day (flat day)
    pre_out = -financing_of(held.loc["2008-01-31"], spread) - (
        -held.loc["2008-01-31", toy.HEDGE]) * borrow
    traded = out / (1 + pre_out)
    assert d.loc["2008-01-31", "cost"] == pytest.approx(traded * 0.0015, rel=1e-9)
    assert d.loc["2008-02-01", "exposure"] == 0.0 and d.loc["2008-02-01", "net"] == 0.0


def financing_of(row: pd.Series, spread: float) -> float:
    return max(0.0, row[row > 0].sum() - 1.0) * spread


def test_double_cost_doubles_only_the_trading_cost():
    panel = _window_panel()
    weights = rule.signal(panel, "all", "last_session", 1.0)
    d = engine.run_weights(panel, weights, engine.Costs(15.0), cash="tbill", info=None).daily
    assert d.loc["2007-12-31", "net_2x"] == pytest.approx(-0.006, abs=1e-12)
    assert d.loc["2008-01-02", "net_2x"] == d.loc["2008-01-02", "net"]


@pytest.mark.parametrize("delisting, loss", [({"*": -0.30}, 0.30), ({"*": 0.0}, 0.0)])
def test_delisting_while_held(delisting, loss):
    """SYNB's series ends on 9 January 2008 and never comes back: on the next session it is
    sold at the delisting return, without cost."""
    names = ["SYNA", "SYNB", toy.HEDGE]
    prices = toy.flat(DAYS, names)
    prices.loc[toy.day("2008-01-10") :, "SYNB"] = np.nan
    panel = toy.panel(prices)
    weights = rule.signal(panel, "all", "last_session", 0.0)
    r = engine.run_weights(panel, weights, engine.Costs(15.0), cash="tbill", info=None,
                           missing="hold", delisting=delisting)
    assert [x["date"] for x in r.diagnostics["delistings"]] == ["2008-01-10"]
    # entry cost 1.0 x 15 bp leaves each fund at weight 0.5 of the value after cost
    assert r.daily.loc["2008-01-10", "net"] == pytest.approx(-0.5 * loss, abs=1e-12)
    assert r.held.loc["2008-01-11", "SYNB"] == 0.0 and r.held.loc["2008-01-11", "SYNA"] > 0

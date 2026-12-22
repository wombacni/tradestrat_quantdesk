"""Loaders on made-up data: T-bill, rolls, costs, off-calendar days, the splice."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from bench import guard
from tests_rb_core import load


def days(*text) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(list(text))


def test_rates_are_completed_after_the_store_ends_and_must_agree():
    stored = pd.Series([5.0, 5.1], index=days("2026-12-09", "2026-12-10"))
    newer = pd.Series([5.1, 5.2], index=days("2026-12-10", "2026-12-11"))
    assert list(load.merge_rates(stored, newer)) == [5.0, 5.1, 5.2]
    with pytest.raises(ValueError, match="differ on 1 days"):
        load.merge_rates(stored, newer + 0.01)


def test_tbill_is_the_rate_of_the_previous_close_over_calendar_days():
    rates = pd.Series([3.6, 7.2], index=days("2024-01-05", "2024-01-08"))
    prices = pd.DataFrame({"SPY": [1.0, 1.0, 1.0]},
                          index=days("2024-01-05", "2024-01-08", "2024-01-09"))
    rf = load.etf_data(prices, rates)["rf"]
    # Monday earns Friday's rate for 3 days, Tuesday Monday's for 1
    np.testing.assert_allclose(rf, [0.0, 0.036 * 3 / 360, 0.072 / 360], rtol=1e-14)
    with pytest.raises(ValueError, match="starts after"):
        load.etf_data(prices, rates.iloc[1:])


def carver(dates: pd.DatetimeIndex, rows: list[tuple]) -> pd.DataFrame:
    """rows: (price, price_contract, forward, forward_contract)."""
    return pd.DataFrame(rows, index=dates,
                        columns=["price", "price_contract", "forward", "forward_contract"])


def test_market_table_by_hand():
    dates = days("2000-01-03", "2000-01-04", "2000-01-05", "2000-01-06")
    contracts = carver(dates, [(100.0, "A", 101.0, "B"), (102.0, "A", 103.0, "B"),
                               (100.0, "A", 105.0, "B"), (108.0, "B", 110.0, "C")])
    table = load.market_table(contracts, spread=0.5, per_block=10.0, pointsize=100.0)
    # one side: (0.5 + 10/100) / price of the contract traded
    np.testing.assert_allclose(table["ret"].iloc[1:], [0.02, 100 / 102 - 1, 108 / 105 - 1])
    assert list(table["roll"]) == [False, False, True, False]
    assert table.at[dates[2], "roll_old"] == pytest.approx(0.6 / 100)
    assert table.at[dates[2], "roll_new"] == pytest.approx(0.6 / 105)
    assert table.at[dates[2], "ratio"] == pytest.approx(1.05)
    np.testing.assert_allclose(table["side"], [0.6 / 100, 0.6 / 102, 0.6 / 105, 0.6 / 108])
    assert not table["unlinked"].any()


def test_a_roll_without_the_forward_has_return_zero_and_is_listed():
    dates = days("2000-01-03", "2000-01-04", "2000-01-05")
    contracts = carver(dates, [(100.0, "A", np.nan, None), (50.0, "B", 51.0, "C"),
                               (55.0, "B", 56.0, "C")])
    table = load.market_table(contracts, spread=1.0, per_block=0.0, pointsize=10.0)
    assert np.isnan(table["ret"].iloc[1])
    assert list(table["unlinked"]) == [False, True, False]
    assert table.at[dates[0], "ratio"] == 1.0
    assert table.at[dates[0], "roll_new"] == pytest.approx(1 / 50)
    out = load.onto_calendar(table, dates)
    assert out["ret"].iloc[1] == 0.0 and bool(out["unlinked"].iloc[1])
    assert out["ret"].iloc[2] == pytest.approx(0.1)


def test_onto_calendar_compounds_skips_and_books_rolls():
    # market dates 3, 4, 6, 7; calendar dates 3, 5, 6, 7: the 4th is off the calendar (and the
    # roll is made there), the 5th has no price
    market = days("2000-01-03", "2000-01-04", "2000-01-06", "2000-01-07")
    contracts = carver(market, [(100.0, "A", 101.0, "B"), (102.0, "A", 104.0, "B"),
                                (106.08, "B", 107.0, "C"), (106.08, "B", 108.0, "C")])
    table = load.market_table(contracts, spread=1.0, per_block=0.0, pointsize=10.0)
    calendar = days("2000-01-03", "2000-01-05", "2000-01-06", "2000-01-07")
    out = load.onto_calendar(table, calendar)
    assert np.isnan(out["ret"].iloc[0])
    assert list(out["priced"]) == [True, False, True, True]
    assert out["ret"].iloc[1] == 0.0
    # (102/100) * (106.08/104) - 1
    assert out["ret"].iloc[2] == pytest.approx(1.02 * 1.02 - 1)
    assert list(out["roll"]) == [False, False, True, False]
    booked = out.loc["2000-01-06"]
    assert booked["roll_old"] == pytest.approx(1 / 102)
    assert booked["roll_new"] == pytest.approx(1 / 104)
    assert booked["ratio"] == pytest.approx(104 / 102)
    assert np.isnan(out["side"].iloc[1])


def leg(dates, ret, side) -> pd.DataFrame:
    return pd.DataFrame({"ret": ret, "priced": True, "side": side, "roll": False,
                         "roll_old": np.nan, "roll_new": np.nan, "ratio": 1.0,
                         "unlinked": False}, index=dates)


def test_splice_takes_the_second_series_after_the_last_day_and_costs_a_roll():
    dates = days("1982-08-30", "1982-08-31", "1982-09-01")
    first = leg(dates, [0.01, 0.02, 0.03], 0.001)
    second = leg(dates, [-0.01, -0.02, -0.03], 0.002)
    out = load.splice(first, second, load.SPLICE_LAST_US20)
    assert list(out["ret"]) == [0.01, 0.02, -0.03]
    assert list(out["side"]) == [0.001, 0.002, 0.002]
    assert list(out["roll"]) == [False, True, False]
    assert out.at[dates[1], "roll_old"] == 0.001 and out.at[dates[1], "roll_new"] == 0.002
    assert out.at[dates[1], "ratio"] == 1.0
    first.at[dates[1], "priced"] = False
    with pytest.raises(ValueError, match="need a price"):
        load.splice(first, second, load.SPLICE_LAST_US20)


def test_replication_data_passes_the_guard_and_holds_the_returns():
    dates = days("1990-01-02", "1990-01-03", "1990-01-04")
    legs = {"MKT": load.market_leg(pd.Series([0.01, -0.02, 0.03], index=dates), 5.0),
            "BOND": leg(dates, [np.nan, np.nan, 0.05], 0.001)}
    data = load.replication_data(legs)
    assert (data["rf"] == 0).all()
    returns = data["prices"].pct_change(fill_method=None)
    np.testing.assert_allclose(returns["MKT"].iloc[1:], [-0.02, 0.03])
    assert returns["BOND"].iloc[2] == pytest.approx(0.05)
    assert (data["extra"]["side"]["MKT"] == 5e-4).all()
    # the guard's own construction (not a read: nothing is logged) on the made-up data
    pre = SimpleNamespace(id="rb_core", warmup_days=None, ppy=252)
    panel = guard._build(pre, data, kind="replication", dataset="made up", start=dates[1],
                         end=dates[-1], grid={"vol": ["sd_63"]})
    assert panel.eval_start == dates[1] and set(panel.extra) == set(load.LEG_COLUMNS)


def test_month_ends_of_data_and_rules():
    dates = days("2024-03-26", "2024-03-27", "2024-03-28", "2024-04-01", "2024-04-02")
    assert load.month_end_disagreements(dates, "2024-04-01") == []
    # a hole over the month end: the data says 03-27 ends March, the rules say 03-28 does
    holed = days("2024-03-26", "2024-03-27", "2024-04-01", "2024-04-02")
    assert load.month_end_disagreements(holed, "2024-04-01") == ["2024-03-27"]

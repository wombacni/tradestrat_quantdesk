"""The rule on made-up data with numbers computed by hand."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from rb_toy import sessions
from tests_rb_core import rule

SYN = rule.Universe("SYN_S", "SYN_B", "SYN_G", "SYN_C", "nyse")
THREE = rule.Universe("SYN_S", "SYN_B", "SYN_G", None, "nyse")


def alternating(n: int, size: float) -> np.ndarray:
    return size * np.where(np.arange(n) % 2 == 0, 1.0, -1.0)


def test_sample_sd_of_63_alternating_returns_by_hand():
    # the last 63 of an alternating series: 32 of one sign, 31 of the other. mean = a/63,
    # sum of squares about it = a^2 (63 - 1/63), over 62: sd = a sqrt(64/63)
    history = alternating(300, 0.01)
    assert rule.sample_sd(history, 63) == pytest.approx(0.01 * np.sqrt(64 / 63), rel=1e-14)


def test_window_756_uses_all_available_returns_until_756_exist():
    history = np.concatenate([alternating(100, 0.05), alternating(252, 0.01)])
    assert rule.sample_sd(history, 756) == pytest.approx(history.std(ddof=1), rel=1e-14)
    assert rule.sample_sd(history, 252) == pytest.approx(history[-252:].std(ddof=1), rel=1e-14)
    assert rule.sample_sd(history, 756) > 1.5 * rule.sample_sd(history, 252)
    long = np.concatenate([alternating(100, 0.05), alternating(756, 0.01)])
    assert rule.sample_sd(long, 756) == pytest.approx(long[-756:].std(ddof=1), rel=1e-14)


def test_252_returns_are_needed():
    with pytest.raises(ValueError, match="251 returns"):
        rule.sample_sd(alternating(251, 0.01), 63)
    rule.sample_sd(alternating(252, 0.01), 63)


def test_inverse_volatility_weights_by_hand():
    histories = {"stock": alternating(252, 0.04), "bond": alternating(252, 0.01),
                 "gold": alternating(252, 0.02)}
    weights = rule.leg_weights(histories, 63)
    assert weights == pytest.approx({"stock": 1 / 7, "bond": 4 / 7, "gold": 2 / 7}, rel=1e-13)


def test_the_late_leg_is_left_out_and_no_other():
    histories = {"stock": alternating(252, 0.02), "bond": alternating(252, 0.01),
                 "commodity": alternating(251, 0.01)}
    assert rule.leg_weights(histories, 63) == pytest.approx({"stock": 1 / 3, "bond": 2 / 3})
    histories["bond"] = alternating(251, 0.01)
    with pytest.raises(ValueError, match="bond: 251 returns"):
        rule.leg_weights(histories, 63)


def test_month_end_is_known_before_the_next_session():
    # 2024-03-29 is Good Friday: 03-28 ends March although a weekday follows it
    dates = pd.DatetimeIndex(["2024-03-26", "2024-03-27", "2024-03-28"])
    fills = rule.month_end_fills(dates, "2024-01-01", "nyse")
    assert list(fills.index) == [pd.Timestamp("2024-03-28")]
    assert list(fills) == [pd.Timestamp("2024-04-01")]
    # Memorial Day, and a year end over the New Year holiday
    assert rule.nyse_following(pd.DatetimeIndex(["2021-05-28"]))[0] == pd.Timestamp("2021-06-01")
    assert rule.nyse_following(pd.DatetimeIndex(["2021-12-31"]))[0] == pd.Timestamp("2022-01-03")


def test_no_row_in_the_middle_of_a_month_and_none_before_the_first_fill():
    dates = sessions("2005-09-01", "2006-01-18")
    fills = rule.month_end_fills(dates, "2005-12-01", "nyse")
    assert [str(d.date()) for d in fills.index] == ["2005-11-30", "2005-12-30"]
    assert [str(d.date()) for d in fills] == ["2005-12-01", "2006-01-03"]


def test_later_rows_never_change_an_earlier_month_end():
    dates = sessions("2023-01-03", "2023-12-29")
    whole = rule.month_end_fills(dates, "2023-01-01", "nyse")
    for cut in ("2023-03-15", "2023-03-31", "2023-06-30"):
        part = rule.month_end_fills(dates[dates <= cut], "2023-01-01", "nyse")
        pd.testing.assert_series_equal(part, whole.loc[:cut])


def test_reference_calendar_takes_the_next_date_of_the_panel():
    # 05-31 (Memorial Day) is in the panel's calendar: there 05-28 does not end May
    dates = pd.DatetimeIndex(["2010-05-27", "2010-05-28", "2010-05-31", "2010-06-01"])
    fills = rule.month_end_fills(dates, "2010-01-01", "reference")
    assert [str(d.date()) for d in fills.index] == ["2010-05-31"]
    by_rule = rule.month_end_fills(dates, "2010-01-01", "nyse")
    assert pd.Timestamp("2010-05-28") in by_rule.index  # by the rules May ends there


def made_up_prices(dates: pd.DatetimeIndex, sizes: dict, commodity_from=None) -> pd.DataFrame:
    """Alternating returns of the given sizes, so every volatility is known."""
    prices = {name: 100 * np.cumprod(1 + alternating(len(dates), size))
              for name, size in sizes.items()}
    frame = pd.DataFrame(prices, index=dates)
    if commodity_from is not None:
        frame.loc[frame.index < commodity_from, "SYN_C"] = np.nan
    return frame


def test_signal_gives_full_rows_dated_the_session_before_the_month():
    dates = sessions("2020-01-02", "2022-03-31")
    prices = made_up_prices(dates, {"SYN_S": 0.02, "SYN_B": 0.01, "SYN_G": 0.04, "SYN_C": 0.01},
                            commodity_from=pd.Timestamp("2030-01-01"))
    signal = rule.risk_signal(SYN, "2021-02-01", rule.ASSET_SETS)
    rows = signal(SimpleNamespace(prices=prices), "three", "sd_252")
    assert rows.index[0] == pd.Timestamp("2021-01-29")
    assert rows.index[-1] == pd.Timestamp("2022-03-31")  # the last day ends March: its row is there
    assert list(rows.columns) == list(prices.columns)
    np.testing.assert_allclose(rows.to_numpy(),
                               np.tile([2 / 7, 4 / 7, 1 / 7, 0.0], (len(rows), 1)), rtol=2e-4)
    assert rows.notna().all().all()
    np.testing.assert_allclose(rows.sum(axis=1), 1.0, rtol=1e-14)


def test_signal_uses_returns_through_the_decision_day_only():
    dates = sessions("2020-01-02", "2022-03-31")
    rng = np.random.default_rng(1)
    prices = pd.DataFrame(100 * np.cumprod(1 + rng.normal(0, 0.01, (len(dates), 3)), axis=0),
                          dates, ["SYN_S", "SYN_B", "SYN_G"])
    signal = rule.risk_signal(THREE, "2021-02-01", rule.ASSET_SETS)
    rows = signal(SimpleNamespace(prices=prices), "three", "sd_63")
    day = rows.index[3]
    changed = prices.copy()
    changed.loc[changed.index > day] *= rng.uniform(0.5, 2.0, ((changed.index > day).sum(), 3))
    again = signal(SimpleNamespace(prices=changed), "three", "sd_63")
    pd.testing.assert_frame_equal(rows.loc[:day], again.loc[:day])
    # the row by hand: the last 63 returns ending on the decision day itself
    returns = prices.pct_change(fill_method=None).loc[:day].iloc[-63:]
    inverse = 1 / returns.std(ddof=1)
    np.testing.assert_allclose(rows.loc[day], inverse / inverse.sum(), rtol=1e-13)


def test_four_equals_three_until_the_commodity_has_252_returns():
    dates = sessions("2004-01-02", "2007-06-29")
    dates = dates[dates != pd.Timestamp("2007-01-02")]  # closed that day (not in the rules)
    prices = made_up_prices(dates, {"SYN_S": 0.02, "SYN_B": 0.01, "SYN_G": 0.04, "SYN_C": 0.02},
                            commodity_from=pd.Timestamp("2006-02-06"))
    signal = rule.risk_signal(SYN, "2005-12-01", rule.ASSET_SETS)
    panel = SimpleNamespace(prices=prices)
    three, four = signal(panel, "three", "sd_63"), signal(panel, "four", "sd_63")
    entry = rule.commodity_entry(four, SYN)
    assert entry == pd.Timestamp("2007-02-28")  # filled 2007-03-01: "from 2007-03"
    assert prices["SYN_C"].pct_change(fill_method=None).loc[:entry].count() >= 252
    before = four.index[four.index < entry]
    assert len(before) == 15
    pd.testing.assert_frame_equal(four.loc[before], three.loc[before])
    assert (four.loc[entry:, "SYN_C"] > 0).all()


def test_without_gold_and_the_benchmarks():
    dates = sessions("2020-01-02", "2022-03-31")
    prices = made_up_prices(dates, {"SYN_S": 0.02, "SYN_B": 0.01, "SYN_G": 0.04, "SYN_C": 0.01})
    panel = SimpleNamespace(prices=prices)
    signal = rule.risk_signal(SYN, "2021-02-01", rule.WITHOUT_GOLD)
    three, four = signal(panel, "three", "sd_252"), signal(panel, "four", "sd_252")
    np.testing.assert_allclose(three.iloc[0], [1 / 3, 2 / 3, 0, 0], rtol=2e-4)
    np.testing.assert_allclose(four.iloc[0], [0.2, 0.4, 0, 0.4], rtol=2e-4)
    mix = rule.fixed_signal(SYN, "2021-02-01", rule.BENCH_60_40)(panel)
    cash = rule.fixed_signal(SYN, "2021-02-01", rule.BENCH_60_BILLS)(panel)
    assert mix.index.equals(three.index) and cash.index.equals(three.index)
    assert (mix == [0.6, 0.4, 0, 0]).all().all() and (cash == [0.6, 0, 0, 0]).all().all()


def test_a_panel_with_other_instruments_is_refused():
    dates = sessions("2020-01-02", "2022-03-31")
    prices = made_up_prices(dates, {"SYN_S": 0.02, "SYN_B": 0.01, "SYN_G": 0.04, "SYN_C": 0.01})
    with pytest.raises(ValueError, match="needs exactly"):
        rule.risk_signal(THREE, "2021-02-01", rule.ASSET_SETS)(
            SimpleNamespace(prices=prices), "three", "sd_63")
    with pytest.raises(ValueError, match="no commodity"):
        rule.risk_signal(THREE, "2021-02-01", rule.ASSET_SETS)(
            SimpleNamespace(prices=prices[["SYN_S", "SYN_B", "SYN_G"]]), "four", "sd_63")

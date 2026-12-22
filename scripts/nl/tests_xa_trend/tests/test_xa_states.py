"""The three states on toy prices, with numbers computed by hand."""

import numpy as np
import pandas as pd
import pytest
from tests_xa_trend import rule

TIE = 1e-12


def frame(values) -> pd.DataFrame:
    return pd.DataFrame({"SYN": values}, index=pd.bdate_range("2020-01-01", periods=len(values)),
                        dtype=float)


def got(state: pd.DataFrame) -> list[float]:
    return state["SYN"].tolist()


def test_return_sign_without_hurdle_and_ties():
    # two-session gains from day 2: 100/100 - 1 = 0 (not above 0), 103/101 - 1 > 0, 99/100 < 1
    prices = frame([100, 101, 100, 103, 99])
    assert got(rule.return_sign_state(prices, None, 2, TIE)) == [0, 0, 0, 1, 0]


def test_return_sign_compares_with_the_compounded_t_bill():
    prices = frame([100, 101, 100, 103])
    rf = pd.Series(0.01, index=prices.index)
    hurdle = rule.tbill_over(rf, 2)
    assert np.isnan(hurdle.iloc[1])
    assert hurdle.iloc[2] == pytest.approx(1.01**2 - 1)        # 2.01 percent
    # 103 / 101 - 1 = 1.98 percent: above zero, below the T-bill
    assert got(rule.return_sign_state(prices, hurdle, 2, TIE)) == [0, 0, 0, 0]
    low = rule.tbill_over(rf / 2, 2)                           # 1.0025 percent
    assert got(rule.return_sign_state(prices, low, 2, TIE)) == [0, 0, 0, 1]


def test_moving_average_warm_up_and_ties():
    # 3-day means from day 2: 2, 8/3, 8/3, 7/3
    prices = frame([1, 2, 3, 3, 2, 2])
    assert got(rule.moving_average_state(prices, 3, TIE)) == [0, 0, 1, 1, 0, 0]
    assert got(rule.moving_average_state(frame([0.1] * 6), 3, TIE)) == [0] * 6


def test_breakout_highs_lows_ties_and_unchanged_days():
    # L = 4, L // 2 = 2
    prices = frame([10, 11, 12, 13, 12.5, 12, 14, 14, 13.9, 13.95])
    #   day 3: highest of 4 -> 1; day 4, 5: lowest of 2 -> 0; day 6: highest of 4 -> 1;
    #   day 7: highest (tie) AND lowest of 2 (tie): lowest wins -> 0; day 9: neither -> unchanged
    assert got(rule.breakout_state(prices, 4, TIE)) == [0, 0, 0, 1, 0, 0, 1, 0, 0, 0]


def test_breakout_keeps_its_state_between_events():
    # L = 6, L // 2 = 3: 5.5 and 5.8 are neither a 6-day high nor a 3-day low
    prices = frame([1, 2, 3, 4, 5, 6, 5.5, 5.8])
    assert got(rule.breakout_state(prices, 6, TIE)) == [0, 0, 0, 0, 0, 1, 1, 1]


def test_breakout_does_nothing_before_enough_closes_exist():
    assert got(rule.breakout_state(frame([1, 2, 3]), 4, TIE)) == [0, 0, 0]
    late = frame([np.nan, np.nan, 1, 2, 3, 4])
    assert got(rule.breakout_state(late, 4, TIE)) == [0, 0, 0, 0, 0, 1]


def test_values_that_differ_by_float_noise_are_equal():
    last = 0.1 + 0.2                                # 0.30000000000000004
    prices = frame([0.3, last])
    assert got(rule.return_sign_state(prices, None, 1, TIE)) == [0, 0]
    assert got(rule.return_sign_state(prices, None, 1, 0.0)) == [0, 1]


def test_strength_is_the_mean_over_lookbacks_and_long_short_maps_to_minus_one_plus_one():
    prices = frame([3, 1, 2, 4, 3.5])
    rf = pd.Series(0.0, index=prices.index)
    # 1-day gain positive: days 2, 3. 3-day gain positive: day 3 (4 > 3), day 4 (3.5 > 1)
    long = rule.strength("return_sign", prices, rf, [1, 3], True, TIE, False)
    both = rule.strength("return_sign", prices, rf, [1, 3], True, TIE, True)
    assert got(long) == [0, 0, 0.5, 1, 0.5]
    assert got(both) == [-1, -1, 0, 1, 0]


def test_unknown_rule_is_refused():
    with pytest.raises(ValueError, match="unknown rule"):
        rule.state("momentum", frame([1, 2]), pd.Series(dtype=float), 1, True, TIE)

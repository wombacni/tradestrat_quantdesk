"""Hand-made cases for the crypto_trend re-implementation. No market data needed."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_spec = importlib.util.spec_from_file_location(
    "reimpl_crypto_trend_mod", Path(__file__).with_name("reimpl.py"))
M = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = M
_spec.loader.exec_module(M)


def days(n: int) -> pd.DatetimeIndex:
    return pd.date_range("2020-01-01", periods=n, freq="D")


def sim(returns, target, state=None, traded=None, rf=0.0, mode="full"):
    returns = np.array(returns, float)
    target = np.array(target, float)
    state = (target > 0).astype(int) if state is None else np.array(state, int)
    traded = np.ones(target.shape, bool) if traded is None else np.array(traded, bool)
    n = len(target)
    return M.simulate(days(n), returns, traded, np.full(n, rf), target, state, mode)


def test_channel_state_entry_stop_exit():
    close = np.array([10, 11, 12, 11.5, 11, 10, 12.5])
    state, stop, both = M.channel_state(close, 3)
    assert state.tolist() == [0, 0, 1, 1, 0, 0, 1]
    assert stop[2] == 11.0      # Mid of the entry day
    assert stop[3] == 11.5      # ratchet: max(11, mid of day 3)
    assert stop[6] == 11.25
    assert not both.any()


def test_stop_of_day_t_does_not_contain_mid_of_day_t():
    # entry on day 2 with stop 12; on day 3 the close 12.5 equals Mid(3) but is above stop(3) = 12
    state, stop, _ = M.channel_state(np.array([10, 11, 14, 12.5]), 3)
    assert state.tolist() == [0, 0, 1, 1]
    assert stop[3] == 12.5


def test_exit_wins_over_entry_on_the_same_day():
    state, _, both = M.channel_state(np.array([1, 1, 20, 16, 15, 16, 16]), 3)
    assert state.tolist() == [0, 0, 1, 1, 1, 0, 1]
    assert both.tolist() == [False] * 5 + [True, False]


def test_volatility_and_size():
    close = pd.DataFrame({"BTC": [100.0, 110.0, 99.0, 99.0], "ETH": [np.nan] * 4}, index=days(4))
    target, state, _ = M.signal(close, 1, trend=False, need_n=False, vol_n=3)
    v = 0.1 * np.sqrt(365)      # returns +10%, -10%, 0: sample sd 0.1
    assert target[3, 0] == pytest.approx(0.5 * 0.25 / v)
    assert (target[:3, 0] == 0).all() and (target[:, 1] == 0).all()
    assert state[:, 0].tolist() == [1, 1, 1, 1] and state[:, 1].tolist() == [0, 0, 0, 0]


def test_size_is_capped_at_one_per_coin():
    close = pd.DataFrame({"BTC": [100.0, 100.01, 100.02, 100.04]}, index=days(4))
    target, _, _ = M.signal(close, 1, trend=False, need_n=False, vol_n=3)
    assert target[3, 0] == 0.5


def test_need_n_delays_the_start():
    close = pd.DataFrame({"BTC": [100.0, 110, 99, 99, 101, 100]}, index=days(6))
    early = M.signal(close, 5, trend=False, need_n=False, vol_n=3)[0]
    late = M.signal(close, 5, trend=False, need_n=True, vol_n=3)[0]
    assert early[3, 0] > 0 and late[3, 0] == 0 and late[4, 0] == early[4, 0] > 0


def test_fill_next_close_earns_from_the_day_after_and_costs():
    rf = 0.0001
    run = sim([[0, 0], [0.05, 0], [0.10, 0]], [[0.2, 0]] * 3, rf=rf)
    assert run.net.iloc[0] == pytest.approx(rf)
    # day of the fill: no coin return yet, cost on the traded 0.2
    assert run.net.iloc[1] == pytest.approx((1 + rf) * (1 - 0.00275 * 0.2) - 1)
    pre = 0.2 * 0.10 + 0.8 * rf
    assert run.net.iloc[2] == pytest.approx(pre)
    assert run.weights.iloc[2, 0] == pytest.approx(0.2 * 1.10 / (1 + pre))
    assert list(run.rows.index) == [days(3)[0]]


def test_band_uses_own_drift_without_cost_and_tbill():
    # filled on day 1; +100% on day 2: own drift 0.4/1.2, outside 20% of the target
    run = sim([[0, 0], [0, 0], [1.0, 0], [0, 0]], [[0.2, 0]] * 4, rf=0.001)
    assert list(run.rows.index) == [days(4)[0], days(4)[2]]
    account = 0.4 / (1 + 0.2 + 0.8 * 0.001)     # day 2
    account /= 1 + (1 - account) * 0.001       # day 3: only the cash earns
    assert run.turnover.iloc[3] == pytest.approx(account - 0.2)
    # +20%: own drift 0.24/1.04 = 0.2308, inside the band of 0.04
    quiet = sim([[0, 0], [0, 0], [0.2, 0], [0, 0]], [[0.2, 0]] * 4)
    assert len(quiet.rows) == 1


def test_state_change_sells_everything():
    run = sim([[0, 0]] * 4, [[0.2, 0], [0.2, 0], [0, 0], [0, 0]])
    assert list(run.rows.index) == [days(4)[0], days(4)[2]]
    assert run.weights["BTC"].tolist() == [0, 0.2, 0.2, 0]


def test_financing_above_100_percent():
    rf = 0.0001
    run = sim([[0, 0], [0, 0], [0.01, 0.02]], [[0.8, 0.5]] * 3, rf=rf)
    pre = 0.8 * 0.01 + 0.5 * 0.02 - 0.3 * (rf + 0.025 / 365)
    assert run.pre.iloc[2] == pytest.approx(pre)


def test_no_order_and_no_fill_without_a_trade():
    traded = [[1, 1], [0, 1], [0, 1], [1, 1], [1, 1]]
    run = sim([[0, 0]] * 5, [[0.2, 0]] * 5, traded=traded)
    # decided on day 0, lapses on day 1, decided again on day 3, filled on day 4
    assert list(run.rows.index) == [days(5)[0], days(5)[3]]
    assert run.weights["BTC"].tolist() == [0, 0, 0, 0, 0.2]
    assert run.lapsed == [(days(5)[1], 0)]


def test_readings_of_the_row():
    # BTC fires on day 2; ETH has drifted inside its band
    target = [[0.2, 0.2], [0.2, 0.2], [0.0, 0.2], [0.0, 0.2]]
    ret = [[0, 0], [0, 0], [0, 0.1], [0, 0]]
    full = sim(ret, target, mode="full")
    coin = sim(ret, target, mode="coin")
    keep = sim(ret, target, mode="drift_rows")
    drifted = 0.2 * 1.1 / 1.02
    assert full.weights.iloc[3].tolist() == pytest.approx([0.0, 0.2])
    assert coin.weights.iloc[3].tolist() == pytest.approx([0.0, 0.22 / 1.02])
    # the row holds the weight at the signal close
    assert keep.rows.iloc[1].tolist() == pytest.approx([0.0, drifted])


def test_rf_uses_the_last_observation_before_the_day():
    rates = pd.Series([3.6, 7.2], index=pd.to_datetime(["2020-01-02", "2020-01-06"]))
    rf = M.rf_daily(rates, pd.date_range("2020-01-02", "2020-01-07", freq="D"))
    assert rf.tolist() == pytest.approx([0.0, 1e-4, 1e-4, 1e-4, 1e-4, 2e-4])


def test_calendar_carries_the_close():
    idx = pd.to_datetime(["2020-01-01", "2020-01-03"])
    close, traded = M.to_calendar(
        {"BTC": pd.Series([10.0, 11.0], index=idx),
         "ETH": pd.Series([2.0], index=idx[1:])}, pd.Timestamp("2020-01-04"))
    assert close["BTC"].tolist() == [10, 10, 11, 11]
    assert traded["BTC"].tolist() == [True, False, True, False]
    assert np.isnan(close["ETH"].iloc[1]) and close["ETH"].iloc[3] == 2


def _synthetic(seed: int, n: int = 700):
    rng = np.random.default_rng(seed)
    idx = days(n)
    close = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.04, (n, 2)), axis=0)),
                         index=idx, columns=list(M.COINS))
    close.iloc[:200, 1] = np.nan
    traded = close.notna()
    rf = pd.Series(0.00005, index=idx)
    return close, traded, rf, rng


@pytest.mark.parametrize("trend,need_n", [(True, True), (False, False), (False, True)])
@pytest.mark.parametrize("n", [5, 30, 150])
def test_no_look_ahead(n, trend, need_n):
    close, traded, rf, rng = _synthetic(7)
    base = M.run_cell(close, traded, rf, n, trend=trend, need_n=need_n)
    assert len(base.rows) > 3
    for cut in (260, 401, 555):
        d = close.index[cut]
        other = close.copy()
        other.iloc[cut + 1:] *= np.exp(rng.normal(0, 0.5, other.iloc[cut + 1:].shape))
        new = M.run_cell(other, traded, rf, n, trend=trend, need_n=need_n)
        pd.testing.assert_frame_equal(base.rows.loc[:d], new.rows.loc[:d])
        pd.testing.assert_series_equal(base.net.loc[:d], new.net.loc[:d])


def test_look_ahead_check_can_fail():
    # changing the close of day d itself changes the row dated d
    close, traded, rf, _ = _synthetic(7)
    base = M.run_cell(close, traded, rf, 5)
    d = base.rows.index[10]
    other = close.copy()
    other.loc[d] *= 0.2
    new = M.run_cell(other, traded, rf, 5)
    assert d not in new.rows.index or not base.rows.loc[d].equals(new.rows.loc[d])

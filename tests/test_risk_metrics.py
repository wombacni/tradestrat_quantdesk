"""quantdesk/risk_metrics.py: hand-computed cases, no look-ahead, missing data, splits."""

import numpy as np
import pandas as pd
import pytest

from quantdesk import market
from quantdesk import risk_metrics as rm

NAN = np.nan


def s(*values):
    return pd.Series(values, index=pd.bdate_range("2026-01-05", periods=len(values)), dtype=float)


def noisy(n=400, k=3, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2024-01-01", periods=n)
    mkt = pd.Series(rng.normal(0, 0.01, n), index=idx)
    ret = pd.DataFrame({f"T{i}": (0.5 + 0.4 * i) * mkt + rng.normal(0, 0.012, n)
                        for i in range(k)}, index=idx)
    close = 100 * np.exp(ret.cumsum())
    high, low = close * 1.01, close * 0.985
    volume = pd.DataFrame(rng.lognormal(12, 0.3, (n, k)), index=idx, columns=ret.columns)
    return ret, mkt, close, high, low, volume


def test_returns():
    c = s(100, 110, 99)
    assert rm.log_returns(c).iloc[1] == pytest.approx(np.log(1.1))
    assert np.isnan(rm.log_returns(c).iloc[0])
    assert rm.period_return(c, 2).iloc[-1] == pytest.approx(-0.01)
    bad = rm.log_returns(s(100, 0, 99, -1, 98))
    assert bad.isna().all()                                   # non-positive prices give no return


def test_realised_and_downside():
    r = s(0.01, -0.02, 0.03, -0.01)
    assert rm.realised_vol(r, 4).iloc[-1] == pytest.approx(np.std([.01, -.02, .03, -.01], ddof=1))
    assert np.isnan(rm.realised_vol(r, 4).iloc[2])            # full window needed by default
    assert rm.realised_vol(r, 4, 3).iloc[2] == pytest.approx(np.std([.01, -.02, .03], ddof=1))
    assert rm.downside_deviation(r, 4).iloc[-1] == pytest.approx(np.sqrt((.02**2 + .01**2) / 4))
    assert rm.downside_deviation(r, 4, target=0.02).iloc[-1] == pytest.approx(
        np.sqrt((.01**2 + .04**2 + 0 + .03**2) / 4))


def test_ewma_equals_market_module():
    rng = np.random.default_rng(1)
    r = pd.Series(rng.normal(0, 0.01, 150), index=pd.bdate_range("2025-01-01", periods=150))
    r.iloc[[0, 40, 41]] = NAN
    pd.testing.assert_series_equal(rm.ewma_vol(r, 0.94), market.ewma_sigma(r, 0.94),
                                   check_names=False, rtol=1e-12)
    pd.testing.assert_series_equal(rm.ewma_vol(r, 0.9, 30), market.ewma_sigma(r, 0.9, 30),
                                   check_names=False, rtol=1e-12)
    frame = rm.ewma_vol(pd.DataFrame({"a": r, "short": r.where(r.index >= r.index[140])}))
    pd.testing.assert_series_equal(frame["a"], rm.ewma_vol(r), check_names=False)
    assert frame["short"].isna().all()


def test_ewma_by_hand():
    r = s(0.01, -0.01, 0.02, 0.03)
    v0 = np.var([0.01, -0.01], ddof=1)
    v1 = 0.5 * v0 + 0.5 * 0.02**2
    out = rm.ewma_vol(r, lam=0.5, seed_window=2)
    assert np.isnan(out.iloc[1])
    assert out.iloc[2] == pytest.approx(np.sqrt(v1))
    assert out.iloc[3] == pytest.approx(np.sqrt(0.5 * v1 + 0.5 * 0.03**2))


def test_percentile_in_window():
    v = s(5, 1, 3, 3, 2)
    out = rm.percentile_in_window(v, 4)
    assert out.iloc[3] == pytest.approx(3 / 4)      # 1, 3, 3 are <= 3 among 5, 1, 3, 3
    assert out.iloc[4] == pytest.approx(2 / 4)
    assert np.isnan(out.iloc[2])
    gap = rm.percentile_in_window(s(1, NAN, 3, NAN), 4, 2)
    assert gap.iloc[2] == 1.0 and np.isnan(gap.iloc[3])
    assert rm.percentile_in_window(v, 5).iloc[-1] == pytest.approx(
        market.percentile_rank(v, v.iloc[-1]))


def test_true_range_and_atr():
    high, low, close = s(11, 12, 15, 9), s(9, 10, 14, 8), s(10, 11, 14.5, 8.5)
    tr = rm.true_range(high, low, close)
    assert np.isnan(tr.iloc[0])
    assert list(tr.iloc[1:]) == [2, 4, 6.5]          # range; gap up; gap down
    atr = rm.atr_pct(high, low, close, 3)
    assert atr.iloc[-1] == pytest.approx((2 / 10 + 4 / 11 + 6.5 / 14.5) / 3)
    gap = rm.true_range(high, low, s(10, NAN, 14.5, 8.5))
    assert np.isnan(gap.iloc[2])                     # no previous close: nothing is assumed


def test_rolling_beta_by_hand():
    x = s(0.01, -0.02, 0.03, 0.00, -0.01)
    y = s(0.03, -0.03, 0.05, 0.01, -0.02)
    beta, resid = rm.rolling_beta(y, x, 5)
    b, a = np.polyfit(x, y, 1)
    e = y - a - b * x
    assert beta.iloc[-1] == pytest.approx(b)
    assert resid.iloc[-1] == pytest.approx(np.sqrt((e**2).sum() / 3))
    assert beta.iloc[:4].isna().all()
    # pairs are used together: a missing x also drops that y
    x2 = x.copy()
    x2.iloc[2] = NAN
    keep = [0, 1, 3, 4]
    assert rm.rolling_beta(y, x2, 5, 4)[0].iloc[-1] == pytest.approx(
        np.polyfit(x.iloc[keep], y.iloc[keep], 1)[0])


def test_rolling_beta_degenerate():
    x = s(0.01, 0.01, 0.01, 0.01)
    y = s(0.02, -0.01, 0.0, 0.01)
    beta, resid = rm.rolling_beta(y, x, 4)
    assert beta.isna().all() and resid.isna().all()          # x does not vary
    x = s(0.01, -0.02, 0.03, 0.0, 0.02)
    beta, resid = rm.rolling_beta(2 * x, x, 4)
    assert beta.iloc[-1] == pytest.approx(2) and resid.iloc[-1] == 0.0
    assert np.isnan(rm.excess_z(2 * x, x, 1, window=4).iloc[-1])      # no noise, no z


def test_excess_z_by_hand_and_beta_window_ends_before_horizon():
    x = s(0.01, -0.02, 0.03, 0.00, -0.01, 0.02, 0.01)
    y = s(0.03, -0.03, 0.05, 0.01, -0.02, 0.10, -0.02)
    h = 2
    b, a = np.polyfit(x.iloc[:5], y.iloc[:5], 1)
    e = y.iloc[:5] - a - b * x.iloc[:5]
    sd = np.sqrt((e**2).sum() / 3)
    want = (y.iloc[5:].sum() - b * x.iloc[5:].sum()) / (sd * np.sqrt(h))
    z = rm.excess_z(y, x, h, window=5)
    assert z.iloc[-1] == pytest.approx(want)
    # a huge move inside the horizon changes z, not the beta and noise it is measured with
    y2 = y.copy()
    y2.iloc[6] += 0.5
    assert rm.excess_z(y2, x, h, window=5).iloc[-1] == pytest.approx(
        want + 0.5 / (sd * np.sqrt(h)))
    y3 = y.copy()
    y3.iloc[5] = NAN                                  # a gap inside the horizon: no figure
    assert np.isnan(rm.excess_z(y3, x, h, window=5).iloc[-1])


def test_excess_move_is_the_return_the_benchmark_does_not_explain():
    x = s(0.01, -0.02, 0.03, 0.00, -0.01, 0.02, 0.01)
    y = s(0.03, -0.03, 0.05, 0.01, -0.02, 0.10, -0.02)
    b, a = np.polyfit(x.iloc[:5], y.iloc[:5], 1)
    sd = np.sqrt(((y.iloc[:5] - a - b * x.iloc[:5]) ** 2).sum() / 3)
    gap = y.iloc[5:].sum() - b * x.iloc[5:].sum()
    own, z = rm.excess_move(y, x, 2, window=5)
    assert own.iloc[-1] == pytest.approx(np.exp(gap) - 1)
    assert z.iloc[-1] == pytest.approx(gap / (sd * np.sqrt(2)))
    pd.testing.assert_series_equal(z, rm.excess_z(y, x, 2, window=5))
    # no noise: the move is still known, its size in units of noise is not
    own, z = rm.excess_move(2 * x, x, 1, window=4)
    assert own.iloc[-1] == pytest.approx(0, abs=1e-12) and np.isnan(z.iloc[-1])


def test_drawdowns_range_and_distance():
    c = s(100, 120, 90, 110, 80, 130)
    assert rm.drawdown_now(c, 6).iloc[-1] == 0
    assert rm.drawdown_now(c, 6, 1).iloc[4] == pytest.approx(80 / 120 - 1)
    assert rm.drawdown_now(c, 2).iloc[3] == 0                # the 120 has left the window
    assert rm.max_drawdown(c, 6).iloc[-1] == pytest.approx(80 / 120 - 1)
    assert rm.max_drawdown(c, 3).iloc[3] == pytest.approx(90 / 120 - 1)
    assert rm.max_drawdown(c, 2).iloc[3] == 0                # 90 -> 110 only rose
    assert rm.max_drawdown(c, 6).iloc[:5].isna().all()
    assert rm.max_drawdown(s(1, 2, 3), 3).iloc[-1] == 0
    assert rm.range_position(c, 5).iloc[4] == 0 and rm.range_position(c, 6).iloc[-1] == 1
    assert rm.range_position(s(5, 5, 5), 3).isna().all()     # flat: no position
    assert rm.distance_to_ma(c, 3).iloc[2] == pytest.approx(90 / (310 / 3) - 1)
    a = rm.distance_to_ma_atr(c, s(*[0.02] * 6), 3)
    assert a.iloc[2] == pytest.approx((90 - 310 / 3) / (0.02 * 90))


def test_max_drawdown_matches_brute_force():
    _, _, close, *_ = noisy(120, 2)
    close.iloc[:30, 1] = NAN
    out = rm.max_drawdown(close, 40, 10)
    for col in close:
        for t in (35, 50, 119):
            seg = close[col].iloc[max(0, t - 39): t + 1].dropna()
            want = min((seg.iloc[i:] / seg.iloc[i]).min() - 1 for i in range(len(seg))) \
                if len(seg) >= 10 else NAN
            assert out[col].iloc[t] == pytest.approx(want, nan_ok=True)


def test_var_volume_and_z():
    r = s(*np.linspace(-0.05, 0.05, 21))
    assert rm.historical_var(r, 21).iloc[-1] == pytest.approx(0.045)
    assert rm.historical_var(s(0.01, 0.02, 0.03), 3).iloc[-1] == 0.0     # never negative
    v = s(10, 20, 30, 40, 100, 200)
    assert rm.relative_volume(v, short=2, long=4).iloc[-1] == pytest.approx(150 / 25)
    assert rm.relative_volume(v, short=2, long=4).iloc[:5].isna().all()
    z = rm.z_against_past(s(1, 2, 3, 10), 3)
    assert z.iloc[-1] == pytest.approx((10 - 2) / 1)           # the current value is excluded
    assert rm.z_against_past(s(2, 2, 2, 5), 3).isna().all()    # the past did not vary


def _all(ret, mkt, close, high, low, volume):
    beta, resid = rm.rolling_beta(ret, mkt, 120, 60)
    return {"lr": rm.log_returns(close), "pr": rm.period_return(close, 5),
            "rv": rm.realised_vol(ret, 21), "ewma": rm.ewma_vol(ret),
            "dn": rm.downside_deviation(ret, 100),
            "pct": rm.percentile_in_window(ret, 100),
            "atr": rm.atr_pct(high, low, close, 14), "beta": beta, "resid": resid,
            "z": rm.excess_z(ret, mkt, 21, 120, 60), "dd": rm.drawdown_now(close, 100),
            "own": rm.excess_move(ret, mkt, 21, 120, 60)[0],
            "mdd": rm.max_drawdown(close, 100), "pos": rm.range_position(close, 100),
            "ma": rm.distance_to_ma(close, 50),
            "maa": rm.distance_to_ma_atr(close, rm.atr_pct(high, low, close), 50),
            "var": rm.historical_var(ret, 100),
            "vol": rm.relative_volume(volume), "vz": rm.z_against_past(volume, 100)}


def test_no_look_ahead():
    data = noisy()
    full = _all(*data)
    cut = 300
    short = _all(*[d.iloc[:cut] for d in data])
    changed = [d.copy() for d in data]
    for d in changed:
        d.iloc[cut:] = d.iloc[cut:] * 3 + 1
    other = _all(*changed)
    for name, frame in full.items():
        pd.testing.assert_frame_equal(short[name], frame.iloc[:cut], obj=name)
        pd.testing.assert_frame_equal(other[name].iloc[:cut], frame.iloc[:cut], obj=name)
        assert frame.iloc[-1].notna().all(), name


def test_series_and_frame_agree():
    ret, mkt, close, high, low, volume = noisy()
    for d in (ret, close):
        d.iloc[50:55, 0] = NAN
    full = _all(ret, mkt, close, high, low, volume)
    one = _all(ret["T0"], mkt, close["T0"], high["T0"], low["T0"], volume["T0"])
    for name, series in one.items():
        assert isinstance(series, pd.Series), name
        pd.testing.assert_series_equal(series, full[name]["T0"], check_names=False, obj=name)


def test_missing_values_are_skipped_not_filled():
    r = s(0.01, NAN, 0.03)
    assert rm.realised_vol(r, 3, 2).iloc[-1] == pytest.approx(np.std([.01, .03], ddof=1))
    assert np.isnan(rm.realised_vol(r, 3).iloc[-1])
    lr = rm.log_returns(s(100, NAN, 121))
    assert lr.isna().all()                        # no return is made up across the gap
    assert np.isnan(rm.drawdown_now(s(100, 90, NAN), 3, 1).iloc[-1])
    assert np.isnan(rm.period_return(s(100, 90, NAN), 1).iloc[-1])


def test_split_adjusted_prices_give_no_jump():
    raw = s(100, 102, 104, 52, 53)                 # 2-for-1 after the third day
    adjusted = raw.where(raw.index >= raw.index[3], raw / 2)
    assert rm.log_returns(adjusted).abs().max() < 0.03
    assert rm.max_drawdown(adjusted, 5).iloc[-1] == 0
    assert rm.log_returns(raw).abs().max() > 0.6   # why adjusted input is required


def test_short_histories_give_nan():
    ret, mkt, close, high, low, volume = noisy(10, 2)
    out = _all(ret, mkt, close, high, low, volume)
    for name in ("rv", "ewma", "dn", "atr", "beta", "resid", "z", "own", "dd", "mdd", "pos", "ma",
                 "var", "vol", "vz"):
        assert out[name].isna().all().all(), name

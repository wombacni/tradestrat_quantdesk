"""Momentum rotation: schedule, buffer rule, trend filter, volatility targeting, look-ahead,
equal-weight benchmark. Fast, synthetic, no network and no data/store."""

import numpy as np
import pandas as pd
import pytest

from quantdesk.strategies import momentum_rotation as MR


def _prices(n=700, cols=("A", "B", "C", "D", "E", "F"), seed=0, drift=None):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2018-01-01", periods=n)
    mu = np.linspace(0.0010, -0.0005, len(cols)) if drift is None else np.asarray(drift)
    r = rng.normal(mu, 0.012, size=(n, len(cols)))
    return pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=list(cols))


def _setup(n=700, **kw):
    close = _prices(n, **kw)
    member = pd.DataFrame(True, index=close.index, columns=close.columns)
    score = close.shift(21) / close.shift(126) - 1
    return close, member, score


def test_rebalance_dates_monthly_and_biweekly():
    idx = pd.bdate_range("2020-01-01", "2020-06-30")
    m = MR.rebalance_dates(idx, "monthly")
    assert [d.strftime("%Y-%m-%d") for d in m][:3] == ["2020-01-31", "2020-02-28", "2020-03-31"]
    assert all(d in idx for d in m)
    b = MR.rebalance_dates(idx, "biweekly")
    assert len(b) in (12, 13) and all(pd.Timestamp(d).isocalendar().week % 2 == 0 for d in b)
    assert all(d.weekday() == 4 for d in b)                  # last trading day of those weeks
    with pytest.raises(ValueError):
        MR.rebalance_dates(idx, "weekly")


def test_buffer_rule_keeps_names_inside_the_band():
    s = pd.Series({"A": 6, "B": 5, "C": 4, "D": 3, "E": 2, "F": 1.0})
    assert MR.select_holdings(s, [], 2, 2.0) == ["A", "B"]
    assert MR.select_holdings(s, ["C"], 2, 1.0) == ["A", "B"]          # no buffer: pure top N
    assert MR.select_holdings(s, ["C"], 2, 2.0) == ["C", "A"]          # rank 3 is within 2N = 4
    assert MR.select_holdings(s, ["E"], 2, 2.0) == ["A", "B"]          # rank 5 fell out of the band
    assert MR.select_holdings(s, ["B", "C", "D"], 2, 2.0) == ["B", "C"]   # at most N, best first
    assert MR.select_holdings(pd.Series(dtype=float), ["A"], 2, 2.0) == []
    nan = s.copy()
    nan["A"] = np.nan
    assert "A" not in MR.select_holdings(nan, ["A"], 2, 2.0)           # no score: not eligible


def test_weights_equal_sum_to_one_and_respect_membership():
    close, member, score = _setup()
    member.loc[:, "A"] = False                                         # A is never a member
    rot = MR.rotation_weights(close, member, score, {"top_n": 3})
    held = rot.base.loc[rot.rebalances[-1]]
    assert held["A"] == 0 and (held > 0).sum() == 3 and held.sum() == pytest.approx(1.0)
    t = rot.targets.dropna(how="all")
    assert set(t.index) == set(rot.rebalances)  # trades only on rebalance days


def test_fewer_eligible_than_slots_leaves_cash():
    close, member, score = _setup()
    member.iloc[:, 2:] = False                                         # only A and B eligible
    rot = MR.rotation_weights(close, member, score, {"top_n": 5})
    w = rot.base.loc[rot.rebalances[-1]]
    assert w.sum() == pytest.approx(2 / 5)


def test_inverse_volatility_weights():
    close, member, score = _setup(drift=np.zeros(6))
    close["B"] = close["A"].iloc[0] * (1 + (close["A"].pct_change().fillna(0) * 0.25)).cumprod()
    rot = MR.rotation_weights(close, member, score, {"top_n": 6, "weighting": "inv_vol"})
    w = rot.base.loc[rot.rebalances[-1]]
    assert w.sum() == pytest.approx(1.0) and w["B"] > w["A"]            # B has a quarter of the vol


def test_trend_filter_switches_to_cash_and_back():
    close, member, score = _setup()
    bench = pd.Series(np.r_[np.linspace(100, 200, 350), np.linspace(200, 120, 150),
                            np.linspace(120, 260, 200)], index=close.index)
    on = MR.trend_on(bench, 100)
    assert not on.iloc[:99].any() and on.iloc[300] and not on.iloc[480] and on.iloc[-1]
    rot = MR.rotation_weights(close, member, score, {"top_n": 2, "trend": 100}, bench=bench)
    off_days = on[~on].index
    t = rot.targets.dropna(how="all")
    off_trades = t.loc[t.index.isin(off_days)]
    assert (off_trades.abs().sum(axis=1) == 0).all()                   # off: all-cash targets
    flips = on.ne(on.shift(1, fill_value=True))
    assert t.index.isin(on.index[flips]).sum() >= 2                    # switch days are trades
    back = on.index[(on & ~on.shift(1, fill_value=True))][-1]
    assert t.loc[back].sum() == pytest.approx(1.0)                     # re-entry: model holdings


def test_volatility_targeting_scales_down_and_never_above_cap():
    close, member, score = _setup(cols=("A", "B", "C"), drift=np.zeros(3))
    close.iloc[:, :] = close.iloc[:, :] ** 1.0
    calm = MR.rotation_weights(close, member, score, {"top_n": 3, "vol_target": 5.0,
                                                      "vol_window": 60})
    assert calm.scale.max() <= 1.0 + 1e-12 and calm.scale.min() == pytest.approx(1.0)
    tgt = MR.rotation_weights(close, member, score, {"top_n": 3, "vol_target": 0.05,
                                                     "vol_window": 60, "vol_cap": 1.0})
    assert tgt.scale.max() <= 1.0 + 1e-12 and tgt.scale.iloc[-1] < 0.6
    capped = MR.rotation_weights(close, member, score, {"top_n": 3, "vol_target": 5.0,
                                                        "vol_window": 60, "vol_cap": 1.5})
    assert capped.scale.max() <= 1.5 + 1e-12
    w = tgt.targets.dropna(how="all").iloc[-1]
    assert w.sum() == pytest.approx(tgt.scale.loc[w.name], rel=1e-9)   # rest is cash


def test_absolute_momentum_sends_failing_slot_to_defensive():
    idx = pd.bdate_range("2019-01-01", periods=500)
    up = pd.Series(100 * 1.0008 ** np.arange(500), index=idx)
    down = pd.Series(100 * 0.9995 ** np.arange(500), index=idx)
    bond = pd.Series(100 * 1.0001 ** np.arange(500), index=idx)
    close = pd.DataFrame({"UP": up, "DOWN": down, "AGG": bond})
    member = pd.DataFrame({"UP": True, "DOWN": True, "AGG": False}, index=idx)
    score = pd.DataFrame({"UP": 1.0, "DOWN": 2.0, "AGG": 0.0}, index=idx)   # DOWN ranks first
    rf = pd.Series(0.00005, index=idx)
    p = {"top_n": 1, "abs_lookback": 252, "defensive": "AGG", "candidates": ["UP", "DOWN"]}
    rot = MR.rotation_weights(close, member, score, p, rf=rf)
    last = rot.base.iloc[-1]
    assert last["AGG"] == 1.0 and last["DOWN"] == 0.0                   # DOWN fails the switch
    p2 = {**p, "defensive": None}
    last2 = MR.rotation_weights(close, member, score, p2, rf=rf).base.iloc[-1]
    assert last2.sum() == 0.0                                           # no defensive: cash


def test_rotation_weights_and_simulation_do_not_look_ahead():
    close, member, score = _setup()
    t = close.index[400]
    params = {"top_n": 3, "trend": 100, "vol_target": 0.12, "vol_window": 60, "buffer": 2.0,
              "weighting": "inv_vol"}

    def run(c):
        sc = c.shift(21) / c.shift(126) - 1
        bench = c.mean(axis=1)
        rot = MR.rotation_weights(c, member, sc, params, bench=bench)
        return rot, MR.simulate(c.pct_change(), rot.targets)

    rot, sim = run(close)
    later = close.copy()
    later.loc[later.index > t] *= np.random.default_rng(5).uniform(
        0.4, 2.5, size=(int((later.index > t).sum()), close.shape[1]))
    rot2, sim2 = run(later)
    pd.testing.assert_frame_equal(rot.targets.loc[:t], rot2.targets.loc[:t])
    pd.testing.assert_frame_equal(rot.base.loc[:t], rot2.base.loc[:t])
    pd.testing.assert_series_equal(rot.scale.loc[:t], rot2.scale.loc[:t])
    pd.testing.assert_frame_equal(sim.loc[:t], sim2.loc[:t])


def test_membership_change_after_t_does_not_change_weights_at_or_before_t():
    close, member, score = _setup()
    t = close.index[300]
    m2 = member.copy()
    m2.loc[m2.index > t, ["A", "B"]] = False
    a = MR.rotation_weights(close, member, score, {"top_n": 2})
    b = MR.rotation_weights(close, m2, score, {"top_n": 2})
    pd.testing.assert_frame_equal(a.targets.loc[:t], b.targets.loc[:t])


def test_simulate_costs_drift_and_cash():
    idx = pd.bdate_range("2020-01-01", periods=5)
    rets = pd.DataFrame({"A": [0.0, 0.10, 0.0, 0.0, 0.0], "B": 0.0}, index=idx)
    tgt = pd.DataFrame(np.nan, index=idx, columns=["A", "B"])
    tgt.iloc[0] = [0.5, 0.0]                         # half in A at the close of day 0
    tgt.iloc[2] = [0.0, 0.0]                         # sell at the close of day 2
    rf = pd.Series(0.001, index=idx)
    s = MR.simulate(rets, tgt, rf)
    assert s["turnover"].iloc[0] == pytest.approx(0.5)
    assert s["gross"].iloc[1] == pytest.approx(0.5 * 0.10 + 0.5 * 0.001)    # cash earns rf
    drifted = 0.5 * 1.1 / (1 + s["gross"].iloc[1]) / (1 + s["gross"].iloc[2])
    assert s["turnover"].iloc[2] == pytest.approx(drifted)  # sells the DRIFTED weight
    assert s["exposure"].iloc[2] == pytest.approx(0.5 * 1.1 / (1 + s["gross"].iloc[1]))
    assert s["gross"].iloc[4] == pytest.approx(0.001)                      # all cash afterwards
    assert MR.net_returns(s, 5.0).iloc[0] == pytest.approx(s["gross"].iloc[0] - 0.5 * 5 / 1e4)


def test_tbill_daily_uses_the_rate_known_at_the_previous_close():
    idx = pd.bdate_range("2020-01-01", periods=4)
    rates = pd.Series([3.6, 3.6, 7.2, 7.2], index=idx)
    d = MR.tbill_daily(rates, idx)
    assert d.iloc[1] == pytest.approx(0.036 / 360) and d.iloc[2] == pytest.approx(0.036 / 360)
    assert d.iloc[3] == pytest.approx(0.072 * 3 / 360)       # 7.2% seen on day 2, Fri->Mon = 3 days


def test_equal_weight_benchmark_uses_point_in_time_members_only():
    idx = pd.bdate_range("2020-01-01", periods=6)
    close = pd.DataFrame({"A": 100.0 * np.cumprod([1, 1.01, 1.01, 1.01, 1.01, 1.01]),
                          "B": 100.0 * np.cumprod([1, 1.00, 1.00, 1.50, 1.00, 1.00]),
                          "H": 100.0 * np.cumprod([1, 2.00, 2.00, 2.00, 2.00, 2.00])}, index=idx)
    member = pd.DataFrame({"A": True, "B": [False, False, True, True, True, True],
                           "H": False}, index=idx)               # H never a member
    ew = MR.ew_returns(close, member)
    assert ew.iloc[1] == pytest.approx(0.01)                     # only A on day 1
    assert ew.iloc[2] == pytest.approx(0.01)                     # B joined at the close of day 2
    assert ew.iloc[3] == pytest.approx((0.01 + 0.50) / 2)  # B counts from the day after joining
    assert ew.iloc[0] == 0.0
    ew2 = MR.ew_returns(close.assign(H=close["H"] * 5.0), member)
    pd.testing.assert_series_equal(ew, ew2)  # a non-member's prices never matter


def test_lag_one_uses_only_data_through_the_day_before_the_decision():
    close, member, score = _setup()
    params = {"top_n": 3, "buffer": 2.0, "weighting": "inv_vol", "lag": 1}
    reb = MR.rebalance_dates(close.index, "monthly")
    d = reb[12]
    pos = close.index.get_loc(d)
    # perturb ONLY the close of the decision day: lag 1 must not move, lag 0 may
    shocked = close.copy()
    shocked.loc[d] *= np.array([0.5, 2.0, 1.0, 1.0, 1.0, 1.0])

    def tgt(c, lag):
        sc = c.shift(21) / c.shift(126) - 1
        return MR.rotation_weights(c, member, sc, {**params, "lag": lag}).targets

    a, b = tgt(close, 1), tgt(shocked, 1)
    pd.testing.assert_frame_equal(a.loc[:d], b.loc[:d])
    assert not tgt(close, 0).loc[d].equals(tgt(shocked, 0).loc[d])
    # lag 1 on the original score = lag 0 on the score of the previous day (equal weights, no overlay)
    p = {"top_n": 3, "buffer": 1.0}
    lagged = MR.rotation_weights(close, member, score, {**p, "lag": 1}).targets
    shifted = MR.rotation_weights(close, member, score.shift(1), {**p, "lag": 0}).targets
    pd.testing.assert_frame_equal(lagged, shifted)
    assert pos > 1


def test_lag_one_trend_and_vol_scale_are_lagged_too():
    close, member, score = _setup()
    bench = close.mean(axis=1)
    p = {"top_n": 3, "trend": 100, "vol_target": 0.12, "vol_window": 60}
    r0 = MR.rotation_weights(close, member, score, p, bench=bench)
    r1 = MR.rotation_weights(close, member, score, {**p, "lag": 1}, bench=bench)
    t = close.index[400]
    later = close.copy()
    later.loc[later.index == t] *= 0.3                 # shock the close of t only
    b2 = later.mean(axis=1)
    r2 = MR.rotation_weights(later, member, later.shift(21) / later.shift(126) - 1,
                             {**p, "lag": 1}, bench=b2)
    pd.testing.assert_frame_equal(r1.targets.loc[:t], r2.targets.loc[:t])

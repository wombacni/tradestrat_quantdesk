"""Follow-up 14 Dec: IBS exits, regime gates and the risk-sized book, on constructed bars.

No network, no data store. Look-ahead: changing rows after t changes no position at or before t.
"""

import numpy as np
import pandas as pd
import pytest

from quantdesk.strategies import meanrev_index as mi


def frame(n=12, cols=("A",), px=100.0):
    idx = pd.bdate_range("2020-01-01", periods=n)
    c = pd.DataFrame(px, index=idx, columns=list(cols))
    return c, c + 1.0, c - 1.0            # IBS = 0.5 everywhere


def pos_of(c, hi, lo, **kw):
    return mi.ibs_positions(c, hi, lo, hi.shift(1), **kw)["A"].to_numpy()


def weak(c, hi, lo, i):
    """Make row i a weak close: close at the low (IBS 0)."""
    c.iloc[i, 0] = lo.iloc[i, 0]


def test_next_close_is_one_day_and_equals_old_rule():
    c, hi, lo = frame()
    weak(c, hi, lo, 3)
    p = pos_of(c, hi, lo, ibs_entry=0.2, exit_rule="next_close")
    assert p.tolist() == [0, 0, 0, 1] + [0] * 8
    old = mi.signals(c, {"variant": "ibs", "universe": ["A"]}, hi, lo)["A"].to_numpy()
    assert (old == p).all()


def test_next_close_keeps_position_while_signal_stays_on():
    c, hi, lo = frame()
    weak(c, hi, lo, 3)
    weak(c, hi, lo, 4)
    assert pos_of(c, hi, lo)[:7].tolist() == [0, 0, 0, 1, 1, 0, 0]


def test_exit_above_prior_high():
    c, hi, lo = frame()
    weak(c, hi, lo, 3)
    c.iloc[4, 0] = 100.5          # below yesterday's high 101: stay
    c.iloc[5, 0] = 100.9
    c.iloc[6, 0] = 101.5          # above the prior high (the high of row 5 is 101): exit here
    hi.iloc[6, 0] = 102.0
    p = pos_of(c, hi, lo, exit_rule="above_prior_high")
    assert p[:8].tolist() == [0, 0, 0, 1, 1, 1, 0, 0]


def test_exit_ibs_above_half():
    c, hi, lo = frame()
    weak(c, hi, lo, 3)
    c.iloc[4, 0] = 99.4            # IBS 0.2: stay (not above 0.5)
    c.iloc[5, 0] = 100.5           # IBS 0.75: exit
    p = pos_of(c, hi, lo, exit_rule="ibs_gt_0.5")
    assert p[:7].tolist() == [0, 0, 0, 1, 1, 0, 0]


def test_max_3d_time_exit_and_early_exit():
    c, hi, lo = frame(n=14)
    weak(c, hi, lo, 3)
    p = pos_of(c, hi, lo, exit_rule="max_3d")
    assert p[:8].tolist() == [0, 0, 0, 1, 1, 1, 0, 0]       # held over 3 sessions (rows 4-6)
    c.iloc[5, 0] = 101.5                                    # above the prior high at age 2
    hi.iloc[5, 0] = 102.0
    p = pos_of(c, hi, lo, exit_rule="max_3d")
    assert p[:8].tolist() == [0, 0, 0, 1, 1, 0, 0, 0]


def test_reentry_restarts_hold_counter():
    c, hi, lo = frame(n=14)
    weak(c, hi, lo, 3)
    weak(c, hi, lo, 5)             # fresh signal at age 2 restarts the counter
    p = pos_of(c, hi, lo, exit_rule="max_3d")
    assert p[:10].tolist() == [0, 0, 0, 1, 1, 1, 1, 1, 0, 0]


def test_regime_gate_blocks_entries_only():
    c, hi, lo = frame()
    weak(c, hi, lo, 3)
    weak(c, hi, lo, 8)
    gate = pd.Series(True, index=c.index)
    gate.iloc[8] = False
    p = pos_of(c, hi, lo, exit_rule="next_close", gate=gate)
    assert p[3] == 1 and p[8] == 0
    gate.iloc[4:] = False           # the gate does not close a position already held
    c2, hi2, lo2 = frame()
    weak(c2, hi2, lo2, 3)
    c2.iloc[5, 0] = 99.2            # IBS 0.1: no exit trigger
    p = pos_of(c2, hi2, lo2, exit_rule="ibs_gt_0.5", gate=gate)
    assert p[3:6].tolist() == [1, 1, 1]


def test_regime_gate_spy_trend_and_vix_median_use_up_to_t():
    idx = pd.bdate_range("2019-01-01", periods=400)
    spy = pd.Series(np.linspace(100, 200, 400), index=idx)
    g = mi.regime_gate("spy_above_200d", idx, spy_close=spy)
    assert not g.iloc[:199].any() and g.iloc[199:].all()     # needs 200 closes; rising = above
    vix = pd.Series(20.0, index=idx)
    vix.iloc[300] = 40.0
    g = mi.regime_gate("vix_above_1y_median", idx, vix=vix)
    assert g.iloc[300] and not g.iloc[299] and not g.iloc[301]
    assert not g.iloc[:100].any()                            # fewer than 126 closes
    assert mi.regime_gate("none", idx).all()
    with pytest.raises(ValueError):
        mi.regime_gate("bogus", idx)


def test_no_lookahead_for_every_exit_and_regime():
    rng = np.random.default_rng(1)
    n = 400
    idx = pd.bdate_range("2018-01-01", periods=n)
    c = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.01, (n, 2)), axis=0)),
                     index=idx, columns=["A", "B"])
    hi = c * (1 + np.abs(rng.normal(0, 0.006, c.shape)))
    lo = c * (1 - np.abs(rng.normal(0, 0.006, c.shape)))
    vix = pd.Series(20 + 5 * rng.standard_normal(n), index=idx)
    k = 300

    def run(c, hi, lo, vix, rule, reg):
        g = mi.regime_gate(reg, c.index, spy_close=c["A"], vix=vix)
        return mi.ibs_positions(c, hi, lo, hi.shift(1), 0.3, rule, g)

    for rule in mi.EXIT_RULES:
        for reg in mi.REGIMES:
            a = run(c, hi, lo, vix, rule, reg)
            c2, hi2, lo2, v2 = c.copy(), hi.copy(), lo.copy(), vix.copy()
            c2.iloc[k + 1:] *= 1.7
            hi2.iloc[k + 1:] *= 1.7
            lo2.iloc[k + 1:] *= 0.4
            v2.iloc[k + 1:] += 30
            b = run(c2, hi2, lo2, v2, rule, reg)
            pd.testing.assert_frame_equal(a.iloc[:k + 1], b.iloc[:k + 1])


def test_ibs_positions_flat_where_bar_has_no_range_or_no_data():
    c, hi, lo = frame()
    hi.iloc[3, 0] = lo.iloc[3, 0] = c.iloc[3, 0]             # zero range: IBS undefined
    c.iloc[5, 0] = np.nan
    assert pos_of(c, hi, lo).sum() == 0


# ------------------------------------------------------------------------------- book
def test_risk_weights_equal_risk_per_signal():
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2020-01-01", periods=200)
    rets = pd.DataFrame({"LOW": rng.normal(0, 0.005, 200), "HIGH": rng.normal(0, 0.02, 200)},
                        index=idx)
    pos = pd.DataFrame(1.0, index=idx, columns=rets.columns)
    w = mi.risk_weights(pos, rets, risk=0.0025, w_cap=1.0)
    vol = rets.rolling(60, min_periods=20).std()
    t = idx[-1]
    assert (w.loc[t] * vol.loc[t]).tolist() == pytest.approx([0.0025, 0.0025])
    assert w.loc[t, "LOW"] > w.loc[t, "HIGH"]
    assert (w.iloc[:19] == 0).all().all()                    # no volatility estimate yet


def test_risk_weights_flat_when_no_signal_and_per_etf_cap():
    idx = pd.bdate_range("2020-01-01", periods=100)
    rets = pd.DataFrame({"A": np.tile([0.001, -0.001], 50), "B": np.tile([0.02, -0.02], 50)},
                        index=idx)
    pos = pd.DataFrame({"A": 1.0, "B": 0.0}, index=idx)
    w = mi.risk_weights(pos, rets, risk=0.0025, w_cap=0.5)
    assert (w["B"] == 0).all()
    assert w["A"].iloc[-1] == pytest.approx(0.5)             # 0.0025 / 0.001 = 2.5, capped


def test_risk_weights_gross_cap_scales_proportionally():
    rng = np.random.default_rng(2)
    idx = pd.bdate_range("2020-01-01", periods=150)
    cols = [f"E{i}" for i in range(12)]
    scale = np.linspace(0.01, 0.03, 12)
    rets = pd.DataFrame(rng.normal(0, 1, (150, 12)) * scale, index=idx, columns=cols)
    pos = pd.DataFrame(1.0, index=idx, columns=cols)
    w = mi.risk_weights(pos, rets, risk=0.0025, w_cap=0.5, max_gross=1.0)
    t = idx[-1]
    assert w.loc[t].sum() == pytest.approx(1.0)
    vol = rets.rolling(60, min_periods=20).std().loc[t]
    r = (w.loc[t] * vol)
    assert r.max() / r.min() == pytest.approx(1.0, rel=1e-9)  # still equal risk after scaling
    # fewer signals: not scaled up
    pos2 = pos.copy()
    pos2.iloc[:, 3:] = 0.0
    w2 = mi.risk_weights(pos2, rets, risk=0.0025, w_cap=0.5, max_gross=1.0)
    assert w2.loc[t].sum() < 1.0


def test_risk_weights_no_lookahead():
    rng = np.random.default_rng(3)
    idx = pd.bdate_range("2020-01-01", periods=200)
    rets = pd.DataFrame(rng.normal(0, 0.01, (200, 3)), index=idx, columns=list("ABC"))
    pos = pd.DataFrame((rng.random((200, 3)) < 0.4).astype(float), index=idx, columns=rets.columns)
    a = mi.risk_weights(pos, rets)
    r2 = rets.copy()
    r2.iloc[150:] *= 5
    b = mi.risk_weights(pos, r2)
    pd.testing.assert_frame_equal(a.iloc[:150], b.iloc[:150])

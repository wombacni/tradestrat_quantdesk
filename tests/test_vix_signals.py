"""VIX signals: timing contract, look-ahead harness, rule mechanics. Synthetic, no store/network."""

import numpy as np
import pandas as pd
import pytest

from quantdesk import vix_signals as vs

CFG = {"hysteresis": 0.03, "level": 0.5, "min_obs": 60, "min_hist": 100}


def make_panel(n=1200, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2010-01-04", periods=n)
    r = rng.normal(0.0004, 0.01, n)
    spy = pd.Series(100 * np.cumprod(1 + r), index=idx)
    vix = pd.Series(
        18 + 6 * np.abs(np.sin(np.arange(n) / 40)) + rng.normal(0, 1.5, n), index=idx
    ).clip(lower=9)
    vix3m = pd.Series(
        vix.rolling(10, min_periods=1).mean() + 1.0 + rng.normal(0, 0.8, n), index=idx
    )
    return pd.DataFrame({"spy": spy, "vix": vix, "vix3m": vix3m})


PARAMS = {
    "o1": {"th": 1.0, "s": 0.5},
    "o2": {"W": 252, "q": 90},
    "o3": {"L": 21},
    "s1": {"th": 1.0},
    "s2": {"W": 252, "q": 90, "H": 5},
    "s3": {"RW": 21, "c": 0.5},
}


def fn_for(rule):
    return lambda p, ret: vs.signal(rule, p, PARAMS[rule], ret, CFG)


@pytest.mark.parametrize("rule", vs.RULES)
@pytest.mark.parametrize("lag", [0, 1, 2])
def test_no_lookahead(rule, lag):
    p = make_panel()
    ret = p["spy"].pct_change().fillna(0.0)
    bad = vs.lookahead_violations(
        fn_for(rule), p, lag, ret=ret if rule == "o3" else None, n_dates=10
    )
    assert bad == []


def test_harness_catches_a_leak():
    p = make_panel(400)

    def leaky(q, ret):  # uses tomorrow's VIX
        return (q["vix"].shift(-1) > q["vix"]).astype(float)

    assert vs.lookahead_violations(leaky, p, 1, n_dates=10) != []


def test_lag_contract_same_day_vix_cannot_change_weight_at_close():
    p = make_panel(600)
    t = p.index[300]
    w1 = vs.decided("o1", p, PARAMS["o1"], 1, cfg=CFG)
    q = p.copy()
    q.loc[t, ["vix", "vix3m"]] = [90.0, 10.0]  # a crash day at t
    w2 = vs.decided("o1", q, PARAMS["o1"], 1, cfg=CFG)
    assert w1.loc[t] == w2.loc[t]  # weight decided at the close of t unchanged
    nxt = p.index[301]
    assert w2.loc[nxt] == 0.5  # it shows up one close later
    # and it earns one day after that: held() shifts once more
    assert vs.held(w2).loc[p.index[302]] == 0.5


def test_o1_hysteresis():
    idx = pd.bdate_range("2020-01-01", periods=6)
    p = pd.DataFrame({"spy": 100.0, "vix": [20, 22, 21, 20.3, 19, 20], "vix3m": 20.0}, index=idx)
    m = vs.sig_o1(p, th=1.0, s=0.0, hyst=0.03)  # ratios 1, 1.1, 1.05, 1.015, .95, 1.0
    assert m.tolist() == [1, 0, 0, 0, 1, 1]  # re-entry only below 0.97


def test_o2_percentile_and_warmup():
    idx = pd.bdate_range("2020-01-01", periods=300)
    vix = pd.Series(np.linspace(10, 30, 300), index=idx)
    p = pd.DataFrame({"spy": 100.0, "vix": vix, "vix3m": vix}, index=idx)
    m = vs.sig_o2(p, 252, 90)
    assert (m.iloc[:251] == 1).all() and m.iloc[-1] == 0.5


def test_o3_scales_down_in_high_vol_and_caps_at_one():
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2015-01-01", periods=800)
    sd = np.where(np.arange(800) > 700, 0.03, 0.008)
    r = pd.Series(rng.normal(0, 1, 800) * sd, index=idx)
    m = vs.sig_o3(r, 21, min_obs=60)
    assert m.max() <= 1.0 and m.iloc[-1] < 0.6 and m.iloc[:50].eq(1.0).all()


def test_s2_hold_clock_restarts():
    idx = pd.bdate_range("2020-01-01", periods=400)
    vix = pd.Series(15.0, index=idx)
    vix.iloc[300] = 80.0
    vix.iloc[303] = 85.0
    p = pd.DataFrame({"spy": 100.0, "vix": vix, "vix3m": vix}, index=idx)
    w = vs.sig_s2(p, W=252, q=95, H=5)
    on = np.flatnonzero(w.to_numpy() == 1.0)
    assert on.min() == 300 and on.max() == 307  # events at 300 and 303, H=5: through 307


def test_s3_changes_only_at_month_end_and_is_nan_before_history():
    p = make_panel(900)
    w = vs.sig_s3(p, 21, 0.5, min_hist=200)
    assert w.iloc[:150].isna().all()
    ch = w.dropna().diff().abs().fillna(0) > 0
    month = p.index.to_period("M")
    last = pd.Series(np.r_[month[:-1] != month[1:], False], index=p.index)
    assert not (ch & ~last.reindex(ch.index)).any()  # the signal only moves on a month-end row


def test_path_returns_costs_and_cash():
    idx = pd.bdate_range("2020-01-01", periods=4)
    asset = pd.Series([0.01, -0.02, 0.01, 0.0], index=idx)
    cash = pd.Series(0.0001, index=idx)
    w = pd.Series([1.0, 1.0, 0.5, 0.5], index=idx)
    out = vs.path_returns(asset, cash, w, cost_bps=5)
    assert out["ret_gross"].iloc[2] == pytest.approx(0.5 * 0.01 + 0.5 * 0.0001)
    assert out["ret"].iloc[2] == pytest.approx(out["ret_gross"].iloc[2] - 0.5 * 5e-4)
    assert out["ret_2x"].iloc[2] == pytest.approx(out["ret_gross"].iloc[2] - 0.5 * 10e-4)
    assert out["turnover"].iloc[0] == 0.0


def test_calendar_folds_and_paired_ci():
    idx = pd.bdate_range("2005-01-03", "2023-12-29")
    f = vs.calendar_folds(idx, 2010, "2021-12-31")
    assert [x["year"] for x in f] == list(range(2010, 2022))
    assert idx[f[0]["test_lo"]].year == 2010 and idx[f[-1]["test_hi"] - 1] <= pd.Timestamp(
        "2021-12-31"
    )
    assert f[0]["train_hi"] == f[0]["test_lo"] - 5
    rng = np.random.default_rng(0)
    a = pd.Series(rng.normal(0.0005, 0.01, 1500))
    ci = vs.paired_sharpe_ci(a, a, n_boot=200)
    assert ci["diff"] == 0 and ci["lo"] == 0 and ci["hi"] == 0

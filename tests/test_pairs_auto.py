"""Pairs with automatic discovery (quantdesk/strategies/pairs_auto.py)."""

import math

import numpy as np
import pandas as pd
import pytest
from statsmodels.tsa.adfvalues import mackinnonp
from statsmodels.tsa.stattools import coint

from quantdesk.backtest import run_backtest
from quantdesk.strategies import REGISTRY
from quantdesk.strategies import pairs_auto as pa

BASE = {"method": "coint", "formation_months": 12, "trade_months": 6, "step_months": 6,
        "prefilter_min_corr": -1.0, "prefilter_max_per_group": 10_000, "min_sigma_bps": 0,
        "max_pairs": 5, "entry_z": 2.0, "exit_z": 0.0, "time_stop_hl_mult": 2.0, "fdr_alpha": 0.05}


def _world(n_days=760, n_rw=14, n_pairs=3, seed=0, start="2015-01-01", ou_sd=0.01):
    """Random walks sharing a market factor, plus planted cointegrated pairs P<k>A / P<k>B
    (A = B x exp(OU), OU half-life about 3 days)."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, periods=n_days)
    mkt = np.cumsum(rng.normal(0, 0.01, n_days))
    cols = {}
    for i in range(n_rw):
        cols[f"R{i:02d}"] = 50 * np.exp(mkt + np.cumsum(rng.normal(0, 0.015, n_days)))
    for k in range(n_pairs):
        x = mkt + np.cumsum(rng.normal(0, 0.015, n_days))
        ou = np.zeros(n_days)
        for t in range(1, n_days):
            ou[t] = 0.8 * ou[t - 1] + rng.normal(0, ou_sd)
        cols[f"P{k}B"] = 40 * np.exp(x)
        cols[f"P{k}A"] = 30 * np.exp(x + ou)
    return pd.DataFrame(cols, index=idx)


# ----------------------------------------------------------------------- statistics
def test_engle_granger_matches_statsmodels():
    rng = np.random.default_rng(4)
    for k in range(4):
        x = np.cumsum(rng.normal(size=260))
        y = 0.7 * x + rng.normal(size=260) * (0.5 + k) + (np.cumsum(rng.normal(size=260))
                                                            if k == 3 else 0)
        ref = coint(y, x, maxlag=1, autolag=None)
        xm = x - x.mean()
        b = (xm * (y - y.mean())).sum() / (xm ** 2).sum()
        e = y - (y.mean() - b * x.mean()) - b * x
        t = pa.adf_tstat(e[:, None], 1)[0]
        assert t == pytest.approx(ref[0], rel=1e-9)
        assert pa._mackinnon_p(np.array([t]))[0] == pytest.approx(ref[1], rel=1e-9, abs=1e-300)
    ts = np.linspace(-9, 3, 61)
    ref = np.array([mackinnonp(v, regression="c", N=2) for v in ts])
    np.testing.assert_allclose(pa._mackinnon_p(ts), ref, rtol=1e-12, atol=1e-300)


def test_benjamini_hochberg_step_up():
    p = np.array([0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216])
    # BH at 5%: thresholds 0.005, 0.010, 0.015, ...: the first two pass, 0.039 > 0.015
    assert pa.bh_reject(p, 0.05).tolist() == [True, True] + [False] * 8
    assert pa.bh_reject(np.array([]), 0.05).tolist() == []
    assert not pa.bh_reject(np.array([np.nan, 0.5]), 0.05).any()


def test_half_life_of_ar1():
    rng = np.random.default_rng(1)
    s = np.zeros(20000)
    for t in range(1, len(s)):
        s[t] = 0.9 * s[t - 1] + rng.normal()
    assert pa.half_life(s[:, None])[0] == pytest.approx(math.log(2) / -math.log(0.9), rel=0.1)
    assert np.isinf(pa.half_life(np.cumsum(np.ones(50))[:, None])[0])


# ----------------------------------------------------------------------- discovery
def test_discovers_planted_pairs_among_random_walks():
    px = _world()
    planted = {(f"P{k}A", f"P{k}B") for k in range(3)}
    # with the return-correlation pre-filter (the configured design) only true pairs survive
    p = {**BASE, "prefilter_min_corr": 0.5}
    out = pa.run(px, p, detail=True)
    sel = {(t["a"], t["b"]) for t in out.extras["trade_log"]}
    assert sel and sel <= planted
    assert all(x["n_selected"] >= 2 for x in out.extras["formation_log"])
    # testing every pair: the planted ones are still found and dominate. A random walk whose
    # path happens to look range-bound in a window can pass against many partners at once
    # (correlated tests); the correlation pre-filter and the beta band are the guard.
    out = pa.run(px, BASE, detail=True)
    pairs = [(t["a"], t["b"]) for t in out.extras["trade_log"]]
    assert planted <= set(pairs)
    assert np.mean([x in planted for x in pairs]) >= 0.6
    dist = pa.run(px, {**BASE, "method": "distance", "time_stop_hl_mult": None}, detail=True)
    assert dist.extras["n_trades"] > 0


def test_fdr_controls_false_discoveries_on_random_walks():
    px = _world(n_days=1300, n_rw=24, n_pairs=0, seed=11)
    p = {**BASE, "step_months": 1}
    sched, stats = pa.formation_stats(px, p)
    assert len(stats) >= 30 and stats[0]["n_tests"] == 24 * 23 // 2
    fdr = [pa.choose(s, p)["n_survivors"] for s in stats]
    raw = [int((s["pvalue"] < 0.05).sum()) for s in stats]
    # under the null BH limits the chance of any discovery to about alpha per date
    assert np.mean(np.array(fdr) > 0) <= 0.15
    assert np.mean(raw) > 5 * max(np.mean(fdr), 0.1)  # unadjusted testing finds plenty
    loose = [pa.choose(s, {**p, "selection": "tstat", "t_threshold": -3.0})["n_survivors"]
             for s in stats]
    assert np.mean(loose) > np.mean(fdr)


# ------------------------------------------------------------------------- trading
def _broken_pair(shift=0.3, n=520, seed=2):
    """Cointegrated in the formation year, then A jumps 30% and never comes back."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2015-01-01", periods=n)
    x = np.cumsum(rng.normal(0, 0.01, n))
    ou = np.zeros(n)
    for t in range(1, n):
        ou[t] = 0.8 * ou[t - 1] + rng.normal(0, 0.01)
    sched = pa.formation_schedule(idx, BASE)
    t_lo = sched[0]["t_lo"]
    a = x + ou
    a[t_lo:] = x[t_lo:] + shift                      # no mean reversion after formation
    return pd.DataFrame({"A": 30 * np.exp(a), "B": 40 * np.exp(x)}, index=idx), sched[0]


def test_spread_that_never_reverts_exits_at_time_stop_and_is_not_reopened():
    px, f = _broken_pair()
    out = pa.run(px, BASE, detail=True)
    log = [t for t in out.extras["trade_log"] if t["formation"] == f["date"].strftime("%Y-%m-%d")]
    assert len(log) == 1
    t = log[0]
    assert t["reason"] == "time_stop" and t["side"] == "short_a"
    assert t["days"] == math.ceil(2 * t["half_life"])
    assert t["entry"] == px.index[f["t_lo"]].strftime("%Y-%m-%d")
    # never entered beyond a wide z stop
    stop = abs(t["entry_z"]) - 0.1
    again = pa.run(px, {**BASE, "stop_z": stop}, detail=True).extras["trade_log"]
    assert all(abs(x["entry_z"]) < stop for x in again)


def test_wide_z_stop_cuts_a_widening_spread():
    px, f = _broken_pair(shift=0.0)
    a = np.log(px["A"].to_numpy())
    a[f["t_lo"]:] += np.linspace(0, 0.6, len(a) - f["t_lo"])     # keeps drifting apart
    px["A"] = np.exp(a)
    p = {**BASE, "time_stop_hl_mult": None, "stop_z": 4.0}
    log = pa.run(px, p, detail=True).extras["trade_log"]
    first = [t for t in log if t["formation"] == f["date"].strftime("%Y-%m-%d")]
    assert first and first[0]["reason"] == "stop_z" and len(first) == 1   # not re-opened


def test_fixed_hedge_weights_move_only_with_prices():
    px, f = _broken_pair(shift=0.15)
    out = pa.run(px, {**BASE, "time_stop_hl_mult": 30.0}, detail=True)
    t = out.extras["trade_log"][0]
    span = px.loc[t["entry"]:t["exit"]].index[:-1]  # days the position is held at the close
    assert len(span) > 3
    w = out.weights.loc[span]
    shares = w / px.loc[span]                         # implied share holdings
    np.testing.assert_allclose(shares.to_numpy(), shares.iloc[[0]].to_numpy().repeat(len(span), 0),
                               rtol=1e-10)
    # entry dollar split is 1 : beta, gross = gross_per_pair x slot
    w0 = w.iloc[0]
    assert -w0["B"] / w0["A"] == pytest.approx(t["beta"])
    assert w0.abs().sum() == pytest.approx(2.0 * out.extras["slot"])


def test_distance_method_is_dollar_neutral_at_entry():
    px, _ = _broken_pair(shift=0.15)
    p = {**BASE, "method": "distance", "time_stop_hl_mult": None}
    out = pa.run(px, p, detail=True)
    t = out.extras["trade_log"][0]
    w0 = out.weights.loc[t["entry"], ["A", "B"]]
    assert w0["A"] == pytest.approx(-w0["B"]) and w0["A"] < 0     # A rich: short A, long B
    assert w0.abs().sum() == pytest.approx(2.0 * out.extras["slot"])


def test_n_trades_counts_pair_round_trips():
    px = _world(seed=5)
    out = pa.run(px, BASE, detail=True)
    log = out.extras["trade_log"]
    assert out.extras["n_trades"] == len(log) > 2
    # one entry into a pair (two legs, weights drifting daily) is one trade
    n_days_changed = int((out.weights.diff().abs().sum(axis=1) > 1e-12).sum())
    assert out.extras["n_trades"] < n_days_changed
    st = out.extras["stats"]
    assert st["trades"] + st["open"] == len(log)
    assert abs(sum(v for v in st["exit_share"].values()) - 1) < 1e-9


def test_leg_without_price_closes_the_pair():
    px, f = _broken_pair(shift=0.15)
    p = {**BASE, "time_stop_hl_mult": 30.0}
    t = pa.run(px, p, detail=True).extras["trade_log"][0]
    gone = px.index.get_loc(pd.Timestamp(t["entry"])) + 3
    px2 = px.copy()
    px2.iloc[gone:, 0] = np.nan                      # A stops trading
    out = pa.run(px2, p, detail=True)
    t2 = out.extras["trade_log"][0]
    assert t2["reason"] == "no_price" and t2["exit"] == px.index[gone].strftime("%Y-%m-%d")
    assert (out.weights.iloc[gone:] == 0).all().all()
    res = run_backtest(px2, out.weights, 0)
    assert np.isfinite(res.returns).all()


def test_positions_close_at_window_end():
    px = _world(seed=6)
    out = pa.run(px, {**BASE, "time_stop_hl_mult": None, "exit_z": -5.0}, detail=True)
    # exit_z -5: the mean-crossing rule never fires, so trades end at the window end
    reasons = {t["reason"] for t in out.extras["trade_log"]}
    assert reasons <= {"window_end", "open"} and "window_end" in reasons


# --------------------------------------------------------------------- look-ahead
def test_no_lookahead_in_selection_and_weights():
    px = _world(n_days=1100, seed=7)
    p = {**BASE, "step_months": 1}
    base = pa.run(px, p, detail=True)
    sched, stats = pa.formation_stats(px, p)
    cut = px.index[700]
    bumped = px.copy()
    rng = np.random.default_rng(0)
    bumped.loc[cut:] *= np.exp(rng.normal(0, 0.05, bumped.loc[cut:].shape)).cumprod(axis=0)
    alt = pa.run(bumped, p, detail=True)
    before = px.index[px.index < cut]
    pd.testing.assert_frame_equal(base.weights.loc[before], alt.weights.loc[before])
    # pair selection and the fixed spread parameters of formations up to the cut are unchanged
    sched2, stats2 = pa.formation_stats(bumped, p)
    n = 0
    for f, s, s2 in zip(sched, stats, stats2, strict=False):
        if f["date"] >= cut:
            break
        n += 1
        for k in ("a", "b", "beta", "alpha", "sigma", "t", "half_life"):
            np.testing.assert_array_equal(s[k], s2[k])
    assert n >= 10
    # trades that started before the cut keep their formation-time hedge ratio and sigma
    early = [t for t in base.extras["trade_log"] if t["entry"] < str(cut.date())]
    early2 = [t for t in alt.extras["trade_log"] if t["entry"] < str(cut.date())]
    assert [(t["a"], t["b"], t["beta"], t["sigma"], t["entry"]) for t in early] == \
        [(t["a"], t["b"], t["beta"], t["sigma"], t["entry"]) for t in early2]


def test_eligibility_is_respected():
    px = _world(seed=8)
    uni = pa.Universe(groups={c: "g" for c in px.columns})
    ends = pd.DatetimeIndex(sorted({f["date"] for f in pa.formation_schedule(px.index, BASE)}))
    elig = pd.DataFrame(True, index=ends, columns=px.columns)
    elig["P0A"] = False
    uni.eligible = elig
    out = pa.run(px, BASE, universe=uni, detail=True)
    assert out.extras["trade_log"]
    assert all("P0A" not in (t["a"], t["b"]) for t in out.extras["trade_log"])
    assert (out.weights["P0A"] == 0).all()


# ----------------------------------------------------------------- graceful fallbacks
def test_tiny_universe_and_short_history_run_flat():
    short = _world(n_days=150, n_rw=2, n_pairs=0)
    out = pa.run(short, {})
    assert out.extras["n_trades"] == 0 and (out.weights == 0).all().all()
    one = _world(n_rw=1, n_pairs=0)
    assert pa.run(one, {}).extras["n_trades"] == 0
    # groups naming tickers that are not in the frame are ignored
    px = _world(n_rw=3, n_pairs=1)
    out = pa.run(px, {**BASE, "groups": {"x": ["P0A", "P0B", "MISSING"]}})
    assert set(out.weights.columns[(out.weights != 0).any()]) <= {"P0A", "P0B"}


def test_registered_family_with_config_params(tmp_path):
    import yaml

    cfg = yaml.safe_load(open("config/strategies.yaml"))
    ids = {s["id"]: s for s in cfg["strategies"]}
    from quantdesk.data import synthetic_prices
    for sid in ("pairs_coint", "pairs_distance"):
        s = ids[sid]
        mod = REGISTRY[s["family"]]
        tick = mod.tickers(s["params"])
        assert 20 <= len(tick) <= 80                  # the small Yahoo universe
        px = synthetic_prices(tick, start="2019-01-01", end="2022-12-31")
        out = mod.run(px, s["params"])
        assert np.isfinite(out.weights.to_numpy()).all()
        assert out.weights.abs().sum(axis=1).max() <= s["params"]["max_gross"] + 1e-9
        assert mod.rules(s["params"]) and out.extras["kind"] == "pairs_auto"
        import json
        json.dumps(out.extras)                        # the dashboard payload is plain JSON


def test_share_class_twins_and_etf_themes():
    tw = pa.share_class_twins(["GOOG", "GOOGL", "BRK-A", "BRK-B", "LBRDA", "LBRDK", "Z", "ZG",
                               "CMCSA", "LEN", "LEN-B", "VIAC", "PARA"])
    assert set(tw) == {("GOOG", "GOOGL"), ("BRK-A", "BRK-B"), ("LBRDA", "LBRDK"), ("Z", "ZG"),
                       ("LEN", "LEN-B")}
    th = pa.etf_themes()
    assert th["XLK"] == th["XLF"] and th["TLT"] == th["IEF"] and th["XLK"] != th["TLT"]


def test_a_dividend_paid_later_does_not_change_eligibility(tmp_path, monkeypatch):
    """The liquidity floor must use the dollars traded at the time: the back-adjusted close of an
    old day shrinks with every later dividend (30 x 200,000 = 6M would read as 5.4M)."""
    from quantdesk import store

    days = pd.bdate_range("2019-01-02", periods=400)
    pay = days[300]

    def eligible(root, dividend):
        raw = pd.Series(30.0, days)
        adj = raw.where(days >= pay, raw * 0.9) if dividend else raw
        for t in ("AAA", "BBB"):
            store.write_daily(t, pd.DataFrame(
                {"open": adj, "high": adj, "low": adj, "close": adj, "volume": 2e5,
                 "close_raw": raw}, index=days), store=root)
        store.write_universe(pd.DataFrame(
            [{"ticker": t, "name": t, "sector": "s", "industry": "", "type": "stock",
              "source": "x"} for t in ("AAA", "BBB")]), store=root)
        pd.DataFrame({"ticker": ["AAA", "BBB"], "start": "2019-01-02", "end": ""}).to_csv(
            root / "meta" / "sp500_membership.csv", index=False)
        return pa.research_data({**BASE, "min_dollar_volume": 5.5e6}, "local", "2019-01-01",
                                store=root)[1].eligible

    plain, paid = eligible(tmp_path / "a", False), eligible(tmp_path / "b", True)
    assert plain.loc[:pay].all().all() and len(plain.loc[:pay]) > 10
    pd.testing.assert_frame_equal(plain, paid)
    monkeypatch.setattr(store, "dollar_volume", lambda c, r, v: c * v)     # the former rule
    assert not eligible(tmp_path / "c", True).loc[:pay].iloc[:-1].any().any()

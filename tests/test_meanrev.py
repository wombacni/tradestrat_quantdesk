"""Mean reversion families: index ETFs (meanrev_index) and residual reversal (residual_reversal).

Constructed cases, look-ahead (changing data after t changes no weight at or before t) and the
close-only fallback. No network, no data store.
"""

import numpy as np
import pandas as pd
import pytest

from quantdesk.backtest import run_backtest
from quantdesk.data import synthetic_panel
from quantdesk.strategies import meanrev_index as mi
from quantdesk.strategies import residual_reversal as rr

ETFS = ["SPY", "QQQ", "IWM", "DIA"]


def bars(n=300, seed=0, cols=ETFS):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2015-01-01", periods=n)
    c = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, (n, len(cols))), axis=0)),
                     index=idx, columns=cols)
    hi = c * (1 + np.abs(rng.normal(0, 0.006, c.shape)))
    lo = c * (1 - np.abs(rng.normal(0, 0.006, c.shape)))
    return c, hi, lo


# ------------------------------------------------------------------------ A: index ETFs
def test_ibs_threshold_entry_and_exit_at_next_close():
    c, hi, lo = bars(10)
    hi[:], lo[:] = c * 1.01, c * 0.99            # IBS = 0.5 everywhere
    d = c.index[4]
    lo.loc[d, "SPY"] = c.loc[d, "SPY"] * 0.999   # close near the low: IBS = 0.1/1.1 < 0.2
    hi.loc[d, "SPY"] = c.loc[d, "SPY"] * 1.01
    out = mi.run(c, {"variant": "ibs"}, ohlc={"high": hi, "low": lo})
    w = out.weights["SPY"]
    assert w.loc[d] == pytest.approx(0.25)       # one slot of four
    assert (w.drop(d) == 0).all()                # flat again at the next close
    assert (out.weights.drop(columns="SPY") == 0).all().all()
    assert out.extras["n_trades"] == 1


def test_ibs_exactly_at_threshold_is_not_an_entry():
    c, hi, lo = bars(5)
    hi[:], lo[:] = c * 1.02, c * 0.98            # IBS 0.5
    d = c.index[2]
    lo.loc[d, "QQQ"] = c.loc[d, "QQQ"] - 0.2
    hi.loc[d, "QQQ"] = c.loc[d, "QQQ"] + 0.8     # IBS = 0.2 exactly
    out = mi.run(c, {"variant": "ibs"}, ohlc={"high": hi, "low": lo})
    assert out.weights["QQQ"].abs().sum() == 0


def test_rsi2_wilder_values():
    s = pd.DataFrame({"x": [10.0, 11, 12, 11, 10, 9, 8]})
    r = mi.rsi(s, 2)["x"]
    assert r.iloc[2] == pytest.approx(100.0)     # only gains so far
    # by hand: up/dn after day 3: up = 0.5*1 + 0.5*0 = 0.5 (seed ewm), dn = 0.5
    d = s["x"].diff()
    up = d.clip(lower=0).ewm(alpha=0.5, adjust=False, min_periods=2).mean()
    dn = (-d).clip(lower=0).ewm(alpha=0.5, adjust=False, min_periods=2).mean()
    assert r.iloc[6] == pytest.approx(100 - 100 / (1 + up.iloc[6] / dn.iloc[6]))
    assert r.iloc[6] < 10 < r.iloc[5]


def test_rsi2_rule_needs_uptrend_and_exits_above_5_day_average():
    up = list(100 * np.exp(np.arange(250) * 0.002))        # long uptrend, above the 200-day
    last = up[-1]
    tail = [last * 0.985, last * 0.970, last * 0.968, last * 0.966,   # falls: RSI(2) < 10
            last * 1.000, last * 1.010, last * 1.012, last * 1.014, last * 1.016, last * 1.018]
    px = up + tail
    c = pd.DataFrame({"SPY": px}, index=pd.bdate_range("2015-01-01", periods=len(px)))
    out = mi.run(c, {"variant": "rsi2", "universe": ["SPY"]})
    w = out.weights["SPY"]
    r2 = mi.rsi(c, 2)["SPY"]
    sma5 = c["SPY"].rolling(5).mean()
    entry = c.index[251]
    assert r2.loc[entry] < 10 and w.loc[:c.index[250]].eq(0).all()
    assert w.loc[entry] == pytest.approx(1.0)               # one ETF: slot 1
    first_exit = next(d for d in c.index[252:] if c.at[d, "SPY"] > sma5.at[d])
    assert w.loc[entry:first_exit].iloc[:-1].eq(1.0).all()
    assert w.loc[first_exit] == 0
    # same drop below the 200-day average: no trade
    down = pd.DataFrame({"SPY": 100 * np.exp(-np.arange(len(px)) * 0.002)}, index=c.index)
    down.iloc[-3:] *= 0.97
    assert mi.run(down, {"variant": "rsi2", "universe": ["SPY"]}).weights.abs().sum().sum() == 0


def test_ret5_long_short_sign():
    c = pd.DataFrame({"SPY": [100, 101, 102, 103, 104, 105, 104, 103, 102, 101, 100.0]},
                     index=pd.bdate_range("2015-01-01", periods=11))
    w = mi.run(c, {"variant": "ret5_ls", "universe": ["SPY"]}).weights["SPY"]
    assert w.iloc[5] == -1.0 and w.iloc[10] == 1.0 and w.iloc[:5].eq(0).all()


def test_vix_scaling_is_capped_and_gross_at_most_one():
    c, hi, lo = bars(400)
    hi[:], lo[:] = c * 1.01, c * 0.999         # IBS ~ 0.09 every day: always long
    vix = pd.Series(15.0, index=c.index)
    vix.iloc[300:] = 60.0                       # 4x its median: capped at 2
    px = c.assign(**{"^VIX": vix})
    out = mi.run(px, {"variant": "ibs_vix"}, ohlc={"high": hi, "low": lo})
    g = out.weights[ETFS].abs().sum(axis=1)
    assert g.max() <= 1.0 + 1e-12
    assert g.iloc[250] == pytest.approx(1.0)    # scale 1, four slots of 0.25
    assert g.iloc[310] == pytest.approx(1.0)    # 4 x 0.25 x 2 = 2, cut to the gross cap
    s = mi.vix_scale(vix, 252, 2.0)
    assert s.max() == pytest.approx(2.0)
    one = mi.run(px[["SPY", "^VIX"]], {"variant": "ibs_vix", "universe": ["SPY", "QQQ", "IWM",
                                                                           "DIA"]},
                 ohlc={"high": hi, "low": lo})
    assert one.weights["SPY"].iloc[310] == pytest.approx(0.5)   # slot 0.25 x capped 2


@pytest.mark.parametrize("variant", ["ibs", "rsi2", "ret5_ls", "ibs_vix"])
def test_index_no_lookahead(variant):
    c, hi, lo = bars(400, seed=3)
    rng = np.random.default_rng(9)
    vix = pd.Series(np.exp(rng.normal(3, 0.3, len(c))), index=c.index)
    px = c.assign(**{"^VIX": vix})
    full = mi.run(px, {"variant": variant}, ohlc={"high": hi, "low": lo}).weights
    t = 330
    px2, hi2, lo2 = px.copy(), hi.copy(), lo.copy()
    px2.iloc[t + 1:] *= rng.uniform(0.5, 1.5, px2.iloc[t + 1:].shape)
    hi2.iloc[t + 1:] = px2[ETFS].iloc[t + 1:] * 1.02
    lo2.iloc[t + 1:] = px2[ETFS].iloc[t + 1:] * 0.97
    alt = mi.run(px2, {"variant": variant}, ohlc={"high": hi2, "low": lo2}).weights
    pd.testing.assert_frame_equal(full.iloc[:t + 1], alt.iloc[:t + 1])
    cut = mi.run(px.iloc[:t + 1], {"variant": variant},
                 ohlc={"high": hi.iloc[:t + 1], "low": lo.iloc[:t + 1]}).weights
    pd.testing.assert_frame_equal(full.iloc[:t + 1], cut)


def test_index_close_only_fallback():
    c, _, _ = bars(300)
    out = mi.run(c, {"variant": "ibs"})
    assert out.weights.abs().sum().sum() == 0
    assert "needs OHLC" in out.extras["note"]
    out = mi.run(c[["SPY", "QQQ"]], {"variant": "rsi2"})     # two of four ETFs present
    assert np.isfinite(out.weights.to_numpy()).all()
    assert out.weights.abs().sum(axis=1).max() <= 0.5 + 1e-12
    assert set(mi.tickers({"variant": "ibs_vix"})) == {*ETFS, "^VIX"}
    assert mi.rules({"variant": "ibs"}) and mi.SUMMARY and mi.REFERENCES


# ------------------------------------------------------------- B: residual reversal
def hand_prep(sig: np.ndarray, beta: float = 1.0) -> dict:
    """A ``prepare`` result with a given signal, flat prices and no gaps."""
    T, N = sig.shape
    return {"index": pd.bdate_range("2015-01-01", periods=T), "cols": [f"S{j}" for j in
                                                                      range(N)],
            "close": np.ones((T, N)), "signal": sig, "raw5": -sig, "gap": np.zeros((T, N), bool),
            "choice": np.zeros((T, N), int), "sectors": ["XLK"], "beta": np.full((T, N), beta),
            "has_open": True}


BP = {"min_names": 10, "tranches": 5, "decile": 0.1, "keep_quantile": 0.2}


def base_signal(T=30, N=20):
    """Constant cross-section 0..N-1: names 0-1 are the bottom decile, 18-19 the top."""
    return np.tile(np.arange(N, dtype=float), (T, 1))


def test_tranches_overlap_and_hold_five_days():
    sig = base_signal()
    res = rr.build(hand_prep(sig), BP)
    W = res["W"]
    # tranche i % 5 forms on day i: after five days all five tranches hold the same book
    assert W[0, 0] == pytest.approx(0.5 / 5 / 2)
    assert W[4, 0] == pytest.approx(0.5 / 2)          # 5 tranches x 0.05
    assert W[10, 19] == pytest.approx(-0.5 / 2)
    assert np.allclose(W[4:].sum(axis=1), 0)          # dollar neutral
    assert np.allclose(np.abs(W[4:]).sum(axis=1), 1)  # gross 1
    assert np.all(W[:, 2:18] == 0)


def test_single_day_signal_is_held_for_one_tranche_cycle():
    T, N = 30, 20
    sig = base_signal(T, N)
    sig[:, 5] = 10.0                                   # name 5 in the middle
    sig[10, 5] = -1.0                                  # bottom decile on day 10 only
    W = rr.build(hand_prep(sig), BP)["W"]
    # tranche 0 on day 10: names 5 and 0 enter from the decile, name 1 (held since day 5,
    # now rank 3 of 20) stays through the band: three longs
    held = W[:, 5]
    assert np.all(held[:10] == 0)
    assert held[10:15] == pytest.approx([0.5 / 5 / 3] * 5)
    assert held[15] == 0                               # tranche re-formed, no longer extreme


def test_buy_hold_band_keeps_name_in_extreme_quintile():
    T, N = 30, 20
    sig = base_signal(T, N)
    sig[:, 5] = 10.0
    sig[10, 5] = -1.0                                  # enters on day 10 (tranche 0)
    sig[15, 5] = 2.5                                   # day 15: rank 4 of 20 = quintile, not decile
    W = rr.build(hand_prep(sig), BP)["W"]
    assert W[15, 5] > 0                                # kept by the band
    sig2 = sig.copy()
    sig2[10, 5] = 2.5                                  # never in the decile: never bought
    assert rr.build(hand_prep(sig2), BP)["W"][:, 5].sum() == 0


def test_gap_excludes_new_entries_only():
    T, N = 30, 20
    sig = base_signal(T, N)
    sig[:, 5] = 10.0
    sig[10:12, 5] = -1.0
    prep = hand_prep(sig)
    prep["gap"][10, 5] = True                         # news-like gap on day 10
    W = rr.build(prep, BP)["W"]
    assert W[10, 5] == 0                               # excluded on day 10
    W2 = rr.build(prep, {**BP, "gap_screen": False})["W"]
    assert W2[10, 5] > 0
    prep2 = hand_prep(sig)
    prep2["gap"][11, 5] = True                         # gap after entry: position kept
    assert rr.build(prep2, BP)["W"][11, 5] > 0


def test_b3_hedges_long_book_with_spy_times_beta():
    sig = base_signal()
    res = rr.build(hand_prep(sig, beta=1.5), {**BP, "variant": "b3"},
                   market_close=np.full(30, 400.0))
    W, Wm = res["W"], res["Wm"]
    assert np.all(W[4:] >= 0) and W[4:].sum(axis=1) == pytest.approx(np.full(26, 0.5))
    assert Wm[4:] == pytest.approx(np.full(26, -0.75))   # -1.5 x 0.5


def test_b2_vix_scaling_capped():
    T = 300
    sig = base_signal(T)
    vix = np.full(T, 15.0)
    vix[280:] = 90.0
    W = rr.build(hand_prep(sig), {**BP, "variant": "b2"}, vix=vix)["W"]
    assert np.abs(W[270]).sum() == pytest.approx(1.0)
    assert np.abs(W[290]).sum() == pytest.approx(2.0)   # capped at 2 x gross


def stock_universe(T=420, N=30, seed=1, drop_at=None, gap=False):
    """Market, two sector ETFs and N stocks (half per sector) with opens; optional
    idiosyncratic 15% fall of stock S0 over the 5 days to ``drop_at`` (or, with ``gap``, on
    that day alone, all of it overnight)."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2014-01-01", periods=T)
    m = rng.normal(0.0003, 0.01, T)
    s1, s2 = rng.normal(0, 0.006, T), rng.normal(0, 0.006, T)
    rets = {"SPY": m, "XLK": m + s1, "XLF": m + s2}
    for j in range(N):
        rets[f"S{j}"] = m + (s1 if j % 2 else s2) + rng.normal(0, 0.01, T)
    r = pd.DataFrame(rets, index=idx)
    if drop_at is not None and not gap:
        r.iloc[drop_at - 4:drop_at + 1, r.columns.get_loc("S0")] -= 0.03
    if drop_at is not None and gap:                    # the same fall as one overnight gap
        r.iloc[drop_at, r.columns.get_loc("S0")] -= 0.15
    close = 100 * (1 + r).cumprod()
    open_ = close.shift(1)
    if gap and drop_at is not None:
        open_.iloc[drop_at, open_.columns.get_loc("S0")] = close.iloc[drop_at]["S0"]
    return close, open_


def test_large_negative_residual_without_gap_is_bought():
    d = 400
    close, open_ = stock_universe(drop_at=d)
    p = {"universe": [f"S{j}" for j in range(30)], "sector_etfs": ["XLK", "XLF"]}

    def long_entries(out):
        """Days on which a tranche opened a long S0 position (closed and open trades)."""
        tr = out.extras["all_trades"]
        return {e for j, e, _x, side, _r in tr if j == 0 and side == 1}

    out = rr.run(close, p, panel={"open": open_}, detail=True)
    assert out.weights["S0"].iloc[d] > out.weights["S0"].iloc[d - 1]
    assert d in long_entries(out)
    close, open_ = stock_universe(drop_at=d, gap=True)
    out = rr.run(close, p, panel={"open": open_}, detail=True)
    assert out.extras["prep"]["gap"][d, 0]
    assert not long_entries(out) & set(range(d, d + 6))   # no new entry for six days


def test_residual_no_lookahead_incl_sector_choice_window_and_membership():
    close, open_ = stock_universe(T=480, seed=4)
    cols = [f"S{j}" for j in range(30)]
    rng = np.random.default_rng(5)
    elig = pd.DataFrame(rng.random((len(close), 30)) > 0.1, index=close.index, columns=cols)
    p = {"universe": cols, "sector_etfs": ["XLK", "XLF"], "min_names": 10}
    for variant in ("b1", "b3", "b4"):
        pv = {**p, "variant": variant}
        full = rr.run(close, pv, universe=elig, panel={"open": open_}).weights
        me = np.nonzero(rr.month_end_rows(close.index))[0]
        for t in (int(me[-3]), int(me[-3]) + 7):         # a month end and mid-month
            c2, o2, e2 = close.copy(), open_.copy(), elig.copy()
            c2.iloc[t + 1:] *= rng.uniform(0.6, 1.4, c2.iloc[t + 1:].shape)
            o2.iloc[t + 1:] *= rng.uniform(0.6, 1.4, o2.iloc[t + 1:].shape)
            e2.iloc[t + 1:] = ~e2.iloc[t + 1:]
            alt = rr.run(c2, pv, universe=e2, panel={"open": o2}).weights
            pd.testing.assert_frame_equal(full.iloc[:t + 1], alt.iloc[:t + 1])
            cut = rr.run(close.iloc[:t + 1], pv, universe=elig.iloc[:t + 1],
                         panel={"open": open_.iloc[:t + 1]}).weights
            pd.testing.assert_frame_equal(full.iloc[:t + 1], cut)


def test_sector_choice_picks_the_fitting_etf_from_past_data():
    close, _ = stock_universe(T=420)
    prep = rr.prepare(close[[f"S{j}" for j in range(30)]], close[["SPY", "XLK", "XLF"]],
                      {"sector_etfs": ["XLK", "XLF"]})
    t = 419
    secs = prep["sectors"]
    assert secs[prep["choice"][t, 1]] == "XLK" and secs[prep["choice"][t, 0]] == "XLF"
    assert (prep["choice"][:252] == -1).all()         # no full 252-day window yet


def test_residual_fallback_on_tiny_close_only_universe():
    px = synthetic_panel([f"T{j}" for j in range(12)] + ["SPY"], "2020-01-01")["close"]
    out = rr.run(px, {"universe": [f"T{j}" for j in range(12)], "min_names": 10})
    assert np.isfinite(out.weights.to_numpy()).all()
    assert "no sector ETFs" in out.extras["note"] and "gap screen off" in out.extras["note"]
    bt = run_backtest(px, out.weights, 5)
    assert np.isfinite(bt.returns).all() and out.extras["n_trades"] > 0
    assert rr.run(px[["T0", "T1"]], {"universe": ["T0", "T1"]}).weights.abs().sum().sum() == 0
    assert rr.rules({}) and rr.SUMMARY and rr.REFERENCES
    assert "XLK" in rr.tickers({"universe": ["AAPL"]})

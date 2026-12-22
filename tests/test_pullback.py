"""Momentum pullback (trend_pullback family): constructed paths, look-ahead, point in time."""

import numpy as np
import pandas as pd
import pytest

from quantdesk.backtest import run_backtest
from quantdesk.data import synthetic_prices
from quantdesk.strategies import pullback as pb

BASE = {"top_pct": 1.0, "score": "mom_6", "trigger": "reclaim_ema10", "lag": 0, "slots": 1,
        "fail_days": 5, "max_hold": 120, "trend_filter": "sma200", "min_history": 260,
        "shock_filter": True, "spike_guard": False, "idle_asset": None}


def path(segments, start=100.0, zig=0.012, seed=0):
    """Close path from (days, daily drift) segments plus an alternating +/- ``zig`` wiggle,
    so the close-based ATR is realistic (about ``zig`` x price)."""
    r = np.concatenate([np.full(n, mu) for n, mu in segments])
    wiggle = zig * np.where(np.arange(len(r)) % 2 == 0, 1.0, -1.0)
    return start * np.exp(np.cumsum(r + wiggle))


def frame(**cols):
    n = len(next(iter(cols.values())))
    idx = pd.bdate_range("2015-01-01", periods=n)
    return pd.DataFrame(cols, index=idx)


UP, PULL, TURN = (300, 0.003), (6, -0.012), (12, 0.006)


def trades(px, params, universe=None):
    out = pb.run(px, {**BASE, **params, "universe": list(px.columns)}, universe=universe,
                 detail=True)
    return out, out.extras["all_trades"]


def test_pullback_bought_on_trigger_and_sold_by_trailing_exit():
    c = path([UP, PULL, TURN, (15, -0.008)])
    px = frame(X=c)
    out, tr = trades(px, {})
    assert len(tr) >= 1
    t0 = tr[0]
    entry = px.index.get_loc(pd.Timestamp(t0["entry"]))
    low = 300 + 6 - 1                                   # last day of the pullback
    assert low < entry <= low + 10                      # bought after the low, on the turn
    assert out.weights["X"].iloc[entry] == pytest.approx(1.0)
    assert out.weights["X"].iloc[:entry].abs().sum() == 0
    assert t0["reason"] == "trail" and t0["exit"] is not None
    assert t0["ret"] > 0


def test_pullback_with_heavy_volume_crash_day_is_rejected():
    c = path([UP, (3, -0.006), (1, -0.08), (2, -0.006), TURN, (10, 0.0)])
    px = frame(X=c)
    vol = pd.DataFrame(1e6, index=px.index, columns=["X"])
    vol.iloc[303] = 6e6                                 # the crash day on 6x volume
    uni = pb.Universe(eligible=pd.DataFrame(True, index=px.index, columns=["X"]), volume=vol)
    _, on = trades(px, {"shock_filter": True}, uni)
    _, off = trades(px, {"shock_filter": False}, uni)
    entries_on = [t for t in on if t["entry"] > str(px.index[303].date())]
    entries_off = [t for t in off if t["entry"] > str(px.index[303].date())]
    assert not entries_on and entries_off
    # the same fall on ordinary volume is not news-like: allowed
    quiet = vol.copy()
    quiet.iloc[303] = 1e6
    _, q = trades(px, {"shock_filter": True}, pb.Universe(eligible=uni.eligible, volume=quiet))
    assert [t for t in q if t["entry"] > str(px.index[303].date())]


def test_winner_that_keeps_rising_is_sold_by_the_time_backstop():
    # wiggles until the low, then a smooth rise that never closes below the 10-day EMA
    c = np.r_[path([UP, PULL]), path([(80, 0.006)], start=path([UP, PULL])[-1], zig=0.0)]
    px = frame(X=c)
    _, tr = trades(px, {"max_hold": 15, "trigger": "breakout", "breakout_days": 3})
    assert tr and tr[0]["reason"] == "time" and tr[0]["days"] == 15


def test_trade_that_does_not_work_is_cut_after_fail_days():
    c = path([UP, PULL, (2, 0.006), (30, -0.0005)])     # turns, then goes nowhere
    px = frame(X=c)
    _, tr = trades(px, {"fail_days": 3, "stop": "low", "trigger": "breakout",
                        "breakout_days": 2})
    assert tr and tr[0]["reason"] == "failed" and tr[0]["days"] == 3


def test_too_deep_pullback_is_rejected():
    c = path([UP, (12, -0.03), TURN, (10, 0.0)])         # about -30 %: far beyond 8 ATR
    px = frame(X=c)
    out, tr = trades(px, {"depth_max": 8.0})
    assert not [t for t in tr if t["entry"] > str(px.index[300].date())]
    c2 = path([UP, (12, -0.03)])
    out2, _ = trades(frame(X=c2), {})
    assert out2.extras["assets"][0]["status"] in ("broken", "no_trend")


def test_slot_goes_to_the_higher_ranked_signal():
    a = path([UP, PULL, TURN, (10, -0.01)])
    b = a * np.exp(np.linspace(0, -0.25, len(a)))       # same wiggles, weaker trend
    px = frame(A=a, B=b)
    out, tr = trades(px, {"slots": 1, "top_pct": 1.0, "trend_filter": "none"})
    first = tr[0]
    same_day = [t for t in tr if t["entry"] == first["entry"]]
    assert first["ticker"] == "A" and len(same_day) == 1


def test_n_trades_counts_round_trips_and_holding_is_capped():
    px = synthetic_prices(list("ABCDEFGH"), start="2012-01-01", end="2019-12-31")
    p = {**BASE, "universe": list(px.columns), "top_pct": 0.5, "slots": 3, "max_hold": 20,
         "trend_filter": "none", "trigger": "breakout"}
    out = pb.run(px, p, detail=True)
    tr = out.extras["all_trades"]
    assert out.extras["n_trades"] == len(tr) == out.extras["stats"]["trades"] > 5
    assert max(t["days"] for t in tr) <= 20
    held = (out.weights > 0).astype(int)
    starts = ((held == 1) & (held.shift(1, fill_value=0) == 0)).to_numpy().sum()
    assert starts == len(tr)                            # one opening per round trip
    assert out.weights.sum(axis=1).max() <= 1 + 1e-9


@pytest.mark.parametrize("lag", [0, 1])
def test_no_lookahead_including_point_in_time_universe(lag):
    px = synthetic_prices(list("ABCDEF") + ["SPY"], start="2012-01-01", end="2018-12-31")
    stocks = list("ABCDEF")
    elig = pd.DataFrame(True, index=px.index, columns=stocks)
    join = px.index[700]
    elig.loc[:join, "C"] = False                        # C joins the index later
    vol = pd.DataFrame(1e6, index=px.index, columns=stocks)
    uni = pb.Universe(eligible=elig, volume=vol)
    p = {**BASE, "top_pct": 0.5, "slots": 3, "trend_filter": "none", "trigger": "breakout",
         "lag": lag, "idle_asset": "SPY", "regime": "sma50"}
    base = pb.run(px, p, universe=uni).weights
    assert base["C"].loc[:join].abs().sum() == 0        # not tradable before it is a member
    assert base[stocks].abs().sum().sum() > 0
    cut = px.index[1000]
    bumped = px.copy()
    bumped.loc[cut:] *= np.linspace(0.6, 1.7, len(bumped.loc[cut:]))[:, None]
    v2 = vol.copy()
    v2.loc[cut:] *= 9
    alt = pb.run(bumped, p, universe=pb.Universe(eligible=elig, volume=v2)).weights
    before = px.index[px.index < cut]
    pd.testing.assert_frame_equal(base.loc[before], alt.loc[before])


def test_idle_asset_holds_unused_capital_and_backtest_runs():
    px = synthetic_prices(list("ABCDEF") + ["SPY"], start="2012-01-01", end="2017-12-31")
    p = {**BASE, "universe": list("ABCDEF"), "top_pct": 0.5, "slots": 4,
         "trend_filter": "none", "trigger": "breakout", "idle_asset": "SPY"}
    w = pb.run(px, p).weights
    assert w.sum(axis=1).iloc[300:].round(9).eq(1.0).all()
    assert "SPY" in pb.tickers(p)
    assert run_backtest(px, w, 5).returns.notna().all()


def test_interface_on_small_list():
    px = synthetic_prices(["AAA", "BBB", "CCC", "SPY"], start="2014-01-01", end="2017-12-31")
    p = {"universe": ["AAA", "BBB", "CCC"], "top_pct": 0.7}
    out = pb.run(px, p)
    assert {"kind", "assets", "trades", "stats", "n_trades"} <= set(out.extras)
    assert out.extras["kind"] == "pullback"
    assert all(a["status"] in ("in", "triggered", "armed", "extended", "broken", "no_trend")
               for a in out.extras["assets"])
    assert len(pb.rules(p)) >= 6 and pb.SUMMARY and len(pb.REFERENCES) >= 8


def test_a_dividend_paid_later_does_not_change_eligibility(tmp_path, monkeypatch):
    """The liquidity floor must use the dollars traded at the time: the back-adjusted close of an
    old day shrinks with every later dividend (30 x 200,000 = 6M would read as 5.4M)."""
    from quantdesk import store

    days = pd.bdate_range("2019-01-02", periods=200)
    pay = days[150]

    def eligible(root, dividend):
        raw = pd.Series(30.0, days)
        adj = raw.where(days >= pay, raw * 0.9) if dividend else raw
        for t in ("AAA", "SPY"):
            store.write_daily(t, pd.DataFrame(
                {"open": adj, "high": adj, "low": adj, "close": adj, "volume": 2e5,
                 "close_raw": raw}, index=days), store=root)
        (root / "meta").mkdir(exist_ok=True)
        pd.DataFrame({"ticker": ["AAA"], "start": "2019-01-02", "end": ""}).to_csv(
            root / "meta" / "sp500_membership.csv", index=False)
        p = {"min_price": 5, "min_dollar_volume": 5.5e6, "idle_asset": None}
        return pb.research_data(p, "local", "2019-01-01", store=root)[1].eligible["AAA"]

    plain, paid = eligible(tmp_path / "a", False), eligible(tmp_path / "b", True)
    assert plain.iloc[30:].all() and not plain.iloc[:19].any()        # 20 days of history first
    pd.testing.assert_series_equal(plain, paid)
    monkeypatch.setattr(store, "dollar_volume", lambda c, r, v: c * v)     # the former rule
    assert not eligible(tmp_path / "c", True).loc[:days[149]].any()

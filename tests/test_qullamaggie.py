"""Qullamaggie family: constructed fill cases, sizing, guards, look-ahead, close-only fallback.

Fast, no network, no local store.
"""

import numpy as np
import pandas as pd
import pytest

from quantdesk.data import synthetic_panel
from quantdesk.strategies import qullamaggie as qm

LOOSE = {"min_price": 0, "min_dollar_volume": 0, "min_history": 5, "adr_len": 5,
         "dv_window": 5, "guards": False, "cost_mult": 0.0, "min_stop_adr": 0.0,
         "max_positions": 10, "risk_pct": 0.01, "pos_cap": 1.0, "max_gross": 1.0,
         "partial": False, "trail_ma": 10}


def make_panel(bars: dict[str, list[tuple]], vol=1e6, start="2020-01-01") -> qm.Panel:
    """bars: ticker -> list of (open, high, low, close)."""
    n = len(next(iter(bars.values())))
    idx = pd.bdate_range(start, periods=n)
    fr = {f: pd.DataFrame({t: [b[i] for b in v] for t, v in bars.items()}, index=idx)
          for i, f in enumerate(("open", "high", "low", "close"))}
    fr["close_raw"] = fr["close"].copy()
    fr["volume"] = pd.DataFrame(vol, index=idx, columns=list(bars))
    return qm.Panel.from_frames(fr)


FLAT = (100.0, 101.0, 99.0, 100.0)


def sim(bars, orders, **over):
    """Run the simulator with orders injected at given signal days."""
    panel = make_panel(bars)
    p = qm._p({**LOOSE, **over})
    B = qm.base_features(panel, p)
    ev = {}
    for t, od in orders:
        ev.setdefault(t, []).append({"j": 0, "kind": "BO", "side": 1, "mode": "stop",
                                     "prio": 1.0, "adr": 0.05, **od})
    out = qm.simulate(panel, p, {"ev": ev, "B": B, "mk": np.ones(len(panel.index), bool)})
    qm.clear_cache()
    return out, panel


def one(out):
    tr = out["trades"] + out["open"]
    assert len(tr) == 1
    return tr[0]


BUY = {"trig": 101.0, "stop_ref": 99.0}


def test_gap_above_trigger_fills_at_the_open():
    bars = {"X": [FLAT] * 10 + [(103, 105, 102.5, 104)] + [(104, 105, 103, 104)] * 5}
    out, _ = sim(bars, [(9, BUY)])
    q = one(out)
    assert q["entry"] == 10 and q["px"] == pytest.approx(103)
    assert q["stop0"] == pytest.approx(99)
    assert q["stop"] == pytest.approx(102.5)            # entry day's low from the next day


def test_trigger_and_stop_in_the_same_bar_is_a_loss():
    bars = {"X": [FLAT] * 10 + [(100, 102, 98.5, 101)] + [FLAT] * 3}
    out, _ = sim(bars, [(9, BUY)])
    q = one(out)
    assert q["px"] == pytest.approx(101) and q["exit"] == 10 and q["reason"] == "stop"
    assert q["exit_px"] == pytest.approx(99)
    assert out["stats"]["stopped_entry_day"] == 1


def test_oracle_stop_is_not_checked_on_the_entry_day():
    bars = {"X": [FLAT] * 10 + [(100, 102, 98.5, 101)] + [(101, 102, 100, 101)] * 3}
    out, _ = sim(bars, [(9, BUY)], entry_stop="oracle")
    q = one(out)
    assert q["stop0"] == pytest.approx(98.5) and q.get("reason") != "stop"


def test_gap_through_stop_fills_at_the_open():
    bars = {"X": [FLAT] * 10 + [(100.5, 102, 100, 101.5), (97, 98, 96, 97)] + [FLAT] * 2}
    out, _ = sim(bars, [(9, BUY)])
    q = one(out)
    assert q["stop"] == pytest.approx(100)              # raised to the entry day's low
    assert q["exit"] == 11 and q["exit_px"] == pytest.approx(97) and q["reason"] == "stop"


def test_no_trigger_no_trade():
    bars = {"X": [FLAT] * 15}
    out, _ = sim(bars, [(9, {"trig": 101.5, "stop_ref": 99.0})])
    assert not out["trades"] and not out["open"]


def test_stop_wider_than_one_adr_is_skipped():
    bars = {"X": [FLAT] * 10 + [(101, 104, 100.5, 103)] * 3}
    out, _ = sim(bars, [(9, {**BUY, "adr": 0.01})])      # 2% stop > 1% ADR
    assert not out["trades"] and not out["open"]
    assert out["stats"]["skipped_wide"] == 1


def test_open_gapping_far_above_trigger_cancels_the_order():
    bars = {"X": [FLAT] * 10 + [(110, 112, 109, 111)] * 3}
    out, _ = sim(bars, [(9, BUY)])                       # stop 10% away > 5% ADR
    assert not out["trades"] and not out["open"]
    assert out["stats"]["cancelled_gap"] == 1


def test_partial_sale_and_break_even_stop():
    up = [(101, 103, 100.5, 102.5), (102.5, 104, 102, 103.5), (103.5, 105, 103, 104.5),
          (104.5, 106, 104, 105.5)]
    down = [(103, 103.5, 100.5, 101), (100, 100.5, 99.5, 100)]
    bars = {"X": [FLAT] * 10 + up + down + [FLAT] * 2}
    out, _ = sim(bars, [(9, BUY)], partial=True, partial_days=3, partial_frac=1 / 3,
                 trail_ma=50)
    q = one(out)
    assert q["partial"] and q["px"] == pytest.approx(101)
    assert q["stop"] == pytest.approx(101)               # break-even after the partial
    assert q["exit"] == 14 and q["exit_px"] == pytest.approx(101)   # stopped at break-even
    # P&L: a third sold at 105.5 (close of day 13, three days after the entry), the rest at 101
    assert q["pnl"] == pytest.approx(q["shares0"] / 3 * 4.5)


def test_trail_exit_on_close_below_average_next_open():
    rise = [(100 + 2 * i, 101.5 + 2 * i, 99.5 + 2 * i, 101 + 2 * i) for i in range(1, 8)]
    bars = {"X": [FLAT] * 10 + rise + [(113, 113.5, 104, 105), (104, 106, 103, 105)]}
    out, _ = sim(bars, [(9, {"trig": 101.0, "stop_ref": 99.0})], trail_ma=3)
    q = one(out)
    assert q["reason"] == "trail" and q["exit"] == 18
    assert q["exit_px"] == pytest.approx(104)            # next day's open


def test_risk_sizing_and_caps():
    bars = {"X": [FLAT] * 10 + [(101, 103, 100.5, 102)] * 3}
    out, _ = sim(bars, [(9, BUY)], risk_pct=0.005, pos_cap=1.0)
    q = one(out)
    # risk 0.5% of equity to a stop 2/101 away -> notional 0.005 / (2 / 101)
    assert q["w0"] == pytest.approx(0.005 / (2 / 101))
    out, _ = sim(bars, [(9, BUY)], risk_pct=0.01, pos_cap=0.2)
    assert one(out)["w0"] == pytest.approx(0.2)
    # two signals, one slot: the higher priority one is taken
    bars2 = {"X": bars["X"], "Y": bars["X"]}
    panel = make_panel(bars2)
    p = qm._p({**LOOSE, "max_positions": 1})
    B = qm.base_features(panel, p)
    ev = {9: [{"j": 0, "kind": "BO", "side": 1, "mode": "stop", "prio": 0.5, "adr": 0.05, **BUY},
              {"j": 1, "kind": "BO", "side": 1, "mode": "stop", "prio": 0.9, "adr": 0.05,
               **BUY}]}
    out = qm.simulate(panel, p, {"ev": ev, "B": B, "mk": np.ones(len(panel.index), bool)})
    assert [q["j"] for q in out["open"] + out["trades"]] == [1]
    assert out["stats"]["no_capacity"] == 1
    qm.clear_cache()


def test_costs_reduce_pnl_and_scale_with_the_multiplier():
    bars = {"X": [FLAT] * 10 + [(101, 103, 100.5, 102)] * 3}
    pn = [one(sim(bars, [(9, BUY)], cost_mult=m)[0])["pnl"] for m in (0.0, 1.0, 2.0)]
    assert pn[0] > pn[1] > pn[2]
    assert pn[0] - pn[2] == pytest.approx(2 * (pn[0] - pn[1]))
    c = qm.DEFAULTS["costs"]
    assert qm.half_spread(5.0, 1e9, c) == pytest.approx(0.001)          # half a cent at $5
    assert qm.half_spread(100.0, 1e7, c) == pytest.approx(0.001)        # 10 bp at $10M
    assert qm.half_spread(100.0, 1e9, c) == pytest.approx(0.0001)


def test_short_fills_target_and_borrow():
    bars = {"X": [FLAT] * 10 + [(100, 100.5, 98.5, 99), (95, 96, 94, 95)] + [FLAT] * 2}
    od = {"kind": "PS", "side": -1, "mode": "stop", "trig": 99.0, "stop_ref": 101.0,
          "adr": 0.05}
    out, _ = sim(bars, [(9, od)], ps_target=5, mode="parabolic_short")
    q = one(out)
    assert q["px"] == pytest.approx(99) and q["side"] == -1
    assert q["stop"] == pytest.approx(100.5)            # entry day's high
    assert q["reason"] == "target" and q["exit_px"] == pytest.approx(95)   # gap below the MA
    pnl0 = q["pnl"]
    out, _ = sim(bars, [(9, od)], ps_target=5, mode="parabolic_short", cost_mult=1.0)
    assert one(out)["pnl"] < pnl0                       # spread, slippage and borrow


def test_bad_print_guard_locks_the_ticker():
    n = 40
    rows = [FLAT] * n
    rows[20] = (180, 182, 178, 180)                     # +80% on normal volume, no reversal
    rows[21:] = [(180, 182, 178, 180)] * (n - 21)
    panel = make_panel({"X": rows})
    p = qm._p({**LOOSE, "guards": True, "guard_days": 10})
    B = qm.base_features(panel, p)
    assert B["guard"][20, 0] and B["guard"][29, 0] and not B["guard"][30, 0]
    assert not B["elig"][25, 0] and B["elig_noguard"][25, 0]
    qm.clear_cache()


def _random_panel(n_tickers=30, n=400, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2018-01-01", periods=n)
    r = rng.normal(0.002, 0.04, (n, n_tickers)) + rng.standard_t(3, (n, n_tickers)) * 0.01
    c = 20 * np.exp(np.cumsum(r, axis=0))
    o = c * np.exp(rng.normal(0, 0.01, c.shape))
    o[1:] = c[:-1] * np.exp(rng.normal(0.002, 0.03, (n - 1, n_tickers)))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.03, c.shape)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.03, c.shape)))
    v = rng.uniform(1e5, 1e6, c.shape) * (1 + 20 * (o / np.vstack([c[:1], c[:-1]]) > 1.08))
    cols = [f"S{i}" for i in range(n_tickers)]
    fr = {k: pd.DataFrame(a, index=idx, columns=cols)
          for k, a in (("open", o), ("high", h), ("low", lo), ("close", c), ("volume", v))}
    fr["close_raw"] = fr["close"]
    return fr


SEARCH = {"min_price": 1, "min_dollar_volume": 1e5, "top_pct": 0.3, "adr_min": 2,
          "base_min": 3, "base_max": 10, "base_depth_adr": 6, "near_adr": 2,
          "prior_move": 0.0, "prior_window": 20, "min_history": 60, "guards": True,
          "max_positions": 5, "ep_vol_mult": 2.0, "ep_gap": 0.05}


@pytest.mark.parametrize("mode", ["breakout", "ep", "parabolic_short"])
def test_no_look_ahead_including_universe_and_ranking(mode):
    fr = _random_panel()
    p = {**SEARCH, "mode": mode, "ps_move_small": 0.3, "ps_move_large": 0.3, "ps_up_days": 2}
    a = qm.run(fr, p, detail=True)
    assert a.extras["n_trades"] > 0
    t0 = 250
    fr2 = {k: v.copy() for k, v in fr.items()}
    rng = np.random.default_rng(9)
    for k in ("open", "high", "low", "close"):
        fr2[k].iloc[t0 + 1:] *= np.exp(rng.normal(0, 0.2, fr2[k].iloc[t0 + 1:].shape))
    fr2["close_raw"] = fr2["close"].copy()     # no split: raw and adjusted close move together
    fr2["volume"].iloc[t0 + 1:] *= 5
    qm.clear_cache()
    b = qm.run(fr2, p, detail=True)
    pd.testing.assert_series_equal(a.returns.iloc[:t0 + 1], b.returns.iloc[:t0 + 1])
    ta = [r for r in a.extras["all_trades"] if r["entry"] <= str(a.returns.index[t0].date())]
    tb = [r for r in b.extras["all_trades"] if r["entry"] <= str(a.returns.index[t0].date())]
    assert [(r["ticker"], r["entry"]) for r in ta] == [(r["ticker"], r["entry"]) for r in tb]
    # features at or before t0: eligibility and momentum ranks
    pa, pb = qm.Panel.from_frames(fr), qm.Panel.from_frames(fr2)
    pp = qm._p(p)
    Ba, Bb = qm.base_features(pa, pp), qm.base_features(pb, pp)
    assert (Ba["elig"][:t0 + 1] == Bb["elig"][:t0 + 1]).all()
    ra = qm.momentum_ranks(pa, Ba, pp["mom_windows"])[:t0 + 1]
    rb = qm.momentum_ranks(pb, Bb, pp["mom_windows"])[:t0 + 1]
    np.testing.assert_array_equal(np.nan_to_num(ra, nan=-1), np.nan_to_num(rb, nan=-1))
    qm.clear_cache()


def test_pivot_base_since_the_high():
    H = np.array([[10, 12, 11, 11.5, 11.2]], dtype=np.float32).T
    L = np.array([[9, 11, 9.5, 10.5, 10.0]], dtype=np.float32).T
    pv = qm.pivot_base(H, L, 4)
    assert pv["pivot"][4, 0] == 12 and pv["age"][4, 0] == 3
    assert pv["low"][4, 0] == pytest.approx(9.5) and pv["low_age"][4, 0] == 2
    assert pv["pivot"][3, 0] == 12 and pv["age"][3, 0] == 2


def test_breakout_signal_needs_old_pivot_and_tight_base():
    # 60 days rising 1%/day (prior move), then a 15-day tight base under 160, then flat
    c = list(100 * 1.01 ** np.arange(60))
    top = c[-1]
    base = [top * (0.97 + 0.02 * (i % 2)) for i in range(15)]
    closes = np.array(c + base)
    rows = [(x * 0.995, x * 1.02, x * 0.98, x) for x in closes]
    rows[60] = (top, top * 1.03, top * 0.99, top * 0.99)  # the pivot, 14 days before the end
    rows[-1] = (top * 0.99, top * 1.01, top * 0.985, top)   # closes near the pivot
    panel = make_panel({"X": rows, "Y": [(10, 10.1, 9.9, 10.0 + 0.001 * i)
                                         for i in range(len(rows))]})
    p = qm._p({**LOOSE, "mom_windows": [21], "top_pct": 0.5, "adr_min": 1,
               "base_min": 10, "base_max": 20, "base_depth_adr": 4, "near_adr": 2,
               "prior_move": 0.3, "prior_window": 40, "ma": 20, "higher_lows": False})
    B = qm.base_features(panel, p)
    S = qm.breakout_signals(panel, B, p)
    t = len(rows) - 1
    assert S["mask"][t, 0] and S["trigger"][t, 0] == pytest.approx(top * 1.03, rel=1e-5)
    assert not S["mask"][t, 1]
    qm.clear_cache()
    p2 = {**p, "base_depth_adr": 0.5}                    # too deep for this ADR multiple
    assert not qm.breakout_signals(panel, qm.base_features(panel, p2), p2)["mask"][t, 0]
    qm.clear_cache()


def test_close_only_input_degrades_to_local_only():
    idx = pd.bdate_range("2020-01-01", periods=50)
    px = pd.DataFrame({"AAPL": np.linspace(100, 110, 50), "SPY": 300.0}, index=idx)
    out = qm.run(px, {"mode": "breakout"})
    assert out.extras["local_only"] and out.extras["n_trades"] == 0
    assert (out.returns == 0).all() and out.returns.index.equals(idx)
    assert qm.rules({"mode": "parabolic_short"}) and qm.rules({"mode": "both"})


def test_runs_on_a_small_synthetic_panel():
    fr = synthetic_panel(["A", "B", "C", "SPY"], "2019-01-01")
    for mode in ("breakout", "ep", "both", "parabolic_short"):
        out = qm.run(fr, {"mode": mode, "universe": ["A", "B", "C"]})
        assert np.isfinite(out.returns).all()
        assert out.weights.abs().sum(axis=1).max() <= 1.0 + 1e-9
        assert "n_trades" in out.extras
    qm.clear_cache()


def test_a_dividend_paid_later_does_not_change_eligibility(monkeypatch):
    """The dollar-volume floor (and the spread model) must use the dollars traded at the time:
    the back-adjusted close of an old day shrinks with every later dividend."""
    from quantdesk import store

    idx = pd.bdate_range("2019-01-02", periods=200)
    pay = 150
    p = qm._p({"min_price": 5, "min_dollar_volume": 5.5e6, "min_history": 60, "guards": False})

    def features(dividend):
        raw = pd.DataFrame({"X": 30.0}, index=idx)
        adj = raw.copy()
        if dividend:
            adj.iloc[:pay] *= 0.9
        fr = {"open": adj, "high": adj * 1.01, "low": adj * 0.99, "close": adj,
              "volume": adj * 0 + 2e5, "close_raw": raw}
        qm.clear_cache()
        return qm.base_features(qm.Panel.from_frames(fr), p)

    plain, paid = features(False), features(True)
    np.testing.assert_array_equal(plain["elig"], paid["elig"])
    np.testing.assert_allclose(plain["dv"], paid["dv"], rtol=1e-6)
    assert plain["elig"][60:].all() and plain["dv"][100, 0] == pytest.approx(6e6)
    monkeypatch.setattr(store, "dollar_volume", lambda c, r, v: c * v)     # the former rule
    assert not features(True)["elig"][:pay].any()
    qm.clear_cache()

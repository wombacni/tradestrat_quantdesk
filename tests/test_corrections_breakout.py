"""scripts/corrections/breakout.py and the ``close_lag`` argument of the Qullamaggie simulator:
the default is the old simulator, a lagged order never uses the close it fills at, the lean
panel loader gives the original panel. Synthetic bars only."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from test_qullamaggie import FLAT, LOOSE, SEARCH, _random_panel, make_panel

from quantdesk import store
from quantdesk.strategies import qullamaggie as qm

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "corrections_breakout", ROOT / "scripts" / "corrections" / "breakout.py")
bk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bk)

PS = {**SEARCH, "ps_move_small": 0.3, "ps_move_large": 0.3, "ps_up_days": 2}
# sum of daily returns, of long and of short exposure, closed trades: written down from the
# simulator as it was before ``close_lag`` existed (commit b50c7d2)
BEFORE = {"breakout": (-0.3739649805159966, 8.597462333738804, 0.0, 97),
          "ep": (-0.2948917746543884, 50.26009750366211, 0.0, 122),
          "parabolic_short": (-2.1197081208229065, 0.0, 118.03239282593131, 731)}


@pytest.fixture(autouse=True)
def _fresh_cache():
    qm.clear_cache()
    yield
    qm.clear_cache()


@pytest.mark.parametrize("mode", list(BEFORE))
def test_default_is_the_old_simulator(mode):
    panel = qm.Panel.from_frames(_random_panel(n_tickers=40, n=500, seed=3))
    p = qm._p({**PS, "mode": mode})
    a, b = qm.simulate(panel, p), qm.simulate(panel, p, close_lag=0)
    got = (a["returns"].sum(), a["gross_long"].sum(), a["gross_short"].sum(), len(a["trades"]))
    assert got == pytest.approx(BEFORE[mode], rel=1e-9, abs=1e-12)
    np.testing.assert_array_equal(a["returns"], b["returns"])
    if mode == "breakout":          # stop orders rest for the next day: the lag changes nothing
        c = qm.simulate(panel, p, close_lag=1)
        np.testing.assert_array_equal(a["returns"], c["returns"])
        assert len(c["trades"]) == len(a["trades"])


# ------------------------------------------------------------------------------ lag-1 fills
def sim(bars, orders, lag, **over):
    panel = make_panel(bars)
    p = qm._p({**LOOSE, **over})
    B = qm.base_features(panel, p)
    ev = {}
    for t, od in orders:
        ev.setdefault(t, []).append({"j": 0, "kind": "EP", "side": 1, "mode": "close",
                                     "prio": 1.0, "adr": 0.05, **od})
    out = qm.simulate(panel, p, {"ev": ev, "B": B, "mk": np.ones(len(panel.index), bool)},
                      close_lag=lag)
    return out


def positions(out):
    return out["trades"] + out["open"]


def test_lagged_close_order_fills_at_the_next_close_with_the_signal_day_low_as_stop():
    bars = {"X": [FLAT] * 10 + [(100, 101.5, 99.2, 100.5)] + [(100.5, 101, 100, 100.5)] * 4}
    q0, = positions(sim(bars, [(9, {})], 0))
    q1, = positions(sim(bars, [(9, {})], 1))
    assert (q0["entry"], q0["px"]) == (9, pytest.approx(100.0))
    assert (q1["entry"], q1["px"]) == (10, pytest.approx(100.5))
    assert q1["t_sig"] == 9 and q1["stop0"] == pytest.approx(99.0)   # low of the signal day


def test_no_trade_when_the_entry_close_is_at_or_beyond_the_stop():
    for close in (99.0, 98.0):
        bars = {"X": [FLAT] * 10 + [(100, 100, close - 0.5, close)] + [FLAT] * 3}
        out = sim(bars, [(9, {})], 1)
        assert not positions(out) and out["stats"]["beyond_stop"] == 1
        assert np.allclose(out["returns"], 0.0)


def test_lagged_short_needs_the_red_day_of_the_signal_and_respects_the_high():
    short = {"side": -1, "mode": "close_if_red", "kind": "PS"}
    red = (100.0, 101.0, 99.0, 99.5)
    bars = {"X": [FLAT] * 9 + [red, (99.5, 100.5, 99, 100), FLAT, FLAT]}
    q, = positions(sim(bars, [(9, short)], 1, mode="parabolic_short"))
    assert q["entry"] == 10 and q["px"] == pytest.approx(100) and q["stop0"] == pytest.approx(101)
    up = {"X": [FLAT] * 10 + [(100, 102, 100, 101.5)] + [FLAT] * 2}      # not a red day at 9
    assert not positions(sim(up, [(9, short)], 1, mode="parabolic_short"))
    over = {"X": [FLAT] * 9 + [red, (100, 102, 99.5, 101.5)] + [FLAT] * 2}
    out = sim(over, [(9, short)], 1, mode="parabolic_short")
    assert not positions(out) and out["stats"]["beyond_stop"] == 1


def test_an_order_on_the_last_day_stays_unfilled():
    bars = {"X": [FLAT] * 10}
    assert not positions(sim(bars, [(9, {})], 1))
    assert len(positions(sim(bars, [(9, {})], 0))) == 1


@pytest.mark.parametrize("mode", ["ep", "parabolic_short"])
def test_no_look_ahead_at_lag_1(mode):
    fr = _random_panel()
    p = qm._p({**PS, "mode": mode})
    a = qm.simulate(qm.Panel.from_frames(fr), p, close_lag=1)
    t0 = 250
    fr2 = {k: v.copy() for k, v in fr.items()}
    rng = np.random.default_rng(9)
    for k in ("open", "high", "low", "close"):
        fr2[k].iloc[t0 + 1:] *= np.exp(rng.normal(0, 0.2, fr2[k].iloc[t0 + 1:].shape))
    fr2["close_raw"] = fr2["close"].copy()     # no split: raw and adjusted close move together
    fr2["volume"].iloc[t0 + 1:] *= 5
    qm.clear_cache()
    b = qm.simulate(qm.Panel.from_frames(fr2), p, close_lag=1)
    np.testing.assert_array_equal(a["returns"][:t0 + 1], b["returns"][:t0 + 1])

    def entered(out):
        return sorted((q["j"], q["t_sig"], q["entry"], q["px"], q["stop0"])
                      for q in positions(out) if q["entry"] <= t0)

    assert entered(a) == entered(b) and entered(a)
    close = fr["close"].to_numpy(dtype=np.float32)
    for j, t_sig, entry, px, _ in entered(a):
        assert entry == t_sig + 1 and px == pytest.approx(float(close[entry, j]))


# ------------------------------------------------------------------------------- the script
def test_lean_panel_equals_the_original_and_the_floor_drops_nothing_tradable(tmp_path,
                                                                            monkeypatch):
    rng = np.random.default_rng(2)
    days = pd.bdate_range("2019-01-02", periods=400)
    names = [f"S{i}" for i in range(12)] + ["SPY", "QQQ"]
    for i, t in enumerate(names):
        c = (2.0 if i in (0, 1) else 30.0) * np.exp(np.cumsum(rng.normal(0, 0.02, len(days))))
        adj = c.copy()
        if i in (5, 6):
            adj[:200] *= 0.9                                   # a dividend paid on day 200
        raw = adj * 1.0 if i not in (5, 6) else c
        if i == 7:
            raw = np.where(np.arange(len(days)) < 150, c * 4, c)      # a 4:1 split on day 150
        df = pd.DataFrame({"open": adj, "high": adj * 1.02, "low": adj * 0.98, "close": adj,
                           "volume": rng.uniform(1e5, 1e6, len(days)) * (0.01 if i == 2 else 1),
                           "close_raw": raw}, index=days)
        if i == 3:
            df = df.iloc[:30]                                  # too short: left out
        if i == 4:
            df = df.drop(days[100:120])                        # a gap
        store.write_daily(t, df, store=tmp_path)
    store.write_universe(pd.DataFrame(
        [{"ticker": t, "name": t, "sector": "", "industry": "",
          "type": "etf" if t in ("SPY", "QQQ") else "stock", "source": "x"} for t in names]),
        store=tmp_path)
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    a, b = qm.research_data("2019-01-01"), bk.load_panel(start="2019-01-01")
    assert list(a.cols) == list(b.cols) and a.index.equals(b.index)
    for f in ("O", "H", "L", "C", "V", "R"):
        np.testing.assert_array_equal(getattr(a, f), getattr(b, f))
    for m in ("SPY", "QQQ"):
        np.testing.assert_array_equal(a.market[m], b.market[m])

    some = days[days != days[50]]                             # one day is not a session
    c = bk.load_panel(some, start="2019-01-01")
    assert c.index.equals(a.index[a.index.isin(some)]) and c.info["non_session_days_dropped"] == 1
    np.testing.assert_array_equal(c.C, a.C[a.index.isin(some)])

    floor = (5.0, 3e6)
    d = bk.load_panel(start="2019-01-01", floor=floor)
    assert len(d.cols) < len(a.cols) and d.index.equals(a.index)
    p = qm._p({**SEARCH, "mode": "breakout", "min_price": floor[0],
               "min_dollar_volume": floor[1]})
    for mode in ("breakout", "ep", "parabolic_short"):
        q = {**p, "mode": mode}
        qm.clear_cache()
        full = qm.simulate(a, q, close_lag=1)
        qm.clear_cache()
        lean = qm.simulate(d, q, close_lag=1)
        np.testing.assert_array_equal(full["returns"], lean["returns"])


def test_disclosure_series_names_a_dominating_stock_only():
    idx = pd.bdate_range("2020-01-01", periods=5)
    run = {"weights": {0: np.array([[0, 0.5]]), 1: np.array([[0, 0.3], [1, 0.3]]),
                       2: np.array([[1, -0.95], [0, -0.05]])},
           "trades": [{"j": 1, "entry": 4, "w0": 0.2}], "open": []}
    assert list(bk.reveals(run, idx, ["A", "B"])) == ["", "A", "", "B", "B"]


def test_stitched_path_is_the_walk_forward_including_its_switch_charge():
    idx = pd.bdate_range("2001-01-01", "2008-12-31")
    rng = np.random.default_rng(5)
    runs = {}
    values = [1, 2, 3, 4, 5]
    cfg = {"grid": {"x": values}, "combos": [{"x": v} for v in values]}
    for k, c in enumerate(cfg["combos"]):
        # low settings win until 2004, high settings win much more from 2005
        drift = np.where(idx.year < 2005, 1e-3 * (2 - k), 4e-3 * (k - 2))
        ret = pd.Series(drift + rng.normal(0, 0.005, len(idx)), idx)
        gross = pd.Series(0.4 + 0.1 * k, idx)
        cost = pd.Series(1e-5, idx)
        runs[bk.va.combo_key(c)] = {
            "ret": ret, "end_gross": gross, "trades": [],
            "path": bk.ev.BookPath(gross=ret + cost, cost=cost, long=gross, exposure=gross,
                                   n_pos=gross)}
    wf = bk.walk(runs, cfg, bk.plain)
    path, _ = bk.stitch(runs, wf)
    assert wf.folds["switched"].any()
    np.testing.assert_allclose(path.gross - path.cost, wf.returns, atol=1e-15)

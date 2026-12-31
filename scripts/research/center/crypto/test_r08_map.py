"""The fast books against a slow list of single positions, and no look ahead."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r08_map as M


def made_up(size=1200, coins=3, seed=1):
    r = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(r.normal(0, .004, (size, coins)), 0))
    wide = np.abs(r.normal(0, .003, (size, coins)))
    oi = 1000 * np.exp(np.cumsum(r.normal(0, .01, (size, coins)), 0))
    return {"close": close, "high": close * (1 + wide), "low": close * (1 - wide), "oi": oi,
            "quote": r.exponential(1, (size, coins)), "buy": np.ones((size, coins)),
            "names": ["BTCUSDT/BTC/0", "AUSDT/A/0", "BUSDT/B/0"],
            "times": pd.date_range("2022-01-01", periods=size, freq="5min")}


def slow(t, c, name="main"):
    cfg = M.CFG["maps"][name]
    m = .005 if c == 0 else cfg["margin"]
    held, longs, unknown, out = 0., [], 0., []
    hl = t["low"][:, c].reshape(-1, 12).min(1)
    for i in range(len(t["close"])):
        if i % 12 == 0:
            out.append(sum(q for p, q in longs if p >= hl[i // 12]) / held if held else np.nan)
        now = t["oi"][i, c]
        p = (t["high"][i, c] + t["low"][i, c] + t["close"][i, c]) / 3
        if not held:
            held = unknown = now
            continue
        longs = [(a, q) for a, q in longs if a < t["low"][i, c]]
        left = unknown + sum(q for _, q in longs)
        if now < left:
            longs, unknown = [(a, q * now / left) for a, q in longs], unknown * now / left
        else:
            longs += [(p * (1 - 1 / lev) / (1 - m), (now - left) / len(cfg["leverage"]))
                      for lev in cfg["leverage"]]
        held = now
    return np.array(out)


def test_books_equal_a_list_of_positions(monkeypatch):
    monkeypatch.setitem(M.CFG, "bin", 1e-5)
    t = made_up()
    got = M.run("main", "2022-12-31", t)["down"]
    for c in range(3):
        a, b = got[1:, c], slow(t, c)[1:]
        assert np.nanmax(np.abs(a - b)) < .02 and np.corrcoef(a, b)[0, 1] > .999


def test_nothing_later_is_used():
    t = made_up()
    u = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in t.items()}
    for k in ("close", "high", "low", "oi", "quote"):
        u[k][600:] *= 1.7
    for name in ("main", "volume"):
        ahead = np.full((100, 3), .02)
        a, b = M.run(name, "", t, ahead), M.run(name, "", u, ahead)
        for k in ("down", "up", "unknown", "ahead_down", "ahead_up"):
            assert np.allclose(a[k][:50], b[k][:50], atol=.004, equal_nan=True), (name, k)

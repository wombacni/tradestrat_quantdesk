"""Made-up markets of stage 2: the shared base's maker (volatility in clusters, volume that swells
with movement, buying that goes with the price inside a bar and says nothing about later ones), and
the traps of this plan.

    always     a token swap after a halt of four days in two coins, split in two as the table
               builder does; three coins without an estimate of the spread, two that lose it
    momentum   a drift that goes on in the direction of the last 30 or 60 bars, by the seed,
               pattern or no pattern
    spreads    half of the coins cost 60 bp a side, and every coin four times its spread after a
               wide day: whoever trades less, or at calmer moments, looks better after costs
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from .panel import PRICES, Panel4, of_world
from .stage2 import BASE, CAL

from crypto_base import fake as base_fake  # isort: skip
from crypto_base import world as wd  # isort: skip

SWAPS, UNPRICED, HALT, FACTOR = 2, 5, 96, 1000.0
FULL = ("open", "high", "low", "close", "quote", "buy", "trades", "hs")


def split_swap(b: wd.Bars, col: int, row: int) -> wd.Bars:
    """No trade for ``HALT`` hours from ``row`` on, then prices in a new unit: the bars after it are
    a coin of their own, as ``tables.split_coins`` makes them."""
    old = {k: getattr(b, k)[:, col].copy() for k in FULL}
    new = {k: v.copy() for k, v in old.items()}
    for k in PRICES:
        old[k][row:] = np.nan
        new[k] = new[k] * FACTOR
        new[k][: row + HALT] = np.nan
    for k in ("quote", "buy", "trades"):
        old[k][row:] = 0.0
        new[k][: row + HALT] = 0.0
    out = {}
    for k in FULL:
        x = np.column_stack([getattr(b, k), new[k]])
        x[:, col] = old[k]
        out[k] = x.astype(np.float32)
    return replace(b, **out, names=[*b.names, f"{b.names[col]}/1"],
                   asset=np.r_[b.asset, b.asset[col]], more={},
                   continued=np.r_[b.continued, True], _cache={})


def unsplit_swap(b: wd.Bars, col: int, row: int) -> wd.Bars:
    """The fault itself: a change of the unit between two bars of one coin."""
    out = {k: getattr(b, k).copy() for k in PRICES}
    for k in PRICES:
        out[k][row:, col] *= FACTOR
    return replace(b, **out, _cache={})


def with_traps(w: wd.World, seed: int, spreads: bool) -> tuple[wd.World, dict]:
    rng, b = np.random.default_rng([seed, 77]), w.spot
    n, rows = b.n, len(b.times)
    btc = w.code(BASE["bitcoin"])
    alive = np.flatnonzero((b.trades[rows // 3: rows - rows // 6] > 0).mean(axis=0) > 0.9)
    some = rng.permutation(alive[alive != btc])
    bare, swapped = some[:UNPRICED], some[UNPRICED: UNPRICED + SWAPS]
    hs = b.hs.copy()
    hs[:, bare[:3]] = np.nan
    hs[rows // 2:, bare[3:]] = np.nan
    if spreads:
        dear = rng.permutation(n)[: n // 2]
        hs[:, dear] = np.where(np.isfinite(hs[:, dear]), 0.0060, np.nan)
        day = wd.to_days(b)
        with np.errstate(invalid="ignore", divide="ignore"):
            width = np.log(day.high / day.low)
            wide = width > 1.5 * wd.rolling_median(np.nan_to_num(width), 30, 10)
        after = np.vstack([np.zeros((1, n), bool), wide[:-1]]).repeat(24, axis=0)
        hs = np.where(after[:rows], 4 * hs, hs)
    b, cuts = replace(b, hs=hs.astype(np.float32), _cache={}), []
    for col in swapped:
        row = int(rng.integers(rows // 3, rows - rows // 4))
        b = split_swap(b, int(col), row)
        cuts.append((int(col), str(b.times[row])))
    w = wd.World(b, w.um, w.assets, w.rf, w.usdt, w.drawn, notes=w.notes)
    return w, {"unpriced": [int(i) for i in bare], "swaps": cuts}


def momentum(p: Panel4, strength: float, back: int) -> None:
    """Every bar drifts by ``strength`` usual ranges for each usual move of the ``back`` bars before
    it. The drift goes on through a pause, with a pattern in it or without."""
    c = p.logs["close"]
    n, m = c.shape
    r = np.diff(np.vstack([c[:1], c]), axis=0)
    span = p.logs["high"] - p.logs["low"]
    u = np.vstack([np.full((1, m), np.nan), wd.rolling_median(span, 60, 30)[:-1]])
    add, path = np.zeros((n, m)), np.zeros((n + 1, m))       # path of the new log price
    for t in range(n):
        if t > back:
            past = (path[t] - path[t - back]) / (u[t] * np.sqrt(back))
            add[t] = np.nan_to_num(strength * u[t] * np.clip(past, -2, 2))
        path[t + 1] = path[t] + np.nan_to_num(r[t]) + add[t]
    after = np.cumsum(add, axis=0)
    before = np.vstack([np.zeros((1, m)), after[:-1]])
    logs = p.logs
    logs["open"], logs["close"] = logs["open"] + before, logs["close"] + after
    mid = (before + after) / 2
    logs["high"] = np.fmax(logs["high"] + mid, np.fmax(logs["open"], logs["close"]))
    logs["low"] = np.fmin(logs["low"] + mid, np.fmin(logs["open"], logs["close"]))
    p.quote, p.buy = (x * np.exp(after) for x in (p.quote, p.buy))
    p._view = None


def made(seed: int, kind: str = "noise", coins: int | None = None, start=None, end=None
         ) -> tuple[wd.World, Panel4]:
    """(the world, its 4-hour panel) of one made-up market. ``kind``: noise, momentum, spreads, or
    the name of an effect, which the reading plants as it goes along."""
    with np.errstate(all="ignore"):
        w = base_fake.world(seed, 60, coins=coins or CAL["coins"], start=start or CAL["start"],
                            end=end or CAL["end"])
        w, traps = with_traps(w, seed, kind == "spreads")
        p = of_world(w)
        if kind == "momentum":
            bars, strength = list(CAL["momentum"].items())[seed % len(CAL["momentum"])]
            momentum(p, strength, bars)
    crash = np.flatnonzero(w.notes["maker"].crash >= 0)
    p.notes |= {"traps": traps,
                "falls": np.flatnonzero(np.isin(p.bars.asset, crash)).tolist()}
    return w, p

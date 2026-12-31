"""crypto-r08: the map of estimated forced closings, steps of five minutes, written out by the hour.

Formulas and reasons: docs/research/center/departments/crypto/rounds/crypto-r08.md. Settings:
config/research/cr_forced_map.yaml. Longs and shorts are two books on a grid of closing prices;
each always adds up to the open contracts. ``Book`` holds one side of all coins.

    r08_map.py run <map>        writes nl_results/center/crypto/r08/map_<map>.npz (hour x coin)
    r08_map.py hours            the measures of each hour that need no map
No return after an hour is computed here.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "src")]
from nl.crypto_base import tables as T  # noqa: E402

from quantdesk import store  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "research" / "cr_forced_map.yaml").read_text())
OUT = store.root() / "nl_results" / "center" / "crypto" / "r08"
DAY = 288


class Book:
    """One side. ``x[c, b]`` times ``m[c]``: contracts of coin c whose closing price lies in bin b.
    ``sign`` 1: longs, closed when the price falls to the bin; -1: shorts, on the mirrored grid."""

    def __init__(self, coins: int, bins: int):
        self.x, self.m = np.zeros((coins, bins)), np.ones(coins)
        self.unknown, self.top = np.zeros(coins), np.full(coins, -1)

    def start(self, c: np.ndarray, n: np.ndarray) -> None:
        self.x[c], self.m[c], self.unknown[c], self.top[c] = 0, 1, n, -1

    def load(self, c: int, low: int) -> float:
        """Contracts in the bins from ``low`` up to the price."""
        if low > self.top[c]:
            return 0.
        return self.x[c, max(low, 0):self.top[c] + 1].sum() * self.m[c]

    def step(self, low: np.ndarray, at: np.ndarray, weight: np.ndarray, before: np.ndarray,
             now: np.ndarray, renew, on: np.ndarray) -> None:
        """``low``: bin of the bar's extreme; ``at``: coin x leverage, bins of new positions."""
        gone = np.zeros(len(low))
        for c in np.flatnonzero(on & (low <= self.top)):
            gone[c] = self.load(c, low[c])
            self.x[c, low[c]:self.top[c] + 1] = 0
            self.top[c] = low[c] - 1
        left = before - gone
        with np.errstate(all="ignore"):
            keep = np.where(on, np.where(now < left, now / left, 1.) * (1 - renew), 1.)
        keep = np.where(np.isfinite(keep), keep, 1.)
        self.m *= keep
        self.unknown *= keep
        new = np.where(on, now - left * keep, 0.).clip(0)
        c = np.flatnonzero(new > 0)
        for k in range(at.shape[1]):
            self.x[c, at[c, k]] += new[c] * weight[k] / self.m[c]
        self.top[c] = np.maximum(self.top[c], at[c].max(axis=1))
        small = np.flatnonzero(self.m < 1e-9)
        self.x[small] *= self.m[small, None]
        self.m[small] = 1.


def rows_from(first: pd.Timestamp, last: pd.Timestamp) -> tuple[int, int]:
    g = T.grid("um", 5)
    return int(g.searchsorted(first, "right")), int(g.searchsorted(last, "right"))


def read(end: str) -> dict:
    """Tables row x coin from the first day to ``end`` (24:00), bars that ended in it. Open interest
    of row t is the state at the end of bar t: the table holds it one row later."""
    end = T.refuse_locked(pd.Timestamp(end))
    a, b = rows_from(pd.Timestamp(CFG["start"]), end + T.DAY)
    where = T.folder() / "um_5"
    t = {k: np.array(np.load(where / f"{k}.npy", mmap_mode="r")[:, a:b]).T
         for k in ("high", "low", "close", "quote", "buy")}
    oi = np.load(where / "oi.npy", mmap_mode="r")
    stop = min(b + 1, oi.shape[1])
    x = np.array(oi[:, a + 1:stop]).T
    if len(x) < b - a:
        x = np.vstack([x, np.full((b - a - len(x), x.shape[1]), np.nan, np.float32)])
    t["oi"] = np.where(x > 0, x, np.nan)
    t["times"], t["names"] = T.grid("um", 5)[a:b], T.fine_coins("um")
    return t


def rates(oi: np.ndarray) -> np.ndarray:
    """Day x coin: mean over the 30 days before of the rises of open interest in a day (log)."""
    with np.errstate(all="ignore"):
        up = np.diff(np.log(oi), axis=0, prepend=np.nan).clip(0)
    days = len(oi) // DAY
    up = np.where(up > CFG["restart_step"], 0, up)[:days * DAY].reshape(days, DAY, -1)
    d = pd.DataFrame(np.where(np.isfinite(up).any(axis=1), np.nansum(up, axis=1), np.nan))
    r = d.rolling(CFG["rate_days"], min_periods=5).mean().shift(1)
    middle = d.expanding().median().median(axis=1).shift(1).bfill()     # the first days of a coin
    return r.T.fillna(middle).T.to_numpy().clip(0, .95)


def run(name: str, end: str, t: dict | None = None, ahead: np.ndarray | None = None) -> dict:
    """Loads by hour. Hour h covers rows 12h .. 12h+11; the state is that of its start."""
    cfg, t = CFG["maps"][name], t or read(end)
    low, high, close, oi = t["low"], t["high"], t["close"], t["oi"]
    size, n = close.shape
    lev = np.array(cfg["leverage"], float)
    w = np.full(len(lev), 1 / len(lev))
    asset = [x.split("/")[1] for x in t["names"]]
    m = np.array([CFG["margin_large"] if a in CFG["large"] and cfg["margin"] == .01
                  else cfg["margin"] for a in asset])[:, None]
    down, up = np.log((1 - 1 / lev) / (1 - m)), np.log((1 + 1 / lev) / (1 + m))   # coin x leverage
    with np.errstate(all="ignore"):
        lo, hi = np.log(np.nanmin(low, 0)), np.log(np.nanmax(high, 0))
    # borders lie on whole multiples of the step: the range of the period sets only the size
    lo = np.floor((np.nan_to_num(lo) - .30) / CFG["bin"]) * CFG["bin"]
    hi = np.ceil((np.nan_to_num(hi) + .30) / CFG["bin"]) * CFG["bin"]
    bins = int(np.ceil((hi - lo).max() / CFG["bin"])) + 4
    share = None
    if cfg["source"] != "oi":
        r = rates(oi)
        q = np.nan_to_num(t["quote"])
        days = size // DAY
        mean = pd.DataFrame(q[:days * DAY].reshape(days, DAY, n).mean(1)).rolling(
            30, min_periods=1).mean().shift(1).bfill().to_numpy()
        share = (r, q, mean)
    hours = size // 12
    out = {k: np.full((hours, n), np.nan, np.float32) for k in
           ("down", "up", "unknown", "ahead_down", "ahead_up")}
    longs, shorts = Book(n, bins), Book(n, bins)
    held, price = np.zeros(n), np.full(n, np.nan)
    stale = np.zeros(n, int)
    hl, hh = (f(x[:hours * 12].reshape(hours, 12, n), axis=1) for f, x in
              ((np.fmin.reduce, low), (np.fmax.reduce, high)))
    clock = time.time()

    def spot(p, base):
        return np.floor((np.nan_to_num(np.log(p), nan=base) - base) / CFG["bin"]).astype(int)

    for i in range(size):
        if i % 12 == 0 and i // 12 < hours:
            h = i // 12
            c = np.flatnonzero((held > 0) & np.isfinite(price))
            bl, bh = spot(hl[h], lo), spot(1 / hh[h], -hi)
            if ahead is not None:
                al = spot(price * np.exp(-ahead[h]), lo)
                ah = spot(np.exp(-ahead[h]) / price, -hi)
            for j in c:
                out["down"][h, j] = longs.load(j, bl[j]) / held[j]
                out["up"][h, j] = shorts.load(j, bh[j]) / held[j]
                if ahead is not None and np.isfinite(ahead[h, j]):
                    out["ahead_down"][h, j] = longs.load(j, al[j]) / held[j]
                    out["ahead_up"][h, j] = shorts.load(j, ah[j]) / held[j]
            out["unknown"][h, c] = longs.unknown[c] / held[c]
        traded = np.isfinite(close[i])
        p = np.where(traded, (high[i].astype(float) + low[i] + close[i]) / 3, price)
        seen = np.isfinite(oi[i]) & np.isfinite(p)
        real = np.where(seen, oi[i], held).astype(float)
        now = real if share is None else np.where(seen | (held > 0), 1., 0.)
        with np.errstate(all="ignore"):
            again = seen & ((held <= 0) | (stale > CFG["restart_hours"] * 12)
                            | ((share is None) & (np.log(now / held) > CFG["restart_step"])))
        stale = np.where(seen, 0, stale + 1)
        if again.any():
            c = np.flatnonzero(again)
            longs.start(c, now[c])
            shorts.start(c, now[c])
            held[c] = now[c]
        on = (held > 0) & np.isfinite(p) & ~again
        if share is None:
            renew = 1 - (1 - cfg["renew_a_day"]) ** (1 / DAY)
        else:
            d = min(i // DAY, len(share[0]) - 1)
            f = share[0][d] / DAY
            if cfg["source"] == "volume":
                f = f * share[1][i] / np.where(share[2][d] > 0, share[2][d], np.inf)
            renew = np.clip(np.nan_to_num(f), 0, .95)
            renew = 1 - (1 - renew) * (1 - cfg["renew_a_day"]) ** (1 / DAY)
        if on.any():
            lp = np.log(np.where(on, p, 1.))[:, None]
            at_l = ((lp + down - lo[:, None]) / CFG["bin"]).astype(int).clip(0, bins - 1)
            at_s = ((-lp - up + hi[:, None]) / CFG["bin"]).astype(int).clip(0, bins - 1)
            ext_l = np.where(traded, spot(low[i], lo), bins)
            ext_s = np.where(traded, spot(1 / high[i], -hi), bins)
            longs.step(ext_l, at_l, w, held, now, renew, on)
            shorts.step(ext_s, at_s, w, held, now, renew, on)
            held = np.where(on, now, held)
        price = p
        if i % 30000 == 29999:
            total = longs.unknown + longs.x.sum(1) * longs.m
            off = np.abs(total / np.where(held > 0, held, 1) - (held > 0)).max()
            print(f"  {name} row {i + 1}/{size}, {time.time() - clock:.0f} s, books off {off:.1e}",
                  flush=True)
    return out


def hour_measures(t: dict) -> dict:
    """By hour: start price, low, high, close, open interest at both ends, volume, holes."""
    hours, n = len(t["close"]) // 12, t["close"].shape[1]

    def cut(x):
        return x[:hours * 12].reshape(hours, 12, n)
    level = pd.DataFrame(t["close"]).ffill(limit=12).to_numpy()
    oi = t["oi"]
    first = np.vstack([np.full((1, n), np.nan, np.float32), oi[11:hours * 12 - 1:12]])
    start = np.vstack([np.full((1, n), np.nan, np.float32), level[11:hours * 12 - 1:12]])
    with np.errstate(all="ignore"):
        still = (np.diff(oi, axis=0, prepend=np.nan) == 0) | ~np.isfinite(oi)
    return {"start": start, "low": np.fmin.reduce(cut(t["low"]), axis=1),
            "high": np.fmax.reduce(cut(t["high"]), axis=1), "close": level[11:hours * 12:12],
            "oi0": first, "oi1": oi[11:hours * 12:12], "quote": np.nansum(cut(t["quote"]), axis=1),
            "buy": np.nansum(cut(t["buy"]), axis=1), "bars": np.isfinite(cut(t["close"])).sum(1),
            "still": cut(still).sum(1)}


if __name__ == "__main__":
    END = "2022-12-31"
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "hours":
        np.savez(OUT / "hours_2022.npz", **hour_measures(read(END)))
    else:
        np.savez(OUT / f"map_{sys.argv[2]}_2022.npz", **run(sys.argv[2], END))

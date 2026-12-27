"""Recheck of crypto_engine: outcomes, readings, picks, averages by unit and chance figures, all
written from the plan's words. No measure of the test is imported; what is shared (order rules,
class means, tiles, block bootstrap) is the own code of the map's recheck."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests_crypto_map_recheck"))
from common import bootstrap_p, mean, others, tile  # noqa: E402
from prep import due, outcome  # noqa: E402

MAP, WORK = Path(os.environ["RECHECK_WORK"]), Path(os.environ["ENGINE_WORK"])
WARM, FIRST_DAY = pd.Timestamp("2019-03-01"), 577
HOURS, WAIT, HOLE = {"h4": 4, "d1": 24}, {"h4": 6, "d1": 1}, {"h4": 30, "d1": 5}
UNIT, BLOCK = {"h4": "week", "d1": "month"}, {"h4": 4, "d1": 3}
FEE, BP = 0.0010, 1e4
RESULT = HERE.parents[2] / "docs/research/next-level/results/crypto_engine"
PARENT = yaml.safe_load((HERE.parents[2] / "config/research/chart_patterns.yaml").read_text())
GAPS = {"breakaway_gap", "exhaustion_gap", "gap_filled"}
GROUPS = {g: [k for k in v if k not in GAPS] for g, v in PARENT["groups"].items()}
RARE = json.loads((RESULT / "result.json").read_text())["rare"]


def cooled(hit: np.ndarray, quiet: int = 10) -> np.ndarray:
    out = np.zeros(hit.shape, bool)
    for j in np.flatnonzero(hit.any(axis=0)):
        last = -99
        for t in np.flatnonzero(hit[:, j]):
            if t - last > quiet:
                out[t, j], last = True, t
    return out


class Panel:
    """One bar size: tables bars x coins, readings of the return after a signal."""

    def __init__(self, size: str):
        self.size, self.folder = size, WORK / size
        d = np.load(MAP / "spot_days.npz")
        ever = d["use"][FIRST_DAY:].any(axis=0)
        ever[int(d["btc"])] = True
        cols = np.flatnonzero(ever)
        self.use = self.load("use")
        n, h = len(self.use), HOURS[size]
        self.days = WARM + pd.to_timedelta(h * np.arange(1, n + 1), "h")
        self.day = FIRST_DAY + (h * np.arange(1, n + 1)) // 24 - 1
        self.cls, self.beta, self.sigma = (np.array(d[k][:, cols])[self.day]
                                           for k in ("cls", "beta", "sigma"))
        self.close, self.hs = self.load("close"), np.nan_to_num(self.load("hs"))
        self.traded = self.load("traded")
        self.read = self.use & ~self.load("no_btc")
        t = self.days.normalize() - pd.Timestamp("1970-01-05")
        u = np.asarray(t.days // 7) if UNIT[size] == "week" else np.asarray(
            self.days.year * 12 + self.days.month)
        self.unit = u - u.min()
        self.year = self.days.year.to_numpy()
        self.month = np.asarray(self.days.year * 12 + self.days.month)
        self.test = (self.days >= "2022-01-01") & (self.days < "2025-01-01")
        self.kept: dict = {}

    def load(self, name: str) -> np.ndarray:
        return np.array(np.load(self.folder / f"{name}.npy", mmap_mode="r"))

    def f(self, h: int, delay: int = 1) -> np.ndarray:
        """Return from the close of bar t + ``delay`` over h bars."""
        if (h, delay) not in self.kept:
            out = np.full(self.close.shape, np.nan, np.float32)
            for j in range(out.shape[1]):
                on = self.traded[:, j]
                if on.any():
                    over = np.flatnonzero(on)[-1] < len(on) - 1 - HOLE[self.size]
                    got, good = due(self.close[:, j], on, self.close[:, j], self.hs[:, j], over,
                                    WAIT[self.size])
                    out[:, j] = outcome(got, good, None, h, delay)
            self.kept[h, delay] = out
        return self.kept[h, delay]

    def e(self, kind: str, h: int, delay: int = 1) -> np.ndarray:
        key = (kind, h, delay)
        if key not in self.kept:
            f = self.f(h, delay)
            if kind == "e1":
                x = f - others(f, self.use, self.cls, 3, False)
            elif kind == "vol":
                x = f - others(f, self.use, tile(self.sigma, self.use, 5), 5, False)
            else:
                x = f - self.beta * mean(f, self.use)[:, None]
                if kind == "e2":
                    level = pd.DataFrame(self.close).ffill(limit=HOLE[self.size]).to_numpy()
                    past = np.full(level.shape, np.nan)
                    past[21:] = level[21:] / level[:-21] - 1
                    x = x - others(x, self.use, tile(past, self.use, 5), 5, True)
            self.kept[key] = x.astype(np.float32)
        return self.kept[key]

    def trip(self, h: int, delay: int = 1, times: float = 1.0) -> np.ndarray:
        """Two fees and the half-spreads at both fills."""
        out = np.zeros(self.hs.shape, np.float32)
        m = len(out) - delay - h
        out[:m] = self.hs[delay: delay + m] + self.hs[delay + h: delay + h + m]
        return times * (2 * FEE + out)

    # ------------------------------------------------------------------------- signals, picks
    def hit(self, name: str) -> np.ndarray:
        return self.load(f"hit_{name}")

    def events(self, name: str) -> np.ndarray:
        use = self.read if name in ("break", "break_down", "leave_zone", "air_above") else self.use
        return cooled(self.hit(name) & use)

    def group(self, g: str) -> np.ndarray:
        return cooled(np.logical_or.reduce([self.hit(k) for k in GROUPS[g] if k != "in_range"])
                      & self.use)

    def shapes(self, mark: str) -> tuple[np.ndarray, np.ndarray]:
        """The five shapes together, split by one of the three marks."""
        x = np.logical_or.reduce([self.events(k) for k in ("base", "flag", "cup", "double_bottom",
                                                           "triangle")]) & self.read
        m = self.load(f"mark_{mark}")
        return x & (m == 1), x & (m == 0)

    def forecast(self, name: str, who: str = "engine") -> np.ndarray:
        k = np.load(WORK / "outputs.npy").tolist().index(name)
        return np.array(np.load(self.folder / f"z_{who}.npy", mmap_mode="r")[:, :, k])

    def members(self, g: str) -> list:
        return [k for k in GROUPS[g] if k != "in_range" and f"{k}_10" not in RARE[self.size]]

    def early(self, g: str) -> np.ndarray:
        none = np.ones(self.use.shape, np.float32)
        for k in self.members(g):
            none *= 1 - self.forecast(f"{k}_10")
        return self.best((1 - none) * self.forecast("exit_up"), self.read)

    def waiting(self, g: str) -> np.ndarray:
        return cooled(np.logical_or.reduce([self.hit(k) for k in self.members(g)]) & self.use
                      ) & self.read

    def best(self, z: np.ndarray, pool: np.ndarray) -> np.ndarray:
        """The best fifth of the pool at every test bar with ten forecasts or more."""
        v = np.where(pool & np.isfinite(z) & self.test[:, None], z, np.nan)
        n = np.isfinite(v).sum(axis=1)
        r = pd.DataFrame(v).rank(axis=1, method="first", ascending=False).to_numpy()
        return (r <= np.maximum(1, (n * 0.2).astype(int))[:, None]) & (n >= 10)[:, None]


# ------------------------------------------------------------------------------------ averages
def per_unit(p: Panel, mask: np.ndarray, e: np.ndarray, keep=None) -> tuple:
    k = mask & np.isfinite(e)
    if keep is not None:
        k &= keep
    t, i = np.nonzero(k)
    size = int(p.unit.max()) + 1
    n = np.bincount(p.unit[t], minlength=size).astype(float)
    return np.bincount(p.unit[t], weights=e[t, i], minlength=size) / np.maximum(n, 1), n


def level(m, w) -> float:
    return float((m * w).sum() / w.sum()) if w.sum() else np.nan


def one_arm(p, a, e, keep=None) -> tuple[float, list]:
    m, n = per_unit(p, a, e, keep)
    w = np.minimum(n, 10)
    return level(m, w), [(m, w)]


def contrast(p, a, b, e, keep=None) -> tuple[float, list]:
    x, y = one_arm(p, a, e, keep), one_arm(p, b, e, keep)
    return x[0] - y[0], x[1] + y[1]


def paired(p, a, b, e, keep=None) -> tuple[float, list]:
    """a minus b inside each week or month that has both, weight of the smaller arm, ten at most."""
    (ma, na), (mb, nb) = per_unit(p, a, e, keep), per_unit(p, b, e, keep)
    w = np.where((na > 0) & (nb > 0), np.minimum(np.minimum(na, nb), 10), 0.0)
    return level(ma - mb, w), [((ma - mb) * (w > 0), w)]


def slices(p, a, b, e, hold: int = 5, times: float = 1.0) -> tuple[float, list, np.ndarray]:
    """The mean reading of the picks (minus that of b) at every test bar, after the cost of what
    changes against the picks of ``hold`` bars before."""
    side = times * (FEE + np.vstack([p.hs[1:], p.hs[-1:]]))[p.test]
    x, ok = 0.0, True
    for sign, mask in ((1, a), (-1, b)):
        if mask is None:
            continue
        m = mask[p.test]
        w = m / np.maximum(m.sum(axis=1, keepdims=True), 1)
        old = np.vstack([np.zeros((hold, w.shape[1])), w[:-hold]])
        cost = (np.abs(w - old) * side).sum(axis=1)
        gone = ~w[hold:].any(axis=1)
        cost[:-hold] += np.where(gone, (w[:-hold] * side[hold:]).sum(axis=1), 0)
        x = x + sign * (mean(e[p.test], m) - cost)
        ok = ok & m.any(axis=1)
    x = np.where(ok, x, np.nan)
    t = np.flatnonzero(p.test)[np.isfinite(x)]
    size, v = int(p.unit.max()) + 1, x[np.isfinite(x)]
    n = np.bincount(p.unit[t], minlength=size).astype(float)
    m = np.bincount(p.unit[t], weights=v, minlength=size) / np.maximum(n, 1)
    return level(m, np.minimum(n, 10)), [(m, np.minimum(n, 10))], x


def blocks_p(p, parts, first: str, sided: int = 0) -> tuple[float, float]:
    """(p, standard error) from circular blocks of weeks or months, from the first one on."""
    a = int(p.unit[np.flatnonzero(p.days >= pd.Timestamp(first))[0]])
    two, se = bootstrap_p([(m[a:], w[a:]) for m, w in parts], BLOCK[p.size])
    if sided:
        est = level(*parts[0]) - (level(*parts[1]) if len(parts) > 1 else 0)
        two = two / 2 if est * sided > 0 else 1 - two / 2
    return two, se


# ------------------------------------------------------------------------------- dealing again
def dealt(p, masks: list, tables: list, runs: int, seed: int = 5):
    """Every draw hands the picks of each mask to random used coins of the same class at the same
    bar. Yields, per draw, for every mask and table the sum by unit and the number by unit."""
    rng, size = np.random.default_rng(seed), int(p.unit.max()) + 1
    jobs = []
    for mask in masks:
        fine = p.use & np.logical_and.reduce([np.isfinite(e) for e in tables])
        k = mask & fine
        rows = np.flatnonzero(k.any(axis=1))
        c = np.where(fine[rows], p.cls[rows], 9).astype(np.float32)
        have = np.stack([(c == g).sum(axis=1) for g in range(3)], 1)
        take = np.stack([(k[rows] & (c == g)).sum(axis=1) for g in range(3)], 1)
        start = np.cumsum(np.c_[np.zeros(len(rows), int), have[:, :2]], axis=1)
        vals = [np.where(fine[rows], e[rows], 0).astype(np.float32) for e in tables]
        n = np.bincount(p.unit[rows], weights=take.sum(axis=1), minlength=size)
        jobs.append((rows, c, take, start, vals, n))
    for _ in range(runs):
        out = []
        for rows, c, take, start, vals, n in jobs:
            order = np.argsort(c + rng.random(c.shape, dtype=np.float32) * 0.999, axis=1)
            r = np.arange(len(rows))[:, None]
            sums = []
            for v in vals:
                s = np.c_[np.zeros(len(rows)), np.cumsum(np.take_along_axis(v, order, 1), axis=1,
                                                         dtype=float)]
                got = (s[r, start + take] - s[r, start]).sum(axis=1)
                sums.append(np.bincount(p.unit[rows], weights=got, minlength=size))
            out.append((sums, n))
        yield out


def deals_p(p, kind: str, masks: list, tables: list, est: list, runs: int, sided: int = 0) -> list:
    """Per table the chance p of the estimate (doubled where the test is read both ways)."""
    got = [[] for _ in tables]
    for draw in dealt(p, masks, tables, runs):
        for k in range(len(tables)):
            parts = [(s[k] / np.maximum(n, 1), n) for s, n in draw]
            if kind == "paired":
                (ma, na), (mb, nb) = parts
                w = np.where((na > 0) & (nb > 0), np.minimum(np.minimum(na, nb), 10), 0.0)
                got[k].append(level(ma - mb, w))
            else:
                x = [level(m, np.minimum(n, 10)) for m, n in parts]
                got[k].append(x[0] - (x[1] if len(x) > 1 else 0))
    out = []
    for x, e in zip(got, est, strict=True):
        x = np.array(x)
        up, down = (1 + (x >= e).sum()) / (1 + runs), (1 + (x <= e).sum()) / (1 + runs)
        out.append((up if sided > 0 else min(1, 2 * min(up, down)), float(x.mean()),
                    float(x.std())))
    return out

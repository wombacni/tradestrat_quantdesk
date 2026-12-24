"""x_rs_onset_map: the relative lines, states, onsets, conditions and cells (plan, sections 2 to 4).

Everything is day x stock arrays and causal: row t uses rows up to t only. Readings of points the
plan leaves open, chosen before any real result was computed:

* A session without a close inside a series carries the last level (return 0) in the lines. The
  close on t and the 380-of-385 count are read after rule R1; a fill needs a real close on t+1.
* A state that cannot be computed (history too short) is not "false": it blocks the onset.
* Type D: the stock is eligible on the onset day o and on o + 21.
* EMA: one path started at X(t-379); its value on t is compared with its value on t-5.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.signal import lfilter

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "rs_onset.yaml").read_text())


@dataclass
class Data:
    """``close`` as the data has it (NaN without a close), ``seen``: after rule R1, ``sector``:
    whole numbers, -1 for none, ``spy``: total-return level. Rows: sessions."""

    days: pd.DatetimeIndex
    names: list
    close: np.ndarray
    seen: np.ndarray
    member: np.ndarray
    sector: np.ndarray
    spy: np.ndarray

    def cut(self, cutoff) -> Data:
        """The rows up to ``cutoff``; stocks without a close by then leave the panel."""
        n = int(self.days.searchsorted(pd.Timestamp(cutoff), side="right"))
        keep = np.isfinite(self.close[:n]).any(axis=0)
        return Data(self.days[:n], [x for x, k in zip(self.names, keep, strict=True) if k],
                    self.close[:n][:, keep], self.seen[:n][:, keep], self.member[:n][:, keep],
                    self.sector[:n][:, keep], self.spy[:n])


@dataclass
class Cell:
    """One entry cell: events (rows ``t``, columns ``i``); ``flag`` marks the events of ``base``
    that meet the cell's condition, for the contrast."""

    name: str
    block: str
    t: np.ndarray
    i: np.ndarray
    base: str | None = None
    kind: str | None = None            # rising | acceleration, for a contrast
    meta: dict = field(default_factory=dict)


def lag(a: np.ndarray, k: int, fill=np.nan) -> np.ndarray:
    if k == 0:
        return a
    out = np.full(a.shape, fill, dtype=np.result_type(a, type(fill)))
    if k < len(a):
        out[k:] = a[:-k]
    return out


def rolling_sum(a: np.ndarray, n: int) -> np.ndarray:
    """Sum of the last n rows (rows before the first count as zero)."""
    c = np.cumsum(a, axis=0, dtype=float)
    out = c.copy()
    out[n:] -= c[:-n]
    return out


class Features:
    """The lines of a panel and what the cells need."""

    def __init__(self, data: Data):
        self.data = data
        c = CONFIG
        n_days, _ = data.close.shape
        at = np.arange(n_days)[:, None]
        has = np.isfinite(data.close)
        self.has = has
        first = np.where(has.any(axis=0), has.argmax(axis=0), n_days)
        last = np.where(has.any(axis=0), n_days - 1 - has[::-1].argmax(axis=0), -1)
        self.first, self.last = first, last
        where = np.maximum.accumulate(np.where(has, at, 0), axis=0)
        level = np.take_along_axis(data.close, where, axis=0)
        level[(at < first) | (at > last)] = np.nan
        self.level = level
        self.obs = np.where(at <= last, at - first, -1)     # sessions since the first close
        r = np.full(level.shape, np.nan)
        r[1:] = level[1:] / level[:-1] - 1.0
        self.r = r
        self.r_spy = np.r_[0.0, data.spy[1:] / data.spy[:-1] - 1.0]
        seen = np.isfinite(data.seen)
        count = rolling_sum(seen, c["eligible"]["window"])
        self.eligible = (data.member & seen & (count >= c["eligible"]["closes"] - 0.5)
                         & (data.sector >= 0) & np.isfinite(r))
        self._sector_means()
        d_m = np.log1p(r) - np.log1p(self.r_spy)[:, None]
        d_s = np.log1p(r) - np.log1p(self.m)
        self.d, self.x, self.s = {}, {}, {}
        for leg, d in (("M", d_m), ("S", d_s), ("Z", (d_m + d_s) / 2.0)):
            clean = np.where(np.isfinite(d), d, 0.0)
            self.d[leg] = clean
            self.x[leg] = np.cumsum(clean, axis=0)
            self.s[leg] = self._sd(clean)
        month = data.days.year * 12 + data.days.month
        self.month = np.asarray(month)
        self.year = np.asarray(data.days.year)
        self.month_end = np.r_[self.month[1:] != self.month[:-1], False]
        self.max_cache: dict = {}
        self.mom = lag(level, c["momentum"]["skip"]) / lag(level, c["momentum"]["long"]) - 1.0
        self.mom6 = level / lag(level, c["momentum"]["short"]) - 1.0
        self.fifth = self.groups(self.mom, c["momentum"]["groups"])

    # ------------------------------------------------------------------------------- pieces
    def _sector_means(self) -> None:
        """``m``: mean return of the other eligible stocks of the stock's sector (its own return
        where there are fewer than three others, so that the sector line stands still)."""
        least = CONFIG["eligible"]["sector_others"]
        sector, r = self.data.sector, self.r
        self.codes = [int(g) for g in np.unique(sector) if g >= 0]
        spy = np.broadcast_to(self.r_spy[:, None], r.shape)
        m = np.where(np.isfinite(r), r, spy)
        self.sector_mean = np.full((len(r), len(self.codes)), np.nan)
        for k, g in enumerate(self.codes):
            own = sector == g
            use = own & self.eligible
            total = np.where(use, r, 0.0).sum(axis=1)
            n = use.sum(axis=1)
            good = n > least
            self.sector_mean[good, k] = total[good] / n[good]
            others = n[:, None] - use
            top = total[:, None] - np.where(use, r, 0.0)
            ok = own & (others >= least)
            np.divide(top, others, out=m, where=ok)
        self.m = m

    def _sd(self, d: np.ndarray) -> np.ndarray:
        n = CONFIG["noise"]
        mean = rolling_sum(d, n) / n
        var = (rolling_sum(d * d, n) / n - mean * mean) * n / (n - 1)
        out = np.sqrt(np.maximum(var, 0.0))
        out[(self.obs < n) | (out < 1e-9)] = np.nan
        return out

    def groups(self, score: np.ndarray, k: int) -> np.ndarray:
        """Fifths (0 lowest) among the eligible stocks of a day; -1 outside. Ties by column."""
        ok = self.eligible & np.isfinite(score)
        order = np.argsort(np.where(ok, score, np.inf), axis=1, kind="stable")
        rank = np.empty_like(order)
        np.put_along_axis(rank, order, np.arange(score.shape[1])[None, :], axis=1)
        n = ok.sum(axis=1)[:, None]
        return np.where(ok, rank * k // np.maximum(n, 1), -1)

    def highest(self, leg: str, n: int) -> np.ndarray:
        if (leg, n) not in self.max_cache:
            self.max_cache[leg, n] = pd.DataFrame(self.x[leg]).rolling(n, min_periods=1).max() \
                .to_numpy()
        return self.max_cache[leg, n]

    # ------------------------------------------------------------------------------- states
    def z(self, leg: str, n: int) -> np.ndarray:
        x = self.x[leg]
        return (x - lag(x, n)) / (self.s[leg] * np.sqrt(n))

    def state(self, kind: str, leg: str, n: int, threshold: float | None = None):
        """(true, computable) of one line."""
        x = self.x[leg]
        if kind == "C":
            return rolling_sum(x, 5) / 5 > rolling_sum(x, n) / n, self.obs >= n - 1
        if kind == "H":
            keep = CONFIG["new_high_memory"]
            hit = (x >= self.highest(leg, n)) & (self.obs >= n - 1)
            return rolling_sum(hit, keep) > 0.5, self.obs >= n - 1 + keep - 1
        if kind == "B":
            mean = rolling_sum(x, n) / n
            sd = np.sqrt(np.maximum(rolling_sum(x * x, n) / n - mean * mean, 0.0))
            return x > mean + CONFIG["band"] * sd, self.obs >= n - 1
        z = self.z(leg, n)
        limit = CONFIG["run_threshold"] if threshold is None else threshold
        with np.errstate(invalid="ignore"):
            return z >= limit, np.isfinite(z) & (self.obs >= max(n, CONFIG["noise"]))

    def joint(self, kind: str, n: int, threshold: float | None = None):
        a, da = self.state(kind, "M", n, threshold)
        b, db = self.state(kind, "S", n, threshold)
        return a & b, da & db

    def onset(self, state, quiet: int) -> np.ndarray:
        """True on t, false and computable on each of the ``quiet`` sessions before."""
        on, known = state
        on = on & known
        before_on = lag(rolling_sum(on, quiet), 1, 1.0)
        before_known = lag(rolling_sum(known, quiet), 1, 0.0)
        return on & (before_on < 0.5) & (before_known > quiet - 0.5)

    # --------------------------------------------------------------------------- conditions
    def rising(self, smoother: str, w: int, leg: str) -> np.ndarray:
        x, step = self.x[leg], CONFIG["increasing"]["step"]
        if smoother == "AVG":
            now = rolling_sum(x, w)
            return now > lag(now, step)
        if smoother == "EMA":
            start = CONFIG["increasing"]["ema_start"]
            return self._ema(x, w, start, 0) > self._ema(x, w, start, step)
        u = np.arange(w, dtype=float)[::-1]
        weights = u - u.mean()                     # weight of X(t-j), j = 0..w-1
        return lfilter(weights, [1.0], x, axis=0) > 0.0

    @staticmethod
    def _ema(x: np.ndarray, w: int, start: int, step: int) -> np.ndarray:
        """Value on t - step of the exponential path that starts at X(t - start)."""
        a, n = 2.0 / (w + 1.0), start - step
        q = 1.0 - a
        source = a * x - a * q ** n * lag(x, n, 0.0)
        part = lfilter([1.0], [1.0, -q], source, axis=0)
        return lag(part, step, 0.0) + q ** n * lag(x, start, 0.0)

    def acceleration(self, name: str, leg: str) -> np.ndarray:
        """RAW or QUAD in units of its own standard deviation on a driftless line."""
        w = CONFIG["acceleration"]["window"]
        n = w // 2
        if name == "RAW":
            weights = np.r_[np.ones(n), -np.ones(n)]
        else:
            u = np.arange(w + 1, dtype=float) - w / 2.0
            design = np.column_stack([np.ones(w + 1), u, u * u])
            on_x = np.linalg.pinv(design)[2][::-1]          # weight of X(t-j), j = 0..w
            weights = np.cumsum(on_x)[:w]                   # weight of d(t-j)
        out = lfilter(weights, [1.0], self.d[leg], axis=0)
        return out / (self.s[leg] * np.sqrt((weights ** 2).sum()))

    def condition(self, name: str) -> np.ndarray:
        """``AVG_10`` ... ``SLP_126`` (both lines), ``RAW``, ``QUAD`` (mean of both lines)."""
        if name in ("RAW", "QUAD"):
            mean = (self.acceleration(name, "M") + self.acceleration(name, "S")) / 2.0
            with np.errstate(invalid="ignore"):
                return mean >= CONFIG["acceleration"]["threshold"]
        smoother, w = name.split("_")
        return self.rising(smoother, int(w), "M") & self.rising(smoother, int(w), "S")

    def age(self, state) -> np.ndarray:
        """Sessions of the current spell (1 on its first day); breaks of up to ``pause`` false
        sessions do not end it; 0 where the state is false."""
        on = state[0] & state[1]
        pause = CONFIG["ages"]["pause"]
        spell = np.zeros(on.shape[1], dtype=int)
        gap = np.full(on.shape[1], pause + 1)
        out = np.zeros(on.shape, dtype=int)
        for t in range(len(on)):
            now = on[t]
            gap = np.where(now, 0, gap + 1)
            spell = np.where(gap > pause, 0, spell + 1)
            out[t] = np.where(now, spell, 0)
        return out


CONDITIONS = [f"{s}_{w}" for s in CONFIG["increasing"]["smoothers"]
              for w in CONFIG["increasing"]["windows"]]
ACCELERATIONS = ["RAW", "QUAD"]


def _start(f: Features) -> np.ndarray:
    return f.year >= CONFIG["first_year"]


def cells(f: Features) -> list[Cell]:
    """The 79 entry cells, in the order of the plan's table."""
    c = CONFIG
    frames, types, quiet = c["frames"], c["types"], c["quiet"]
    from_start = _start(f)[:, None]
    ends = f.month_end[:, None] & from_start & f.eligible
    out: list[Cell] = []

    def add(name, block, mask, **more):
        t, i = np.nonzero(mask)
        out.append(Cell(name, block, t, i, **more))

    def daily(state, g):
        return f.onset(state, g) & f.eligible & from_start

    states = {}
    for kind in types:
        for n in frames:
            state = f.joint(kind, n)
            if kind == "R" or n == c["one_leg_frame"]:
                states[kind, n] = state
            add(f"A_{kind}_{n}", "A", daily(state, quiet["default"]),
                meta={"type": kind, "frame": n})
    n = c["one_leg_frame"]
    for kind in types:
        for leg in ("M", "S"):
            add(f"B_{kind}_{leg}", "B", daily(f.state(kind, leg, n), quiet["default"]),
                meta={"type": kind, "leg": leg})
    for kind in types:
        for g in (quiet["short"], quiet["long"]):
            add(f"C_{kind}_{g}", "C", daily(states[kind, n], g), meta={"type": kind, "quiet": g})

    conditions = {name: f.condition(name) for name in CONDITIONS + ACCELERATIONS}
    f.conditions = conditions
    wait = c["increasing"]["wait"]
    recent = {leg: rolling_sum(f.x[leg], 5) / 5 for leg in ("M", "S")}
    for frame in (63, 126):
        begun = f.onset(states["R", frame], quiet["default"]) & f.eligible
        base = lag(begun, wait, False) & f.eligible & from_start
        name = f"D_{frame}_base"
        add(name, "D", base, meta={"frame": frame})
        if frame == 63:
            for cond in CONDITIONS:
                add(f"D_63_{cond}", "D", base & conditions[cond], base=name, kind="rising",
                    meta={"frame": 63, "condition": cond})
        gap = np.ones(base.shape, dtype=bool)
        for leg in ("M", "S"):
            gap &= recent[leg] > lag(f.x[leg], wait, np.inf)
        add(f"D_{frame}_GAP", "D", base & gap, base=name, kind="rising",
            meta={"frame": frame, "condition": "GAP"})
        if frame == 63:
            for cond in ACCELERATIONS:
                add(f"D_63_{cond}", "D", base & conditions[cond], base=name,
                    kind="acceleration", meta={"frame": 63, "condition": cond})
    level = {k: states["R", k][0] & states["R", k][1] for k in frames}
    lf = c["level_frame"]
    for cond in [f"SLP_{w}" for w in c["increasing"]["windows"]] + ACCELERATIONS:
        add(f"E_{cond}", "E", ends & level[lf] & conditions[cond], base=f"F_{lf}",
            kind="acceleration" if cond in ACCELERATIONS else "rising",
            meta={"condition": cond})
    for k in frames:
        add(f"F_{k}", "F", ends & level[k], meta={"frame": k})
    edges = [0, *c["ages"]["edges"], 10 ** 9]
    for k in c["ages"]["frames"]:
        age = f.age(states["R", k])
        for lo, hi in zip(edges[:-1], edges[1:], strict=True):
            label = f"{lo + 1}-{hi}" if hi < 10 ** 9 else f"over{lo}"
            add(f"G_{k}_{label}", "G", ends & (age > lo) & (age <= hi),
                meta={"frame": k, "age": label})
    number = sum(level[k].astype(int) for k in frames)
    known = np.logical_and.reduce([states["R", k][1] for k in frames])
    for k in range(5):
        add(f"H_{k}", "H", ends & known & (number == k), meta={"count": k})
    for k in c["thresholds"]["frames"]:
        for value in c["thresholds"]["values"]:
            add(f"T_{k}_{value}", "T", daily(f.joint("R", k, value), quiet["default"]),
                meta={"frame": k, "threshold": value})
    return out


def shown(f: Features) -> list[Cell]:
    """The momentum rows beside the cells (not counted)."""
    ends = f.month_end[:, None] & _start(f)[:, None] & f.eligible
    k = CONFIG["momentum"]["groups"]
    out = []
    for name, mask in (("top fifth 12-1", f.fifth == k - 1),
                       ("top tenth 12-1", f.groups(f.mom, 10) == 9),
                       ("top fifth 6 months", f.groups(f.mom6, k) == k - 1)):
        t, i = np.nonzero(ends & mask)
        out.append(Cell(name, "shown", t, i))
    return out

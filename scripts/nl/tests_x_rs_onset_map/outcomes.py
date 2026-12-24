"""Forward readings, baselines and exits (plan, sections 5 and 6). Row t = the signal day; the
fill is the close of t + 1. Readings chosen before any real result was computed:

* No real close on t + 1: no fill, the stock leaves the event list and the baselines of that day.
* A series that ends in the window earns SPY's return after its last close; in an exit study the
  trade ends on the last close. An exit order on a day without a close takes the last level.
* The largest relative gain is measured on return minus SPY from the fill, zero at the fill.
"""

from __future__ import annotations

import numpy as np

from .core import CONFIG, Features

CAP = CONFIG["exits"]["cap"]


def valued(f: Features, last_day_return: float = 0.0) -> np.ndarray:
    """Level of one share, moved into SPY after the series' last close."""
    level = f.level.copy()
    spy = f.data.spy
    for j in np.flatnonzero((f.last >= 0) & (f.last < len(level) - 1)):
        k = f.last[j]
        level[k + 1:, j] = level[k, j] * (1 + last_day_return) * spy[k + 1:] / spy[k]
    return level


class Outcomes:
    """f^M and its two baselines for every signal day and stock, per horizon."""

    def __init__(self, f: Features, horizons=None, beside: bool = True):
        self.f = f
        self.v = valued(f)
        self.spy = f.data.spy
        self.fill = lag_forward(f.has, 1, False)
        self.pool = f.eligible & self.fill
        self.horizons = list(horizons or CONFIG["horizons"])
        self.fm, self.base, self.e1, self.e2 = {}, {}, {}, {}
        for h in self.horizons:
            self.fm[h], self.base[h], self.e1[h], self.e2[h] = self.excess(self.v, h)
        if beside:
            self.fs, self.fb = {}, {}
            self._others()

    def excess(self, v: np.ndarray, h: int):
        start, stop = lag_forward(v, 1), lag_forward(v, 1 + h)
        market = lag_forward(self.spy, 1 + h) / lag_forward(self.spy, 1)
        fm = np.where(self.fill, stop / start - market[:, None], np.nan)
        use = self.pool & np.isfinite(fm)
        x = np.where(use, fm, 0.0)
        with np.errstate(invalid="ignore", divide="ignore"):
            base = x.sum(axis=1) / use.sum(axis=1)
            e2 = np.full(fm.shape, np.nan)
            for g in range(CONFIG["momentum"]["groups"]):
                own = use & (self.f.fifth == g)
                n, total = own.sum(axis=1)[:, None], (x * own).sum(axis=1)[:, None]
                other = (total - x) / np.where(n > 1, n - 1, np.nan)
                e2 = np.where(own, fm - other, e2)
        return (fm.astype(np.float32), base, (fm - base[:, None]).astype(np.float32),
                e2.astype(np.float32))

    def _others(self) -> None:
        """f^S (sector mean compounded) and f^b (market times beta)."""
        f = self.f
        path = np.cumsum(np.log1p(np.where(np.isfinite(f.m), f.m, 0.0)), axis=0)
        n = CONFIG["noise"]
        r = np.where(np.isfinite(f.r), f.r, 0.0)
        s = f.r_spy[:, None]

        def mean(a):
            c = np.cumsum(a, axis=0)
            c[n:] = c[n:] - c[:-n].copy()
            return c / n

        with np.errstate(invalid="ignore", divide="ignore"):
            average = mean(s)
            var = mean(s * s) - average ** 2
            beta = (mean(r * s) - mean(r) * average) / var
        beta[f.obs < n] = np.nan
        for h in self.horizons:
            market = (lag_forward(self.spy, 1 + h) / lag_forward(self.spy, 1))[:, None]
            own = self.fm[h] + market
            sector = np.exp(lag_forward(path, 1 + h) - lag_forward(path, 1))
            self.fs[h] = (own - sector).astype(np.float32)
            self.fb[h] = (own - 1.0 - beta * (market - 1.0)).astype(np.float32)

    def pool_path(self, length: int = CAP) -> np.ndarray:
        """day x (0..length): mean over the day's eligible, filled stocks of f^M."""
        start = lag_forward(self.v, 1)
        n = self.pool.sum(axis=1)
        out = np.full((len(self.v), length + 1), np.nan)
        days = np.flatnonzero((n > 0) & (self.f.year >= CONFIG["first_year"]))
        for t in days:
            use = np.flatnonzero(self.pool[t])
            piece = self.v[t + 1:t + 2 + length, use] / start[t, use]
            market = self.spy[t + 1:t + 2 + length] / self.spy[t + 1]
            out[t, :len(piece)] = piece.mean(axis=1) - market
        return out


def lag_forward(a: np.ndarray, k: int, fill=np.nan) -> np.ndarray:
    out = np.full(a.shape, fill, dtype=np.result_type(a, type(fill)))
    if k < len(a):
        out[:-k] = a[k:]
    return out


EXITS = ([f"average_{n}" for n in CONFIG["exits"]["average"]]
         + [f"fall_{k}" for k in CONFIG["exits"]["fall"]]
         + [f"time_{h}" for h in CONFIG["exits"]["time"]]
         + ["give_back_third", "give_back_half", "run_over"])
LINE_EXITS = [e for e in EXITS if not e.startswith("time_")]


class Line:
    """One relative line per column with what the exits read: the line, its standard deviation and
    its moving averages."""

    def __init__(self, x: np.ndarray, sd: np.ndarray, last: np.ndarray):
        self.x, self.sd, self.last = x, sd, last
        c = np.cumsum(x, axis=0)
        self.mean = {}
        for n in CONFIG["exits"]["average"]:
            total = c.copy()
            total[n:] -= c[:-n]
            self.mean[n] = total / n


def holding(line: Line, t: np.ndarray, i: np.ndarray, frame: int, length: int,
            names=None) -> tuple[dict, dict, np.ndarray]:
    """Sessions from the fill to the exit per rule, whether the exit was seen, and the last session
    that could be seen (end of the series, of the data or ``length``)."""
    c = CONFIG["exits"]
    names = names or EXITS
    n = len(t)
    if n == 0:
        none = np.zeros(0, dtype=int)
        return {k: none for k in names}, {k: none.astype(bool) for k in names}, none
    end = np.minimum(line.last[i] - (t + 1), length)
    rows = (t + 1)[:, None] + np.arange(length + 1)[None, :]
    seen = np.arange(length + 1)[None, :] <= end[:, None]
    rows = np.minimum(rows, len(line.x) - 1)
    cols = i[:, None]
    x = np.where(seen, line.x[rows, cols], np.nan)
    q = (line.sd[t, i] * np.sqrt(21))[:, None]
    high = np.fmax.accumulate(x, axis=1)
    out, exit_seen = {}, {}

    def put(name, trigger):
        trigger &= seen
        hit = trigger.any(axis=1)
        k = trigger.argmax(axis=1) + 1
        good = hit & (k <= end)
        out[name], exit_seen[name] = np.where(good, k, end), good

    with np.errstate(invalid="ignore"):
        for name in names:
            head, _, tail = name.partition("_")
            if head == "average":
                mean = line.mean[int(tail)][rows, cols]
                above = np.logical_or.accumulate(x > mean, axis=1)
                put(name, above & (x < mean))
            elif head == "fall":
                put(name, x <= high - int(tail) * q)
            elif head == "time":
                k = np.full(n, int(tail))
                out[name], exit_seen[name] = np.minimum(k, end), k <= end
            elif head == "give":
                part = c["give_back"][0 if tail.endswith("third") else 1]
                gain, peak = x - x[:, :1], high - x[:, :1]
                on = peak >= c["give_back_from"] * q
                put(name, np.where(on, gain <= peak * (1 - part),
                                   gain <= -c["give_back_from"] * q))
            else:
                past = line.x[np.maximum(rows - frame, 0), cols]
                put(name, x < past)
    return out, exit_seen, end


class ExitStudy:
    """Everything the exit cells need for one set of entries."""

    def __init__(self, o: Outcomes, line: Line, pool: np.ndarray, t, i, frame: int):
        ok = o.pool[t, i]
        ok &= t + 1 + CAP < len(o.v)
        self.t, self.i = t[ok], i[ok]
        t, i = self.t, self.i
        self.hold, self.seen, _ = holding(line, t, i, frame, CAP)
        rows = (t + 1)[:, None] + np.arange(CAP + 1)[None, :]
        spy = o.spy[rows]
        self.path = o.v[rows, i[:, None]] / o.v[t + 1, i][:, None] - spy / spy[:, :1]
        self.best = self.path.max(axis=1) if len(t) else np.zeros(0)
        self.pool = pool[t]
        self.o = o

    def at(self, hold: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(relative gain, gain minus the mean of the day's eligible stocks) after ``hold``."""
        rows = np.arange(len(hold))
        gain = self.path[rows, hold]
        return gain, gain - self.pool[rows, hold]

    def after(self, hold: np.ndarray) -> np.ndarray:
        """Relative return in the sessions after the exit (NaN beyond the data)."""
        k = CONFIG["exits"]["after"]
        a, b = self.t + 1 + hold, self.t + 1 + hold + k
        good = b < len(self.o.v)
        b = np.minimum(b, len(self.o.v) - 1)
        v, spy = self.o.v, self.o.spy
        return np.where(good, v[b, self.i] / v[a, self.i] - spy[b] / spy[a], np.nan)

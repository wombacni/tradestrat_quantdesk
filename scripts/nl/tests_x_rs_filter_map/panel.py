"""The panel of the second map and the study built on it: base events, outcomes, winners.

A panel is prices, members, sectors and SPY (``Data`` of the first map) plus day x stock tables that
may be missing (None): traded dollar volume, results days, sales growth and its change, insider
buys, change in 13F managers, and the daily values taken from minute bars. A row of a table holds
what is known at that day's close, so that cutting rows cuts knowledge.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_x_rs_onset_map import core
from tests_x_rs_onset_map.outcomes import Outcomes

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "rs_filter.yaml").read_text())
TABLES = ("dv", "results", "sales_growth", "sales_change", "insider", "breadth", "close_raw")
MINUTES = ("first", "last", "at1530", "rv5", "volume", "early_volume", "late_volume", "vwap",
           "half_day")


@dataclass
class Panel:
    data: core.Data
    dv: np.ndarray | None = None            # traded dollar volume
    results: np.ndarray | None = None       # True on the reaction day of a results filing
    sales_growth: np.ndarray | None = None  # latest quarter filed, on the year
    sales_change: np.ndarray | None = None  # minus the same for the quarter before
    insider: np.ndarray | None = None       # open-market buys known and filed in the last 182 days
    breadth: np.ndarray | None = None       # change in the number of 13F managers
    close_raw: np.ndarray | None = None     # close as traded, for LAST30
    minutes: dict | None = None             # name -> day x stock, last column of each: SPY
    notes: dict = field(default_factory=dict)

    def cut(self, cutoff) -> Panel:
        n = int(self.data.days.searchsorted(pd.Timestamp(cutoff), side="right"))
        keep = np.isfinite(self.data.close[:n]).any(axis=0)
        tables = {k: None if getattr(self, k) is None else getattr(self, k)[:n][:, keep]
                  for k in TABLES}
        minutes = None if self.minutes is None else {
            k: v[:n][:, np.r_[keep, True]] for k, v in self.minutes.items()}
        return replace(self, data=self.data.cut(cutoff), minutes=minutes, **tables)


@dataclass
class Events:
    """The base events of one kind, all years (years before 2005 only feed the medians)."""

    name: str
    frame: int
    t: np.ndarray
    i: np.ndarray


class Periods:
    """Which signal days count in which half at which horizon (windows end inside the block)."""

    def __init__(self, days: pd.DatetimeIndex, halves=None):
        year = np.asarray(days.year)
        self.n = len(days)
        self.stop = {}
        for half, blocks in (halves or CONFIG["halves"]).items():
            stop = np.full(self.n, -1)
            for a, b in blocks:
                inside = (year >= a) & (year <= b)
                if inside.any():
                    stop[inside] = np.flatnonzero(inside).max()
            self.stop[half] = stop
        for name, first in (("all", CONFIG["first_year"]), ("late", 2011)):
            self.stop[name] = np.where(year >= first, self.n - 1, -1)
        first = np.asarray(days >= pd.Timestamp(CONFIG["intraday"]["first"]))
        self.stop["intraday"] = np.where(first, self.n - 1, -1)

    def ok(self, sample: str, horizon: int) -> np.ndarray:
        return np.arange(self.n) + 1 + horizon <= self.stop[sample]


SAMPLES = ("search", "held", "all", "late")


def base_events(f: core.Features) -> dict[str, Events]:
    quiet = core.CONFIG["quiet"]["default"]
    out = {}
    for name, (kind, frame) in CONFIG["bases"].items():
        state = f.joint("R", frame)
        mask = (f.onset(state, quiet) if kind == "onset"
                else state[0] & state[1] & f.month_end[:, None])
        t, i = np.nonzero(mask & f.eligible)
        out[name] = Events(name, frame, t, i)
    return out


def tails(o: Outcomes, horizon: int = 252) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """day x stock: known, among the best 5% and among the worst 5% of the day's eligible, filled
    stocks by f^M (both rounded up)."""
    fm = np.where(o.pool, o.fm[horizon], np.nan)
    known = np.isfinite(fm)
    n = known.sum(axis=1)
    k = np.ceil(CONFIG["tail"] * n - 1e-9).astype(int)[:, None]
    order = np.argsort(np.where(known, -fm, np.inf), axis=1, kind="stable")
    rank = np.empty_like(order)
    np.put_along_axis(rank, order, np.arange(fm.shape[1])[None, :], axis=1)
    return known, known & (rank < k), known & (rank >= n[:, None] - k)


class Study:
    """Features, base events and outcomes of a panel."""

    def __init__(self, panel: Panel):
        self.panel = panel
        self.f = core.Features(panel.data)
        self.bases = base_events(self.f)
        self.f.max_cache.clear()
        self.o = Outcomes(self.f, CONFIG["horizons"], beside=False)
        self.known, self.best, self.worst = tails(self.o)
        self.periods = Periods(panel.data.days)

    def values(self, events: Events) -> dict[str, np.ndarray]:
        """The outcomes at the events."""
        t, i = events.t, events.i
        known = self.known[t, i]
        return {"e2_126": self.o.e2[126][t, i].astype(float),
                "e2_252": self.o.e2[252][t, i].astype(float),
                "best": np.where(known, self.best[t, i], np.nan),
                "worst": np.where(known, self.worst[t, i], np.nan),
                "e1_126": self.o.e1[126][t, i].astype(float),
                "e1_252": self.o.e1[252][t, i].astype(float),
                "fM_126": self.o.fm[126][t, i].astype(float),
                "fM_252": self.o.fm[252][t, i].astype(float)}

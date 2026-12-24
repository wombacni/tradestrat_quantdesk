"""Forward readings on a panel with dead names. As in the first map (fill at the close of t+1,
return minus the market), except that a series that ends pays its delisting return on the day after
its last close and earns the market from then on.
"""

from __future__ import annotations

import numpy as np
from tests_x_rs_onset_map import core
from tests_x_rs_onset_map import outcomes as first


def valued(f: core.Features, pay: np.ndarray) -> np.ndarray:
    """Level of one share; after the last close: that close x (1 + ``pay``), then the market."""
    level, spy = f.level.copy(), f.data.spy
    for j in np.flatnonzero((f.last >= 0) & (f.last < len(level) - 1)):
        k = f.last[j]
        level[k + 1:, j] = level[k, j] * (1 + pay[j]) * spy[k + 1:] / spy[k]
    return level


def against(fm: np.ndarray, use: np.ndarray, group: np.ndarray) -> np.ndarray:
    """``fm`` minus the mean of the other stocks of the same day and group (-1: no group)."""
    out = np.full(fm.shape, np.nan, dtype=np.float32)
    k = int(group.max()) + 1
    if k <= 0:
        return out
    ok = use & np.isfinite(fm) & (group >= 0)
    t, i = np.nonzero(ok)
    key = t * k + group[t, i]
    x = fm[t, i].astype(float)
    n = np.bincount(key, minlength=len(fm) * k)
    total = np.bincount(key, weights=x, minlength=len(fm) * k)
    with np.errstate(invalid="ignore", divide="ignore"):
        other = (total[key] - x) / np.where(n[key] > 1, n[key] - 1, np.nan)
    out[t, i] = x - other
    return out


class Outcomes(first.Outcomes):
    """e1, e2 as before; ``e_vol``: against the same volatility fifth; ``e2_vol``: against stocks
    of the same momentum fifth and the same volatility fifth."""

    def __init__(self, f: core.Features, pay: np.ndarray, horizons, beside: bool = False):
        self.f = f
        self.v = valued(f, pay)
        self.spy = f.data.spy
        self.fill = first.lag_forward(f.has, 1, False)
        self.pool = f.eligible & self.fill
        self.horizons = list(horizons)
        self.fm, self.base, self.e1, self.e2 = {}, {}, {}, {}
        self.e_vol, self.e2_vol = {}, {}
        both = np.where((f.fifth >= 0) & (f.vol_fifth >= 0),
                        f.fifth * core.CONFIG["momentum"]["groups"] + f.vol_fifth, -1)
        for h in self.horizons:
            self.fm[h], self.base[h], self.e1[h], self.e2[h] = self.excess(self.v, h)
            self.e_vol[h] = against(self.fm[h], self.pool, f.vol_fifth)
            self.e2_vol[h] = against(self.fm[h], self.pool, both)
        if beside:
            self.fs, self.fb = {}, {}
            self._others()

    def table(self, reading: str, h: int) -> np.ndarray:
        return {"e1": self.e1, "e2": self.e2, "e_vol": self.e_vol, "e2_vol": self.e2_vol,
                "fM": self.fm}[reading][h]

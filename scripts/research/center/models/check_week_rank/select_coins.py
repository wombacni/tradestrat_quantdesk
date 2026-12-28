"""Steps 3 to 5: which coins of which contract each decision takes."""

import numpy as np
import pandas as pd
from common import SCRATCH

from crypto_base import readings as rd
from tests_crypto_models import evaluate as ev
from tests_crypto_models.features import ranks


class Data:
    def __init__(self, filled: bool = True):
        g = np.load(SCRATCH / "grid.npz")
        u = np.load(SCRATCH / f"um_{'filled' if filled else 'unfilled'}.npz")
        self.g = {k: g[k] for k in g.files}
        self.um = {k: u[k] for k in u.files if k != "times"}
        self.times = pd.DatetimeIndex(u["times"])                      # perpetual rows (bar end)
        self.dec = pd.DatetimeIndex(self.g["times"])                   # decisions with forecasts, 2022 on
        self.row = self.times.get_indexer(self.dec)                    # their perpetual row
        assert (self.row >= 0).all()
        self.use = self.g["use"]
        self.traded = self.um["trades"] > 0
        # first live contract of the coin's asset, in table order
        c = np.cumsum(self.traded, axis=1, dtype=np.int32)
        live = (c - np.pad(c, ((0, 0), (24, 0)))[:, :c.shape[1]]) > 0
        chosen = np.full(self.use.shape, -1, dtype=np.int32)
        for j, a in enumerate(self.g["spot_asset"]):
            for k in np.flatnonzero(self.g["um_asset"] == a):
                free = (chosen[:, j] < 0) & live[k, self.row]
                chosen[free, j] = k
        self.chosen = chosen
        hs = np.where(chosen >= 0, self.um["hs"][np.maximum(chosen, 0), self.row[:, None]], np.nan)
        self.step4 = self.use & np.isfinite(hs)

    def takes(self, use: np.ndarray) -> list:
        v = ranks(self.g["vol"], use)
        return [v, v * v, ranks(self.g["beta"], use)]

    def final(self, mix: np.ndarray, use: np.ndarray | None = None, more: list | None = None) -> np.ndarray:
        """Step 3 on the one table of all decisions."""
        use = self.use if use is None else use
        return ev.neutral(mix, use, self.takes(use) + list(more or []))

    def fifths(self, score: np.ndarray, mask: np.ndarray) -> dict:
        """decision time -> (contracts of the best fifth, of the worst)."""
        top, low = rd.outer(score, mask & np.isfinite(score))
        out = {}
        for n, t in enumerate(self.dec):
            if top[n].any() and low[n].any():
                out[t] = (self.chosen[n][top[n]].copy(), self.chosen[n][low[n]].copy())
        return out

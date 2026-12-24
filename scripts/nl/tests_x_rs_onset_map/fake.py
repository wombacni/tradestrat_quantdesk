"""Made-up panels: pure noise (every stock has the same expected return whatever its past), or with
planted episodes in which a stock goes on beating its sector and the market."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .core import Data


def panel(seed: int, stocks: int = 700, start: str = "2000-01-03", end: str = "2018-12-31",
          planted: float = 0.0, length: int = 250, sectors: int = 11) -> Data:
    """``planted``: extra daily return during an episode of ``length`` sessions; a stock begins one
    about every five years."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    n = len(days)
    market = 0.0003 + 0.010 * rng.standard_t(5, n) / np.sqrt(5 / 3)
    group = 0.006 * rng.standard_normal((n, sectors))
    sector = rng.integers(0, sectors, stocks)
    noise = rng.uniform(0.008, 0.028, stocks)
    own = rng.standard_t(5, (n, stocks)) / np.sqrt(5 / 3) * noise
    r = market[:, None] + group[:, sector] + own
    if planted:
        begin = rng.random((n, stocks)) < 1 / 1250
        count = np.cumsum(begin, axis=0)
        count[length:] -= count[:-length].copy()
        r += planted * (count > 0)
    r = np.clip(r, -0.5, 0.5)
    close = 50 * np.cumprod(1 + r, axis=0)
    member = np.zeros((n, stocks), dtype=bool)
    for j in range(stocks):
        first = 0 if rng.random() < 0.6 else int(rng.integers(0, n - 300))
        last = n if rng.random() < 0.75 else int(rng.integers(first + 250, n + 1))
        close[:first, j] = np.nan
        close[last:, j] = np.nan
        joined = first if rng.random() < 0.6 else int(rng.integers(first, last))
        member[joined:last, j] = True
    holes = rng.random((n, stocks)) < 0.0003
    close[holes] = np.nan
    return Data(days, [f"S{j}" for j in range(stocks)], close, close.copy(), member,
                np.broadcast_to(sector, (n, stocks)).copy(), 100 * np.cumprod(1 + market))

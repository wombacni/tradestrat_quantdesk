"""Made-up panels for the third map: a market with a crisis, sectors, a factor that moves recent
winners together (zero on average), unequal own volatility, series that end with a pay-off, suspect
closes and filings. No effect unless one is planted:

* ``sales``: extra daily return while a stock's sales growth is rising
* ``episodes``: extra daily return during spells of about a year in which a stock goes on winning
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_x_rs_onset_map.core import Data

from .data import Panel
from .settings import CONFIG


def panel(seed: int, stocks: int = 800, sales: float = 0.0, episodes: float = 0.0,
          momentum: float = 0.003, sectors: int = 11, start: str = "2016-01-04",
          end: str = "2021-12-31") -> Panel:
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    n = len(days)
    storm = np.ones(n)
    at = int(rng.integers(n // 3, 2 * n // 3))
    storm[at:at + 45] = 3.0
    market = 0.0004 + 0.009 * storm * rng.standard_t(5, n) / np.sqrt(5 / 3)
    group = 0.006 * storm[:, None] * rng.standard_normal((n, sectors))
    sector = rng.integers(0, sectors, stocks)
    noise = rng.uniform(0.012, 0.036, stocks)
    beta = rng.uniform(0.7, 1.5, stocks)
    r = market[:, None] * beta + 0.0004 * (1 - beta) + group[:, sector] \
        + rng.standard_t(5, (n, stocks)) / np.sqrt(5 / 3) * noise * np.sqrt(storm)[:, None]
    phase = rng.integers(0, 63, stocks)
    spell = (np.arange(n)[:, None] + phase) // 63
    rising = rng.random((spell.max() + 1, stocks))[spell, np.arange(stocks)] - 0.5
    r[1:] += sales * (rising[:-1] > 0)
    if episodes:
        begin = rng.random((n, stocks)) < 1 / 1000
        count = np.cumsum(begin, axis=0)
        count[250:] -= count[:-250].copy()
        r += episodes * (count > 0)
    shock = momentum * storm * rng.standard_normal(n)
    c = np.cumsum(r, axis=0)
    for t in range(253, n, 21):
        past = c[t - 1] - c[t - 253]
        load = 2 * past.argsort().argsort() / (stocks - 1) - 1
        r[t:t + 21] += shock[t:t + 21, None] * load
        c[t:t + 21] = c[t - 1] + np.cumsum(r[t:t + 21], axis=0)
    close = 50 * np.cumprod(1 + np.clip(r, -0.5, 0.5), axis=0)
    member = np.zeros((n, stocks), dtype=bool)
    end_row = np.full(stocks, n)
    pay = np.zeros(stocks)
    for j in range(stocks):
        first = 0 if rng.random() < 0.7 else int(rng.integers(0, n - 320))
        last = n if rng.random() < 0.8 else int(rng.integers(first + 300, n + 1))
        close[:first, j] = np.nan
        close[last:, j] = np.nan
        joined = first if rng.random() < 0.6 else int(rng.integers(first, last))
        member[joined:last, j] = True
        if last < n:
            end_row[j] = last - 1
            pay[j] = 0.0 if rng.random() < 0.9 else -0.55
    suspect = (rng.random((n, stocks)) < 0.001) & np.isfinite(close)
    member &= ~suspect
    change = np.where(rng.random(stocks) < 0.05, np.nan, rising)
    data = Data(days, [f"S{j}" for j in range(stocks)], close, close.copy(), member,
                np.broadcast_to(sector, (n, stocks)).copy(), 100 * np.cumprod(1 + market))
    kinds = [CONFIG["delisting"]["headline"], *CONFIG["delisting"]["beside"]]
    gone = end_row < n
    pays = {kinds[0]: pay, "flat_30": np.where(gone, -0.30, 0.0),
            "strict_v1": np.where(gone & (pay < 0), -1.0, 0.0)}
    dv = np.broadcast_to(np.exp(rng.normal(16.8, 0.8, stocks)), (n, stocks)).copy()
    return Panel(data, suspect, change, pays, end_row, dv, change)

"""Made-up panels for the second map: a market, sectors, a factor that moves recent winners together
(its return is zero on average), own noise; volume, results days, filings and minute values at
random. ``even``: every stock has the same own volatility, so that no filter can pick a tail.
``planted``: extra daily return of stocks whose sales growth is rising; ``combined``: of stocks for
which exactly one of "sales rising" and "insider bought" is true."""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_x_rs_onset_map.core import Data

from .panel import Panel


def panel(seed: int, stocks: int = 600, start: str = "2000-01-03", end: str = "2021-12-31",
          even: bool = True, planted: float = 0.0, combined: float = 0.0, sectors: int = 11,
          minutes: bool = True, momentum: float = 0.004) -> Panel:
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    n = len(days)
    market = 0.0003 + 0.010 * rng.standard_t(5, n) / np.sqrt(5 / 3)
    group = 0.006 * rng.standard_normal((n, sectors))
    sector = rng.integers(0, sectors, stocks)
    noise = np.full(stocks, 0.016) if even else rng.uniform(0.008, 0.028, stocks)
    own = rng.standard_t(5, (n, stocks)) / np.sqrt(5 / 3) * noise
    # filings: a state that lasts a year on average, known at once
    phase = rng.integers(0, 252, stocks)
    spell = (np.arange(n)[:, None] + phase) // 252
    rising = rng.random((spell.max() + 1, stocks))[spell, np.arange(stocks)] - 0.5
    phase = rng.integers(0, 126, stocks)
    spell = (np.arange(n)[:, None] + phase) // 126
    bought = (rng.random((spell.max() + 1, stocks))[spell, np.arange(stocks)] < 0.3).astype(float)
    drift = planted * (rising > 0) + combined * ((rising > 0) != (bought > 0))
    r = market[:, None] + group[:, sector] + own
    r[1:] += drift[:-1]
    if momentum:                       # loading: the rank of the last 252 days' return, monthly
        shock = momentum * rng.standard_normal(n)
        c = np.cumsum(r, axis=0)
        for t in range(253, n, 21):
            past = c[t - 1] - c[t - 253]
            load = 2 * past.argsort().argsort() / (stocks - 1) - 1
            r[t:t + 21] += shock[t:t + 21, None] * load
            c[t:t + 21] = c[t - 1] + np.cumsum(r[t:t + 21], axis=0)
    r = np.clip(r, -0.5, 0.5)
    close = 50 * np.cumprod(1 + r, axis=0)
    member = np.zeros((n, stocks), dtype=bool)
    alive = np.zeros((n, stocks), dtype=bool)
    for j in range(stocks):
        first = 0 if rng.random() < 0.6 else int(rng.integers(0, n - 300))
        last = n if rng.random() < 0.75 else int(rng.integers(first + 250, n + 1))
        alive[first:last, j] = True
        joined = first if rng.random() < 0.6 else int(rng.integers(first, last))
        member[joined:last, j] = True
    close[~alive] = np.nan
    size = np.exp(rng.normal(18, 1.0, stocks))
    dv = np.where(alive, size * np.exp(rng.normal(0, 0.4, (n, stocks))), np.nan)
    offset = rng.integers(0, 63, stocks)
    results = ((np.arange(n)[:, None] + offset) % 63 == 0) & alive
    known = np.arange(n)[:, None]
    quarter = (known + offset) // 63
    managers = rng.normal(0, 30, (quarter.max() + 1, stocks))[quarter, np.arange(stocks)]
    spy = 100 * np.cumprod(1 + market)
    data = Data(days, [f"S{j}" for j in range(stocks)], close, close.copy(), member,
                np.broadcast_to(sector, (n, stocks)).copy(), spy)
    hide = lambda a, day: np.where(alive & (days >= day)[:, None], a, np.nan)  # noqa: E731
    bars = None
    if minutes:
        everything = np.column_stack([close, spy])
        step = np.vstack([np.zeros(stocks + 1), np.log(everything[1:] / everything[:-1])])
        share = rng.beta(4, 3, step.shape)
        since = (days >= "2016-01-04")[:, None]
        first = np.where(since, everything / np.exp(step * share), np.nan)
        volume = np.where(since & np.isfinite(everything), 1e6, np.nan)
        bars = {"first": first, "last": np.where(since, everything, np.nan),
                "at1530": np.where(since, everything / np.exp(
                    rng.normal(0, 0.003, step.shape)), np.nan),
                "rv5": np.where(since, 1e-4 * rng.gamma(4, 0.5, step.shape), np.nan),
                "volume": volume, "early_volume": volume * rng.beta(20, 80, step.shape),
                "late_volume": volume * rng.beta(20, 80, step.shape),
                "vwap": first * np.exp(rng.normal(0, 0.002, step.shape)),
                "half_day": np.zeros(step.shape)}
    return Panel(data, dv=dv, results=results, sales_growth=hide(rising + 0.05, "2011-01-03"),
                 sales_change=hide(rising, "2011-01-03") if not (planted or combined)
                 else np.where(alive, rising, np.nan),
                 insider=hide(bought, "2006-07-03") if not combined
                 else np.where(alive, bought, np.nan),
                 breadth=hide(managers, "2013-11-15"), close_raw=close.copy(), minutes=bars)

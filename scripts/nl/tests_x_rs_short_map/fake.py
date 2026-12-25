"""Made-up panels of the real shape: for the tests, the noise check and the power statement.

Returns have a market and a sector part, unequal volatility, a crisis in March 2020 and series
that end. Half-hour returns add up to the day's session return and carry no information about
later days. ``lead`` plants a drift (per week) in the stocks that led their sector over the 21
sessions to two days before; ``steady`` plants it only in leaders with many up-days against their
sector.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import MARKET, K
from .settings import CONFIG

SECTORS = 11


def make(seed: int, stocks: int = 300, start="2016-01-04", end="2021-12-31", lead: float = 0.0,
         steady: float = 0.0, minutes: bool = True) -> dict:
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    n, m = len(days), stocks
    names = [f"SYN{i:04d}" for i in range(m)]
    sector = rng.integers(0, SECTORS, m)
    sigma = 0.012 * np.exp(rng.normal(0, 0.45, m))
    crisis = np.where((days >= "2020-02-20") & (days <= "2020-04-30"), 3.5, 1.0)
    market = rng.normal(0.0003, 0.009, n) * crisis
    sec = rng.normal(0, 0.006, (n, SECTORS)) * crisis[:, None]
    noise = rng.standard_t(5, (n, m)) * sigma * crisis[:, None] / np.sqrt(5 / 3)
    # the last term: volatile stocks lead more often and would else have the higher mean return
    logret = market[:, None] + sec[:, sector] + noise - (sigma * crisis[:, None]) ** 2 / 2
    if lead or steady:
        cum = np.zeros((n + 1, m))
        ups = np.zeros((n + 1, m))
        for d in range(n):
            if d >= 24:
                own = cum[d - 1] - cum[d - 22]
                tot = np.bincount(sector, weights=own, minlength=SECTORS)
                cnt = np.bincount(sector, minlength=SECTORS)
                xs = own - (tot[sector] - own) / np.maximum(cnt[sector] - 1, 1)
                top = xs >= np.quantile(xs, 0.8)
                drift = lead / 5 * top
                if steady:
                    share = (ups[d - 1] - ups[d - 22]) / 21
                    drift = drift + steady / 5 * (top & (share >= np.quantile(share[top], 2 / 3)))
                logret[d] += drift
            cum[d + 1] = cum[d] + logret[d]
            tot = np.bincount(sector, weights=logret[d], minlength=SECTORS)
            cnt = np.bincount(sector, minlength=SECTORS)
            ups[d + 1] = ups[d] + (logret[d] > (tot[sector] - logret[d])
                                   / np.maximum(cnt[sector] - 1, 1))
    close = 30 * np.exp(rng.normal(0, 0.5, m)) * np.exp(np.cumsum(logret, axis=0))
    ended = rng.random(m) < 0.08
    last = np.where(ended, rng.integers(400, n - 30, m), n)
    for i in np.flatnonzero(ended):
        close[last[i] + 1:, i] = np.nan
    size = np.exp(rng.normal(np.log(2e7), 1.1, m))
    dollars = size * np.exp(rng.normal(0, 0.5, (n, m)))
    dollars[~np.isfinite(close)] = np.nan
    news = rng.random((n, m)) < 1 / 63
    prices = pd.DataFrame(close, index=days, columns=names).rename_axis("date")
    step = prices.pct_change(fill_method=None).to_numpy()
    prices[MARKET] = 100 * np.cumprod(1 + np.nan_to_num(np.nanmean(step, axis=1)))
    c = CONFIG["floor"]
    dv = pd.DataFrame(dollars).rolling(c["sessions"], min_periods=c["least"]).median().shift(1)
    tables = {"member": np.isfinite(close), "tradable": (dv >= c["dollar_volume"]).to_numpy(),
              "suspect": np.zeros((n, m), dtype=bool), "sector": np.tile(sector, (n, 1)),
              "dv": dv.to_numpy(), "dollars": dollars, "mid": np.tile(size > 3e7, (n, 1)),
              "news": news}
    # traded prices: another scale than the total-return level; the last minute bar misses the
    # close by the step of the closing auction
    own = np.random.default_rng([seed, 1])
    scale = own.uniform(0.8, 1.2, m)
    tables["raw"] = close * scale
    extra = {k: pd.DataFrame(v, index=days, columns=names).rename_axis("date")
             for k, v in tables.items()}
    pay = np.where(rng.random(m) < 0.25, -0.55, 0.0)
    extra["ends"] = pd.DataFrame({
        "label": np.array(names)[ended], "available": days[np.minimum(last[ended], n - 1)],
        "reason": "made up", "by_reason_v1": pay[ended],
        "flat_30": -0.30, "strict_v1": np.where(pay[ended] < 0, -1.0, 0.0)})
    out = {"prices": prices, "rf": pd.Series(0.0, index=days, name="rf"), "extra": extra,
           "minutes": None}
    if minutes:
        part = rng.dirichlet(np.ones(K + 1) * 2, (n, m))
        sign = rng.normal(0, 1, (n, m, K + 1))
        raw = sign * np.sqrt(part) * (sigma * crisis[:, None])[:, :, None]
        raw = raw - raw.mean(axis=2, keepdims=True) + (logret / (K + 1))[:, :, None]
        hp = np.exp(np.cumsum(raw, axis=2))                 # [night, 13 half-hours] -> levels
        last_bar = close * scale * np.exp(own.normal(0, 0.001, (n, m)))
        hp = hp / hp[:, :, -1:] * last_bar[:, :, None]
        thin = size < np.quantile(size, 1 / 3)
        hn = np.where(thin[None, :], rng.integers(4, K + 1, (n, m)), K).astype(np.int8)
        hn[~np.isfinite(close)] = 0
        hv = (dollars / 30)[:, :, None] * rng.dirichlet(np.ones(K) * 3, (n, m))
        out["minutes"] = {"names": names, "days": days, "hp": hp.astype(np.float32),
                          "hv": np.nan_to_num(hv).astype(np.float32), "hn": hn, "missing": []}
    return out

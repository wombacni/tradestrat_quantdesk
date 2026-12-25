"""Made-up panels of the real shape, for the tests, the noise check and the power statement.

Returns have a market, a sector, an industry and an own part, unequal volatility, a crisis in
March 2020 and series that end. ``gap``: in half of the industries the stocks come in twins. Two
twins share their own part, and a gap with that deviation (half-life ten sessions) opens and
closes between them: the pair structure that must be found. ``quiet_gap`` multiplies the gap while
the market is quiet. With ``gap=0`` no two stocks have anything in common but the market, the
sector and the industry, whose parts are random walks: nothing converges. One company has two share
classes. ``ratio``: how far the 15:30 price may differ from the close. ``bill``: T-bill a day.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import states
from .data import KINDS, SECTORS
from .settings import CONFIG

HEDGE = {"sic": {}, "sector": {s: f"SYNF{k:02d}" for k, s in enumerate(SECTORS)}}
CLASSES = [["SYN0000", "SYN0001"]]


def _gap(rng, n: int, m: int, half: float = 10.0) -> np.ndarray:
    keep = 0.5 ** (1 / half)
    shock = rng.normal(0, np.sqrt(1 - keep**2), (n, m))
    out = np.zeros((n, m))
    for t in range(1, n):
        out[t] = keep * out[t - 1] + shock[t]
    return out


def make(seed: int, stocks: int = 300, start="2016-01-04", end="2021-12-31", gap: float = 0.0,
         quiet_gap: float = 1.0, minutes: bool = True, ratio: float = 0.002,
         bill: float = 0.00004) -> dict:
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    n, m = len(days), stocks
    names = [f"SYN{i:04d}" for i in range(m)]
    groups = m // 10
    industry = np.arange(m) // 2 % groups                    # neighbours are in one industry
    sector = industry % len(SECTORS)
    sic = 1011 + industry * 13
    sic = np.where(sic % 100 == 0, sic + 1, sic)
    sigma = 0.014 * np.exp(rng.normal(0, 0.35, groups * 5))[np.arange(m) // 2]
    crisis = np.where((days >= "2020-02-20") & (days <= "2020-04-30"), 3.0, 1.0)
    before = pd.bdate_range(end=days[0] - pd.Timedelta(days=1), periods=1600)
    history = rng.normal(0.0003, 0.009, len(before))
    market = rng.normal(0.0003, 0.009, n) * crisis
    level = pd.Series(100 * np.exp(np.cumsum(np.r_[history, market])), index=before.append(days))
    sec = rng.normal(0, 0.005, (n, len(SECTORS))) * crisis[:, None]
    ind = rng.normal(0, 0.006, (n, groups)) * crisis[:, None]
    own = rng.standard_t(5, (n, m)) * sigma * crisis[:, None] / np.sqrt(5 / 3)
    # without the last term a volatile stock has the higher mean simple return than its calm fund,
    # and buying it against the fund would earn that without any tie
    own -= ((sigma * crisis[:, None]) ** 2 + (0.006 * crisis[:, None]) ** 2) / 2
    twin = np.zeros((n, m))
    if gap:
        tied = np.flatnonzero((industry % 2 == 0) & (np.arange(m) % 2 == 0)
                              & (np.arange(m) + 1 < m))
        own[:, tied + 1] = own[:, tied]
        width = np.full(n, gap)
        if quiet_gap != 1.0:
            width = width * np.where(states.market(level, days)["quiet"], quiet_gap, 1.0)
        twin[:, tied + 1] = _gap(rng, n, len(tied)) * width[:, None]
    own[:, 1] = own[:, 0]                                    # the two share classes
    twin[:, 0] = 0.0
    twin[:, 1] = _gap(rng, n, 1)[:, 0] * gap
    logs = np.cumsum(market[:, None] + sec[:, sector] + ind[:, industry] + own, axis=0) + twin
    price = 40 * np.exp(rng.normal(0, 0.4, m)) * np.exp(logs - logs[0])
    ended = rng.random(m) < 0.08
    last = np.where(ended, rng.integers(400, n - 30, m), n)
    for i in np.flatnonzero(ended):
        price[last[i] + 1:, i] = np.nan
    size = np.exp(rng.normal(np.log(6e7), 0.8, m))
    size[1] = size[0]
    dollars = size * np.exp(rng.normal(0, 0.4, (n, m)))
    dollars[~np.isfinite(price)] = np.nan
    funds = 50 * np.exp(np.cumsum(market[:, None] + sec, axis=0))
    prices = pd.DataFrame(np.column_stack([price, funds]), index=days,
                          columns=[*names, *HEDGE["sector"].values()]).rename_axis("date")
    company = np.arange(m)
    company[1] = 0
    scale = rng.uniform(0.8, 1.2, m)
    raw = price * scale
    tables = {"member": np.isfinite(price), "suspect": np.zeros((n, m), dtype=bool),
              "sic": np.tile(sic, (n, 1)), "sector": np.tile(sector, (n, 1)),
              "company": np.tile(company, (n, 1)), "price": raw, "dollars": dollars}
    extra = {k: pd.DataFrame(v, index=days, columns=names).rename_axis("date")
             for k, v in tables.items()}
    paid = np.where(rng.random(m) < 0.25, -0.55, 0.0)
    extra["ends"] = pd.DataFrame({
        "label": np.array(names)[ended], "available": days[np.minimum(last[ended], n - 1)],
        "reason": "made up", KINDS[0]: paid[ended], "flat_30": -0.30,
        "strict_v1": np.where(paid[ended] < 0, -1.0, 0.0)})
    extra["market"] = level.to_frame("SYNM").rename_axis("date")
    out = {"prices": prices, "rf": pd.Series(bill, index=days, name="rf"), "extra": extra,
           "minutes": None}
    if minutes:
        have = np.arange(m) % 5 != 4                         # one stock in five has no minute bars
        late = raw * np.exp(rng.normal(0, ratio, (n, m)))
        prev = np.vstack([raw[:1], raw[:-1]])
        first = prev * (raw / prev) ** rng.random((n, m))    # part of the move comes at night
        cols = np.flatnonzero(have)
        out["minutes"] = {"names": [names[i] for i in cols], "days": days,
                          "first": first[:, cols], "p1530": late[:, cols], "last": raw[:, cols]}
    return out


def panel(made: dict):
    """The :class:`data.Panel` of a made-up world, with a synthetic panel of the bench."""
    from bench.panel import synthetic_panel

    from .data import from_panel

    out = from_panel(made["prices"], made["extra"], made["rf"], made["minutes"], hedge=HEDGE,
                     classes=CLASSES)
    days = out.days
    out.bench = synthetic_panel(
        made["prices"][out.names], rf=made["rf"],
        eval_start=days[int(days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))])
    return out

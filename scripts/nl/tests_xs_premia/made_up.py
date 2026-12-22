"""Made-up data with the shape of the real sources, for the preflight of run_locked.py and the
tests: ETF prices with dividends and a split, and futures contract frames with rolls. Instrument
names start with "SYN" (the bench refuses anything else without a pre-registered panel)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import futures  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_xs_premia import futures_rule, rule, sessions  # noqa: E402

SYN = tuple(f"SYN{i}" for i in range(14))
#: three signals, two, one, and a bucket of two that never gets weight
BUCKETS = (rule.Bucket("a", ("momentum", "value", "yield"), SYN[:5]),
           rule.Bucket("b", ("momentum", "yield"), SYN[5:9]),
           rule.Bucket("c", ("momentum",), SYN[9:12]),
           rule.Bucket("d", ("momentum",), SYN[12:]))


def days_of(n: int, start: str = "2000-01-03") -> pd.DatetimeIndex:
    return sessions.planned_sessions(start, pd.Timestamp(start) + pd.Timedelta(days=2 * n))[:n]


def etf_tables(days: int = 1500, seed: int = 0, late=(), twins=(), no_dividend=(),
               names=SYN, start: str = "2000-01-03") -> dict:
    """``adj_close``, ``close`` and ``dividend`` of random walks with a quarterly dividend.
    ``late``: (column, first row with a price); ``twins``: (column, column it copies);
    ``no_dividend``: columns that never pay."""
    index = days_of(days, start)
    rng = np.random.default_rng(seed)
    n = len(names)
    move = rng.normal(0.0002, rng.uniform(0.006, 0.02, n), (days, n))
    rate = rng.uniform(0.0, 0.015, n)
    close = 100.0 * np.cumprod(1.0 + move, axis=0)
    paid = np.zeros((days, n))
    for j in range(n):
        for t in range(20 + 3 * j, days, 63):
            paid[t, j] = rate[j] * close[t, j] * rng.uniform(0.5, 1.5)
    paid[:, list(no_dividend)] = 0.0
    for to, source in twins:
        close[:, to], paid[:, to] = close[:, source], paid[:, source]
    gross = np.ones((days, n))
    gross[1:] = close[1:] / (close[:-1] - paid[1:])  # as the source back-adjusts adj_close
    total = np.cumprod(gross, axis=0)
    for column, first in late:
        close[:first, column] = total[:first, column] = paid[:first, column] = np.nan
    out = {"adj_close": total, "close": close, "dividend": paid}
    return {k: pd.DataFrame(v, index=index, columns=list(names)) for k, v in out.items()}


def etf_panel(eval_start=None, rf: float = 0.00008, **how):
    tables = etf_tables(**how)
    prices = tables["adj_close"]
    return synthetic_panel(prices, pd.Series(rf, index=prices.index),
                           extra={"close": tables["close"], "dividend": tables["dividend"]},
                           eval_start=eval_start)


def contract_frames(markets=SYN, days: int = 1500, seed: int = 1,
                    start: str = "2000-01-03") -> dict:
    """One frame per market with the columns of the futures source: quarterly contracts, a roll
    every 63 sessions that can be linked through the forward, carry contract three months after
    (odd markets: before) the price contract."""
    index = days_of(days, start)
    rng = np.random.default_rng(seed)

    def code(q):  # contract q as "YYYYMM00"
        return f"{2000 + q // 4}{3 * (q % 4) + 3:02d}00"

    out = {}
    for j, market in enumerate(markets):
        level = 100.0 * np.cumprod(1.0 + rng.normal(0.0001, 0.01, days))
        slope = rng.normal(0.0, 0.01) + rng.normal(0.0, 0.002, days)
        step = -1 if j % 2 else 1
        q = 1 + (np.arange(days) + 11 * j) // 63
        forward = level * np.exp(slope)  # the next contract
        carry = level * np.exp(step * slope)
        frame = pd.DataFrame(
            {"price": level, "price_contract": [code(k) for k in q], "carry": carry,
             "carry_contract": [code(k + step) for k in q], "forward": forward,
             "forward_contract": [code(k + 1) for k in q]}, index=index)
        # on the first day of a new contract its price is the old row's forward times a move
        rolled = np.flatnonzero(np.diff(q) != 0) + 1
        for i in rolled:
            frame.iloc[i:, [0, 2, 4]] *= frame.iloc[i - 1, 4] / frame.iloc[i - 1, 0]
        frame.iloc[rng.choice(days, days // 5, replace=False), [2]] = np.nan
        out[market] = frame
    return out


def futures_loader(frames: dict, buckets=BUCKETS) -> futures_rule.FuturesData:
    """A ``FuturesData`` on made-up frames (the reference calendar is the first market's)."""
    specs = {m: futures.Spec(multiplier=10.0, tick_size=0.01, ticks_per_side=1, fee=2.0)
             for m in frames}
    return futures_rule.FuturesData(buckets, load=frames.__getitem__, specs=specs,
                                    reference=next(iter(frames)))


def futures_panel(loaded: futures_rule.FuturesData, end, eval_start=None):
    got = loaded(None, pd.Timestamp(end))
    return synthetic_panel(got["prices"], got["rf"], extra=got["extra"], eval_start=eval_start)

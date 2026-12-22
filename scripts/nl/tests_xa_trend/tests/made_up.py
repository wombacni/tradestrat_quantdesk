"""Made-up data and settings for the tests. Every instrument name starts with "SYN"."""

from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd
from bench.panel import synthetic_panel
from tests_xa_trend import load, sessions
from tests_xa_trend.settings import Benchmarks, Universe, load_settings

REAL = load_settings()


def universe(name: str, kind: str, sizes: dict[str, int], markets: list[str]) -> Universe:
    """``sizes``: class -> number of markets, taken from ``markets`` in order."""
    names = iter(markets)
    classes = {next(names): group for group, n in sizes.items() for _ in range(n)}
    return Universe(name, kind, classes)


MARKETS = [f"SYN{i:02d}" for i in range(12)]
BROAD = universe("broad31", "etf", {"equity": 4, "rates": 3, "commodities": 3, "currencies": 2},
                 MARKETS)
CORE = universe("core12", "etf", {"equity": 3, "rates": 3, "commodities": 2, "currencies": 1},
                [MARKETS[i] for i in (0, 1, 2, 4, 5, 6, 7, 8, 10)])


def settings(n_boot: int = 200):
    """The real rule numbers on made-up markets."""
    first_set = universe("futures_before_etfs", "futures",
                         {"equity": 3, "rates": 2, "commodities": 3, "currencies": 2}, MARKETS)
    second = universe("futures_many_markets", "futures",
                      {"equity": 2, "rates": 2, "commodities": 4, "currencies": 2}, MARKETS[2:])
    return dataclasses.replace(
        REAL, n_boot=n_boot, calendar_market="SYNSP",
        benchmarks={"etf": Benchmarks("SYN00", {"SYN00": 0.6, "SYN04": 0.4}),
                    "futures": Benchmarks("SYNSP", {"SYNSP": 0.6, "SYN03": 0.4})},
        universes={"broad31": BROAD, "core12": CORE, "futures_before_etfs": first_set,
                   "futures_many_markets": second})


def nyse_days(start: str, end: str) -> pd.DatetimeIndex:
    return sessions.nyse_sessions(pd.Timestamp(start), pd.Timestamp(end), REAL.nyse)


def walks(days: pd.DatetimeIndex, names: list[str], seed: int = 0, decimals: int | None = None,
          late: dict | None = None) -> pd.DataFrame:
    """Random-walk prices; ``late``: market -> position of its first price; ``decimals`` rounds
    them so that equal closes (ties) happen."""
    rng = np.random.default_rng(seed)
    scale = np.linspace(0.004, 0.02, len(names))
    steps = rng.normal(0.0002, scale, (len(days), len(names)))
    prices = pd.DataFrame(20.0 * np.exp(np.cumsum(steps, axis=0)), index=days, columns=names)
    if decimals is not None:
        prices = prices.round(decimals)
    for name, first in (late or {}).items():
        prices.loc[days[:first], name] = np.nan
    return prices


def rates(days: pd.DatetimeIndex, seed: int = 1) -> pd.Series:
    rng = np.random.default_rng(seed)
    return pd.Series(rng.uniform(0.0, 0.0002, len(days)), index=days)


def panel(prices: pd.DataFrame, rf: pd.Series | None = None, grid=None, start: int = 0):
    """A synthetic bench panel; results count from row ``start``."""
    made = synthetic_panel(prices, rf, eval_start=prices.index[start])
    return made if grid is None else dataclasses.replace(made, grid=grid)


def source_frame(days: pd.DatetimeIndex, seed: int, months: int = 3,
                 extra_days: int = 40) -> pd.DataFrame:
    """A made-up contract file: rolls every ``months`` months, prices on the days of ``days``
    and on some Saturdays (off the calendar)."""
    rng = np.random.default_rng(seed)
    saturdays = days[days.day_of_week == 4][:extra_days] + pd.Timedelta(days=1)
    index = days.union(saturdays)
    number = ((index.year - index[0].year) * 12 + index.month - 1) // months
    spot = 100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, len(index))))
    label = np.array([f"C{n:03d}" for n in range(number.max() + 3)])
    return pd.DataFrame(
        {"price": spot, "price_contract": label[number],
         "carry": spot * 1.01, "carry_contract": label[number + 2],
         "forward": spot * 1.005, "forward_contract": label[number + 1]}, index=index)


def reader(days: pd.DatetimeIndex, names: list[str]):
    """``read(market)`` over made-up contract files; the first market is the calendar market."""
    frames = {m: source_frame(days, i) for i, m in enumerate(names)}
    return frames.__getitem__


def specs(names: list[str]) -> dict:
    return {m: {"multiplier": 10.0, "tick_size": 0.01, "ticks_per_side": 1.0, "fee": 0.5}
            for m in names}


def futures_inputs(names: list[str], days: pd.DatetimeIndex, start: int):
    """(panel of signal levels, contracts, held) as the replication runner builds them."""
    read = reader(days, names)
    data = load.futures_fetch(names, names[0], read)(None, days[-1])
    contracts, held = load.contract_frames(names, data["prices"].index, read)
    return panel(data["prices"], data["rf"], start=start), contracts, held

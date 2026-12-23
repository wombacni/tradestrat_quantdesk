"""ndx_gold_mix, the frozen rule and its comparison books as pure functions
(docs/research/next-level/prereg/ndx_gold_mix.md).

Every function returns a weights frame for the bench engine: one row per decision date t, as
fractions of NAV. No price enters any weight: the targets are constants on calendar dates. With
lag 1 the engine fills a row at the close of the next period. Without a row the weights drift.

Rows of a book that is reset in month m
    the first date on which all its instruments have a price (the first fill is the second), and
    daily data (ppy 252): every last session of the month before m, so that the fill is the
            close of the first session of m. The last session comes from the NYSE holiday rules,
            which are known in advance, not from where the data ends;
    monthly data (ppy 12): the month end ``lag`` months before the last month end before m, so
            that the fill is "the last value before the reset month".

A weight sum above 1 is borrowed (the engine charges the T-bill rate plus the spread); below 1
the rest earns the T-bill rate.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk.feeds import calendar as exchange

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "ndx_gold_mix.yaml")
    .read_text())
MIX = tuple(CONFIG["funds"]["mix"])
BENCHMARK, SECOND = CONFIG["funds"]["benchmark"], CONFIG["funds"]["second"]
SIXTY_FORTY = dict(CONFIG["funds"]["sixty_forty"])
THIRDS = tuple(CONFIG["funds"]["thirds"])
EXPOSURES = tuple(float(x) for x in CONFIG["exposures"])
PLAIN, LEVERED = EXPOSURES
JANUARY = int(CONFIG["january"])
K_DIGITS = int(CONFIG["k_digits"])


# ------------------------------------------------------------------------------- calendar
def nyse_following(dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The first NYSE session after each date, by the holiday rules (special closures such as
    days of mourning are not in the rules)."""
    years = range(dates.min().year, dates.max().year + 2)
    holidays = sorted(day for year in years for day in exchange.holidays("XNYS", year))
    following = np.busday_offset(dates.to_numpy().astype("datetime64[D]"), 1, roll="backward",
                                 holidays=np.array(holidays, dtype="datetime64[D]"))
    return pd.DatetimeIndex(following.astype("datetime64[ns]"))


def ends_month(dates: pd.DatetimeIndex) -> np.ndarray:
    """True where a session is the last one of its month (daily data)."""
    return np.asarray(nyse_following(dates).to_period("M") != dates.to_period("M"))


def reset_days(dates: pd.DatetimeIndex, month: int, ppy: int = 252,
               lag: int = 1) -> pd.DatetimeIndex:
    """The decision dates of the resets of ``month`` (see the module text)."""
    if month not in range(1, 13):
        raise ValueError(f"rebalance_month must be 1 to 12, got {month!r}")
    if ppy not in (252, 12):
        raise ValueError(f"ppy must be 252 or 12, got {ppy!r}")
    if not len(dates):
        return dates
    if ppy == 252:
        return dates[ends_month(dates) & (dates.month == (month - 2) % 12 + 1)]
    return dates[dates.month == (month - 2 - lag) % 12 + 1]


# ---------------------------------------------------------------------------------- books
def first_day(prices: pd.DataFrame, names: Sequence[str]) -> pd.Timestamp:
    """The first date on which every one of ``names`` has a price."""
    has = prices[list(names)].notna().all(axis=1)
    if not has.any():
        raise ValueError(f"no date on which all of {list(names)} have a price")
    return has.idxmax()


def book(prices: pd.DataFrame, weights: Mapping[str, float], month: int | None,
         ppy: int = 252, lag: int = 1) -> pd.DataFrame:
    """``weights`` on the first day all its instruments have a price and at every reset of
    ``month``; ``month=None``: on the first day only (bought once, never reset)."""
    days = prices.index[prices.index >= first_day(prices, list(weights))]
    rows = days[:1]
    if month is not None:
        rows = rows.union(reset_days(days, month, ppy, lag))
    return pd.DataFrame({name: float(w) for name, w in weights.items()}, index=rows)


def targets(pair: Sequence[str], exposure: float = PLAIN) -> dict[str, float]:
    """Half of ``exposure`` in each of the two: 50/50 at 1.0, 65/65 at 1.3."""
    a, b = pair
    if a == b:
        raise ValueError("the mix needs two different instruments")
    if not 0 < exposure <= 2:
        raise ValueError(f"exposure {exposure!r} is outside (0, 2]")
    return {a: exposure / 2.0, b: exposure / 2.0}


def signal(panel, rebalance_month: int, exposure: float = PLAIN,
           pair: Sequence[str] = MIX, lag: int = 1) -> pd.DataFrame:
    """The rule: half of ``exposure`` in each part, reset once a year in ``rebalance_month``."""
    return book(panel.prices, targets(pair, exposure), rebalance_month, panel.ppy, lag)


def never_reset(panel, pair: Sequence[str] = MIX) -> pd.DataFrame:
    """Comparison 3: the plain mix bought 50/50 on the first day and left alone."""
    return book(panel.prices, targets(pair), None, panel.ppy)


def hold(panel, name: str) -> pd.DataFrame:
    """One instrument bought on the first day and held (the index, gold)."""
    return book(panel.prices, {name: 1.0}, None, panel.ppy)


def fixed(panel, weights: Mapping[str, float], rebalance_month: int = JANUARY,
          lag: int = 1) -> pd.DataFrame:
    """A fixed mix reset once a year (comparisons 4 and 5; comparison 2 with ``{index: k}``)."""
    return book(panel.prices, weights, rebalance_month, panel.ppy, lag)


def thirds(names: Sequence[str] = THIRDS) -> dict[str, float]:
    return {n: 1.0 / len(names) for n in names}


def matched_weight(mix_returns: pd.Series, index_returns: pd.Series) -> float:
    """Comparison 2: k = volatility of the mix's path over the index's, on the same periods,
    rounded to ``K_DIGITS`` so that the stored number is the one that is used."""
    if not mix_returns.index.equals(index_returns.index):
        raise ValueError("the two paths cover different days")
    k = float(mix_returns.std(ddof=1) / index_returns.std(ddof=1))
    if not np.isfinite(k) or k <= 0:
        raise ValueError(f"the volatility ratio is {k!r}")
    return round(k, K_DIGITS)


def period_start(panel, weights: Mapping[str, float]) -> pd.DataFrame:
    """``weights`` at the first fill of the evaluation window and then left alone: decided on the
    last date before the window (locked period: the day the January cell is reset)."""
    before = panel.prices.index[panel.prices.index < panel.eval_start]
    if not len(before):
        raise ValueError("no date before the evaluation window")
    return pd.DataFrame({n: float(w) for n, w in weights.items()}, index=before[-1:])

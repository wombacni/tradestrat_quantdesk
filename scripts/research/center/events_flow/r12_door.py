"""events_flow-r12: the only door to prices of coin perpetuals. It refuses what must stay closed.

``hours(field)`` and ``fives(field)`` give bars that END inside a learning quarter, everything else
is empty. So no return that touches another quarter can be formed, not even as a past move: the
first days of a quarter have no past week. What needs the long past and says nothing about the
direction of a price comes as a finished number: ``likeness`` (how alike coins moved over 180
days), ``swing`` (width of the daily moves), ``listed`` (trade and age).
"""

from __future__ import annotations

import os
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
HALVES = yaml.safe_load((ROOT / "config/research/ef_linked_coins_halves.yaml").read_text())
LEARN = [pd.Period(q, "Q") for q in HALVES["quarters_learning"]]
DAY, HOUR = pd.Timedelta(days=1), pd.Timedelta(hours=1)
FLOOR, AGE = 10e6, 30
STABLE = {"USDC", "BUSD", "TUSD", "FDUSD", "USDT", "DAI", "USDP", "UST"}
INDEX = {"DEFIUSDT", "BTCDOMUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT"}  # baskets, no coins


class Closed(Exception):
    """Something the workshop must not see."""


def is_open(when: pd.Timestamp) -> bool:
    """A bar that ends at 00:00 belongs to the day before."""
    return (pd.Timestamp(when) - pd.Timedelta(seconds=1)).to_period("Q") in LEARN


def mask(times: pd.DatetimeIndex) -> np.ndarray:
    return (times - pd.Timedelta(seconds=1)).to_period("Q").isin(LEARN)


def _tables():
    sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT / "scripts/data")]
    from crypto_base import tables

    return tables


def _folder(minutes: int) -> Path:
    return Path(os.environ["QUANTDESK_STORE"]) / f"nl_results/crypto_base/dev/um_{minutes}"


@cache
def coins() -> list[str]:
    """Ticker of each row of the hourly tables; a later life of a ticker gets a number."""
    c = pd.read_csv(_folder(60).parent / "coins.csv").query("market == 'um'")
    n = c.groupby("symbol").cumcount()
    return [s if k == 0 else f"{s}#{k}" for s, k in zip(c.symbol, n, strict=True)]


def is_coin(name: str) -> bool:
    return name.split("#")[0].removesuffix("USDT") not in STABLE and name not in INDEX


def keep() -> list[str]:
    return [n for n in coins() if is_coin(n)]


def _raw(minutes: int, field: str) -> tuple[np.ndarray, pd.DatetimeIndex]:
    return np.load(_folder(minutes) / f"{field}.npy", mmap_mode="r"), _tables().grid("um", minutes)


@cache
def hours(field: str = "close") -> pd.DataFrame:
    """Hourly table, rows = end of the bar, learning quarters only. Nothing closed is loaded."""
    x, t = _raw(60, field)
    k = mask(t)
    return pd.DataFrame(np.asarray(x[:, k], float).T, t[k], coins()).loc[:, keep()]


@cache
def fives(field: str = "close") -> pd.DataFrame:
    """Five-minute table under the same lock, liquid coins only (those the tables hold)."""
    x, t = _raw(5, field)
    names = _tables().fine_coins("um")
    c = pd.read_csv(_folder(60).parent / "coins.csv").query("market == 'um'")
    at = dict(zip(c.coin, coins(), strict=True))
    k = mask(t)
    d = pd.DataFrame(np.asarray(x[:, k], np.float32).T, t[k], [at[n] for n in names])
    return d.loc[:, [n for n in d if is_coin(n)]]


# ---------------------------------------------------------- finished numbers from the long past
@cache
def _daily() -> tuple[pd.DataFrame, pd.DataFrame]:
    """All years, inside this module only: log move and dollars of each day (row = the day)."""
    t = _tables().grid("um", 60)
    c, q = _raw(60, "close")[0], _raw(60, "quote")[0]
    mid = np.flatnonzero(t.hour == 0)
    mid = mid[mid >= 24]
    names = coins()
    px = pd.DataFrame(np.asarray(c[:, mid], float).T, t[mid] - DAY, names).loc[:, keep()]
    cum = np.cumsum(np.nan_to_num(np.asarray(q, float)), axis=1)
    usd = pd.DataFrame((cum[:, mid] - cum[:, mid - 24]).T, t[mid] - DAY, names).loc[:, keep()]
    move = np.log(px / px.shift(1)).where(usd > 0)
    return move, usd


@cache
def listed() -> pd.DataFrame:
    """Known at the end of the day: 30-day middle of the trade above 10 million, 30 days old."""
    move, usd = _daily()
    med = usd.where(usd > 0).rolling(30, min_periods=20).median()
    ok = (med >= FLOOR) & ((usd > 0).cumsum() >= AGE) & (usd > 0)
    return ok[(ok.index >= "2021-01-01") & (ok.index < "2025-01-01")]


@cache
def usual() -> pd.DataFrame:
    """Middle of the daily trade over 30 days, dollars, known at the end of the day."""
    usd = _daily()[1]
    return usd.where(usd > 0).rolling(30, min_periods=20).median()


@cache
def swing(days: int = 30) -> pd.DataFrame:
    """Width of the daily moves, freed of the day's mean; known at the end of the day."""
    move = _daily()[0]
    x = move.sub(move.where(listed().reindex(move.index, fill_value=False)).mean(axis=1), axis=0)
    return x.rolling(days, min_periods=days // 2).std()


@cache
def likeness(last: pd.Timestamp, days: int = 180, least: int = 60) -> pd.DataFrame:
    """Correlation of daily moves, freed of the day's mean, over the days that end with ``last``."""
    if last >= pd.Timestamp("2025-01-01"):
        raise Closed(f"{last:%Y-%m-%d}")
    ok = listed().loc[last] if last in listed().index else None
    if ok is None:
        raise Closed(f"no list for {last:%Y-%m-%d}")
    names = list(ok.index[ok])
    x = _daily()[0].loc[last - (days - 1) * DAY : last, names]
    x = x.sub(x.mean(axis=1), axis=0)
    r = x.corr(min_periods=least).fillna(0.0).to_numpy(copy=True)
    np.fill_diagonal(r, 0.0)
    return pd.DataFrame(r, names, names)


@cache
def beta(last: pd.Timestamp, days: int = 180, least: int = 60) -> pd.Series:
    """How much a coin moves when the mean of the listed coins moves by one, over the same days."""
    names = list(likeness(last, days, least).index)
    x = _daily()[0].loc[last - (days - 1) * DAY : last, names]
    every = x.mean(axis=1)
    c = x.sub(x.mean()).mul(every - every.mean(), axis=0).sum(min_count=least)
    v = pd.DataFrame({n: ((every - every.mean()) ** 2).where(x[n].notna()) for n in names}).sum()
    return (c / v).clip(0, 3).fillna(1.0)


# no dictionary and no frame of the whole past leaves by mistake
__all__ = [
    *("Closed", "beta", "coins", "fives", "hours", "is_open"),
    *("likeness", "listed", "swing", "usual"),
]

"""momentum-r12: the workshop's bench. Five-minute marks of the learning part, windows between two
clock times in any zone, means with errors by day, and the log of every look.

Prices come only through ``r12_bars.bars``, which refuses the closed part. The marks are kept in the
store (``ext/mo_minutes_ground/learn5/``), learning part only.
"""

from __future__ import annotations

import csv
import sys
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_bars import HALVES, ROOT, STORE, Closed, bars, files, is_open

MARKS = STORE / "mo_minutes_ground" / "learn5"
TRIALS = Path(__file__).parent / "trials.csv"
COSTS = ROOT / "config/research/mo_minutes_costs.csv"
NY, LDN, FRA, TYO = "America/New_York", "Europe/London", "Europe/Berlin", "Asia/Tokyo"
STALE = 10  # minutes a mark may be old


# dollar pairs that were not loaded, from two that were (signs of their logs)
MADE = {
    "AUDUSD": (("AUDJPY", 1), ("USDJPY", -1)),
    "USDCAD": (("USDJPY", 1), ("CADJPY", -1)),
    "USDTRY": (("EURTRY", 1), ("EURUSD", -1)),
}


@cache
def marks(name: str) -> pd.DataFrame:
    """Log close at each five-minute mark (UTC), high and low since the last mark; NaN if stale."""
    if name in MADE:
        (a, x), (b, y) = MADE[name]
        return (x * marks(a)[["c"]] + y * marks(b)[["c"]]).dropna()
    target = MARKS / f"{name}.parquet"
    if target.exists():
        return pd.read_parquet(target)
    have = set(files())
    years = [y for y in HALVES["years_learning"] if (name, y) in have]
    if not all(is_open(name, y) for y in years):
        raise Closed(name)
    whole = pd.concat([five_minutes(bars(name, y)) for y in years])
    MARKS.mkdir(parents=True, exist_ok=True)
    whole.to_parquet(target)
    return whole


def five_minutes(b: pd.DataFrame) -> pd.DataFrame:
    """Minute bars to five-minute marks: last close, none if older than ``STALE`` minutes."""
    if b.empty:  # a file whose bars were all cut (ETXEUR 2019 holds another index)
        return pd.DataFrame(columns=["c", "h", "l"], index=pd.DatetimeIndex([]), dtype=float)
    grid = pd.date_range(b.index[0].ceil("5min"), b.index[-1].floor("5min"), freq="5min")
    at = b.index.searchsorted(grid, side="right") - 1
    age = (grid - b.index[at]).total_seconds().to_numpy() / 60
    part = pd.DataFrame({"c": np.log(b.c.to_numpy()[at])}, index=grid)
    part.loc[age > STALE, "c"] = np.nan
    slot = b.index.ceil("5min")
    part["h"] = np.log(b.h.groupby(slot).max()).reindex(grid)
    part["l"] = np.log(b.l.groupby(slot).min()).reindex(grid)
    return part


def utc(days: pd.DatetimeIndex, clock: str, zone: str, plus: int = 0) -> pd.DatetimeIndex:
    """The moment ``clock`` in ``zone`` on each day, ``plus`` days later, in UTC."""
    local = (days + pd.Timedelta(days=plus) + pd.Timedelta(clock + ":00")).tz_localize(
        zone, ambiguous="NaT", nonexistent="NaT"
    )
    return local.tz_convert("UTC").tz_localize(None)


def price(name: str, when: pd.DatetimeIndex, column: str = "c") -> np.ndarray:
    m = marks(name)[column]
    return m.reindex(when).to_numpy()


def days(years: list[int] | None = None) -> pd.DatetimeIndex:
    years = years or HALVES["years_learning"]
    return pd.DatetimeIndex(
        np.concatenate([pd.bdate_range(f"{y}-01-01", f"{y}-12-31").to_numpy() for y in years])
    )


def window(names: list[str], a: tuple, b: tuple, d: pd.DatetimeIndex | None = None) -> pd.DataFrame:
    """Log return from ``a`` to ``b`` (clock, zone[, days later]) by day and instrument, in bp."""
    d = days() if d is None else d
    start, end = utc(d, *a), utc(d, *b)
    same = start.year == end.year  # nothing is held over the end of a learning year
    out = {n: np.where(same, 1e4 * (price(n, end) - price(n, start)), np.nan) for n in names}
    return pd.DataFrame(out, index=d)


def against_dollar(table: pd.DataFrame) -> pd.DataFrame:
    """Turn USDxxx into the foreign currency's return."""
    return table.apply(lambda s: -s if s.name.startswith("USD") else s)


def mean_t(x: pd.Series) -> tuple[float, float, int]:
    x = x.dropna()
    if len(x) < 10:
        return np.nan, np.nan, len(x)
    return float(x.mean()), float(x.mean() / x.std() * np.sqrt(len(x))), len(x)


def by_year(table: pd.DataFrame) -> pd.DataFrame:
    """Mean (t) of the daily average over instruments, by year and over all."""
    daily = table.mean(axis=1)
    rows = {y: mean_t(daily[daily.index.year == y]) for y in sorted(set(daily.index.year))}
    rows["2011 on"] = mean_t(daily[daily.index.year >= 2011])
    rows["all"] = mean_t(daily)
    return pd.DataFrame(rows, index=["bp", "t", "days"]).T.round(2)


def costs() -> pd.DataFrame:
    return pd.read_csv(COSTS).set_index("name")


def look(idea: str, form: str, data: str, result: str, forms: int = 1, unit: str = "bp") -> None:
    """One row a look, with the number of forms that were compared in it."""
    row = [
        datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "momentum-r12", "lead",
        "mo_minutes_ground", f"{idea}: {form}", data, "learning years 2000 to 2021", "workshop",
        f"[{forms} forms] {result}", unit,
    ]  # fmt: skip
    with TRIALS.open("a", newline="") as out:
        csv.writer(out, lineterminator="\n").writerow(row)


LARGE = ["EURUSD", "USDCHF", "AUDUSD", "USDCAD"]
ABROAD = ["AUXAUD", "JPXJPY", "ETXEUR"]

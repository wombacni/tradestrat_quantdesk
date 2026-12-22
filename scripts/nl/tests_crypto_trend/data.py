"""Real data of ``crypto_trend``: fetch functions for ``bench.guard`` and the day-stamp check.

A fetch function is ``fetch(start, end) -> {"prices", "rf", "extra"}`` with ``start`` ignored (all
history is warm-up, the guard cuts). Calendar: every UTC day from the first coin's first bar to the
last bar on or before ``end``. Row d is the UTC day that has ENDED (close = price at 24:00 UTC of
d). A day without a trade, or before a coin's listing, is NaN. ``rf[d]`` is one calendar day of
DTB3 / 360, the last observation on or before d-1 (the bench convention: by observation date).
``extra["dollar_volume"]`` (same days and coins) is for the liquidity report only; no rule reads it.
A coin with a ``first_day`` in the config has no rows before it.

Which exchange each coin comes from is one setting: ``sources`` in
``config/research/crypto_trend.yaml``.
"""

from __future__ import annotations

import hashlib
import importlib.util
import sys
from collections.abc import Callable, Mapping
from pathlib import Path

import pandas as pd

from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

ROOT = Path(__file__).resolve().parents[3]
LOADERS = ROOT / "scripts" / "nl" / "data"

OLD_COINS = ("LTC", "XRP", "XMR", "BCH", "ETC", "DASH", "ZEC", "EOS")
#: the coins of each read, under the names of the pre-registration's sets ("main": dev and locked)
SETS = {"main": ("BTC", "ETH"), "btc_before_the_paper": ("BTC",), "old_coins": OLD_COINS}
SOURCES: dict[str, str | None] = dict(rule.SETTINGS["sources"])
FIRST_DAY = {c: pd.Timestamp(v) for c, v in rule.SETTINGS["first_day"].items()}
#: loader files of scripts/nl/data the reads go through: pinned by sha256 in every output, because
#: the preflight's "committed code" check does not cover them
LOADER_FILES = ("common.py", "loaders_crypto.py", "loaders_xasset.py")

DAY = pd.Timedelta(days=1)
#: a daily close and the last hourly close of that day differ by less than this (relative) ...
CLOSE_TOLERANCE = 1e-3
#: ... on all but this share of the compared days (a shift of one day misses nearly every day)
MAX_MISMATCH_SHARE = 0.01
MIN_COMPARED_SHARE = 0.5  # share of daily rows that must have hourly bars, else nothing is shown
MAX_RATE_AGE_DAYS = 14    # the T-bill file may end at most this long before the last price


class DayStampError(ValueError):
    """The table's dates are not the UTC days that have ended."""


# ------------------------------------------------------------------------------ day stamps
def _naive_utc(values) -> pd.DatetimeIndex:
    out = pd.DatetimeIndex(values)
    return out if out.tz is None else out.tz_convert("UTC").tz_localize(None)


def assert_day_stamps(df: pd.DataFrame, hourly: pd.DataFrame | None = None, *,
                      rtol: float = CLOSE_TOLERANCE,
                      max_mismatch_share: float = MAX_MISMATCH_SHARE,
                      min_compared_share: float = MIN_COMPARED_SHARE) -> dict:
    """Raise :class:`DayStampError` unless ``df`` has the loader's contract.

    ``df``: daily bars, index ``date`` = the UTC day COVERED (which has ended), column
    ``available`` = 00:00 UTC of the following day; a ``bar_end`` column, if present, lies within
    (date, date + 1]. With ``hourly`` (index ``bar_end``, UTC, column ``close``) the close of row
    d must be the last hourly close with d 00:00 < bar_end <= d+1 00:00: the only check that sees a
    table whose ``date`` and ``available`` were shifted together. Returns counts.
    """
    index = df.index
    if not isinstance(index, pd.DatetimeIndex) or index.tz is not None or index.hasnans \
            or not (index.is_monotonic_increasing and index.is_unique) \
            or (index != index.normalize()).any():
        raise DayStampError("daily index must be sorted, unique, tz-naive days (00:00)")
    if not len(df):
        raise DayStampError("no daily rows to check")
    if "available" not in df.columns:
        raise DayStampError("no 'available' column: when is the row known?")
    bad = _naive_utc(df["available"]) != index + DAY
    if bad.any():
        raise DayStampError(f"'available' is not 00:00 UTC of the next day on {int(bad.sum())} "
                            f"row(s), first {index[bad][0].date()}: 'date' is not the day covered")
    if "bar_end" in df.columns:
        end = _naive_utc(df["bar_end"])
        outside = ~((end > index) & (end <= index + DAY))
        if outside.any():
            raise DayStampError(f"'bar_end' lies outside the day on {int(outside.sum())} row(s), "
                                f"first {index[outside][0].date()}")
    report = {"rows": len(df), "first": str(index[0].date()), "last": str(index[-1].date()),
              "compared": 0, "mismatches": 0}
    if hourly is None:
        return report

    ends = _naive_utc(hourly.index)
    bars = pd.Series(hourly["close"].to_numpy(dtype=float), index=ends).dropna().sort_index()
    covered = (bars.index - pd.Timedelta(seconds=1)).floor("D")  # 00:00 closes the day before
    last = bars.groupby(covered).last()
    both = index.intersection(last.index)
    if not len(both) or len(both) < min_compared_share * len(df):
        raise DayStampError(f"only {len(both)} of {len(df)} daily rows have hourly bars: the "
                            "stamps cannot be verified")
    gap = (df.loc[both, "close"].astype(float) / last.loc[both] - 1.0).abs()
    miss = gap[gap > rtol]
    report |= {"compared": len(both), "mismatches": int(len(miss))}
    if len(miss) > max_mismatch_share * len(both):
        raise DayStampError(
            f"the daily close is not the last hourly close of its day on {len(miss)} of "
            f"{len(both)} days (first {miss.index[0].date()}): the dates are shifted or the two "
            "tables disagree")
    return report


# ---------------------------------------------------------------------------- building blocks
def calendar_table(daily: Mapping[str, pd.DataFrame], column: str) -> pd.DataFrame:
    """``column`` of the coins on every UTC day from the first bar to the last; NaN = no trade."""
    have = [d for d in daily.values() if len(d)]
    if not have:
        raise ValueError("no daily bar at all")
    days = pd.date_range(min(d.index[0] for d in have), max(d.index[-1] for d in have), freq="D",
                         name="date")
    return pd.DataFrame({coin: d[column].reindex(days).astype(float) if len(d)
                         else pd.Series(float("nan"), index=days) for coin, d in daily.items()},
                        index=days)


def daily_rf(rates: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """One calendar day of DTB3 / 360 per day of ``index`` (every day of the calendar).

    Day d earns the last rate observed on or before d-1, so weekends and holidays carry the last
    known value and Monday earns one day, not three.
    """
    if not len(index) or (index[1:] - index[:-1] != DAY).any():
        raise ValueError("rf needs a calendar of consecutive days")
    known = rates.dropna().sort_index()
    if known.empty or known.index[0] >= index[0]:
        raise ValueError("no T-bill rate before the first price date")
    if index[-1] - known.index[-1] > pd.Timedelta(days=MAX_RATE_AGE_DAYS):
        raise ValueError(f"the T-bill file ends {known.index[-1].date()}, too long before "
                         f"{index[-1].date()}")
    extended = pd.date_range(index[0] - DAY, index[-1], freq="D")
    return tbill_daily(known, extended).iloc[1:].set_axis(index).rename("rf")


def loader_module(name: str):
    """A module of ``scripts/nl/data`` loaded by path (our own ``data`` module would shadow it)."""
    full = f"nl_data_{name}"
    if full not in sys.modules:
        spec = importlib.util.spec_from_file_location(full, LOADERS / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        sys.modules[full] = module  # only a module that imported completely
    return sys.modules[full]


def loader_hashes() -> dict[str, str]:
    """sha256 of the loader files as they are on disk now."""
    return {f"scripts/nl/data/{name}": hashlib.sha256((LOADERS / name).read_bytes()).hexdigest()
            for name in LOADER_FILES}


#: taken at import, before any loader is loaded: an edit during a run cannot change the pin
LOADER_SHA256 = loader_hashes()


def load_daily(coin: str, source: str) -> pd.DataFrame:
    return loader_module("loaders_crypto").load_crypto_daily(coin, source=source)


def load_hourly(coin: str, source: str) -> pd.DataFrame:
    return loader_module("loaders_crypto").load_crypto_hourly(coin, source=source)


def load_rates() -> pd.Series:
    from quantdesk import store

    return store.read_rates()


def load_spy(end) -> pd.Series:
    """SPY total-return levels on NYSE sessions up to ``end`` (mix and alpha, not traded)."""
    wide = loader_module("loaders_xasset").load_etf_panel(
        "adj_close", tickers=["SPY"], end=str(pd.Timestamp(end).date()))
    return wide["SPY"].dropna().rename("SPY")


def missing_sources(coins, sources: Mapping[str, str | None] | None = None) -> list[str]:
    sources = SOURCES if sources is None else sources
    return [c for c in coins if not sources.get(c)]


def make_fetch(set_name: str, *, sources: Mapping[str, str | None] | None = None,
               daily: Callable | None = None, hourly: Callable | None = None,
               rates: Callable | None = None, report: dict | None = None) -> Callable:
    """The fetch function of one read (``set_name`` in :data:`SETS`). Each coin's daily table is
    cut at ``end``, checked against its hourly bars (:func:`assert_day_stamps`) and laid on the
    calendar. ``report`` (a dict) receives the check's counts and the source per coin."""
    coins = SETS[set_name]

    def fetch(start, end) -> dict:
        used = SOURCES if sources is None else sources
        absent = missing_sources(coins, used)
        if absent:
            raise ValueError(f"no data source set for {absent}: see 'sources' in "
                             f"{rule.CONFIG.name}")
        end = pd.Timestamp(end)
        frames = {}
        for coin in coins:
            d = (daily or load_daily)(coin, used[coin])
            d = d[d.index <= end]
            if coin in FIRST_DAY:
                d = d[d.index >= FIRST_DAY[coin]]
            if len(d):
                h = (hourly or load_hourly)(coin, used[coin])
                h = h[_naive_utc(h.index) <= end + DAY]
                checked = assert_day_stamps(d, h)
            else:
                checked = {"rows": 0}
            if coin in FIRST_DAY:
                checked["first_day_applied"] = str(FIRST_DAY[coin].date())
            if report is not None:
                report[coin] = {"source": used[coin], **checked}
            frames[coin] = d
        prices = calendar_table(frames, "close")
        return {"prices": prices, "rf": daily_rf((rates or load_rates)(), prices.index),
                "extra": {"dollar_volume": calendar_table(frames, "dollar_volume")}}

    return fetch

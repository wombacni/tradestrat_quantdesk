"""The loader handed to the guard: funds and hedge on SPY sessions, T-bill return, extras.

Dataset (clarification C3): the daily store plus the documented overlay of verified
distributions that the source lacks (``scripts/nl/data/loaders_muni_cef``). The overlay touches
the adjusted close only; close_raw and volume are the store's.

Timing: the close and volume of day t are known at the close of t. ``rf[t]`` is earned from the
close of t-1 to the close of t and uses the rate observed at t-1 or earlier (``tbill_daily``).
Nothing is filled, dropped or repaired silently: a problem in a file raises.
"""

from __future__ import annotations

import hashlib
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk.strategies.momentum_rotation import tbill_daily

ROOT = Path(__file__).resolve().parents[3]
OVERLAY_FILE = ROOT / "scripts" / "nl" / "data" / "loaders_muni_cef.py"
sys.path.append(str(OVERLAY_FILE.parent))  # team 1B's loaders import their neighbours this way

import loaders_muni_cef  # noqa: E402

CORRECTIONS = loaders_muni_cef.CORRECTIONS
COLUMNS = ("close", "close_raw", "volume")
#: a distribution smaller than this (USD a share) is rounding of the float32 store
ROUNDING_USD = 1e-4


class DataError(ValueError):
    """A file does not allow what the rule needs."""


@dataclass(frozen=True)
class Sources:
    """The files of the dataset."""

    daily_dir: Path        # <ticker>.parquet of the store: funds and MUB
    calendar_file: Path    # SPY of the store: the session calendar
    rates_file: Path       # date, dtb3
    benchmark_file: Path   # ext/etf_daily: SPY total return for the SPY comparisons


def default_sources(store: str | Path | None = None) -> Sources:
    """The files under ``store`` (default ``$QUANTDESK_STORE``)."""
    root = store or os.environ.get("QUANTDESK_STORE")
    if not root:
        raise DataError("set QUANTDESK_STORE or pass --store")
    root = Path(root)
    return Sources(
        daily_dir=root / "daily",
        calendar_file=root / "daily" / "SPY.parquet",
        rates_file=root / "meta" / "rates.csv",
        benchmark_file=root / "ext" / "etf_daily" / "clean" / "daily.parquet",
    )


def overlay(close: pd.DataFrame, close_raw: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """The adjusted close of the dataset and what each correction did: ``applied``,
    ``already_in_data`` (the store implies it by now) or ``not_in_panel``."""
    panels, flags = loaders_muni_cef.apply_distributions(
        {"close": close, "close_raw": close_raw}, CORRECTIONS)
    rows = [{**r, "date": str(pd.Timestamp(r["date"]).date())} for r in flags.to_dict("records")]
    return panels["close"], rows


def overlay_stamp(flags: list[dict]) -> dict:
    """For the result files: the flag table and the hash of the file it came from."""
    return {"file": str(OVERLAY_FILE.relative_to(ROOT)),
            "sha256": hashlib.sha256(OVERLAY_FILE.read_bytes()).hexdigest(), "flags": flags}


def _fund_file(folder: Path, ticker: str) -> Path:
    path = folder / f"{ticker}.parquet"
    if not path.exists():
        raise DataError(f"no file for {ticker} in {folder}")
    return path


def _load(path: Path) -> pd.DataFrame:
    """Columns close (total return), close_raw, volume as float64, by date."""
    frame = pd.read_parquet(path)
    missing = [c for c in COLUMNS if c not in frame.columns]
    if missing:
        raise DataError(f"{path}: columns {missing} are missing")
    frame = frame[list(COLUMNS)].astype("float64")
    frame.index = pd.DatetimeIndex(frame.index)
    return frame


def _check_dates(path: Path, frame: pd.DataFrame, days: pd.DatetimeIndex | None) -> None:
    """Only dates and missing values are looked at. A date inside the span of ``days`` that is
    no session would be lost, so it raises."""
    if not (frame.index.is_monotonic_increasing and frame.index.is_unique):
        raise DataError(f"{path}: dates are not sorted and unique")
    if (frame.close.isna() != frame.close_raw.isna()).any():
        raise DataError(f"{path}: close and close_raw are not missing on the same days")
    if days is None:
        return
    off = frame.index[(frame.index >= days[0]) & (frame.index <= days[-1])].difference(days)
    if len(off):
        raise DataError(f"{path}: {len(off)} date(s) that are no SPY session, first "
                        f"{off[0].date()}")


def read_fund(folder: Path, ticker: str, days: pd.DatetimeIndex | None = None) -> pd.DataFrame:
    """One checked file, on its own dates."""
    path = _fund_file(folder, ticker)
    frame = _load(path)
    _check_dates(path, frame, days)
    if (frame[["close", "close_raw"]] <= 0).any().any() or (frame.volume < 0).any():
        raise DataError(f"{path}: a price of zero or less, or a negative volume")
    return frame


def preflight(sources: Sources, funds: list[str], hedge: str | None = None) -> None:
    """Run before a one-time read, whose failure would count as the read: files, columns, dates,
    missing values, and that calendar, T-bill and SPY benchmark load. No price of a fund is
    compared or computed with, so a price of zero or less is only found by the load itself."""
    shared = (sources.calendar_file, sources.rates_file, sources.benchmark_file)
    problems = [f"missing file {path}" for path in shared if not path.exists()]
    days = None
    if not problems:
        days = read_sessions(sources)
        if read_rf(sources, days).isna().any() or read_benchmark(sources, days).isna().any():
            problems.append("the T-bill or SPY benchmark series misses a session")
    for ticker in [*funds, *([hedge] if hedge else [])]:
        try:
            path = _fund_file(sources.daily_dir, ticker)
            _check_dates(path, _load(path), days)
        except DataError as exc:
            problems.append(str(exc))
    if problems:
        raise DataError("preflight failed:\n  " + "\n  ".join(problems))


def read_sessions(sources: Sources) -> pd.DatetimeIndex:
    """Dates with a SPY price."""
    spy = pd.read_parquet(sources.calendar_file, columns=["close"]).close.dropna()
    days = pd.DatetimeIndex(spy.index)
    if not (days.is_monotonic_increasing and days.is_unique):
        raise DataError(f"{sources.calendar_file}: dates are not sorted and unique")
    return days


def read_rf(sources: Sources, days: pd.DatetimeIndex) -> pd.Series:
    """Daily T-bill return on ``days`` from DTB3 by observation date."""
    rates = pd.read_csv(sources.rates_file, parse_dates=["date"], index_col="date")["dtb3"]
    return tbill_daily(rates.dropna(), days)


def read_benchmark(sources: Sources, days: pd.DatetimeIndex, ticker: str = "SPY") -> pd.Series:
    """Total-return level of ``ticker`` from the ETF table (index ``date``), on ``days`` (NaN
    where absent)."""
    table = pd.read_parquet(sources.benchmark_file, columns=["ticker", "adj_close"],
                            filters=[("ticker", "==", ticker)])
    if table.empty:
        raise DataError(f"{sources.benchmark_file}: no rows for {ticker}")
    level = table["adj_close"].set_axis(pd.DatetimeIndex(table.index)).sort_index()
    return level.astype("float64").reindex(days).rename("spy")


def read_funds(sources: Sources, tickers: list[str],
               days: pd.DatetimeIndex) -> dict[str, pd.DataFrame]:
    """Wide frames close, close_raw, volume (date x ticker) of the store on ``days``."""
    wide: dict[str, dict[str, pd.Series]] = {c: {} for c in COLUMNS}
    for ticker in tickers:
        frame = read_fund(sources.daily_dir, ticker, days).reindex(days)
        for column in COLUMNS:
            wide[column][ticker] = frame[column]
    return {c: pd.DataFrame(v, index=days, columns=tickers) for c, v in wide.items()}


def fetcher(sources: Sources, funds: list[str], hedge: str | None,
            notes: dict | None = None) -> Callable:
    """``fetch(start, end)`` for the guard, for one fund list (and the hedge where there is one).
    It returns all dates it has; the guard cuts. ``notes`` receives the overlay's flag table."""
    tickers = list(funds) + ([hedge] if hedge else [])

    def fetch(start, end) -> dict:
        days = read_sessions(sources)
        wide = read_funds(sources, tickers, days)
        close, flags = overlay(wide["close"], wide["close_raw"])
        if notes is not None:
            notes["overlay"] = overlay_stamp(flags)
        return {"prices": close, "rf": read_rf(sources, days),
                "extra": {"close_raw": wide["close_raw"], "volume": wide["volume"],
                          "spy": read_benchmark(sources, days)}}

    return fetch


def coverage(prices: pd.DataFrame) -> dict:
    """Per instrument: first and last date with a price and the sessions missing between them."""
    out = {}
    for name, column in prices.items():
        seen = column.dropna()
        if seen.empty:
            out[name] = {"first": None, "last": None, "missing_sessions": 0}
            continue
        inside = column.loc[seen.index[0] : seen.index[-1]]
        out[name] = {"first": str(seen.index[0].date()), "last": str(seen.index[-1].date()),
                     "missing_sessions": int(inside.isna().sum())}
    return out


def implied_dividends(close: pd.DataFrame, close_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Cash per share and day for the whole-share account, which holds raw prices:
    D_t = raw(t-1) x close(t) / close(t-1) - raw(t), t-1 being the previous price date. With it
    the account earns exactly the total return of ``close``. Returns (dividends, counts).
    Uses no date after t."""
    out = pd.DataFrame(0.0, index=close.index, columns=close.columns)
    n_paid = n_negative = 0
    for name in close.columns:
        adjusted, raw = close[name].dropna(), close_raw[name].dropna()
        if len(adjusted) < 2:
            continue
        paid = (raw.shift(1) * adjusted / adjusted.shift(1) - raw).fillna(0.0)
        n_negative += int((paid < -ROUNDING_USD).sum())
        paid = pd.Series(np.where(paid > ROUNDING_USD, paid, 0.0), index=paid.index)
        n_paid += int((paid > 0).sum())
        out.loc[paid.index, name] = paid
    return out, {"distributions": n_paid, "negative_set_to_zero": n_negative}

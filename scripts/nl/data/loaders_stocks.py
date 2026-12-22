"""Loaders for ``ext/us_stocks_delisted/clean`` (build with ``build_stocks.py``).

STATUS: DO NOT USE UNTIL THE MAIN SESSION RULES ON IT. The tables come from the public DoltHub
database ``post-no-preference/stocks``. It states CC BY-SA 4.0 and names no upstream source, and
the same publisher's ``earnings`` database carries what look like a vendor's ratings, so the
origin is doubtful. Every loader therefore raises unless the caller passes
``acknowledge_unapproved=True``. See ``docs/research/next-level/data/us_stocks_delisted.md``.

Timing: the row of session t was published about 00:30 New York time on t+1 (commit times). A rule
that uses it follows the protocol's lag 1. Rows before 2018-01-16 were filled in later, for
companies and symbols of a later date: they are NOT survivorship-free and a symbol there may be
another company's. Prices are raw (unadjusted); dates are US exchange dates.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import dataset_dir, read_clean  # noqa: E402

DS = "us_stocks_delisted"
FIELDS = ("open", "high", "low", "close", "volume")


def _require(acknowledge_unapproved: bool) -> None:
    if acknowledge_unapproved is not True:
        raise PermissionError(
            "us_stocks_delisted is not approved for use: read its data sheet; pass "
            "acknowledge_unapproved=True only after the main session has ruled for it")


def load_prices(symbols: Iterable[str] | None = None, start=None, end=None, *,
                acknowledge_unapproved: bool = False) -> pd.DataFrame:
    """Raw daily bars in US dollars (volume in shares), one row per (date, symbol).

    Index ``date``; columns ``symbol, open, high, low, close, volume``; NaN where the source value
    was not positive or was a copy of the day before. ``symbol`` is the symbol as collected: a
    reused symbol appears under the same name, so join on a membership interval, never on the
    symbol alone. Value of session t: usable from t+1.
    """
    _require(acknowledge_unapproved)
    path = dataset_dir(DS) / "clean" / "prices.parquet"
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run build_stocks.py clean")
    filters = []
    if symbols is not None:
        filters.append(("symbol", "in", sorted(set(symbols))))
    if start is not None:
        filters.append(("date", ">=", pd.Timestamp(start)))
    if end is not None:
        filters.append(("date", "<=", pd.Timestamp(end)))
    out = pd.read_parquet(path, filters=filters or None)
    out["symbol"] = out["symbol"].astype(str)
    return out.set_index("date")


def load_splits(*, acknowledge_unapproved: bool = False) -> pd.DataFrame:
    """Splits from 2014-03-28 on (earlier ones are missing). Columns ``symbol, ex_date,
    to_factor, for_factor, ratio`` where ``ratio`` = new shares per old share."""
    _require(acknowledge_unapproved)
    return read_clean(DS, "splits")


def load_dividends(*, acknowledge_unapproved: bool = False) -> pd.DataFrame:
    """Cash amounts in US dollars per share by ex-date: ``symbol, ex_date, amount``.

    The share basis is mixed: many amounts before 2015 are divided by later splits (smaller than
    the store implies on 13 to 18% of ex-days in 2011 to 2013). See the data sheet.
    """
    _require(acknowledge_unapproved)
    return read_clean(DS, "dividends")


def load_symbols(*, acknowledge_unapproved: bool = False) -> pd.DataFrame:
    """Names of the membership symbols: ``symbol, security_name, listing_exchange, is_etf,
    last_seen``. The name is that of the symbol's latest holder, not of a past one."""
    _require(acknowledge_unapproved)
    return read_clean(DS, "symbols")


def total_returns(close: pd.Series, splits: pd.Series | None = None,
                  dividends: pd.Series | None = None) -> pd.Series:
    """Daily total return (decimal) of one symbol from raw closes.

    ``splits`` maps ex-date to new shares per old share, ``dividends`` ex-date to cash per new
    share. r_t = ratio_t * (close_t + dividend_t) / close_{t-1} - 1. An ex-date without a price
    row is applied to the next priced session. The first value is NaN.
    """
    close = close.sort_index().astype("float64")
    idx = pd.DatetimeIndex(close.index)

    def on_sessions(s: pd.Series | None, fill: float, how: str) -> np.ndarray:
        out = np.full(len(idx), fill)
        if s is None or s.empty:
            return out
        pos = idx.searchsorted(pd.DatetimeIndex(s.index))
        for p, v in zip(pos, s.to_numpy(dtype="float64"), strict=True):
            if 0 < p < len(idx):
                out[p] = out[p] * v if how == "mul" else out[p] + v
        return out

    ratio = on_sessions(splits, 1.0, "mul")
    cash = on_sessions(dividends, 0.0, "add")
    values = ratio * (close.to_numpy() + cash) / close.shift(1).to_numpy() - 1.0
    return pd.Series(values, index=idx, name="total_return")

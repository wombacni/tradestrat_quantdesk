"""Loader for the prepared Databento minute bars and auction ("cross") prices. This docstring is the
contract.

The data was bought (licence: internal use), lies outside git under
``$QUANTDESK_STORE/ext/databento/`` and is built from the vendor's files by
``scripts/data/databento_prepare.py``. Without it every reader raises ``MinuteDataMissing`` (CI has
none; use ``available()`` to skip). Checks and known holes: ``QUALITY.md`` beside the data and
``docs/DATA.md``, section "Databento minute bars".

Functions
---------
- ``available(store=None) -> bool``
- ``tickers(store=None) -> list[str]``: labels with bars.
- ``read_bars(ticker, start=None, end=None, session="regular", adjusted=True, store=None)``
- ``read_crosses(tickers=None, start=None, end=None, adjusted=True, official_only=True,
  store=None)``
- ``cross_panel(field, tickers=None, start=None, end=None, adjusted=True, official_only=True,
  store=None)``
- ``sessions(start=None, end=None, store=None)``: the exchange calendar.
- ``read_events(tickers=None, kinds=None, store=None)``: splits, spin-offs, breaks of identity.
- ``coverage(store=None)``: one row per ticker.
``start`` and ``end`` are dates, both inclusive.

Tickers
-------
A series carries the label of ``meta/ndx100_membership.csv`` (raw file, e.g. META, WTW, GEN, FISV,
BKR, TCOM), joined from the symbols the company used at the time (FB, WLTW, SYMC and NLOK, FI, BHGE,
CTRP). They are also the labels of ``quantdesk.universes.membership("ndx100", ...)``, except MYL
(there VTRS).
Dates on which a symbol meant something else are cut out: they are absent, not NaN. Where the label
passes from one company to another while both belong to the series (FOX and FOXA on 19 March 2019),
``segment`` goes up by one: never compute a return, a range or an average across two segments.

Time
----
Naive timestamps in America/New_York. A bar is stamped at its START: the bar 09:30 holds the trades
of 09:30:00 to 09:30:59 and is known at 09:31. Only minutes with a trade have a row; nothing is
filled.

"Regular session" means bars stamped from 09:30 to one minute before the close: 15:59, or 12:59 on
an early close (13:00). ``sessions()`` gives ``open`` and ``close`` as timestamps and
``early_close``. Trades of a cross are part of the vendor's bars: the opening cross is in the 09:30
bar (its volume and range; the bar's open can be a trade just before the cross), the closing cross
prints at or after 16:00 and so is in the 16:00 bar, NOT in a regular bar. ``session="regular"``
(default), ``"pre"``, ``"post"`` or ``"all"``.

``read_bars`` columns
---------------------
``open high low close volume split_factor segment`` (index ``ts``). ``segment`` is explained above.
``split_factor`` is the number of today's shares (end of the data) that one share of that day has
become. ``adjusted=True``: price = raw / split_factor and volume = raw x split_factor, so both are
on one share basis over the whole history. ``adjusted=False``: as traded. Either form converts to
the other with the column. Adjusted means SPLITS ONLY: dividends, special dividends and spin-offs
are not in the prices. The day of a large distribution shows as an overnight fall; those days are in
``read_events()`` (kind ``distribution``), with the factor that the daily store applies.
Volume is the volume of ONE exchange (stocks: Nasdaq; SPY, QQQ, IWM, DIA: NYSE Arca), not the tape.

``read_crosses`` columns
------------------------
One row per ticker and session on which the ticker has bars: ``date ticker open_cross open_size
close_cross close_size official split_factor segment``. A cross that did not take place or is not in
the data is NaN (its size too); no replacement is made here, the caller chooses and counts it.
``official`` is False where the exchange of the data was not the listing exchange that day (QQQ on
Arca; stocks before they moved their listing to Nasdaq, or after they left): such auctions are thin
and are not the official price. ``official_only=True`` (default) turns them into NaN. The first day
of a new listing has an IPO cross, which is not an opening cross: NaN.
``cross_panel(field)`` gives the same as a date x ticker frame, index = all sessions.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pandas as pd

from . import store as store_mod

SESSION_CODES = {"pre": 0, "regular": 1, "post": 2}
PRICES = ["open", "high", "low", "close"]
CROSS_FIELDS = ("open_cross", "open_size", "close_cross", "close_size")


class MinuteDataMissing(FileNotFoundError):
    """The prepared Databento data is not on this machine."""


def base_dir(store=None) -> Path:
    return store_mod.root(store) / "ext" / "databento"


def _need(path: Path, what: str) -> Path:
    if not path.exists():
        raise MinuteDataMissing(
            f"{what} not found: {path}. The Databento minute bars are licensed data outside git; "
            "set QUANTDESK_STORE to the store that holds them, or build them from the raw files "
            "with scripts/data/databento_prepare.py (see docs/DATA.md)."
        )
    return path


def available(store=None) -> bool:
    b = base_dir(store)
    return all((b / f).exists() for f in ("crosses.parquet", "sessions.parquet", "bars"))


def tickers(store=None) -> list[str]:
    d = _need(base_dir(store) / "bars", "prepared minute bars")
    return sorted(store_mod.file_to_ticker(p.stem) for p in d.glob("*.parquet"))


def _window(df: pd.DataFrame, col: str, start, end) -> pd.DataFrame:
    if start is not None:
        df = df[df[col] >= pd.Timestamp(start).normalize()]
    if end is not None:
        df = df[df[col] < pd.Timestamp(end).normalize() + pd.Timedelta(days=1)]
    return df


def read_bars(
    ticker: str, start=None, end=None, session: str = "regular", adjusted: bool = True, store=None
) -> pd.DataFrame:
    """Minute bars of one ticker, see the module docstring."""
    if session != "all" and session not in SESSION_CODES:
        raise ValueError(
            f"session must be 'all' or one of {sorted(SESSION_CODES)}, not {session!r}"
        )
    d = _need(base_dir(store) / "bars", "prepared minute bars")
    p = d / f"{store_mod.ticker_to_file(ticker)}.parquet"
    if not p.exists():
        raise KeyError(
            f"no minute bars for {ticker!r} ({len(list(d.glob('*.parquet')))} tickers have "
            "them, see minute_store.tickers())"
        )
    flt = []
    if start is not None:
        flt.append(("ts", ">=", pd.Timestamp(start).normalize()))
    if end is not None:
        flt.append(("ts", "<", pd.Timestamp(end).normalize() + pd.Timedelta(days=1)))
    if session != "all":
        flt.append(("session", "==", SESSION_CODES[session]))
    df = pd.read_parquet(p, filters=flt or None).set_index("ts")
    df["volume"] = df["volume"].astype("float64")
    if adjusted:
        for c in PRICES:
            df[c] = df[c] / df["split_factor"]
        df["volume"] = df["volume"] * df["split_factor"]
    return df[[*PRICES, "volume", "split_factor", "segment"]]


def read_crosses(
    tickers: Iterable[str] | None = None,
    start=None,
    end=None,
    adjusted: bool = True,
    official_only: bool = True,
    store=None,
) -> pd.DataFrame:
    """Opening and closing crosses, long format, see the module docstring."""
    df = pd.read_parquet(_need(base_dir(store) / "crosses.parquet", "prepared cross prices"))
    if tickers is not None:
        df = df[df["ticker"].isin([tickers] if isinstance(tickers, str) else list(tickers))]
    df = _window(df, "date", start, end).reset_index(drop=True)
    if official_only:
        df.loc[~df["official"], list(CROSS_FIELDS)] = float("nan")
    if adjusted:
        for side in ("open", "close"):
            df[f"{side}_cross"] = df[f"{side}_cross"] / df["split_factor"]
            df[f"{side}_size"] = df[f"{side}_size"] * df["split_factor"]
    return df


def cross_panel(
    field: str,
    tickers: Iterable[str] | None = None,
    start=None,
    end=None,
    adjusted: bool = True,
    official_only: bool = True,
    store=None,
) -> pd.DataFrame:
    """One cross field as a date x ticker frame over all sessions of the period."""
    if field not in CROSS_FIELDS:
        raise ValueError(f"field must be one of {CROSS_FIELDS}, not {field!r}")
    df = read_crosses(tickers, start, end, adjusted, official_only, store)
    return df.pivot(index="date", columns="ticker", values=field).reindex(
        sessions(start, end, store).index
    )


def sessions(start=None, end=None, store=None) -> pd.DataFrame:
    """Exchange sessions: index ``date``; ``open``, ``close`` (timestamps, New York),
    ``early_close``, ``minutes`` (390, or 210 on an early close)."""
    df = pd.read_parquet(_need(base_dir(store) / "sessions.parquet", "prepared session calendar"))
    return _window(df, "date", start, end).set_index("date")


def read_events(
    tickers: Iterable[str] | None = None, kinds: Iterable[str] | None = None, store=None
) -> pd.DataFrame:
    """``ticker date kind factor source``. ``split``: in ``split_factor``. ``distribution``: a
    spin-off or special dividend of more than 5% of the price, NOT in the prices (``factor`` = what
    the daily store divides earlier prices by). ``new_company``: first day of a new ``segment``."""
    df = pd.read_parquet(_need(base_dir(store) / "events.parquet", "prepared event list"))
    if tickers is not None:
        df = df[df["ticker"].isin([tickers] if isinstance(tickers, str) else list(tickers))]
    if kinds is not None:
        df = df[df["kind"].isin([kinds] if isinstance(kinds, str) else list(kinds))]
    return df.reset_index(drop=True)


def coverage(store=None) -> pd.DataFrame:
    """One row per ticker (index): ``first last sessions expected missing_sessions minute_share
    open_cross_share close_cross_share member_sessions member_covered`` and the gaps to the daily
    close in bp. Shares are over the sessions between first and last; cross shares count official
    crosses only."""
    return pd.read_parquet(_need(base_dir(store) / "coverage.parquet", "prepared coverage table"))

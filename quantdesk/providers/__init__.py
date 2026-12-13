"""Pluggable data providers that produce frames in the canonical store format.

Every provider implements the same small interface (``Provider``) and declares what it
supports. Network or terminal access is isolated in a few small methods per provider so that
everything else (adjustment arithmetic, time zones, chunking) is unit-tested with fakes.

- ``daily(tickers, start, end)`` yields ``(ticker, frame)`` with columns
  ``open, high, low, close, volume, close_raw`` (see ``quantdesk.store``). A ticker the provider
  has no data for is simply not yielded; the reason may be left in ``provider.errors[ticker]``.
- ``intraday(symbol, start, end, market)`` yields chunks of 1-minute bars (tz-aware UTC or
  exchange-local naive index, columns ``open, high, low, close, volume``), oldest first, so the
  caller can store each chunk as it arrives and an interrupted download resumes where it stopped.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Protocol, runtime_checkable

import pandas as pd

DAILY = "daily"
INTRADAY_US = "intraday_us"
INTRADAY_EU = "intraday_eu"


class MissingCredentials(RuntimeError):
    """A provider needs keys/login that are not configured. Callers skip the step (it is not
    marked done, so a later run with credentials picks it up) instead of retrying."""


@runtime_checkable
class Provider(Protocol):
    name: str
    supports: frozenset[str]
    notes: dict[str, str]          # dataset -> remark recorded in the manifest (e.g. "CFD quote")
    errors: dict[str, str]

    def daily(self, tickers: list[str], start: str,
              end: str | None = None) -> Iterator[tuple[str, pd.DataFrame]]: ...

    def intraday(self, symbol: str, start: str, end: str | None,
                 market: str) -> Iterator[pd.DataFrame]: ...


def normalise_ticker(t: str) -> str:
    """Yahoo-style ticker: upper case, share classes with '-' (BRK.B / BRK/B / BRK B -> BRK-B).

    Index (^GSPC), future (GC=F) and FX (EURUSD=X) symbols are kept as they are; foreign Yahoo
    suffixes such as ``SAP.DE`` (2+ letters) and the one-letter exchange suffixes ``.L .T .F .V``
    (London, Tokyo, Frankfurt, TSX Venture) are kept.
    """
    t = str(t).strip().upper()
    if not t or t.startswith("^") or "=" in t:
        return t
    t = re.sub(r"[ /]", ".", t)
    m = re.fullmatch(r"([A-Z0-9]+)\.([A-EG-KM-SUW-Z])", t)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    return t


def month_chunks(start: pd.Timestamp, end: pd.Timestamp) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """[start, end) split at calendar month boundaries (keeps tz)."""
    out, cur = [], start
    while cur < end:
        nxt = (cur.tz_localize(None) if cur.tz else cur).to_period("M").to_timestamp() \
            + pd.offsets.MonthBegin(1)
        if cur.tz is not None:
            nxt = nxt.tz_localize(cur.tz)
        nxt = min(nxt, end)
        out.append((cur, nxt))
        cur = nxt
    return out


def get_provider(name: str, **kw) -> Provider:
    """Instantiate a provider by name (imports lazily, so optional packages stay optional)."""
    name = name.lower()
    if name == "yahoo":
        from .yahoo import YahooProvider
        return YahooProvider(**kw)
    if name == "alpaca":
        from .alpaca import AlpacaProvider
        return AlpacaProvider(**kw)
    if name == "dukascopy":
        from .dukascopy import DukascopyProvider
        return DukascopyProvider(**kw)
    if name == "bloomberg":
        from .bloomberg import BloombergProvider
        return BloombergProvider(**kw)
    if name == "csvdir":
        from .csvdir import CsvDirProvider
        return CsvDirProvider(**kw)
    raise ValueError(f"unknown provider {name!r} (yahoo, alpaca, dukascopy, bloomberg, csvdir)")

"""Dukascopy 1-minute candles (``dukascopy-python``), used for the DAX.

The instrument is Dukascopy's **Germany 40 CFD** (``DEU.IDX/EUR``; in dukascopy-python 7.x the
constant ``dukascopy_python.instruments.I_DEU_IDX_EUR`` = ``"DEU.IDX-EUR"``, mapped to the
v1 feed name ``"DEU.IDX/EUR"``; the old ``INSTRUMENT_IDX_EUROPE_E_DAAX`` = ``"E_DAAX"`` code is
only kept in ``dukascopy_python.compat``). It is a broker CFD quote that tracks the cash DAX,
not the official Xetra index; the manifest records this. Candles are on the BID side, the
``volume`` column is Dukascopy's own CFD volume figure as given (small fractions such as 0.003
per minute; not exchange volume, not a tick count).

Times come back as UTC; the store converts them to Europe/Berlin and keeps 09:00-17:30. Bars
are requested month by month so an interrupted download resumes at the last stored month.
The data is stored under the symbol ``^GDAXI`` so ``config/strategies.yaml`` keeps working.

Network access is isolated in ``_fetch``.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterator

import pandas as pd

from . import INTRADAY_EU, month_chunks

log = logging.getLogger(__name__)

INSTRUMENTS = {"^GDAXI": "DEU.IDX-EUR", "DAX": "DEU.IDX-EUR"}
BERLIN = "Europe/Berlin"


def candles_to_frame(df: pd.DataFrame) -> pd.DataFrame:
    """``dukascopy_python.to_dataframe`` output (UTC index ``timestamp``) -> OHLCV, UTC."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    out = df[["open", "high", "low", "close", "volume"]].astype(float)
    idx = pd.DatetimeIndex(out.index)
    out.index = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
    return out.sort_index()


class DukascopyProvider:
    name = "dukascopy"
    supports = frozenset({INTRADAY_EU})

    def __init__(self, side: str = "bid", pause: float = 1.0, max_retries: int = 3,
                 backoff: float = 30.0, sleep: Callable[[float], None] = time.sleep,
                 now: Callable[[], pd.Timestamp] | None = None, **_):
        self.side = side
        self.pause = pause
        self.max_retries = max_retries
        self.backoff = backoff
        self.sleep = sleep
        self.now = now or (lambda: pd.Timestamp.now(tz="UTC"))
        self.errors: dict[str, str] = {}
        self.notes = {INTRADAY_EU: f"Dukascopy DEU.IDX/EUR (Germany 40 CFD quote, {side} side, "
                                   "Dukascopy CFD volume), NOT the Xetra cash index"}

    # ------------------------------------------------------------------ network (only here)
    def _fetch(self, instrument: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
        import dukascopy_python as dk

        side = dk.OfferSide.BID if self.side == "bid" else dk.OfferSide.ASK
        # start/end must be tz-aware: the library calls .astimezone(utc), which would treat a
        # naive datetime as the computer's local time
        candles = dk.fetch_candles(instrument, 1, dk.TimeUnit.MINUTE, side,
                                   start.tz_convert("UTC").to_pydatetime(),
                                   end.tz_convert("UTC").to_pydatetime())
        return dk.to_dataframe(candles)

    # --------------------------------------------------------------------------- logic
    def daily(self, tickers, start, end=None):
        raise NotImplementedError("dukascopy is used for intraday DAX bars only")

    def intraday(self, symbol: str, start, end, market: str = "EU") -> Iterator[pd.DataFrame]:
        inst = INSTRUMENTS.get(symbol, symbol)
        s = pd.Timestamp(start)
        s = s.tz_localize(BERLIN) if s.tz is None else s.tz_convert(BERLIN)
        e = pd.Timestamp(end) if end is not None else self.now()
        e = e.tz_localize(BERLIN) if e.tz is None else e.tz_convert(BERLIN)
        for cs, ce in month_chunks(s, e):
            for attempt in range(self.max_retries + 1):
                try:
                    df = candles_to_frame(self._fetch(inst, cs, ce))
                    break
                except Exception as exc:
                    if attempt == self.max_retries:
                        raise
                    log.warning("dukascopy %s %s failed (%s); retrying", inst, cs.date(), exc)
                    self.sleep(self.backoff * 2 ** attempt)
            self.sleep(self.pause)
            if not df.empty:
                yield df

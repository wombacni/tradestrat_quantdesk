"""Alpaca market data (``alpaca-py``): 1-minute and daily US stock/ETF bars.

Keys come from the environment (``ALPACA_API_KEY`` / ``ALPACA_SECRET_KEY``); never put them in a
file in this repository. A free "Basic" account can query the full consolidated (SIP) history
from 2016 on, except the most recent 15 minutes; requests therefore end at now - 20 minutes.

Intraday bars use ``adjustment="split"``: prices are split-adjusted but NOT dividend-adjusted.
That is deliberate: the opening strategies are flat overnight, so a dividend never falls inside
a position, while an unadjusted split would distort the ATR and range statistics across days.

Daily bars (an alternative to Yahoo) use ``adjustment="all"`` for OHLC + volume and a second
``adjustment="raw"`` request for ``close_raw``.

Network access is isolated in ``_get_bars``; the rest is tested with a fake.
"""

from __future__ import annotations

import logging
import os
import time
from collections.abc import Callable, Iterator

import pandas as pd

from . import DAILY, INTRADAY_US, MissingCredentials, month_chunks, normalise_ticker

log = logging.getLogger(__name__)

NY = "America/New_York"
SIP_DELAY = pd.Timedelta(minutes=20)    # free plan: no SIP data for the last 15 minutes
# errors that a retry cannot fix (bad keys, plan does not include the feed / range)
NO_RETRY_MARKERS = ("forbidden", "unauthorized", "not authorized", "subscription", "401", "403")


def bars_to_frame(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """``BarSet.df`` (MultiIndex symbol, timestamp UTC) -> one symbol's OHLCV, tz-aware UTC."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    if isinstance(df.index, pd.MultiIndex):
        if symbol not in df.index.get_level_values(0):
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
        df = df.xs(symbol, level=0)
    out = df[["open", "high", "low", "close", "volume"]].astype(float)
    idx = pd.DatetimeIndex(out.index)
    out.index = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
    return out.sort_index()


def daily_to_canonical(adj: pd.DataFrame, raw: pd.DataFrame) -> pd.DataFrame:
    """Combine an ``all``-adjusted and a ``raw`` daily request into the store layout."""
    if adj.empty:
        return pd.DataFrame()
    out = adj.copy()
    out.index = out.index.tz_convert(NY).tz_localize(None).normalize()
    r = raw["close"].copy() if not raw.empty else pd.Series(dtype=float)
    if not r.empty:
        r.index = r.index.tz_convert(NY).tz_localize(None).normalize()
    out["close_raw"] = r.reindex(out.index)
    return out


class AlpacaProvider:
    name = "alpaca"
    supports = frozenset({DAILY, INTRADAY_US})

    def __init__(self, api_key: str | None = None, secret_key: str | None = None,
                 feed: str = "sip", batch_size: int = 200, pause: float = 0.35,
                 max_retries: int = 4, backoff: float = 20.0,
                 now: Callable[[], pd.Timestamp] | None = None,
                 sleep: Callable[[float], None] = time.sleep, **_):
        self.api_key = api_key or os.environ.get("ALPACA_API_KEY")
        self.secret_key = secret_key or os.environ.get("ALPACA_SECRET_KEY")
        self.feed = feed
        self.batch_size = batch_size
        self.pause = pause            # free plan: 200 requests per minute
        self.max_retries = max_retries
        self.backoff = backoff
        self.now = now or (lambda: pd.Timestamp.now(tz="UTC"))
        self.sleep = sleep
        self.errors: dict[str, str] = {}
        self.notes = {INTRADAY_US: f"Alpaca 1-minute bars, feed={feed}, adjustment=split "
                                   "(dividends not adjusted intraday)",
                      DAILY: "Alpaca daily bars, adjustment=all; close_raw from adjustment=raw"}
        self._client_obj = None

    def check_ready(self) -> None:
        """Raise ``MissingCredentials`` before any request if the keys are not set."""
        if not (self.api_key and self.secret_key):
            raise MissingCredentials("ALPACA_API_KEY / ALPACA_SECRET_KEY are not set "
                                     "(see docs/DATA.md)")

    # ------------------------------------------------------------------ network (only here)
    def _client(self):
        if self._client_obj is None:
            self.check_ready()
            from alpaca.data.historical import StockHistoricalDataClient

            self._client_obj = StockHistoricalDataClient(self.api_key, self.secret_key)
        return self._client_obj

    def _get_bars(self, symbols: list[str], start: pd.Timestamp, end: pd.Timestamp,
                  timeframe: str, adjustment: str) -> pd.DataFrame:
        """One ``get_stock_bars`` request (the client follows next_page_token itself)."""
        from alpaca.data.enums import Adjustment, DataFeed
        from alpaca.data.requests import StockBarsRequest
        from alpaca.data.timeframe import TimeFrame

        req = StockBarsRequest(
            symbol_or_symbols=symbols,
            timeframe=TimeFrame.Minute if timeframe == "1Min" else TimeFrame.Day,
            start=start.to_pydatetime(), end=end.to_pydatetime(),
            adjustment=Adjustment(adjustment), feed=DataFeed(self.feed),
        )
        return self._client().get_stock_bars(req).df

    def _get_with_retry(self, *args) -> pd.DataFrame:
        for attempt in range(self.max_retries + 1):
            try:
                return self._get_bars(*args)
            except MissingCredentials:
                raise
            except Exception as exc:
                text = str(exc).lower()
                if attempt == self.max_retries or any(m in text for m in NO_RETRY_MARKERS):
                    raise
                wait = self.backoff * 2 ** attempt
                log.warning("alpaca request failed (%s); retry in %.0fs", exc, wait)
                self.sleep(wait)
        raise RuntimeError("unreachable")

    # --------------------------------------------------------------------------- logic
    def _cap_end(self, end) -> pd.Timestamp:
        cap = self.now() - SIP_DELAY
        if end is None:
            return cap
        e = pd.Timestamp(end)
        e = e.tz_localize(NY) if e.tz is None else e
        return min(e.tz_convert("UTC"), cap)

    def intraday(self, symbol: str, start, end, market: str = "US") -> Iterator[pd.DataFrame]:
        if market != "US":
            raise ValueError("alpaca only serves US markets")
        s = pd.Timestamp(start)
        s = s.tz_localize(NY) if s.tz is None else s.tz_convert(NY)
        e = self._cap_end(end).tz_convert(NY)
        for cs, ce in month_chunks(s, e):
            df = bars_to_frame(self._get_with_retry([normalise_ticker(symbol)], cs, ce, "1Min",
                                                    "split"), normalise_ticker(symbol))
            self.sleep(self.pause)
            if df.empty:
                continue
            yield df     # UTC; the store converts to New York time and keeps 09:30-16:00

    def daily(self, tickers: list[str], start: str,
              end: str | None = None) -> Iterator[tuple[str, pd.DataFrame]]:
        s = pd.Timestamp(start).tz_localize(NY)
        e = self._cap_end(end)
        tickers = list(dict.fromkeys(tickers))
        for i in range(0, len(tickers), self.batch_size):
            batch = tickers[i:i + self.batch_size]
            sym = {t: normalise_ticker(t).replace("-", ".") for t in batch}  # Alpaca: BRK.B
            try:
                adj = self._get_with_retry(list(sym.values()), s, e, "1Day", "all")
                raw = self._get_with_retry(list(sym.values()), s, e, "1Day", "raw")
            except Exception as exc:
                for t in batch:
                    self.errors[t] = f"alpaca daily failed: {exc}"
                continue
            for t in batch:
                df = daily_to_canonical(bars_to_frame(adj, sym[t]), bars_to_frame(raw, sym[t]))
                if df.empty:
                    self.errors[t] = "no data from alpaca"
                    continue
                yield t, df
            self.sleep(self.pause)

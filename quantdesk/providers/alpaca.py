"""Alpaca market data (``alpaca-py``): 1-minute and daily US stock/ETF bars, and NBBO quotes.

Keys come from the environment (``ALPACA_API_KEY`` / ``ALPACA_SECRET_KEY``); never put them in a
file in this repository. A free "Basic" account can query the full consolidated (SIP) history
from 2016 on, except the most recent 15 minutes; requests therefore end at now - 20 minutes.

Intraday bars use ``adjustment="split"``: prices are split-adjusted but NOT dividend-adjusted.
That is deliberate: the opening strategies are flat overnight, so a dividend never falls inside
a position, while an unadjusted split would distort the ATR and range statistics across days.

Daily bars (an alternative to Yahoo) use ``adjustment="all"`` for OHLC + volume and a second
``adjustment="raw"`` request for ``close_raw``.

The minute archive (``quantdesk/minute_archive.py``) uses ``raw_minute_bars`` instead: unadjusted
bars, one HTTP request per page so that every page counts against one rate limiter shared by all
worker threads, and ``asof`` for renamed companies. Only the market-data host is ever called,
never the trading API.

Network access is isolated in ``_get_bars`` and ``_get_json``; the rest is tested with a fake.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections.abc import Callable, Iterator

import pandas as pd

from . import DAILY, INTRADAY_US, MissingCredentials, month_chunks, normalise_ticker

log = logging.getLogger(__name__)

NY = "America/New_York"
SIP_DELAY = pd.Timedelta(minutes=20)    # free plan: no SIP data for the last 15 minutes
# errors that a retry cannot fix (bad keys, plan does not include the feed / range)
NO_RETRY_MARKERS = ("forbidden", "unauthorized", "not authorized", "subscription", "401", "403")
# HTTP answers that a retry cannot fix (invalid symbol or parameter, keys, plan)
NO_RETRY_STATUS = (400, 401, 403, 404, 422)
PAGE_LIMIT = 10_000                     # most bars the API returns in one page
RAW_COLS = ["ts", "open", "high", "low", "close", "volume", "trades", "vwap"]


class RateLimiter:
    """Token bucket for all threads: ``per_minute`` requests a minute, at most ``burst`` at once.
    ``hold(seconds)`` stops everybody (after an HTTP 429)."""

    def __init__(self, per_minute: float, burst: int = 5,
                 clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep):
        self.rate, self.burst = per_minute / 60.0, float(burst)
        self.clock, self.sleep = clock, sleep
        self.tokens, self.last, self.until = float(burst), clock(), 0.0
        self.lock = threading.Lock()

    def take(self) -> None:
        with self.lock:
            now = self.clock()
            self.tokens = min(self.burst, self.tokens + (now - self.last) * self.rate)
            self.last = now
            self.tokens -= 1.0                    # may go negative: the queue of waiting threads
            wait = max(-self.tokens / self.rate if self.tokens < 0 else 0.0, self.until - now)
        if wait > 0:
            self.sleep(wait)

    def hold(self, seconds: float) -> None:
        with self.lock:
            self.until = max(self.until, self.clock() + seconds)


def alpaca_symbol(ticker: str) -> str:
    """Share classes with a dot: BRK-B -> BRK.B."""
    return normalise_ticker(ticker).replace("-", ".")


def raw_bars_to_frame(rows: list[dict]) -> pd.DataFrame:
    """Bars as the API sends them -> ``RAW_COLS``, ``ts`` naive New York time (bar start)."""
    df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "v", "n", "vw"])
    df.columns = RAW_COLS
    ts = pd.to_datetime(df["ts"], utc=True)
    df["ts"] = ts.dt.tz_convert(NY).dt.tz_localize(None).astype("datetime64[ns]")
    for c in ("open", "high", "low", "close"):
        df[c] = df[c].astype("float64")
    df["volume"] = df["volume"].astype("float64").fillna(0).astype("int64")
    df["trades"] = df["trades"].astype("float64").fillna(0).astype("int32")
    df["vwap"] = df["vwap"].astype("float32")
    return df.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)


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
                 sleep: Callable[[float], None] = time.sleep,
                 limiter: RateLimiter | None = None, **_):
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
        self.limiter = limiter or RateLimiter(180)
        self._local = threading.local()          # one HTTP session per thread
        self._count = threading.Lock()
        self.requests = self.limited = 0         # pages asked for; HTTP 429 answers
        self.rate: dict[str, str] = {}           # rate-limit headers of the last answer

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

    def _raw_client(self):
        """This thread's client without data models; keeps the rate-limit headers it sees."""
        if getattr(self._local, "client", None) is None:
            self.check_ready()
            from alpaca.data.historical import StockHistoricalDataClient

            c = StockHistoricalDataClient(self.api_key, self.secret_key, raw_data=True)
            c._retry = 0                          # retries are ours: they must pass the limiter

            def note(r, *_, **__):
                self.rate = {k.lower(): v for k, v in r.headers.items()
                             if k.lower().startswith("x-ratelimit")}

            c._session.hooks["response"].append(note)
            self._local.client = c
        return self._local.client

    def _get_json(self, path: str, params: dict, version: str = "v2") -> dict:
        """One GET on the market-data host = one request against the rate limit."""
        return self._raw_client().get(path, params, api_version=version) or {}

    def get_page(self, path: str, params: dict, version: str = "v2") -> dict:
        """``_get_json`` through the shared limiter, with retries. After an HTTP 429 all threads
        wait until the time that the answer's reset header names."""
        for attempt in range(self.max_retries + 1):
            self.limiter.take()
            with self._count:
                self.requests += 1
            try:
                return self._get_json(path, params, version)
            except MissingCredentials:
                raise
            except Exception as exc:
                status = getattr(exc, "status_code", None)
                if attempt == self.max_retries or status in NO_RETRY_STATUS:
                    raise
                if status == 429:
                    with self._count:
                        self.limited += 1
                    reset = self.rate.get("x-ratelimit-reset", "")
                    left = int(reset) - self.now().timestamp() if reset.isdigit() else 15.0
                    self.limiter.hold(min(max(left, 1.0), 60.0))
                    continue
                wait = self.backoff * 2 ** attempt
                log.warning("alpaca request failed (%s, HTTP %s); retry in %.0fs",
                            type(exc).__name__, status, wait)
                self.sleep(wait)
        raise RuntimeError("unreachable")

    def raw_minute_bars(self, symbol: str, start: pd.Timestamp, end: pd.Timestamp,
                        asof: str | None = None) -> pd.DataFrame:
        """Unadjusted 1-minute bars of ``[start, end)`` (New York time), pre- and post-market
        included. ``asof`` = a day on which ``symbol`` meant the company wanted: the API then
        also returns the bars of its earlier and later symbols; ``"-"`` switches that off."""
        s = pd.Timestamp(start).tz_localize(NY)
        e = min(pd.Timestamp(end).tz_localize(NY) - pd.Timedelta(seconds=1), self._cap_end(None))
        if e <= s:
            return raw_bars_to_frame([])
        sym = alpaca_symbol(symbol)
        params = {"symbols": sym, "timeframe": "1Min", "adjustment": "raw", "feed": self.feed,
                  "limit": PAGE_LIMIT, "sort": "asc",
                  "start": s.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "end": e.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")}
        if asof:
            params["asof"] = asof
        rows: list[dict] = []
        while True:
            out = self.get_page("/stocks/bars", params)
            rows += (out.get("bars") or {}).get(sym) or []
            token = out.get("next_page_token")
            if not token:
                return raw_bars_to_frame(rows)
            params = {**params, "page_token": token}

    def raw_daily_bars(self, symbols: list[str], start: str, end: str, adjustment: str = "raw",
                       asof: str | None = None) -> dict[str, pd.DataFrame]:
        """Daily bars of many symbols from ``start`` to ``end`` (both included), ``RAW_COLS`` with
        ``ts`` = the session's date. ``{symbol as asked: frame}``; a symbol without a bar is
        absent. ``adjustment`` = ``raw`` or ``all`` (splits, dividends, spin-offs)."""
        names = {alpaca_symbol(x): x for x in symbols}
        s = pd.Timestamp(start).tz_localize(NY)
        e = min(pd.Timestamp(end).tz_localize(NY) + pd.Timedelta(hours=23), self._cap_end(None))
        params = {"symbols": ",".join(names), "timeframe": "1Day", "adjustment": adjustment,
                  "feed": self.feed, "limit": PAGE_LIMIT, "sort": "asc",
                  "start": s.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "end": e.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")}
        if asof:
            params["asof"] = asof
        rows: dict[str, list] = {}
        while True:
            out = self.get_page("/stocks/bars", params)
            for sym, bars in (out.get("bars") or {}).items():
                rows.setdefault(sym, []).extend(bars)
            token = out.get("next_page_token")
            if not token:
                break
            params = {**params, "page_token": token}
        frames = {}
        for sym, bars in rows.items():
            if sym in names:
                df = raw_bars_to_frame(bars)
                df["ts"] = df["ts"].dt.normalize()
                frames[names[sym]] = df.drop_duplicates("ts", keep="last").reset_index(drop=True)
        return frames

    def quotes(self, symbol: str, start: pd.Timestamp, end: pd.Timestamp,
               asof: str | None = None, limit: int = 1000) -> list[dict]:
        """NBBO quotes of ``[start, end]`` (New York time), newest first, at most ``limit``: one
        request, no paging. Each row has ``t`` (UTC), ``bp`` (bid) and ``ap`` (ask). ``asof`` as
        in ``raw_minute_bars``."""
        s = pd.Timestamp(start).tz_localize(NY)
        e = min(pd.Timestamp(end).tz_localize(NY), self._cap_end(None))
        if e <= s:
            return []
        sym = alpaca_symbol(symbol)
        params = {"symbols": sym, "feed": self.feed, "limit": limit, "sort": "desc",
                  "start": s.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "end": e.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")}
        if asof:
            params["asof"] = asof
        return (self.get_page("/stocks/quotes", params).get("quotes") or {}).get(sym) or []

    def corporate_actions(self, symbols: list[str] | None, start: str, end: str) -> list[dict]:
        """All corporate actions of the symbols (``None``: of the whole market) between two
        dates, one dict each with its ``type`` (``forward_splits``, ``cash_dividends``,
        ``cash_mergers``, ``name_changes``, ``worthless_removals``, ...)."""
        params = {"start": start, "end": end, "limit": 1000, "sort": "asc"}
        if symbols is not None:
            params["symbols"] = ",".join(alpaca_symbol(x) for x in symbols)
        rows: list[dict] = []
        while True:
            out = self.get_page("/corporate-actions", params, "v1")
            for kind, items in (out.get("corporate_actions") or {}).items():
                rows += [{"type": kind, **x} for x in items]
            token = out.get("next_page_token")
            if not token:
                return rows
            params = {**params, "page_token": token}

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

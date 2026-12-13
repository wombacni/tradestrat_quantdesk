"""Price data: download, cache and a synthetic generator for offline work.

Providers
---------
- ``yahoo``     : adjusted daily closes via the ``yfinance`` package (free, unofficial,
                  rate-limited; fine for a once-a-day GitHub Actions job).
- ``stooq``     : free CSV endpoint, used as a per-ticker fallback when Yahoo fails.
- ``synthetic`` : reproducible fake prices for tests and offline development.
                  Everything built from it is flagged ``synthetic`` in the output and
                  the dashboard shows a banner, so it is never mistaken for real data.
- ``local``     : the local Parquet store built by ``scripts/fetch_data.py``
                  (``quantdesk.store``, root ``$QUANTDESK_STORE`` or ``data/store``).

All prices are adjusted closes (splits and dividends), one column per ticker,
indexed by trading date.
"""

from __future__ import annotations

import io
import logging
import os
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

CACHE_DIR = Path(os.environ.get("QUANTDESK_CACHE", "data/cache"))


# --------------------------------------------------------------------------- yahoo
def _download_yahoo(tickers: list[str], start: str) -> pd.DataFrame:
    import yfinance as yf

    raw = yf.download(
        tickers,
        start=start,
        auto_adjust=True,
        progress=False,
        group_by="column",
        threads=True,
    )
    if raw is None or raw.empty:
        return pd.DataFrame()
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]]
    if not isinstance(close, pd.DataFrame):
        close = close.to_frame()
    if close.shape[1] == 1 and len(tickers) == 1:
        close.columns = tickers
    close.index = pd.to_datetime(close.index).tz_localize(None)
    return close.dropna(how="all", axis=1)


# --------------------------------------------------------------------------- stooq
def _download_stooq(ticker: str, start: str) -> pd.Series | None:
    import requests

    sym = ticker.lower().replace(".", "-") + ".us"
    url = f"https://stooq.com/q/d/l/?s={sym}&i=d"
    key = os.environ.get("STOOQ_API_KEY")
    if key:
        url += f"&apikey={key}"
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        df = pd.read_csv(io.StringIO(r.text))
    except Exception as exc:  # network, parsing, "No data"
        log.warning("stooq failed for %s: %s", ticker, exc)
        return None
    if "Close" not in df.columns or df.empty:
        return None
    s = df.set_index(pd.to_datetime(df["Date"]))["Close"].rename(ticker)
    return s[s.index >= pd.Timestamp(start)]


# ----------------------------------------------------------------------- synthetic
def synthetic_prices(tickers: Iterable[str], start: str = "2012-01-01", seed: int = 7,
                     end: str | None = None) -> pd.DataFrame:
    """Correlated geometric random walks with a shared market factor.

    Tickers that appear together in a sector share a factor, so pairs and
    ETF-vs-basket logic have something to find. Purely for offline testing.
    """
    tickers = list(dict.fromkeys(tickers))
    idx = pd.bdate_range(start, end or pd.Timestamp.today().normalize())
    n, k = len(idx), len(tickers)
    rng = np.random.default_rng(seed)
    market = rng.normal(0.0003, 0.010, n)
    sectors = {i: rng.normal(0, 0.007, n) for i in range(6)}
    rets = np.empty((n, k))
    for j, t in enumerate(tickers):
        h = sum(ord(c) for c in t)
        beta = 0.6 + (h % 7) / 10
        sector = sectors[h % 6]
        idio = rng.normal(0.0001, 0.008 + (h % 5) / 1000, n)
        rets[:, j] = beta * market + 0.8 * sector + idio
    prices = 100 * np.exp(np.cumsum(rets, axis=0))
    return pd.DataFrame(prices, index=idx, columns=tickers)


# ------------------------------------------------------------------------- public
def load_prices(tickers: Iterable[str], start: str, source: str = "yahoo",
                use_cache: bool = True) -> pd.DataFrame:
    """Return adjusted closes for ``tickers`` from ``start``.

    ``source`` is ``yahoo`` (with Stooq fallback per missing ticker), ``synthetic`` or
    ``local`` (the Parquet store). Downloaded data is cached in ``data/cache/prices.csv``; the
    cache is merged with fresh downloads so a partial outage does not wipe history.
    """
    tickers = sorted(set(tickers))
    if source == "synthetic":
        return synthetic_prices(tickers, start)
    if source == "local":
        close = _local_daily(tickers, start, ("close",))["close"]
        if close.empty:
            raise RuntimeError("No price data in the local store; run scripts/fetch_data.py.")
        return close[[t for t in tickers if t in close.columns]]

    cache_file = CACHE_DIR / "prices.csv"
    cached = pd.DataFrame()
    if use_cache and cache_file.exists():
        cached = pd.read_csv(cache_file, index_col=0, parse_dates=True)

    fresh = pd.DataFrame()
    try:
        fresh = _download_yahoo(tickers, start)
    except Exception as exc:
        log.warning("yahoo download failed: %s", exc)

    missing = [t for t in tickers if t not in fresh.columns or fresh[t].dropna().empty]
    for t in missing:
        s = _download_stooq(t, start)
        if s is not None and not s.empty:
            fresh = fresh.join(s, how="outer") if not fresh.empty else s.to_frame()

    if not cached.empty:
        # fresh values win; cached fills anything the providers did not return
        fresh = fresh.combine_first(cached) if not fresh.empty else cached

    if fresh.empty:
        raise RuntimeError("No price data could be loaded from any provider.")

    fresh = fresh.sort_index()
    if use_cache:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        fresh.to_csv(cache_file)

    still_missing = [t for t in tickers if t not in fresh.columns]
    if still_missing:
        log.warning("no data for: %s", ", ".join(still_missing))
    cols = [t for t in tickers if t in fresh.columns]
    return fresh.loc[fresh.index >= pd.Timestamp(start), cols]


# ------------------------------------------------------------------ market data
def _split_fields(raw: pd.DataFrame, tickers: list[str]) -> dict[str, pd.DataFrame]:
    out = {}
    for field in ("Close", "Volume"):
        if isinstance(raw.columns, pd.MultiIndex):
            f = raw[field]
        else:  # single ticker
            f = raw[[field]].rename(columns={field: tickers[0]})
        f.index = pd.to_datetime(f.index)
        out[field.lower()] = f.dropna(how="all", axis=1)
    return out


def load_ohlcv(tickers: Iterable[str], start: str,
               source: str = "yahoo") -> dict[str, pd.DataFrame]:
    """Daily adjusted close and volume, as ``{"close": df, "volume": df}``."""
    tickers = sorted(set(tickers))
    if source == "local":
        d = _local_daily(tickers, start, ("close", "volume"))
        if d["close"].empty:
            raise RuntimeError("none of the requested tickers is in the local store")
        return d
    if source == "synthetic":
        close = synthetic_prices(tickers, start)
        rng = np.random.default_rng(11)
        rets = close.pct_change().abs().fillna(0)
        base = rng.uniform(5e6, 5e7, len(tickers))
        vol = base * np.exp(rng.normal(0, 0.25, close.shape)) * (1 + 40 * rets.values)
        volume = pd.DataFrame(vol, index=close.index, columns=tickers)
        for t in tickers:
            if t.startswith("^"):
                volume[t] = np.nan
        return {"close": close, "volume": volume}

    import yfinance as yf

    raw = yf.download(tickers, start=start, auto_adjust=True, progress=False,
                      group_by="column", threads=True)
    if raw is None or raw.empty:
        raise RuntimeError("market download returned no data")
    out = _split_fields(raw, tickers)
    out["close"].index = out["close"].index.tz_localize(None)
    out["volume"].index = out["volume"].index.tz_localize(None)
    return out


def load_intraday(tickers: Iterable[str], interval: str = "5m", period: str = "30d",
                  source: str = "yahoo") -> dict[str, pd.DataFrame]:
    """Intraday bars (US/Eastern timestamps) as ``{"close": df, "volume": df}``.

    Yahoo serves 5-minute bars for roughly the last 60 days. Intraday data is
    only used for the market overview, never for backtests.
    """
    tickers = sorted(set(tickers))
    if source == "local":
        return _local_intraday_panel(tickers, interval, period)
    if source == "synthetic":
        days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=20)
        idx = pd.DatetimeIndex([d + pd.Timedelta(hours=9, minutes=30) + pd.Timedelta(minutes=5 * k)
                                for d in days for k in range(78)])
        rng = np.random.default_rng(3)
        mkt = rng.normal(0, 0.0007, len(idx))
        rets = np.column_stack([0.9 * mkt + rng.normal(0.00001 * (i - 5), 0.0006, len(idx))
                                for i in range(len(tickers))])
        close = pd.DataFrame(100 * np.exp(np.cumsum(rets, axis=0)), index=idx, columns=tickers)
        u = np.tile(np.r_[np.linspace(3, 1, 39), np.linspace(1, 2.5, 39)], len(days))
        vol = pd.DataFrame(np.outer(u, rng.uniform(2e4, 2e5, len(tickers)))
                           * np.exp(rng.normal(0, 0.3, close.shape)), index=idx, columns=tickers)
        return {"close": close, "volume": vol}

    import yfinance as yf

    raw = yf.download(tickers, interval=interval, period=period, auto_adjust=True,
                      progress=False, group_by="column", threads=True, prepost=False)
    if raw is None or raw.empty:
        raise RuntimeError("intraday download returned no data")
    out = _split_fields(raw, tickers)
    for df in out.values():
        idx = df.index
        if idx.tz is not None:
            idx = idx.tz_convert("America/New_York").tz_localize(None)
        df.index = idx
    return out


# ----------------------------------------------------------------- intraday OHLC store
INTRADAY_DIR = Path(os.environ.get("QUANTDESK_INTRADAY", "history/intraday"))
_TZ = {"US": "America/New_York", "EU": "Europe/Berlin"}


def synthetic_intraday_ohlc(
    ticker: str, market: str, days: int = 160, seed: int = 21
) -> pd.DataFrame:
    """Random-walk 5-minute bars with a mild opening-momentum effect, for offline tests."""
    rng = np.random.default_rng(seed + sum(map(ord, ticker)))
    o_h, o_m, n_bars = (9, 30, 78) if market == "US" else (9, 0, 102)
    sessions = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    rows, px = [], 100.0
    for d in sessions:
        px *= np.exp(rng.normal(0, 0.006))                      # overnight gap
        drift = rng.normal(0, 0.0004)
        start = d + pd.Timedelta(hours=o_h, minutes=o_m)
        for k in range(n_bars):
            r = rng.normal(drift if k < 6 or k >= n_bars - 6 else 0, 0.0012)
            o, c = px, px * np.exp(r)
            hi = max(o, c) * (1 + abs(rng.normal(0, 0.0005)))
            lo = min(o, c) * (1 - abs(rng.normal(0, 0.0005)))
            rows.append((start + pd.Timedelta(minutes=5 * k), o, hi, lo, c, rng.uniform(1e4, 1e5)))
            px = c
    cols = ["dt", "open", "high", "low", "close", "volume"]
    return pd.DataFrame(rows, columns=cols).set_index("dt")


def _download_intraday_ohlc(ticker: str, market: str) -> pd.DataFrame:
    import yfinance as yf

    raw = yf.download(ticker, interval="5m", period="60d", auto_adjust=False, progress=False,
                      prepost=False)
    if raw is None or raw.empty:
        return pd.DataFrame()
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    df = raw.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]]
    idx = df.index
    if idx.tz is not None:
        idx = idx.tz_convert(_TZ[market]).tz_localize(None)
    df.index = idx
    return df.dropna(subset=["close"])


def load_intraday_store(ticker: str, market: str, source: str = "yahoo",
                        save: bool = False) -> pd.DataFrame:
    """5-minute OHLC bars in exchange-local time: stored history merged with a fresh download.

    Yahoo serves only ~60 days of 5-minute bars, so the daily close run appends them to
    ``history/intraday/<ticker>.csv.gz`` (committed) and the sample grows every day.
    """
    if source == "synthetic":
        return synthetic_intraday_ohlc(ticker, market)
    if source == "local":
        from . import store

        return store.read_intraday(ticker, interval="5min", market=market)
    f = INTRADAY_DIR / f"{ticker.replace('^', '_').replace('=', '_')}.csv.gz"
    old = pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else pd.DataFrame()
    try:
        new = _download_intraday_ohlc(ticker, market)
    except Exception as exc:
        log.warning("intraday download failed for %s: %s", ticker, exc)
        new = pd.DataFrame()
    df = pd.concat([old, new]) if len(old) and len(new) else (new if len(new) else old)
    if df.empty:
        return df
    df = df[~df.index.duplicated(keep="last")].sort_index()
    if save:
        f.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(f, float_format="%.4f", compression="gzip")
    return df


# ------------------------------------------------------------------- local store & panels
PANEL_FIELDS = ("open", "high", "low", "close", "volume", "close_raw")


def _local_daily(tickers: list[str], start: str, fields) -> dict[str, pd.DataFrame]:
    from . import store

    out = store.read_daily(tickers, start=start, fields=fields)
    return {f: df.sort_index() for f, df in out.items()}


def _local_intraday_panel(tickers: list[str], interval: str, period: str
                          ) -> dict[str, pd.DataFrame]:
    """Close/volume of intraday bars from the store, last ``period`` (e.g. ``30d``)."""
    from . import store

    step = interval.replace("m", "min") if interval.endswith("m") else interval
    have = set(store.list_intraday())
    close, volume = {}, {}
    for t in tickers:
        if t not in have:
            continue
        bars = store.read_intraday(t, interval=step)
        if bars.empty:
            continue
        days = bars.index.normalize().unique()
        n = int(period.rstrip("d")) if period.endswith("d") else len(days)
        bars = bars[bars.index.normalize() >= days[-min(n, len(days))]]
        close[t], volume[t] = bars["close"], bars["volume"]
    if not close:
        raise RuntimeError("no intraday bars for these tickers in the local store")
    return {"close": pd.DataFrame(close).sort_index(), "volume": pd.DataFrame(volume).sort_index()}


def synthetic_panel(tickers: Iterable[str], start: str, seed: int = 13
                    ) -> dict[str, pd.DataFrame]:
    """Plausible daily OHLCV + close_raw built around ``synthetic_prices`` (offline/CI)."""
    tickers = list(dict.fromkeys(tickers))
    close = synthetic_prices(tickers, start)
    rng = np.random.default_rng(seed)
    shape = close.shape
    prev = close.shift().bfill()
    open_ = prev * np.exp(rng.normal(0, 0.004, shape))
    hi = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.006, shape)))
    lo = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.006, shape)))
    rets = close.pct_change().abs().fillna(0)
    vol = rng.uniform(1e6, 3e7, len(tickers)) * np.exp(rng.normal(0, 0.3, shape)) \
        * (1 + 30 * rets.values)
    # unadjusted close sits above the adjusted one in the past (about 1.5 % dividends a year)
    years_left = np.arange(len(close))[::-1][:, None] / 252
    raw = close * np.exp(0.015 * years_left)
    frames = {"open": open_, "high": hi, "low": lo, "close": close,
              "volume": pd.DataFrame(vol, index=close.index, columns=tickers),
              "close_raw": raw}
    for t in tickers:
        if t.startswith("^"):
            frames["volume"][t] = np.nan
    return {k: pd.DataFrame(v, index=close.index, columns=tickers) for k, v in frames.items()}


def load_panel(tickers: Iterable[str], start: str, source: str = "yahoo"
               ) -> dict[str, pd.DataFrame]:
    """Daily OHLCV panel ``{"open","high","low","close","volume","close_raw": wide frame}``.

    open/high/low/close are split- and dividend-adjusted, volume split-adjusted, close_raw is
    the unadjusted close (for price and dollar-volume filters).
    """
    tickers = sorted(set(tickers))
    if source == "synthetic":
        return synthetic_panel(tickers, start)
    if source == "local":
        return _local_daily(tickers, start, PANEL_FIELDS)
    from .providers.yahoo import YahooProvider

    cols: dict[str, dict[str, pd.Series]] = {f: {} for f in PANEL_FIELDS}
    for t, df in YahooProvider().daily(tickers, start):
        for f in PANEL_FIELDS:
            cols[f][t] = df[f]
    if not cols["close"]:
        raise RuntimeError("panel download returned no data")
    return {f: pd.DataFrame(v).sort_index() for f, v in cols.items()}

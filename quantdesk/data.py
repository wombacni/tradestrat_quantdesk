"""Price data: download, cache and a synthetic generator for offline work.

Providers
---------
- ``yahoo``     : adjusted daily closes via the ``yfinance`` package (free, unofficial,
                  rate-limited; fine for a once-a-day GitHub Actions job).
- ``stooq``     : free CSV endpoint, used as a per-ticker fallback when Yahoo fails.
- ``synthetic`` : reproducible fake prices for tests and offline development.
                  Everything built from it is flagged ``synthetic`` in the output and
                  the dashboard shows a banner, so it is never mistaken for real data.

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

    ``source`` is ``yahoo`` (with Stooq fallback per missing ticker) or ``synthetic``.
    Downloaded data is cached in ``data/cache/prices.csv``; the cache is merged with
    fresh downloads so a partial outage does not wipe history.
    """
    tickers = sorted(set(tickers))
    if source == "synthetic":
        return synthetic_prices(tickers, start)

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

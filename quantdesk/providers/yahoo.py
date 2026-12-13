"""Yahoo Finance daily bars via ``yfinance`` (free, unofficial, rate-limited).

We download with ``auto_adjust=False, actions=True``. For daily bars Yahoo returns
``Open/High/Low/Close`` already split-adjusted (not dividend-adjusted), ``Adj Close`` split- and
dividend-adjusted, ``Volume`` split-adjusted, and the split ratios in ``Stock Splits``. From that:

- dividend factor  ``f_t = Adj Close_t / Close_t``; adjusted ``open/high/low/close = OHLC_t * f_t``
  (one common factor per day, so intraday ranges stay consistent)
- unadjusted close ``close_raw_t = Close_t * prod(split ratios on dates after t)``

This is the same arithmetic yfinance itself uses for ``auto_adjust=True`` (``utils.auto_adjust``:
OHLC x Adj Close / Close), with ``close_raw`` added. Only ``_download`` touches the network;
everything else is plain pandas and unit-tested.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterator

import numpy as np
import pandas as pd

from . import DAILY, normalise_ticker

log = logging.getLogger(__name__)

# log/exception text that makes a batch worth retrying after a pause (rate limits, timeouts)
RATE_LIMIT_MARKERS = ("rate limit", "too many requests", "yfratelimiterror", "429",
                      "timed out", "timeout", "connection reset", "temporarily unavailable")


def yahoo_to_canonical(frame: pd.DataFrame) -> pd.DataFrame:
    """One ticker's yfinance frame (auto_adjust=False, actions=True) -> canonical daily frame."""
    f = frame.copy()
    f.columns = [str(c) for c in f.columns]
    if "Close" not in f.columns:
        return pd.DataFrame()
    f = f[f["Close"].notna() & (f["Close"] > 0)]
    if f.empty:
        return pd.DataFrame()
    close = f["Close"].astype(float)
    adj = f["Adj Close"].astype(float) if "Adj Close" in f.columns else close
    factor = (adj / close).where(lambda s: np.isfinite(s) & (s > 0)).ffill().bfill().fillna(1.0)
    splits = f["Stock Splits"].astype(float) if "Stock Splits" in f.columns else \
        pd.Series(0.0, index=f.index)
    splits = splits.where(splits > 0, 1.0).fillna(1.0)
    after = splits[::-1].cumprod()[::-1].shift(-1, fill_value=1.0)   # product over dates > t
    out = pd.DataFrame({
        "open": f["Open"].astype(float) * factor,
        "high": f["High"].astype(float) * factor,
        "low": f["Low"].astype(float) * factor,
        "close": adj,
        "volume": f["Volume"].astype(float) if "Volume" in f.columns else np.nan,
        "close_raw": close * after,
    }, index=f.index)
    idx = pd.DatetimeIndex(out.index)
    out.index = (idx.tz_localize(None) if idx.tz is not None else idx).normalize()
    return out


def _split_batch(raw: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """Columns of one ticker from a yfinance download (group_by='ticker' or 'column')."""
    if raw is None or raw.empty:
        return pd.DataFrame()
    cols = raw.columns
    if isinstance(cols, pd.MultiIndex):
        for level in range(cols.nlevels):
            if ticker in cols.get_level_values(level):
                return raw.xs(ticker, axis=1, level=level).dropna(how="all")
        return pd.DataFrame()
    return raw.dropna(how="all")


class _LogCapture(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.messages: list[str] = []

    def emit(self, record):
        try:
            self.messages.append(record.getMessage())
        except Exception:
            pass


class YahooProvider:
    name = "yahoo"
    supports = frozenset({DAILY})

    def __init__(self, batch_size: int = 100, pause: float = 2.0, max_retries: int = 5,
                 backoff: float = 30.0, sleep: Callable[[float], None] = time.sleep, **_):
        self.batch_size = batch_size
        self.pause = pause
        self.max_retries = max_retries
        self.backoff = backoff
        self.sleep = sleep
        self.errors: dict[str, str] = {}
        self.notes = {DAILY: "Yahoo Finance via yfinance: OHLC adjusted with Adj Close / Close; "
                             "close_raw rebuilt from split ratios"}

    # ------------------------------------------------------------------ network (only here)
    def _download(self, symbols: list[str], start: str, end: str | None
                  ) -> tuple[pd.DataFrame, bool]:
        """One ``yf.download`` call. Returns (frame, rate_limited)."""
        import yfinance as yf

        cap = _LogCapture()
        yl = logging.getLogger("yfinance")
        yl.addHandler(cap)
        try:
            raw = yf.download(symbols, start=start, end=end, auto_adjust=False, actions=True,
                              group_by="ticker", threads=True, progress=False, repair=False,
                              multi_level_index=True, timeout=30)
        except Exception as exc:  # YFRateLimitError or a network failure for the whole batch
            log.warning("yahoo batch failed: %r", exc)
            return pd.DataFrame(), True  # retry with backoff either way
        finally:
            yl.removeHandler(cap)
        text = " ".join(cap.messages).lower()
        return (raw if raw is not None else pd.DataFrame()), any(m in text
                                                                 for m in RATE_LIMIT_MARKERS)

    # --------------------------------------------------------------------------- logic
    def daily(self, tickers: list[str], start: str,
              end: str | None = None) -> Iterator[tuple[str, pd.DataFrame]]:
        tickers = list(dict.fromkeys(tickers))
        for i in range(0, len(tickers), self.batch_size):
            batch = tickers[i:i + self.batch_size]
            sym = {t: normalise_ticker(t) for t in batch}
            pending = list(batch)
            for attempt in range(self.max_retries + 1):
                raw, limited = self._download([sym[t] for t in pending], start, end)
                still = []
                for t in pending:
                    df = yahoo_to_canonical(_split_batch(raw, sym[t].upper()))
                    if df.empty:
                        still.append(t)
                    else:
                        self.errors.pop(t, None)
                        yield t, df
                pending = still
                if not pending or not limited or attempt == self.max_retries:
                    break
                wait = self.backoff * 2 ** attempt
                log.warning("yahoo rate limit / batch failure; %d tickers pending, retry %d/%d "
                            "in %.0fs", len(pending), attempt + 1, self.max_retries, wait)
                self.sleep(wait)
            for t in pending:
                self.errors[t] = "no data from yahoo (delisted, renamed or rate-limited)"
            if i + self.batch_size < len(tickers):
                self.sleep(self.pause)

    def intraday(self, symbol, start, end, market):
        raise NotImplementedError("yahoo intraday history is only ~60 days; use alpaca/dukascopy")

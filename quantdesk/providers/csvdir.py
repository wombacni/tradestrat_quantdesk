"""Generic importer for a folder of CSV / TXT / Parquet / Excel files.

This is the route for Stooq bulk packs, FirstRate Data, Norgate or EODHD exports and Bloomberg
Excel/CSV exports. Two layouts are understood:

- one file per ticker (ticker = file name stem, e.g. ``AAPL.csv`` or Stooq's ``aapl.us.txt`` with
  ``strip_suffix=".US"``), or
- one long file (or several) with a ticker column (``ticker_column=...``).

Columns are matched case-insensitively after removing ``<>`` (Stooq) and spaces; the usual
aliases are built in (``Date``/``Datetime``/``Timestamp``, ``Vol`` -> volume,
``Adj Close`` -> adj_close, ``Symbol`` -> ticker). Anything else is given with ``mapping``,
e.g. ``{"PX_LAST": "close", "PX_VOLUME": "volume"}``.

Adjustment (daily):

- ``adjusted=True``  (default): open/high/low/close in the file are already split- and dividend-
  adjusted (Stooq, Norgate "total return" exports). ``close_raw`` comes from a ``close_raw``
  column if mapped, otherwise it is set to the adjusted close and the manifest says so.
- ``adjusted=False``: open/high/low/close are unadjusted. If an ``adj_close`` column exists,
  OHLC are scaled by ``adj_close / close`` and ``close_raw = close``; if not, prices stay
  unadjusted (logged as a warning).

Intraday files: timestamps without a zone are read in ``tz`` (default: the exchange zone);
``bar_label="end"`` shifts end-labelled bars to the start-labelled store convention.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pandas as pd

from ..store import MARKETS
from . import DAILY, INTRADAY_EU, INTRADAY_US, normalise_ticker

log = logging.getLogger(__name__)

ALIASES = {
    "date": "date", "datetime": "date", "timestamp": "date", "time": "time", "dt": "date",
    "day": "date", "tradedate": "date",
    "open": "open", "high": "high", "low": "low", "close": "close", "last": "close",
    "volume": "volume", "vol": "volume",
    "adjclose": "adj_close", "adj_close": "adj_close", "adjustedclose": "adj_close",
    "close_raw": "close_raw", "closeraw": "close_raw", "unadjustedclose": "close_raw",
    "ticker": "ticker", "symbol": "ticker", "security": "ticker",
}
SUFFIXES = (".csv", ".txt", ".parquet", ".xlsx", ".csv.gz", ".txt.gz")


def parse_mapping(text: str | None) -> dict[str, str]:
    """``"Date=date,PX_LAST=close"`` -> dict (CLI helper)."""
    if not text:
        return {}
    out = {}
    for part in text.split(","):
        if part.strip():
            k, _, v = part.partition("=")
            out[k.strip()] = v.strip()
    return out


def _key(col: str) -> str:
    return re.sub(r"[<>\s]", "", str(col)).lower()


def _read_file(path: Path) -> pd.DataFrame:
    name = path.name.lower()
    if name.endswith(".parquet"):
        df = pd.read_parquet(path)
        return df.reset_index() if not isinstance(df.index, pd.RangeIndex) else df
    if name.endswith(".xlsx"):
        return pd.read_excel(path)
    return pd.read_csv(path, sep=None, engine="python")


class CsvDirProvider:
    name = "csvdir"
    supports = frozenset({DAILY, INTRADAY_US, INTRADAY_EU})

    def __init__(self, path: str | Path, mapping: dict[str, str] | None = None,
                 ticker_column: str | None = None, tz: str | None = None,
                 adjusted: bool = True, strip_suffix: str | None = None,
                 bar_label: str = "start", date_format: str | None = None, **_):
        self.path = Path(path)
        self.mapping = {_key(k): v for k, v in (mapping or {}).items()}
        self.ticker_column = _key(ticker_column) if ticker_column else None
        self.tz = tz
        self.adjusted = adjusted
        self.strip_suffix = strip_suffix.upper() if strip_suffix else None
        self.bar_label = bar_label
        self.date_format = date_format
        self.errors: dict[str, str] = {}
        self.notes: dict[str, str] = {}
        self._frames: dict[str, pd.DataFrame] | None = None

    # --------------------------------------------------------------------------- reading
    def _ticker_from_name(self, path: Path) -> str:
        stem = path.name
        for s in SUFFIXES:
            if stem.lower().endswith(s):
                stem = stem[: -len(s)]
                break
        t = stem.upper()
        if self.strip_suffix and t.endswith(self.strip_suffix):
            t = t[: -len(self.strip_suffix)]
        return normalise_ticker(t)

    def _standardise(self, df: pd.DataFrame) -> pd.DataFrame:
        ren = {}
        for c in df.columns:
            k = _key(c)
            ren[c] = self.mapping.get(k) or (
                "ticker" if self.ticker_column and k == self.ticker_column else ALIASES.get(k, k))
        df = df.rename(columns=ren)
        df = df.loc[:, ~df.columns.duplicated()]
        if "date" not in df.columns:
            raise ValueError(f"no date column in {list(df.columns)}; pass a mapping")
        d = df["date"].astype(str)
        if self.date_format:
            dt = pd.to_datetime(d, format=self.date_format)
        elif d.str.fullmatch(r"\d{8}").all():          # Stooq YYYYMMDD
            dt = pd.to_datetime(d, format="%Y%m%d")
        else:
            dt = pd.to_datetime(d, utc=d.str.contains(r"[+-]\d\d:?\d\d$|Z$").any())
        if "time" in df.columns:                         # separate time column (Stooq HHMMSS)
            t = df["time"].astype(str).str.replace(":", "").str.zfill(6)
            if not (t == "000000").all():
                dt = dt + pd.to_timedelta(t.str[:2] + ":" + t.str[2:4] + ":" + t.str[4:6])
        df = df.drop(columns=[c for c in ("date", "time") if c in df.columns])
        df.index = pd.DatetimeIndex(dt)
        return df.sort_index()

    def _load(self) -> dict[str, pd.DataFrame]:
        if self._frames is not None:
            return self._frames
        files = [self.path] if self.path.is_file() else sorted(
            p for p in self.path.rglob("*") if p.is_file() and p.name.lower().endswith(SUFFIXES))
        frames: dict[str, list[pd.DataFrame]] = {}
        for f in files:
            try:
                df = self._standardise(_read_file(f))
            except Exception as exc:
                log.warning("skipping %s: %s", f, exc)
                self.errors[f.name] = str(exc)
                continue
            if "ticker" in df.columns:
                for t, g in df.groupby("ticker"):
                    t = str(t).upper()
                    if self.strip_suffix and t.endswith(self.strip_suffix):
                        t = t[: -len(self.strip_suffix)]
                    frames.setdefault(normalise_ticker(t), []).append(g.drop(columns="ticker"))
            else:
                frames.setdefault(self._ticker_from_name(f), []).append(df)
        self._frames = {t: pd.concat(v).sort_index() for t, v in frames.items()}
        return self._frames

    def tickers(self) -> list[str]:
        return sorted(self._load())

    # ----------------------------------------------------------------------------- daily
    def to_daily(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.apply(pd.to_numeric, errors="coerce")
        close = df["close"]
        out = pd.DataFrame(index=df.index)
        vol = df["volume"] if "volume" in df.columns else pd.Series(np.nan, index=df.index)
        if self.adjusted:
            for c in ("open", "high", "low"):
                out[c] = df[c] if c in df.columns else close
            out["close"] = close
            out["close_raw"] = df["close_raw"] if "close_raw" in df.columns else close
        else:
            k = (df["adj_close"] / close) if "adj_close" in df.columns else 1.0
            for c in ("open", "high", "low"):
                out[c] = (df[c] if c in df.columns else close) * k
            out["close"] = close * k
            out["close_raw"] = close
        out["volume"] = vol
        idx = out.index
        out.index = (idx.tz_localize(None) if idx.tz is not None else idx).normalize()
        return out

    def daily(self, tickers: list[str] | None, start: str | None = None,
              end: str | None = None) -> Iterator[tuple[str, pd.DataFrame]]:
        frames = self._load()
        if self.adjusted:
            self.notes[DAILY] = (f"csvdir import from {self.path} (prices as adjusted in the "
                                 "file; close_raw = adjusted close unless a close_raw column)")
        else:
            self.notes[DAILY] = f"csvdir import from {self.path} (adjusted with adj_close/close)"
        if not self.adjusted and not any("adj_close" in f.columns for f in frames.values()):
            log.warning("adjusted=False and no adj_close column: prices stay unadjusted")
        for t in (tickers or sorted(frames)):
            df = frames.get(t)
            if df is None or "close" not in df.columns:
                self.errors[t] = "not in import folder" if df is None else "no close column"
                continue
            out = self.to_daily(df)
            if start:
                out = out[out.index >= pd.Timestamp(start)]
            if end:
                out = out[out.index <= pd.Timestamp(end)]
            if len(out):
                yield t, out

    # -------------------------------------------------------------------------- intraday
    def intraday(self, symbol: str, start=None, end=None,
                 market: str = "US") -> Iterator[pd.DataFrame]:
        df = self._load().get(symbol)
        if df is None:
            self.errors[symbol] = "not in import folder"
            return
        df = df[[c for c in ("open", "high", "low", "close", "volume") if c in df.columns]]
        df = df.apply(pd.to_numeric, errors="coerce")
        idx = pd.DatetimeIndex(df.index)
        if idx.tz is None:
            idx = idx.tz_localize(self.tz or MARKETS[market]["tz"], ambiguous="NaT",
                                  nonexistent="NaT")
        if self.bar_label == "end":
            idx = idx - pd.Timedelta(minutes=1)
        df.index = idx
        df = df[df.index.notna()]
        if start is not None:
            df = df[df.index >= pd.Timestamp(start, tz=df.index.tz)]
        if end is not None:
            df = df[df.index < pd.Timestamp(end, tz=df.index.tz) + pd.Timedelta(days=1)]
        self.notes[INTRADAY_US if market == "US" else INTRADAY_EU] = \
            f"csvdir import from {self.path}"
        for _, part in df.groupby(df.index.year):
            yield part

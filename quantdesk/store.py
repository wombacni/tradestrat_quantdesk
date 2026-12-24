"""Local, provider-agnostic market data store (one canonical format, Parquet files).

Layout under the store root (env ``QUANTDESK_STORE``, default ``data/store/``)::

    daily/<TICKER>.parquet            one file per ticker, see DAILY_COLS
    intraday/<SYMBOL>/<YYYY>.parquet  1-minute bars, one file per symbol and calendar year
    meta/universe.csv                 ticker,name,sector,industry,type,source
    meta/sp500_membership.csv         ticker,start,end  (point-in-time S&P 500 intervals)
    meta/rates.csv                    date,dtb3  (3-month T-bill, % p.a., FRED DTB3)
    meta/manifest.json                per dataset: provider, fetch time, start/end, rows, failures
    meta/failures.csv, meta/quality.csv

Conventions
-----------
- **Daily**: naive DatetimeIndex (trading date). ``open, high, low, close`` are split- AND
  dividend-adjusted with one common factor per day, ``volume`` is split-adjusted and
  ``close_raw`` is the unadjusted close (for price and dollar-volume filters).
- **Intraday**: naive exchange-local timestamps (US: America/New_York, EU: Europe/Berlin), each
  bar labelled by its START time, regular session only (US 09:30-16:00, DAX 09:00-17:30).
- Values are stored as float32 (relative precision ~6e-8, far below any price tick) so that the
  transfer bundle (``quantdesk.bundle``) round-trips bit for bit. Readers return float64.
- Writers merge into existing files and replace them atomically (temp file + ``os.replace``):
  an interrupted run never leaves a half-written file and never loses existing history.
- Nothing is written unchecked: ``quantdesk.write_gate`` sets rows with impossible values aside
  (``meta/quarantine/``), refuses another company's prices under a known symbol, and notes large
  moves and restated returns (``meta/flags.csv``).

Strategies never read files directly; they go through ``quantdesk.data`` (``source="local"``).

Known bad days of the daily files are listed in ``config/price_corrections.yaml``; the daily
readers apply them in memory (``corrected=False`` returns the stored numbers, files are never
rewritten).
"""

from __future__ import annotations

import json
import logging
import os
import re
from collections.abc import Iterable
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

log = logging.getLogger(__name__)

DAILY_COLS = ["open", "high", "low", "close", "volume", "close_raw"]
INTRADAY_COLS = ["open", "high", "low", "close", "volume"]
UNIVERSE_COLS = ["ticker", "name", "sector", "industry", "type", "source"]
MEMBERSHIP_COLS = ["ticker", "start", "end"]
DTYPE = "float32"
ADJUSTED_COLS = ["open", "high", "low", "close"]
_CONFIG = Path(__file__).resolve().parent.parent / "config"
PRICE_CORRECTIONS_PATH = _CONFIG / "price_corrections.yaml"
_RETURN_ACTIONS = ("set_return", "neutral")
_RANGE_ACTIONS = ("drop_before", "scale_raw")      # act on a stretch, need no row on their date

# Regular sessions in exchange-local time (same hours as quantdesk/strategies/opening.py).
MARKETS = {
    "US": {"tz": "America/New_York", "open": "09:30", "close": "16:00", "early_close": "13:00"},
    "EU": {"tz": "Europe/Berlin", "open": "09:00", "close": "17:30"},
}


# ------------------------------------------------------------------------------ paths
def root(path: str | os.PathLike | None = None) -> Path:
    """Store root: explicit argument, else env ``QUANTDESK_STORE``, else ``data/store``."""
    return Path(path or os.environ.get("QUANTDESK_STORE", "data/store"))


def meta_dir(store: str | os.PathLike | None = None) -> Path:
    return root(store) / "meta"


# File-name-safe ticker encoding. Upper-case letters, digits and '-' are kept; everything else is
# an escape that starts with '_' and is lower-case, so names never collide on case-insensitive
# file systems (macOS) and decoding is unambiguous.
_ESC = {"_": "__", "^": "_i", "=": "_e", "/": "_s", ".": "_d"}
_UNESC = {v[1]: k for k, v in _ESC.items()}


def ticker_to_file(ticker: str) -> str:
    out = []
    for ch in ticker:
        if ch in _ESC:
            out.append(_ESC[ch])
        elif ch.isascii() and (ch.isupper() or ch.isdigit() or ch == "-"):
            out.append(ch)
        elif ch.isascii() and ch.islower():
            out.append("_l" + ch)
        else:
            out.append(f"_x{ord(ch):04x}")
    return "".join(out)


def file_to_ticker(name: str) -> str:
    out, i = [], 0
    while i < len(name):
        ch = name[i]
        if ch != "_":
            out.append(ch)
            i += 1
            continue
        code = name[i + 1]
        if code in _UNESC:
            out.append(_UNESC[code])
            i += 2
        elif code == "l":
            out.append(name[i + 2])
            i += 3
        elif code == "x":
            out.append(chr(int(name[i + 2:i + 6], 16)))
            i += 6
        else:
            raise ValueError(f"bad escape in store file name {name!r}")
    return "".join(out)


def daily_path(ticker: str, store=None) -> Path:
    return root(store) / "daily" / f"{ticker_to_file(ticker)}.parquet"


def intraday_dir(symbol: str, store=None) -> Path:
    return root(store) / "intraday" / ticker_to_file(symbol)


# ------------------------------------------------------------------------- low-level io
def _atomic_write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    df = df.copy()
    df.index = pd.DatetimeIndex(df.index).as_unit("ns")   # one time unit across pandas versions
    try:
        df.to_parquet(tmp, engine="pyarrow", compression="zstd", index=True)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def atomic_write_parquet_plain(df: pd.DataFrame, path: Path) -> None:
    """A table without an index (side files of the store)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        df.to_parquet(tmp, engine="pyarrow", compression="zstd", index=False)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def atomic_write_csv(df: pd.DataFrame, path: Path, **kw) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    df.to_csv(tmp, **kw)
    os.replace(tmp, path)


def _read_parquet(path: Path) -> pd.DataFrame:
    df = pd.read_parquet(path, engine="pyarrow")
    df.index = pd.DatetimeIndex(df.index)
    df.index.name = "date" if "daily" in path.parts else "dt"
    return df


# ------------------------------------------------------------------------ canonical form
def canonical_daily(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalise a daily frame to the store layout (raises on missing columns)."""
    df = df.copy()
    df.columns = [str(c).lower() for c in df.columns]
    if "close_raw" not in df.columns and "close" in df.columns:
        raise ValueError("daily frame needs close_raw (unadjusted close)")
    missing = [c for c in DAILY_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"daily frame is missing columns {missing}")
    idx = pd.DatetimeIndex(pd.to_datetime(df.index))
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    df.index = idx.normalize()
    df.index.name = "date"
    df = df[DAILY_COLS].apply(pd.to_numeric, errors="coerce").astype("float64")
    df = df[df["close"].notna()]
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df


def canonical_intraday(df: pd.DataFrame, market: str) -> pd.DataFrame:
    """Normalise 1-minute bars: tz-aware input is converted to exchange time; regular session."""
    df = df.copy()
    df.columns = [str(c).lower() for c in df.columns]
    if "volume" not in df.columns:
        df["volume"] = np.nan
    missing = [c for c in INTRADAY_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"intraday frame is missing columns {missing}")
    idx = pd.DatetimeIndex(pd.to_datetime(df.index))
    if idx.tz is not None:
        idx = idx.tz_convert(MARKETS[market]["tz"]).tz_localize(None)
    df.index = idx
    df.index.name = "dt"
    df = df[INTRADAY_COLS].apply(pd.to_numeric, errors="coerce").astype("float64")
    df = session_filter(df.dropna(subset=["close"]), market)
    return df[~df.index.duplicated(keep="last")].sort_index()


def session_filter(df: pd.DataFrame, market: str) -> pd.DataFrame:
    """Keep bars that START inside the regular session [open, close) on trading days.

    US: on NYSE early-close days (13:00) the bars after the close are extended-hours trading
    and are dropped. EU: the DAX CFD is also quoted on Xetra holidays (24/26/31 Dec, Easter
    Monday, 1 May, ...); those days have no cash session and are dropped.
    """
    if df.empty:
        return df
    m = MARKETS[market]
    out = df.between_time(m["open"], m["close"], inclusive="left")
    out = out[out.index.day_of_week < 5]
    if out.empty:
        return out
    days = out.index.normalize()
    years = range(days.min().year, days.max().year + 1)
    if market == "US":
        early = days.isin(sorted(us_early_closes(years)))
        eh, em = (int(x) for x in m["early_close"].split(":"))
        minute = out.index.hour * 60 + out.index.minute
        out = out[~(early & (minute >= eh * 60 + em))]
    elif market == "EU":
        out = out[~days.isin(sorted(xetra_holidays(years)))]
    return out


# ----------------------------------------------------------------------- trading calendars
def _easter(year: int) -> pd.Timestamp:
    """Gregorian Easter Sunday (anonymous Gregorian algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    j = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * j) // 451
    month, day = divmod(h + j - 7 * m + 114, 31)
    return pd.Timestamp(year, month, day + 1)


def us_early_closes(years: Iterable[int]) -> set[pd.Timestamp]:
    """NYSE 13:00 closes: 3 July and 24 December when they fall Monday-Thursday, and the day
    after Thanksgiving (matches Alpaca SIP bar counts 2016-2026)."""
    out = set()
    for y in years:
        for d in (pd.Timestamp(y, 7, 3), pd.Timestamp(y, 12, 24)):
            if d.day_of_week <= 3:
                out.add(d)
        nov1 = pd.Timestamp(y, 11, 1)
        thanksgiving = nov1 + pd.Timedelta(days=(3 - nov1.day_of_week) % 7 + 21)
        out.add(thanksgiving + pd.Timedelta(days=1))
    return out


# Xetra closures that are not every year (checked against Yahoo ^GDAXI daily bars 2013-2026)
XETRA_WHIT_MONDAY_CLOSED = range(2015, 2022)
XETRA_UNITY_DAY_CLOSED = range(2000, 2020)        # 3 October
XETRA_EXTRA_CLOSED = {pd.Timestamp("2017-10-31")}  # 500 years of the Reformation


def xetra_holidays(years: Iterable[int]) -> set[pd.Timestamp]:
    """Weekdays without a Xetra session: 1 Jan, Good Friday, Easter Monday, 1 May, 24-26 Dec,
    31 Dec, plus Whit Monday / 3 October in the years they were closed."""
    years = list(years)
    out = set()
    for y in years:
        e = _easter(y)
        out |= {pd.Timestamp(y, 1, 1), e - pd.Timedelta(days=2), e + pd.Timedelta(days=1),
                pd.Timestamp(y, 5, 1), pd.Timestamp(y, 12, 24), pd.Timestamp(y, 12, 25),
                pd.Timestamp(y, 12, 26), pd.Timestamp(y, 12, 31)}
        if y in XETRA_WHIT_MONDAY_CLOSED:
            out.add(e + pd.Timedelta(days=50))
        if y in XETRA_UNITY_DAY_CLOSED:
            out.add(pd.Timestamp(y, 10, 3))
    out |= {d for d in XETRA_EXTRA_CLOSED if d.year in set(years)}
    return {d for d in out if d.day_of_week < 5}


# ------------------------------------------------------------------------ price corrections
@lru_cache(maxsize=8)
def _corrections(path: str, mtime_ns: int) -> dict[str, tuple[dict, ...]]:
    cfg = yaml.safe_load(Path(path).read_text()) or {}
    out: dict[str, list[dict]] = {}
    for e in cfg.get("corrections") or []:
        action = e.get("action")
        if action not in (*_RETURN_ACTIONS, *_RANGE_ACTIONS, "set_value", "drop_row"):
            raise ValueError(f"{path}: unknown action {action!r} for {e.get('ticker')}")
        if action in ("set_return", "set_value", "scale_raw") and e.get("value") is None:
            raise ValueError(f"{path}: {action} for {e.get('ticker')} needs a value")
        e = {**e, "date": pd.Timestamp(e["date"])}
        if "since" in e:
            e["since"] = pd.Timestamp(e["since"])
        if action == "neutral":
            e["value"] = 0.0
        out.setdefault(str(e["ticker"]), []).append(e)
    return {t: tuple(v) for t, v in out.items()}


def load_price_corrections(path: str | os.PathLike | None = None) -> dict[str, tuple[dict, ...]]:
    """``{ticker: entries}`` of ``config/price_corrections.yaml`` (empty without the file)."""
    p = Path(path or PRICE_CORRECTIONS_PATH)
    return _corrections(str(p), p.stat().st_mtime_ns) if p.exists() else {}


def apply_price_corrections(df: pd.DataFrame, entries: Iterable[dict],
                            ticker: str = "") -> pd.DataFrame:
    """Corrected copy of one ticker's daily frame (any of ``DAILY_COLS``).

    Order: ``drop_before``, ``scale_raw``, ``drop_row``, ``set_value``, then the returns. Scaling
    all earlier rows by one factor changes the return of that one day only, so several entries
    compose in any order.
    ``set_return`` / ``neutral`` need the ``close`` column when an adjusted column is present.
    """
    if not entries or df.empty:
        return df
    entries = tuple(entries)
    for e in entries:
        if e["action"] == "drop_before":
            df = df[df.index >= e["date"]]
    for e in entries:
        if e["action"] == "scale_raw" and "close_raw" in df.columns:
            days = (df.index < e["date"]) & (df.index >= e.get("since", pd.Timestamp.min))
            df = df.assign(close_raw=df["close_raw"].where(~days, df["close_raw"] * e["value"]))
    entries = [e for e in entries if e["action"] not in _RANGE_ACTIONS]
    found = []
    for e in entries:
        if e["date"] in df.index:
            found.append(e)
        else:
            log.warning("price correction skipped: %s has no row on %s",
                        ticker, e["date"].date())
    if not found:
        return df
    df = df[~df.index.isin([e["date"] for e in found if e["action"] == "drop_row"])].copy()
    for e in found:
        if e["action"] == "set_value":
            for c in [c for c in (*ADJUSTED_COLS, "close_raw") if c in df.columns]:
                v = e["value"] if c in ("close", "close_raw") else e.get(c)
                if v is not None:
                    df.loc[e["date"], c] = float(v)
    returns = [e for e in found if e["action"] in _RETURN_ACTIONS and e["date"] in df.index]
    adjusted = [c for c in ADJUSTED_COLS if c in df.columns]
    if returns and adjusted:
        close = df["close"].to_numpy(dtype="float64")
        factor = np.ones(len(df))
        for e in returns:
            i = df.index.get_loc(e["date"])
            if i == 0:
                log.warning("price correction skipped: %s has no row before %s",
                            ticker, e["date"].date())
                continue
            factor[:i] *= close[i] / (close[i - 1] * (1.0 + float(e["value"])))
        df[adjusted] = df[adjusted].to_numpy(dtype="float64") * factor[:, None]
    return df


# --------------------------------------------------------------------------------- daily
def _rescale_old(old: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """Bring old rows onto the adjustment basis of ``new`` using their overlapping dates.

    A provider re-adjusts the whole history after every dividend or split. If the overlap shows
    a different adjustment factor, old prices are multiplied by the median price ratio and old
    volume by the median volume ratio (a split changes both, a dividend only prices).
    """
    common = old.index.intersection(new.index)
    if len(common) == 0:
        return old
    o, n = old.loc[common], new.loc[common]
    pr = (n["close"] / o["close"]).replace([np.inf, -np.inf], np.nan).dropna()
    vr = (n["volume"] / o["volume"]).replace([np.inf, -np.inf], np.nan)
    vr = vr[(o["volume"] > 0) & (n["volume"] > 0)].dropna()
    old = old.copy()
    if len(pr) and abs(pr.median() - 1) > 1e-5:
        k = float(pr.median())
        old[["open", "high", "low", "close"]] *= k
        log.info("rescaled stored prices by %.6f to the new adjustment basis", k)
    # ignore volume noise from a partial last day: only act on clear split-like ratios
    if len(vr) >= 2 and abs(vr.median() - 1) > 0.05:
        old["volume"] *= float(vr.median())
    return old


def merge_daily(old: pd.DataFrame | None, new: pd.DataFrame) -> pd.DataFrame:
    """New rows win on overlapping dates; old rows outside the new range are kept (rescaled)."""
    new = canonical_daily(new)
    if old is None or old.empty:
        return new
    old = _rescale_old(old.astype("float64"), new)
    merged = pd.concat([old[~old.index.isin(new.index)], new]).sort_index()
    return merged[DAILY_COLS]


def write_daily(ticker: str, df: pd.DataFrame, store=None,
                accept_new_company: bool = False) -> pd.DataFrame:
    """Check ``df`` (``quantdesk.write_gate``), merge what passes into ``daily/<ticker>.parquet``
    and return the merged frame. Rows with a hard fault are set aside. ``RefusedWrite`` if no row
    passes or if the delivery is not the stored company; ``accept_new_company`` then replaces the
    file, and the old one is kept under ``meta/replaced/``."""
    from . import write_gate as gate

    path = daily_path(ticker, store)
    old = _read_parquet(path) if path.exists() else None
    c = gate.check_daily(ticker, df, old)
    gate.set_aside(ticker, c.refused, store_root=store)
    if c.rows.empty and len(c.refused):
        raise gate.RefusedWrite(f"all {len(c.refused)} rows refused: "
                                + ", ".join(sorted(set(c.refused["reason"]))))
    if c.other_company:
        if not accept_new_company:
            gate.set_aside(ticker, c.rows.assign(reason="other_company"), store_root=store)
            raise gate.RefusedWrite(f"not the stored company: {c.other_company}")
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        _atomic_write_parquet(old, meta_dir(store) / "replaced" / f"{path.stem}-{stamp}.parquet")
        old = None
    gate.note_flags(ticker, c.flags, store)
    merged = merge_daily(old, c.rows)
    _atomic_write_parquet(merged.astype(DTYPE), path)
    return merged


def list_daily(store=None) -> list[str]:
    d = root(store) / "daily"
    if not d.exists():
        return []
    return sorted(file_to_ticker(p.stem) for p in d.glob("*.parquet") if not p.name.startswith("."))


def read_daily_one(ticker: str, store=None, corrected: bool = True) -> pd.DataFrame:
    """All columns of one ticker (empty without a file); ``corrected`` as in ``read_daily``."""
    path = daily_path(ticker, store)
    if not path.exists():
        return pd.DataFrame(columns=DAILY_COLS, dtype="float64")
    df = _read_parquet(path).astype("float64")
    return apply_price_corrections(df, load_price_corrections().get(ticker, ()),
                                   ticker) if corrected else df


def last_daily_date(ticker: str, store=None) -> pd.Timestamp | None:
    path = daily_path(ticker, store)
    if not path.exists():
        return None
    idx = pd.read_parquet(path, columns=["close"]).index
    return pd.Timestamp(idx.max()) if len(idx) else None


def read_daily(tickers: Iterable[str] | None = None, start: str | None = None,
               fields: Iterable[str] = ("close",), store=None,
               corrected: bool = True) -> dict[str, pd.DataFrame]:
    """Wide frames per field: ``{"close": DataFrame(date x ticker), ...}``.

    Tickers without a file are left out (with a log warning). ``corrected`` applies
    ``config/price_corrections.yaml`` in memory; ``False`` returns the stored numbers.
    """
    fields = list(fields)
    bad = [f for f in fields if f not in DAILY_COLS]
    if bad:
        raise ValueError(f"unknown fields {bad}; choose from {DAILY_COLS}")
    tickers = list(dict.fromkeys(tickers)) if tickers is not None else list_daily(store)
    cols: dict[str, dict[str, pd.Series]] = {f: {} for f in fields}
    missing = []
    fixes = load_price_corrections() if corrected else {}
    from . import wide

    fast: dict[str, pd.DataFrame] = {}
    plain = [t for t in tickers if t not in fixes]
    if len(plain) >= wide.MIN_TICKERS and wide.is_current(store):
        have = set(list_daily(store))
        fast = _read_wide([t for t in plain if t in have], fields, start, store)
    in_fast = set(next(iter(fast.values())).columns) if fast else set()
    for t in tickers:
        if t in in_fast:
            continue
        path = daily_path(t, store)
        if not path.exists():
            missing.append(t)
            continue
        entries = fixes.get(t, ())
        # a return correction scales by a ratio of closes, whatever fields were asked for
        need_close = ("close" not in fields and any(f in ADJUSTED_COLS for f in fields)
                      and any(e["action"] in _RETURN_ACTIONS for e in entries))
        df = pd.read_parquet(path, columns=[*fields, "close"] if need_close else fields,
                             engine="pyarrow")
        df.index = pd.DatetimeIndex(df.index)
        if entries:
            df = apply_price_corrections(df.astype("float64"), entries, t)
        if start is not None:
            df = df[df.index >= pd.Timestamp(start)]
        for f in fields:
            cols[f][t] = df[f].astype("float64")
    if missing:
        log.warning("not in store (%d): %s", len(missing), ", ".join(missing[:20])
                    + (" ..." if len(missing) > 20 else ""))
    out = {}
    for f in fields:
        frame = pd.DataFrame(cols[f]) if cols[f] else pd.DataFrame(dtype="float64")
        frame.index = pd.DatetimeIndex(frame.index, name="date")
        if fast:
            frame = pd.concat([fast[f], frame], axis=1) if len(frame.columns) else fast[f]
            frame = frame[[t for t in tickers if t in frame.columns]]
            frame.index.name = "date"
        out[f] = frame.sort_index()
    return out


def _read_wide(tickers: list[str], fields: list[str], start, store=None) -> dict:
    """The same frames as from the single files, out of the fast copy (``quantdesk.wide``)."""
    from . import wide

    got = wide.read(tickers, dict.fromkeys(["close", *fields]), store)
    has_row = got["close"].notna().any(axis=1)          # a stored row always has a close
    if start is not None:
        has_row &= has_row.index >= pd.Timestamp(start)
    return {f: got[f][has_row].astype("float64") for f in fields}


def split_adjusted_close(close, close_raw):
    """Close adjusted for splits but NOT for dividends (Series or date x ticker frame).

    ``close`` is adjusted for both, so an old value shrinks with every dividend paid later;
    ``close_raw`` is the price as traded, on another share basis than the split-adjusted
    ``volume``. A split shows as a day on which the two returns differ by more than a dividend can
    explain (ratio above 1.2 or below 0.85). A cash payment or spin-off of that size is treated
    like a split."""
    ok = close.notna() & close_raw.notna() & (close > 0) & (close_raw > 0)
    f = (close_raw.where(ok) / close.where(ok)).ffill()       # splits x dividends after t
    step = (f.shift(1) / f).fillna(1.0)                       # what happened on day t
    split = step.where((step > 1.2) | (step < 0.85), 1.0)
    after = split[::-1].cumprod()[::-1].shift(-1).fillna(1.0)     # product over days > t
    return close_raw / after


def dollar_volume(close, close_raw, volume):
    """Dollars traded per day as they were at the time: split-adjusted price x split-adjusted
    volume. Never use ``close * volume``: its old values depend on dividends paid later, which
    is information from the future in a liquidity filter. Pass the full history: ``volume`` is
    split-adjusted with all splits to date, so on frames cut at an earlier date a later split is
    missing from the price but not from the volume."""
    return split_adjusted_close(close, close_raw) * volume


def trading_days(start=None, end=None, store=None) -> pd.DatetimeIndex:
    """NYSE sessions from ``start`` to ``end`` (inclusive): the dates of the SPY daily file.

    Use it to index US research panels: a union of all daily files also holds NYSE holidays
    (from futures, foreign indices and ^VIX).
    """
    if not daily_path("SPY", store).exists():
        raise FileNotFoundError("trading_days needs the SPY daily file in the store")
    days = read_daily(["SPY"], start=start, fields=("close",), store=store)["close"].index
    return days if end is None else days[days <= pd.Timestamp(end)]


# ------------------------------------------------------------------------------ intraday
def write_intraday(symbol: str, df: pd.DataFrame, market: str, store=None) -> int:
    """Merge canonical 1-minute bars into the per-year files; returns rows written."""
    from . import write_gate as gate

    c = gate.check_intraday(symbol, canonical_intraday(df, market))
    gate.set_aside(symbol, c.refused, "intraday", store)
    df = c.rows
    if df.empty:
        return 0
    d = intraday_dir(symbol, store)
    for year, part in df.groupby(df.index.year):
        path = d / f"{year}.parquet"
        if path.exists():
            # re-filter stored rows too, so files written before a calendar fix are cleaned
            old = session_filter(_read_parquet(path).astype("float64"), market)
            part = pd.concat([old[~old.index.isin(part.index)], part]).sort_index()
        _atomic_write_parquet(part[INTRADAY_COLS].astype(DTYPE), path)
    return len(df)


def list_intraday(store=None) -> list[str]:
    d = root(store) / "intraday"
    if not d.exists():
        return []
    return sorted(file_to_ticker(p.name) for p in d.iterdir() if p.is_dir())


def intraday_years(symbol: str, store=None) -> list[int]:
    d = intraday_dir(symbol, store)
    return sorted(int(p.stem) for p in d.glob("*.parquet")) if d.exists() else []


def last_intraday_ts(symbol: str, store=None) -> pd.Timestamp | None:
    years = intraday_years(symbol, store)
    if not years:
        return None
    df = _read_parquet(intraday_dir(symbol, store) / f"{years[-1]}.parquet")
    return pd.Timestamp(df.index.max()) if len(df) else None


def intraday_market(symbol: str, store=None) -> str:
    """Market of a stored intraday symbol, from the manifest (default US)."""
    info = read_manifest(store).get("datasets", {}).get(f"intraday/{symbol}", {})
    return info.get("market", "EU" if symbol in ("^GDAXI", "DAX") else "US")


def read_intraday_1min(symbol: str, start=None, end=None, store=None) -> pd.DataFrame:
    years = intraday_years(symbol, store)
    if start is not None:
        years = [y for y in years if y >= pd.Timestamp(start).year]
    if end is not None:
        years = [y for y in years if y <= pd.Timestamp(end).year]
    if not years:
        return pd.DataFrame(columns=INTRADAY_COLS, dtype="float64")
    d = intraday_dir(symbol, store)
    df = pd.concat([_read_parquet(d / f"{y}.parquet") for y in years]).astype("float64")
    if start is not None:
        df = df[df.index >= pd.Timestamp(start)]
    if end is not None:
        e = pd.Timestamp(end)
        # a plain date includes that whole day
        df = df[df.index < e + pd.Timedelta(days=1)] if e == e.normalize() else df[df.index <= e]
    # the trading calendar is applied on read as well (files from before a calendar fix)
    return session_filter(df, intraday_market(symbol, store)).sort_index()


def resample_session(df: pd.DataFrame, interval: str, market: str) -> pd.DataFrame:
    """Aggregate 1-minute bars to ``interval`` inside each session, anchored at the open.

    Bins start at the session open (09:30, 09:35, ... for US 5-minute bars) and are labelled by
    their start time. A bar never spans two sessions. OHLC = first/max/min/last, volume = sum.
    """
    if df.empty:
        return df.copy()
    step = pd.Timedelta(interval)
    if step == pd.Timedelta("1min"):
        return session_filter(df, market).copy()
    df = session_filter(df, market)
    m = MARKETS[market]
    oh, om = (int(x) for x in m["open"].split(":"))
    day = df.index.normalize()
    open_ts = day + pd.Timedelta(hours=oh, minutes=om)
    k = (df.index - open_ts) // step
    label = open_ts + k * step
    g = df.groupby(label)
    out = pd.DataFrame({
        "open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
        "close": g["close"].last(), "volume": g["volume"].sum(min_count=1),
    })
    out.index = pd.DatetimeIndex(out.index, name="dt")
    return out


def read_intraday(symbol: str, start=None, end=None, interval: str = "5min",
                  market: str | None = None, store=None) -> pd.DataFrame:
    """Bars of ``interval`` (default 5 minutes) in exchange-local naive time, columns
    ``open, high, low, close, volume``: the layout of ``quantdesk.data.load_intraday_store``."""
    market = market or intraday_market(symbol, store)
    df = read_intraday_1min(symbol, start, end, store)
    return resample_session(df, interval, market)


# --------------------------------------------------------------------------------- meta
def read_universe(store=None) -> pd.DataFrame:
    p = meta_dir(store) / "universe.csv"
    if not p.exists():
        return pd.DataFrame(columns=UNIVERSE_COLS)
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def write_universe(df: pd.DataFrame, store=None) -> None:
    atomic_write_csv(df[UNIVERSE_COLS], meta_dir(store) / "universe.csv", index=False)


def read_membership(store=None, raw: bool = False) -> pd.DataFrame:
    """S&P 500 membership intervals: ``ticker, start, end, orig`` (end exclusive; NaT = still in).

    ``ticker`` is the symbol the data store (Yahoo) serves for that company in that interval:
    the membership file's label translated with ``config/ticker_changes.yaml`` (renames) and
    cleaned of reused symbols; ``orig`` is the file's own label (for display). ``raw=True``
    returns the file as stored (``orig == ticker``)."""
    p = meta_dir(store) / "sp500_membership.csv"
    if not p.exists():
        return pd.DataFrame(columns=[*MEMBERSHIP_COLS, "orig"])
    df = pd.read_csv(p, dtype={"ticker": str}, keep_default_na=False)
    df["start"] = pd.to_datetime(df["start"])
    df["end"] = pd.to_datetime(df["end"].replace("", None))
    if raw:
        df["orig"] = df["ticker"]
        return df
    from .refdata import apply_ticker_changes
    return apply_ticker_changes(df)


def members_on(date, membership: pd.DataFrame | None = None, store=None,
               original: bool = False) -> list[str]:
    """Tickers in the S&P 500 on ``date`` (point in time), as store tickers.

    ``original=True`` returns the membership file's own labels instead (ANTM instead of ELV)."""
    m = read_membership(store) if membership is None else membership
    d = pd.Timestamp(date)
    live = (m["start"] <= d) & (m["end"].isna() | (m["end"] > d))
    col = "orig" if original and "orig" in m.columns else "ticker"
    return sorted(set(m.loc[live, col]))


def read_rates(store=None) -> pd.Series:
    """3-month T-bill rate in % p.a. (FRED DTB3), indexed by date."""
    p = meta_dir(store) / "rates.csv"
    if not p.exists():
        return pd.Series(dtype=float, name="dtb3")
    df = pd.read_csv(p, parse_dates=["date"])
    return df.set_index("date")["dtb3"].astype(float)


def read_manifest(store=None) -> dict:
    p = meta_dir(store) / "manifest.json"
    return json.loads(p.read_text()) if p.exists() else {"datasets": {}}


def update_manifest(key: str, info: dict, store=None) -> dict:
    """Merge ``info`` into ``manifest["datasets"][key]`` (adds a fetch time)."""
    man = read_manifest(store)
    ds = man.setdefault("datasets", {})
    ds[key] = {**ds.get(key, {}), **info,
               "fetched_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}
    man["updated_at"] = ds[key]["fetched_at"]
    atomic_write_text(meta_dir(store) / "manifest.json", json.dumps(man, indent=1, default=str))
    return man


def manifest_summary(store=None) -> dict:
    """Short description of the store for pipeline outputs (providers and coverage)."""
    man = read_manifest(store)
    out = {"root": str(root(store)), "updated_at": man.get("updated_at"), "datasets": {}}
    for k, v in man.get("datasets", {}).items():
        if k.startswith("intraday/") or k in ("daily", "universe", "sp500_membership", "rates"):
            out["datasets"][k] = {f: v.get(f) for f in
                                  ("provider", "start", "end", "tickers", "rows", "note")
                                  if v.get(f) is not None}
    return out


# ----------------------------------------------------------------------------- coverage
def _dir_size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.exists() else 0


def coverage(store=None, gap_days: int = 7) -> pd.DataFrame:
    """One row per stored series: kind, symbol, rows, first, last, max gap (days), bytes."""
    rows = []
    for t in list_daily(store):
        path = daily_path(t, store)
        idx = pd.read_parquet(path, columns=["close"]).index
        idx = pd.DatetimeIndex(idx)
        gaps = idx.to_series().diff().dt.days
        rows.append({"kind": "daily", "symbol": t, "rows": len(idx),
                     "first": idx.min() if len(idx) else None,
                     "last": idx.max() if len(idx) else None,
                     "max_gap_days": int(gaps.max()) if len(idx) > 1 else 0,
                     "gaps": int((gaps > gap_days).sum()), "bytes": path.stat().st_size})
    for s in list_intraday(store):
        d = intraday_dir(s, store)
        df = read_intraday_1min(s, store=store)
        days = pd.DatetimeIndex(df.index.normalize().unique())
        gaps = days.to_series().diff().dt.days
        rows.append({"kind": "intraday", "symbol": s, "rows": len(df),
                     "first": df.index.min() if len(df) else None,
                     "last": df.index.max() if len(df) else None,
                     "max_gap_days": int(gaps.max()) if len(days) > 1 else 0,
                     "gaps": int((gaps > gap_days).sum()), "bytes": _dir_size(d)})
    cols = ["kind", "symbol", "rows", "first", "last", "max_gap_days", "gaps", "bytes"]
    return pd.DataFrame(rows, columns=cols)


def disk_usage(store=None) -> dict[str, int]:
    r = root(store)
    return {k: _dir_size(r / k) for k in ("daily", "intraday", "meta")}


_SAFE_RE = re.compile(r"^[A-Za-z0-9_\-]+$")


def is_safe_file_stem(stem: str) -> bool:
    return bool(_SAFE_RE.match(stem))

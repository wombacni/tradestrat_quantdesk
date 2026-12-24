"""Checks between a provider and the store: what may be written, what is set aside, what is noted.

``store.write_daily`` and ``store.write_intraday`` send every frame through here first. Limits:
``config/data.yaml``, section ``write_checks``.

**Hard faults are set aside, never written.** The rows go to ``meta/quarantine/daily/<T>.parquet``
(or ``intraday/``) with a ``reason`` and the time they were first seen; what the store held for
that day stays as it was.

- ``bad_price``       close or close_raw <= 0 or not finite; for stocks and funds open/high/low too
- ``bad_range``       stocks and funds: high below low, or open/close outside the day's range
- ``bad_volume``      volume below zero
- ``future_date``     a day that has not begun
- ``two_values``      two different closes for one day in one delivery
- ``other_company``   the whole delivery: on the days both have, neither the price as traded nor the
                      daily returns agree with the stored file, or it starts long after the file
                      ends. A symbol that now belongs to another company looks like this; merging
                      would rescale and splice two companies' prices.

**Everything that can be real is only noted** in ``meta/flags.csv``: ``big_move``, ``restated``
(the provider changed a past return) and odd ranges of futures and indices, whose settlement price
may lie outside the day's range (and may be negative: crude oil on 20 April 2020).

A bar of a session that is still running is not a fault, but it is not a daily close either:
``drop_unfinished`` removes it before the write (``fetch.cmd_daily``).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

NY = "America/New_York"
CONFIG = Path(__file__).resolve().parent.parent / "config" / "data.yaml"
DEFAULTS = {"range_tolerance": 0.005, "big_move": 0.40, "restated_return": 0.01,
            "same_price": 0.02, "same_return": 0.002, "max_gap_days": 10, "final_after": "18:00"}
FLAG_COLS = ["time", "ticker", "date", "kind", "detail"]
PRICES = ["open", "high", "low", "close", "close_raw"]


class RefusedWrite(ValueError):
    """Nothing of the delivery was written; the stored file is unchanged."""


@dataclass
class Checked:
    rows: pd.DataFrame                                  # canonical, safe to merge
    refused: pd.DataFrame                               # set aside, with a ``reason``
    flags: list[tuple] = field(default_factory=list)    # (date, kind, detail)
    other_company: str = ""                             # why the delivery does not fit the file


@lru_cache(maxsize=1)
def limits() -> dict:
    cfg = yaml.safe_load(CONFIG.read_text()) if CONFIG.exists() else {}
    return {**DEFAULTS, **(cfg.get("write_checks") or {})}


def is_security(ticker: str) -> bool:
    """A stock or fund, as opposed to an index (^), a future or currency (=) or a coin."""
    return not (ticker.startswith("^") or "=" in ticker or ticker.endswith("-USD"))


# ---------------------------------------------------------------------- unfinished sessions
def last_final_day(ticker: str = "", now: pd.Timestamp | None = None) -> pd.Timestamp:
    """The last calendar day whose daily bar is final.

    Stocks, funds, indices, futures and currencies: today once it is ``final_after`` in New York
    (European and Asian sessions of that date ended before). Coins trade to midnight UTC."""
    now = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
    now = now.tz_localize(NY) if now.tz is None else now
    if ticker.endswith("-USD"):
        return now.tz_convert("UTC").tz_localize(None).normalize() - pd.Timedelta(days=1)
    ny = now.tz_convert(NY).tz_localize(None)
    today = ny.normalize()
    return today if ny >= today + pd.Timedelta(limits()["final_after"] + ":00") \
        else today - pd.Timedelta(days=1)


def drop_unfinished(ticker: str, df: pd.DataFrame, now: pd.Timestamp | None = None) -> pd.DataFrame:
    if df.empty:
        return df
    idx = pd.DatetimeIndex(pd.to_datetime(df.index))
    days = (idx.tz_localize(None) if idx.tz is not None else idx).normalize()
    return df[days <= last_final_day(ticker, now)]


# -------------------------------------------------------------------------------- the checks
def _two_values(df: pd.DataFrame) -> pd.DatetimeIndex:
    """Days that appear more than once with different closes."""
    idx = pd.DatetimeIndex(pd.to_datetime(df.index))
    days = (idx.tz_localize(None) if idx.tz is not None else idx).normalize()
    if days.is_unique:
        return days[:0]
    close = next(c for c in df.columns if str(c).lower() == "close")
    c = pd.Series(pd.to_numeric(df[close], errors="coerce").to_numpy(dtype="float64"), index=days)
    g = c.dropna().groupby(level=0)
    spread = g.max() / g.min() - 1
    return pd.DatetimeIndex(spread[spread.abs() > 1e-6].index)


def _hard_faults(df: pd.DataFrame, security: bool, tol: float,
                 latest: pd.Timestamp | None) -> pd.Series:
    """Reason per row, '' for a good row. ``df`` is canonical (daily or intraday)."""
    reason = pd.Series("", index=df.index, dtype=object)

    def mark(mask, why):
        reason[mask.fillna(False).to_numpy() & (reason == "").to_numpy()] = why

    closes = df[[c for c in ("close", "close_raw") if c in df]]
    mark(~np.isfinite(closes).all(axis=1), "bad_price")
    if security:
        prices = df[[c for c in PRICES if c in df]]
        mark((prices <= 0).any(axis=1), "bad_price")
        mark(_odd_range(df, tol), "bad_range")
    mark(df["volume"] < 0, "bad_volume")
    if latest is not None:
        reason[(df.index > latest) & (reason == "").to_numpy()] = "future_date"
    return reason


def _odd_range(df: pd.DataFrame, tol: float) -> pd.Series:
    up, down = 1 + tol, 1 - tol
    out = df["high"] < df["low"] * (1 - 1e-6)
    for c in ("open", "close"):
        out |= (df[c] > df["high"] * up) | (df[c] < df["low"] * down)
    return out


def _other_company(old: pd.DataFrame, new: pd.DataFrame, lim: dict) -> str:
    """'' if ``new`` continues ``old``, else why not. A dividend or split changes the adjusted
    prices by one factor, so the returns stay; the price as traded does not change at all."""
    common = old.index.intersection(new.index)
    if len(common) == 0:
        gap = (new.index.min() - old.index.max()).days
        return f"starts {gap} days after the stored file ends" if gap > lim["max_gap_days"] else ""
    o, n = old.loc[common], new.loc[common]
    raw = (n["close_raw"] / o["close_raw"] - 1).abs().median()
    ret = (n["close"].pct_change(fill_method=None)
           - o["close"].pct_change(fill_method=None)).abs()
    if raw <= lim["same_price"] or (ret.count() >= 5 and ret.median() <= lim["same_return"]):
        return ""
    return (f"price as traded off by {raw:.1%}, daily return by {ret.median():.2%} "
            f"(medians of {len(common)} shared days)")


def _flags(old: pd.DataFrame, new: pd.DataFrame, security: bool, lim: dict) -> list[tuple]:
    """What is new or changed against the stored file and worth a look."""
    out = []
    r = new["close"].pct_change(fill_method=None)
    for d, v in r[(r.abs() > lim["big_move"]) & ~r.index.isin(old.index)].items():
        out.append((d, "big_move", f"{v:+.1%}"))
    common = old.index.intersection(new.index)
    a = old.loc[common, "close"].pct_change(fill_method=None)
    b = new.loc[common, "close"].pct_change(fill_method=None)
    for d in common[((a - b).abs() > lim["restated_return"]).to_numpy()]:
        out.append((d, "restated", f"{a[d]:+.2%} -> {b[d]:+.2%}"))
    if not security:
        odd = _odd_range(new, lim["range_tolerance"]) & ~new.index.isin(old.index)
        out += [(d, "odd_range", "price outside the day's range") for d in new.index[odd]]
    return out


def check_daily(ticker: str, df: pd.DataFrame, old: pd.DataFrame | None,
                now: pd.Timestamp | None = None) -> Checked:
    """``df``: a delivery in the provider layout; ``old``: the stored rows or None."""
    from .store import canonical_daily

    lim = limits()
    double = _two_values(df) if len(df) else pd.DatetimeIndex([])
    new = canonical_daily(df)
    latest = (pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)).tz_localize(None)
    reason = _hard_faults(new, is_security(ticker), lim["range_tolerance"],
                          latest.normalize() + pd.Timedelta(days=1))
    reason[new.index.isin(double)] = "two_values"
    bad = (reason != "").to_numpy()
    out = Checked(new[~bad], new[bad].assign(reason=reason[bad]))
    if old is not None and len(old) and len(out.rows):
        old = old.astype("float64")
        out.other_company = _other_company(old, out.rows, lim)
        if not out.other_company:
            out.flags = _flags(old, out.rows, is_security(ticker), lim)
    return out


def check_intraday(symbol: str, df: pd.DataFrame) -> Checked:
    """``df``: canonical minute bars. Only impossible prices and volumes are set aside."""
    reason = _hard_faults(df, is_security(symbol), limits()["range_tolerance"], None)
    bad = (reason != "").to_numpy()
    return Checked(df[~bad], df[bad].assign(reason=reason[bad]))


# --------------------------------------------------------------------------------- records
def quarantine_path(name: str, kind: str = "daily", store_root=None) -> Path:
    from .store import meta_dir, ticker_to_file

    return meta_dir(store_root) / "quarantine" / kind / f"{ticker_to_file(name)}.parquet"


def set_aside(name: str, rows: pd.DataFrame, kind: str = "daily", store_root=None) -> None:
    """Add refused rows to the name's quarantine file. A row seen before (same day, reason and
    close) keeps its first entry, so a fault that comes back with every download is held once."""
    from .store import atomic_write_parquet_plain

    if rows.empty:
        return
    x = rows.rename_axis("date").reset_index().assign(
        first_seen=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
    path = quarantine_path(name, kind, store_root)
    if path.exists():
        x = pd.concat([pd.read_parquet(path), x], ignore_index=True)
    x = x.assign(_k=x["close"].astype("float32")).drop_duplicates(["date", "reason", "_k"])
    atomic_write_parquet_plain(x.drop(columns="_k"), path)


def quarantine(store_root=None, kind: str = "daily") -> pd.DataFrame:
    """Everything set aside: one row per name and reason."""
    from .store import file_to_ticker

    folder = quarantine_path("X", kind, store_root).parent
    parts = [pd.read_parquet(p, columns=["date", "reason"]).assign(ticker=file_to_ticker(p.stem))
             for p in sorted(folder.glob("[!.]*.parquet"))]
    if not parts:
        return pd.DataFrame(columns=["ticker", "reason", "rows", "first", "last"])
    g = pd.concat(parts).groupby(["ticker", "reason"])["date"]
    return g.agg(rows="size", first="min", last="max").reset_index()


def note_flags(ticker: str, flags: list[tuple], store_root=None) -> None:
    from .store import meta_dir

    if not flags:
        return
    path = meta_dir(store_root) / "flags.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    head = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if head:
            w.writerow(FLAG_COLS)
        w.writerows([now, ticker, pd.Timestamp(d).date(), kind, detail]
                    for d, kind, detail in flags)

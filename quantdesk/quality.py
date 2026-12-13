"""Basic data-quality pass over the daily store, written to ``meta/quality.csv``.

One row per (ticker, issue). Issues:

- ``non_positive_price``  open/high/low/close/close_raw <= 0
- ``high_below_low``      high < low (or close outside [low, high] by more than 0.5%)
- ``big_move``            daily |adjusted return| above ``max_abs_return``. The detail says
                          whether the raw/adjusted ratio changed that day: if it did, the
                          provider recorded a corporate action but the adjustment looks wrong;
                          if not, it is a real move or an unrecorded split.
- ``zero_volume_run``     a run of at least ``zero_volume_run`` days with zero volume
                          (indices have no volume and are skipped)
- ``stale``               last date older than the newest date in the store by more than
                          ``stale_business_days`` business days (delisted or failing download)
- ``short_history``       fewer than ``min_rows`` rows
"""

from __future__ import annotations

import logging

import pandas as pd

from . import store

log = logging.getLogger(__name__)

DEFAULTS = {"max_abs_return": 0.80, "zero_volume_run": 10, "stale_business_days": 5,
            "min_rows": 250}
COLS = ["ticker", "issue", "count", "first", "last", "detail"]


def _runs(mask: pd.Series) -> int:
    """Length of the longest run of True values."""
    if not mask.any():
        return 0
    grp = (~mask).cumsum()
    return int(mask.groupby(grp).sum().max())


def check_daily(ticker: str, df: pd.DataFrame, newest: pd.Timestamp | None = None,
                cfg: dict | None = None, kind: str = "stock") -> list[dict]:
    c = {**DEFAULTS, **(cfg or {})}
    out = []

    def add(issue, mask_or_n, detail="", idx=None):
        if isinstance(mask_or_n, pd.Series):
            n = int(mask_or_n.sum())
            if n == 0:
                return
            hits = mask_or_n[mask_or_n].index
            first, last = hits.min(), hits.max()
        else:
            n = int(mask_or_n)
            first = last = idx
        out.append({"ticker": ticker, "issue": issue, "count": n,
                    "first": None if first is None else pd.Timestamp(first).date(),
                    "last": None if last is None else pd.Timestamp(last).date(),
                    "detail": detail})

    if df.empty:
        add("short_history", 1, "no rows")
        return out
    px = df[["open", "high", "low", "close", "close_raw"]]
    add("non_positive_price", (px <= 0).any(axis=1))
    tol = 0.005
    bad_range = (df["high"] < df["low"]) | (df["close"] > df["high"] * (1 + tol)) | \
        (df["close"] < df["low"] * (1 - tol))
    add("high_below_low", bad_range.fillna(False))
    r = df["close"].pct_change(fill_method=None)
    big = r.abs() > c["max_abs_return"]
    if big.any():
        ratio = (df["close_raw"] / df["close"])
        changed = (ratio / ratio.shift() - 1).abs() > 1e-4
        n_ca = int((big & changed).sum())
        add("big_move", big, f"{n_ca} of them on a day the raw/adjusted ratio changed; "
                             f"max {r.abs().max():.0%}")
    if kind != "index" and not ticker.startswith("^"):
        run = _runs(df["volume"].fillna(0) == 0)
        if run >= c["zero_volume_run"]:
            add("zero_volume_run", run, f"longest run {run} days", df.index.max())
    if newest is not None:
        lag = len(pd.bdate_range(df.index.max(), newest)) - 1
        if lag > c["stale_business_days"]:
            add("stale", lag, f"last {df.index.max().date()}, {lag} business days behind",
                df.index.max())
    if len(df) < c["min_rows"]:
        add("short_history", len(df), f"{len(df)} rows", df.index.max())
    return out


def run_quality(store_root=None, cfg: dict | None = None,
                tickers: list[str] | None = None) -> pd.DataFrame:
    tickers = tickers or store.list_daily(store_root)
    uni = store.read_universe(store_root)
    kinds = dict(zip(uni["ticker"], uni["type"], strict=True)) if len(uni) else {}
    lasts = {t: store.last_daily_date(t, store_root) for t in tickers}
    known = [v for v in lasts.values() if v is not None]
    newest = max(known) if known else None
    rows = []
    for t in tickers:
        df = store.read_daily_one(t, store_root)
        rows += check_daily(t, df, newest, cfg, kinds.get(t, "stock"))
    out = pd.DataFrame(rows, columns=COLS)
    store.atomic_write_csv(out, store.meta_dir(store_root) / "quality.csv", index=False)
    if len(out):
        log.info("quality: %d issues on %d tickers (%s)", len(out), out["ticker"].nunique(),
                 ", ".join(f"{k} {v}" for k, v in out["issue"].value_counts().items()))
    return out


"""Shared by the finishing scripts of team T3: reference series, the six paper books on lag 1,
correlations. Uses the tested helpers of ``finish_t4/lib.py``. Nothing here runs a strategy."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl" / "finish_t4",
           ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import lib  # noqa: E402
import loaders_xasset  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
DAILY = STORE / "nl_results"
REIMPL = STORE / "ext" / "_reimpl"
RESULTS = ROOT / "docs" / "research" / "next-level" / "results"
BOOKS_RUN = "local-2026-12-21-lag1"
#: how idle cash is booked in the record of each paper book (as in audit/streams.py)
BOOK_CASH = {"mom_rot_ndx100": "tbill", "mom_rot_sp500": "tbill", "mom_rot_sectors": "tbill",
             "dual_momentum_etf": "tbill", "meanrev_etf_opt": "none", "portfolio_core": "tbill"}


def git(*args) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                          check=True).stdout.strip()


def bill() -> tuple[pd.Series, pd.DatetimeIndex]:
    calendar = pd.read_parquet(STORE / "daily" / "SPY.parquet").index
    rate = pd.read_csv(STORE / "meta" / "rates.csv", parse_dates=["date"]).set_index("date")
    rate = rate["dtb3"].astype(float)
    on_days = rate.reindex(calendar.union(rate.index)).ffill().reindex(calendar)
    return (on_days.shift(1) / 100 / 252).fillna(0.0), calendar


def others(end: str) -> dict[str, pd.Series]:
    """Daily excess returns of SPY, IEF and the six paper books (lag-1 records) up to ``end``."""
    rate, calendar = bill()
    prices = loaders_xasset.load_etf_panel("adj_close", ["SPY", "IEF"], end=end)
    returns = prices.pct_change(fill_method=None).reindex(calendar)
    out = {s: (returns[s] - rate).dropna().loc[:end] for s in ("SPY", "IEF")}
    books = list(yaml.safe_load((ROOT / "config" / "paper.yaml").read_text())["books"])
    if set(books) != set(BOOK_CASH):
        raise AssertionError(f"paper books changed: {books}")
    for book in books:
        path = ROOT / "history" / "snapshots" / BOOKS_RUN / book
        if json.loads((path / "summary.json").read_text())["lag"] != 1:
            raise AssertionError(f"{book}: not a lag-1 record")
        frame = pd.read_csv(path / "returns.csv", parse_dates=["date"]).set_index("date")
        out[book] = lib.book_excess(lib.onto_calendar(frame, calendar), rate,
                                    BOOK_CASH[book]).loc[:end]
    return out


def monthly(x: pd.Series) -> pd.Series:
    """Daily excess returns compounded to calendar months (month-end stamps)."""
    out = (1.0 + x).groupby(x.index.to_period("M")).prod() - 1.0
    out.index = out.index.to_timestamp("M")
    return out


def correlations(cand: pd.Series, windows: dict[str, tuple[str, str]], *,
                 months: bool = False) -> dict:
    series = others(max(b for _, b in windows.values()))
    if months:
        series = {k: monthly(v) for k, v in series.items()}
    return {
        "definition": ("monthly" if months else "daily") + " excess returns, Pearson, common "
                      "dates; 'worst' = the dates with the lowest 20% of SPY returns",
        "books": f"history/snapshots/{BOOKS_RUN}, parameters chosen on past data, lag 1",
        "windows": {label: {name: lib.correlation_row(cand.loc[a:b], x.loc[a:b],
                                                      series["SPY"].loc[a:b])
                            for name, x in series.items()}
                    for label, (a, b) in windows.items()}}

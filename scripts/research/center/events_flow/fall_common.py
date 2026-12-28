# ruff: noqa: E501
"""Shared tools of the screen `ef_results_fall_short`: settings, the cases, raw bars, order and fill, statistics.

Every reader cuts at the end of 2021 and asserts it. Prices are as traded (raw) everywhere except in the seen form of step 0.
"""

from __future__ import annotations

import csv
import datetime as dt
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk.store import ticker_to_file

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CFG = yaml.safe_load((ROOT / "config/research/ef_results_fall_short.yaml").read_text())
STORE = Path(os.environ["QUANTDESK_STORE"])
OLD = Path(CFG["old_tables"])
OUT = STORE / CFG["out"]
START, END = (pd.Timestamp(CFG["years"][k]) for k in ("start", "end"))
LIM = END + pd.Timedelta(days=1)
EPS = 1e-7


def old_rows(cols: list[str], names: list[str] | None = None) -> pd.DataFrame:
    """Eligible rows of the old reduced table (members of the day; step 1 of the plan), read only."""
    s = CFG["stocks"]
    key = pd.read_parquet(OLD / "key.parquet")
    key = key[key.ok & (key.grp > 0)]                       # ok: from 5 dollars, no split, spin-off or new company, at most 5 days, ATR known
    need = list(dict.fromkeys(["date", "t", "rawprev", "prevc", "atr", "dv20", "gapdays", *cols]))
    out = []
    for p, k in key.groupby("part"):
        x = pd.read_parquet(OLD / "parts" / p, columns=need).iloc[k.row.to_numpy()].reset_index(drop=True)
        assert (x.t.to_numpy() == k.t.to_numpy()).all() and (x.date.to_numpy() == k.date.to_numpy()).all()
        x["grp"], x["earn"] = k.grp.to_numpy(), k.earn.to_numpy()
        out.append(x[x.dv20 >= s["min_turnover_20d"]])
    d = pd.concat(out, ignore_index=True)
    assert d.date.min() >= START and d.date.max() <= END
    assert (d.rawprev >= s["min_last_close"]).all() and (d.gapdays <= s["max_gap_days"]).all()
    return d if names is None else d[d.t.isin(names)]


def cases(d: pd.DataFrame) -> pd.Series:
    """Step 2 of the plan, on bars that ended by 10:00."""
    s = CFG["signal"]
    gap = (d.open - d.prevc) / d.atr
    return d.earn & (gap <= -s["gap_atr"]) & (d.R_1000 >= s["volume_times"]) & (d.P_1000 < d.open) & (d.L_1000 / d.prevc - 1 <= -s["fall"])


def minutes(label: str, days, columns=("open", "high", "low", "close")) -> pd.DataFrame:
    """Raw minute bars of some days, all hours, with `date` and `m` (minutes from 9:30)."""
    days = pd.DatetimeIndex(sorted(set(days)))
    assert len(days) and days.max() <= END
    out = []
    for y in sorted(set(days.year)):
        f = STORE / "ext/alpaca_minutes/bars" / ticker_to_file(label) / f"{y}.parquet"
        if f.exists():
            b = pd.read_parquet(f, columns=["ts", *columns], filters=[("ts", "<", LIM)])
            out.append(b[b.ts.dt.normalize().isin(days)])
    b = pd.concat(out, ignore_index=True)
    assert b.empty or b.ts.max() < LIM
    b["date"] = b.ts.dt.normalize()
    b["m"] = b.ts.dt.hour * 60 + b.ts.dt.minute - 570
    return b


def official(label: str) -> pd.Series:
    """Raw daily close = closing auction."""
    f = STORE / "ext/alpaca_daily/bars/raw" / f"{ticker_to_file(label)}.parquet"
    d = pd.read_parquet(f, columns=["ts", "close"], filters=[("ts", "<", LIM)])
    assert d.ts.max() < LIM
    return pd.Series(d.close.to_numpy(), index=d.ts.dt.normalize())


def auction_bar(b: pd.DataFrame) -> float:
    """Stand-in where the daily store has no close: average price of the largest bar from 16:00 to 16:04 (note `data`, section 2)."""
    x = b[(b.m >= 390) & (b.m <= 394)]
    return float(x.vwap.loc[x.volume.idxmax()]) if len(x) else np.nan


# ------------------------------------------------------------------ order and fill (one day of raw bars: m, open, high, low, close)

def limit_price(b: pd.DataFrame) -> float:
    """Close of the bar 10:00 plus one cent; without a trade in it the last close of 9:56 to 9:59; else no order (NaN)."""
    o = CFG["order"]
    x = b[(b.m >= o["back_to"]) & (b.m <= o["bar"])]
    return float(x.close.iloc[-1]) + o["over"] if len(x) else np.nan


def threshold(limit: float, bp: float) -> float:
    """The high a bar must reach. An order stands at whole cents: a limit between two cents is tested at the higher cent."""
    at = np.ceil(limit * 100 - 1e-6) / 100
    return at + max(CFG["fill"]["cent"], at * bp / 1e4)


def fill_minute(b: pd.DataFrame, limit: float, bp: float | None = None) -> float:
    """Minute of the first live bar that trades through the limit, NaN if none. The price is always the limit."""
    if not np.isfinite(limit):
        return np.nan
    lo, hi = CFG["order"]["live"]
    x = b[(b.m >= lo) & (b.m <= hi)]
    x = x[x.high >= threshold(limit, CFG["fill"]["bp"] if bp is None else bp) - EPS]
    return float(x.m.iloc[0]) if len(x) else np.nan


def exit_price(b: pd.DataFrame, close: float, later: pd.DataFrame | None = None) -> tuple[float, bool]:
    """Official raw close; if nothing traded from 15:50 to 16:09, the next traded price, also of a later day. (price, was it late)"""
    lo, hi = CFG["exit"]["window"]
    if ((b.m >= lo) & (b.m <= hi)).any():
        return float(close), False
    x = b[b.m > hi]
    if len(x):
        return float(x.open.iloc[0]), True
    if later is not None and len(later):
        return float(later.open.iloc[0]), True
    return np.nan, True


def open_at(b: pd.DataFrame, m: int, near: int | None = None) -> float:
    """Open of the first bar at or after minute m of the regular session, at most `near` minutes later."""
    near = CFG["ladder"]["near"] if near is None else near
    x = b[(b.m >= m) & (b.m <= min(m + near, 389))]
    return float(x.open.iloc[0]) if len(x) else np.nan


def play(b: pd.DataFrame, close: float, later: pd.DataFrame | None = None) -> dict:
    """The plan on one stock and day: limit, minute of the fill, exit, return of the short sale from the limit (fraction)."""
    limit = limit_price(b)
    k = fill_minute(b, limit)
    px, late = exit_price(b, close, later)
    live = b[b.m == CFG["order"]["live"][0]]
    over = bool(len(live) and live.open.iloc[0] > limit)
    top = np.nan
    if np.isfinite(k):
        top = max(float(b[(b.m >= k) & (b.m < 390)].high.max()), px) / limit - 1      # the bar of the fill counts whole
    return {"limit": limit, "k": k, "filled": bool(np.isfinite(k)), "exit": px, "late": late, "over": over, "top": top,
            "ret": 1 - px / limit, "k_higher": fill_minute(b, limit, CFG["shown"]["higher_fill_bp"])}


def choose(c: pd.DataFrame) -> pd.Series:
    """The five of the day: lowest last price at 10:00 against the last close first. An unfilled one keeps its place."""
    r = c.assign(_f=c.P_1000 / c.prevc).sort_values(["date", "_f", "t"]).groupby("date").cumcount()
    return r.reindex(c.index) < CFG["account"]["places"]


# ------------------------------------------------------------------ statistics

def ct(x, date) -> tuple[float, float]:
    """Mean and its error clustered by day (as in the seen form)."""
    x, date = np.asarray(x, float), np.asarray(date)
    ok = np.isfinite(x)
    x, date = x[ok], date[ok]
    if len(x) < 2:
        return (float(x.mean()) if len(x) else np.nan), np.nan
    u = pd.Series(x - x.mean()).groupby(date).sum()
    return float(x.mean()), float(np.sqrt((u**2).sum()) / len(x))


def log(params: str, purpose: str, result: str, note: str = "", member: str = "quant") -> None:
    p = HERE / "trials.csv"
    new = not p.exists()
    with open(p, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["timestamp", "round", "member", "idea", "params", "dataset", "period", "purpose", "result", "note"])
        w.writerow([dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "events_flow-r01", member, "ef_results_fall_short", params,
                    "ext/alpaca_minutes, ext/alpaca_daily, earnings calendar; members of the day", "2017-02 to 2021-12", purpose, result, note])

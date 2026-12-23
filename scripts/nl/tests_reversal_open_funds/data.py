"""Data of reversal_open_funds: the fetch functions ``bench.guard`` calls and the data check.
Nothing here computes a result of the rule; no series from here may enter the repository.

``ext/etf_daily`` (Yahoo): returns and fills from the total-return adjusted open, high, low and
close; the signal from the bars as traded. Needs QUANTDESK_STORE (T-bill rates, minute bars); the
external sets follow ``scripts/nl/data/common.ext_root``. Every file is read with a date filter.
"""

from __future__ import annotations

import os
from pathlib import Path

import common
import loaders_factors
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from quantdesk import store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

ID = "reversal_open_funds"
SET_REP = "sectors_countries_1999_2007"
REP_FUNDS = [f for g in rule.CONFIG["replication_groups"] for f in rule.CONFIG["groups"][g]]
MINUTE_FUNDS = ("SPY", "QQQ")
FACTORS = ["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]
FIELDS = ["open", "high", "low", "close", "volume", "adj_open", "adj_high", "adj_low",
          "adj_close"]


def store_dir() -> Path:
    if not os.environ.get("QUANTDESK_STORE"):
        raise RuntimeError("set QUANTDESK_STORE to the data store of the main checkout")
    return Path(os.environ["QUANTDESK_STORE"])


def etf_file() -> Path:
    return common.dataset_dir("etf_daily") / "clean" / "daily.parquet"


def read_etf(end, funds) -> dict[str, pd.DataFrame]:
    """Wide frames (session x fund) of every field, rows up to ``end`` only."""
    t = pd.read_parquet(etf_file(), engine="pyarrow",
                        filters=[("ticker", "in", list(funds)), ("date", "<=", pd.Timestamp(end))])
    if "date" not in t.columns:
        t = t.reset_index()
    t["ticker"] = t["ticker"].astype(str)
    if set(t["ticker"]) != set(funds):
        raise ValueError(f"etf_daily lacks {sorted(set(funds) - set(t['ticker']))}")
    t["date"] = pd.DatetimeIndex(t["date"]).as_unit("ns")
    out = {}
    for f in FIELDS:
        w = t.pivot(index="date", columns="ticker", values=f).sort_index()
        w = w.reindex(columns=list(funds)).astype("float64")
        w.columns.name = None
        out[f] = w
    return out


def tbill(end, sessions: pd.DatetimeIndex) -> pd.Series:
    """Daily T-bill return (DTB3 known at the previous close, actual days over 360)."""
    rates = store.read_rates(store_dir())
    rates.index = pd.DatetimeIndex(rates.index).as_unit("ns")
    rates = rates[rates.index <= pd.Timestamp(end)].dropna()
    if rates.empty or rates.index[0] > sessions[0]:
        raise ValueError("the T-bill rates do not cover the first session")
    return tbill_daily(rates, sessions)


def factors(end) -> pd.DataFrame:
    f = loaders_factors.french_us_factors("daily", "all")[FACTORS]
    f.index = pd.DatetimeIndex(f.index).as_unit("ns")
    f.index.name = "date"
    return f[f.index <= pd.Timestamp(end)].dropna()


def first_minute(end) -> pd.DataFrame:
    """Open of each session's first 1-minute bar of SPY and QQQ (data check only)."""
    out = {}
    for symbol in MINUTE_FUNDS:
        x = store.read_intraday_1min(symbol, end=end, store=store_dir())
        if x.empty:
            continue
        x.index = pd.DatetimeIndex(x.index).as_unit("ns")
        day = x.index.normalize()
        first = x[~day.duplicated()]
        out[symbol] = pd.Series(first["open"].to_numpy(float), index=first.index.normalize())
    frame = pd.DataFrame(out)
    frame.index.name = "date"
    return frame[frame.index <= pd.Timestamp(end)]


def _fetch(end, funds, calendar: str | None, with_minutes: bool) -> dict:
    end = pd.Timestamp(end)
    wide = read_etf(end, funds)
    if calendar:
        days = wide["adj_close"][calendar].dropna().index
    else:
        days = read_etf(end, ["SPY"])["adj_close"]["SPY"].dropna().index
        days = days[days >= wide["adj_close"].dropna(how="all").index[0]]
    wide = {k: v.reindex(days) for k, v in wide.items()}
    extra = {"open": wide["adj_open"], "high": wide["adj_high"], "low": wide["adj_low"],
             "raw_open": wide["open"], "raw_high": wide["high"], "raw_low": wide["low"],
             "raw_close": wide["close"], "volume": wide["volume"], "factors": factors(end)}
    if with_minutes:
        extra["first_minute"] = first_minute(end)
    return {"prices": wide["adj_close"], "rf": tbill(end, days), "extra": extra}


def fetch_main(start, end) -> dict:
    """The 24 funds on SPY's sessions: development and locked period."""
    return _fetch(end, rule.FUNDS, "SPY", with_minutes=True)


def fetch_replication(start, end) -> dict:
    """The sector and country funds, on SPY's sessions; a fund is empty before its first bar.
    (The calendar comes from SPY; SPY itself is not in the set.)"""
    return _fetch(end, REP_FUNDS, None, with_minutes=False)


def ohlc(panel) -> dict[str, pd.DataFrame]:
    return {"open": panel.extra["open"], "high": panel.extra["high"], "low": panel.extra["low"],
            "close": panel.prices}


# ------------------------------------------------------------------------------ data check
def stale_opens(panel) -> pd.DataFrame:
    """True where a fund's open (as traded) equals its previous close."""
    o, c = panel.extra["raw_open"], panel.extra["raw_close"]
    return (o / c.shift(1) - 1.0).abs() <= float(rule.CONFIG["stale_tolerance"])


def check(panel) -> dict:
    """Coverage and consistency of the bars in the evaluation window, and SPY and QQQ opens
    against the first minute bar. No number of the rule."""
    days = panel.prices.loc[panel.eval_start:panel.eval_end].index
    stale = stale_opens(panel).loc[days]
    out: dict = {"window": [panel.eval_start, panel.eval_end], "sessions": int(len(days)),
                 "duplicate_dates": int(panel.prices.index.duplicated().sum()), "funds": {}}
    for name in panel.prices.columns:
        price = panel.prices[name].loc[days]
        o, h, lo, c = (panel.extra[k][name].loc[days]
                       for k in ("raw_open", "raw_high", "raw_low", "raw_close"))
        has = price.notna()
        out["funds"][name] = {
            "first": price.first_valid_index(), "sessions_with_price": int(has.sum()),
            "missing_inside": int((~has.loc[price.first_valid_index():]).sum()),
            "open_missing": int((has & ~(o > 0)).sum()),
            "bar_missing": int((has & (h.isna() | lo.isna() | c.isna())).sum()),
            "high_below_low": int((h < lo).sum()),
            "flat_bars": int((h == lo).sum()),
            "open_outside_bar": int(((o > h * 1.0001) | (o < lo * 0.9999)).sum()),
            "open_equals_previous_close_share": float(stale[name][has].mean()),
            "open_at_high_or_low_share": float(
                (((o / h - 1).abs() < 1e-7) | ((o / lo - 1).abs() < 1e-7))[has].mean()),
            "zero_volume_days": int((panel.extra["volume"][name].loc[days] == 0).sum()),
        }
    by_year = stale.groupby(days.year).mean().mean(axis=1)
    out["open_equals_previous_close_by_year"] = {str(y): float(v) for y, v in by_year.items()}
    if "first_minute" in panel.extra:
        minute = panel.extra["first_minute"]
        out["minute_open"] = {}
        for name in minute.columns:
            both = pd.concat([panel.extra["raw_open"][name], minute[name]], axis=1,
                             keys=["daily", "minute"]).loc[days].dropna()
            gap = (both["daily"] / both["minute"] - 1.0) * 1e4
            out["minute_open"][name] = {
                "days": int(len(gap)),
                "first": both.index.min() if len(gap) else None,
                "median_abs_gap_bp": float(gap.abs().median()) if len(gap) else None,
                "p99_abs_gap_bp": float(np.percentile(gap.abs(), 99)) if len(gap) else None,
                "mean_gap_bp": float(gap.mean()) if len(gap) else None,
                "days_over_20bp": int((gap.abs() > 20).sum())}
    return out


def problems(checked: dict) -> list[str]:
    """What must stop the development run (all 24 funds exist throughout it)."""
    out = ["duplicate dates"] if checked["duplicate_dates"] else []
    for name, d in checked["funds"].items():
        for key in ("missing_inside", "open_missing", "bar_missing", "high_below_low"):
            if d[key]:
                out.append(f"{name}: {key} = {d[key]}")
    for name, m in checked.get("minute_open", {}).items():
        if m["days"] and m["median_abs_gap_bp"] > 10:
            out.append(f"{name}: daily open and first minute bar differ")
    return out


def preflight() -> None:
    """Before a one-time read: files, columns and the date filter; reads no data row."""
    need = {"open", "high", "low", "close", "volume", "adj_open", "adj_high", "adj_low",
            "adj_close", "ticker", "date"}
    missing = need - set(pq.read_schema(etf_file()).names)
    if missing:
        raise ValueError(f"{etf_file()} lacks {sorted(missing)}")
    empty = pd.read_parquet(etf_file(), engine="pyarrow",
                            filters=[("date", "<=", pd.Timestamp("1800-01-01"))])
    if len(empty):
        raise AssertionError("the date filter does not filter")
    if not (store.meta_dir(store_dir()) / "rates.csv").exists():
        raise ValueError("no T-bill rates file")
    if not set(FACTORS) <= set(loaders_factors.french_us_factors("daily", "all").columns):
        raise ValueError("factor file lacks a column")

"""Data of dip_overlay: the fetch functions that ``bench.guard`` calls, the calendar of scheduled
closes and the data check. Nothing here computes a result of the rule, and no series from here
may be written into the repository (Yahoo and exchange data: no redistribution).

``fetch(start, end) -> {"prices", "rf", "extra"}``; every file is read with a date filter (minute
bars through ``quantdesk.store.read_intraday_1min``, which opens no year file after ``end``), so
a fetch returns nothing after the day it was asked for. ``start`` is ignored.

* :func:`fetch_main` - development and locked period: adjusted daily closes of QQQ and SPY from
  data/store (total return), their 1-minute bars, the scheduled closes, the daily high, low and
  close for the next-day form, the T-bill return.
* :func:`fetch_funds` - set ``funds_next_day_1999_2015``: ``ext/etf_daily``, adjusted closes for
  the returns, unadjusted high, low and close for the signal.
* :func:`fetch_indices` - set ``indices_before_the_funds``: ^GSPC and ^NDX of
  ``ext/index_daily`` (price indices, no dividends), from 3 Jan 1972; ^NDX has no price before
  1 Oct 1985.

Needs QUANTDESK_STORE; the external sets follow ``scripts/nl/data/common.ext_root``.
"""

from __future__ import annotations

import os
from pathlib import Path

import common
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from bench import intraday

from quantdesk import store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

ID = "dip_overlay"
SET_FUNDS = "funds_next_day_1999_2015"
SET_INDICES = "indices_before_the_funds"
US = ("QQQ", "SPY")            # column order of the main panel: the core first
INDICES = ("^GSPC", "^NDX")
DAILY_FROM = pd.Timestamp(rule.CONFIG["sets"]["main"]["daily_from"])
MINUTE_FIELDS = ["open", "high", "low", "close"]
JUMP = 0.10                    # a daily move above this is listed
#: NYSE 13:00 closes, verified against the exchange's notices for index_reversal_live (ruling C6)
US_VERIFIED = ("2016-01-01", "2026-12-11")
US_EARLY_VERIFIED = pd.DatetimeIndex("""
2016-11-25 2017-07-03 2017-11-24 2018-07-03 2018-11-23 2018-12-24 2019-07-03 2019-11-29
2019-12-24 2020-11-27 2020-12-24 2021-11-26 2022-11-25 2023-07-03 2023-11-24 2024-07-03
2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24 2026-11-27""".split())


def store_dir() -> Path:
    """The price store named by QUANTDESK_STORE (no default: a wrong store must not be read)."""
    if not os.environ.get("QUANTDESK_STORE"):
        raise RuntimeError("set QUANTDESK_STORE to the data store of the main checkout")
    return Path(os.environ["QUANTDESK_STORE"])


# ------------------------------------------------------------------------------ calendar
def us_early_closes(first, last) -> pd.DatetimeIndex:
    """NYSE 13:00 closes from ``first`` to ``last``, checked against the verified list."""
    first, last = pd.Timestamp(first), pd.Timestamp(last)
    days = pd.DatetimeIndex(sorted(store.us_early_closes(range(first.year, last.year + 1))))
    days = days[(days >= first) & (days <= last)]
    lo, hi = max(first, pd.Timestamp(US_VERIFIED[0])), min(last, pd.Timestamp(US_VERIFIED[1]))
    got = days[(days >= lo) & (days <= hi)]
    want = US_EARLY_VERIFIED[(US_EARLY_VERIFIED >= lo) & (US_EARLY_VERIFIED <= hi)]
    if not got.equals(want):
        raise AssertionError("NYSE early closes: the calendar function and the verified list "
                             f"differ: {sorted(set(got) ^ set(want))}")
    return days


def us_closes(days: pd.DatetimeIndex) -> pd.Series:
    """Scheduled close of each day: 16:00, or 13:00 on the early closes."""
    days = pd.DatetimeIndex(days).as_unit("ns")
    out = pd.Series(days + pd.Timedelta("16h"), index=days, name="close")
    early = days.isin(us_early_closes(days.min(), days.max()))
    out[early] = days[early] + pd.Timedelta("13h")
    return out


# ------------------------------------------------------------------------------ reading
def ext_file(dataset: str, name: str) -> Path:
    return common.dataset_dir(dataset) / "clean" / f"{name}.parquet"


def read_until(path, end, filters: tuple = ()) -> pd.DataFrame:
    """A parquet table with a ``date`` column, rows up to ``end`` only (filtered in the read)."""
    out = pd.read_parquet(path, engine="pyarrow",
                          filters=[*filters, ("date", "<=", pd.Timestamp(end))])
    if "date" in out.columns:
        out = out.set_index("date")
    out.index = pd.DatetimeIndex(out.index).as_unit("ns")
    out.index.name = "date"
    return out.sort_index()


def tbill(end, sessions: pd.DatetimeIndex) -> pd.Series:
    """Daily T-bill return (DTB3 known at the previous close, actual days over 360)."""
    rates = store.read_rates(store_dir())
    rates.index = pd.DatetimeIndex(rates.index).as_unit("ns")
    rates = rates[rates.index <= pd.Timestamp(end)].dropna()
    if rates.empty or rates.index[0] > sessions[0]:
        raise ValueError("the T-bill rates do not cover the first session")
    return tbill_daily(rates, sessions)


def minute_bars(symbols, end) -> pd.DataFrame:
    """1-minute bars as one frame (symbol, time), regular session, stamped at their start."""
    parts = {}
    for symbol in symbols:
        x = store.read_intraday_1min(symbol, end=end, store=store_dir())
        if x.empty:
            raise ValueError(f"no minute bars for {symbol}")
        x = x[MINUTE_FIELDS]
        x.index = pd.DatetimeIndex(x.index).as_unit("ns")
        parts[symbol] = x
    return pd.concat(parts, names=["symbol", "time"]).sort_index()


def _wide(table: pd.DataFrame, key: str, names, field: str, sessions) -> pd.DataFrame:
    out = table.pivot(columns=key, values=field).reindex(index=sessions, columns=list(names))
    out.columns.name = None
    return out.astype("float64")


# ------------------------------------------------------------------------------ fetch
def fetch_main(start, end) -> dict:
    """QQQ and SPY from data/store: see the module text. Daily rows from ``DAILY_FROM``."""
    end = pd.Timestamp(end)
    own = {s: read_until(store.daily_path(s, store_dir()), end).astype("float64") for s in US}
    sessions = own["SPY"].index
    sessions = sessions[sessions >= DAILY_FROM]
    wide = {f: pd.DataFrame({s: own[s][f].reindex(sessions) for s in US}, index=sessions)
            for f in ("high", "low", "close", "close_raw")}
    bars = minute_bars(US, end)
    bar_days = bars.index.get_level_values("time").normalize().unique().sort_values()
    days = sessions[sessions >= bar_days[0]].union(bar_days)
    return {"prices": wide["close"], "rf": tbill(end, sessions),
            "extra": {"bars": bars, "closes": us_closes(days), "high": wide["high"],
                      "low": wide["low"], "close": wide["close"].copy(),
                      "close_raw": wide["close_raw"]}}


def fetch_funds(start, end) -> dict:
    """SPY and QQQ from ext/etf_daily from QQQ's first bar: ``adj_close`` for the returns; high,
    low and close as traded (consistent within a day) for the signal."""
    end = pd.Timestamp(end)
    table = read_until(ext_file("etf_daily", "daily"), end, (("ticker", "in", list(US)),))
    table["ticker"] = table["ticker"].astype(str)
    if set(table["ticker"]) != set(US):
        raise ValueError(f"etf_daily lacks {sorted(set(US) - set(table['ticker']))}")
    first = max(table.index[table["ticker"] == s].min() for s in US)
    sessions = pd.DatetimeIndex(sorted(set(table.index[table.index >= first])))
    wide = {f: _wide(table, "ticker", US, f, sessions)
            for f in ("high", "low", "close", "adj_close")}
    return {"prices": wide["adj_close"], "rf": tbill(end, sessions),
            "extra": {"high": wide["high"], "low": wide["low"], "close": wide["close"]}}


def fetch_indices(start, end) -> dict:
    """^GSPC and ^NDX closes (price indices) from the first session of the set; the sessions are
    those of ^GSPC. High and low are real from 1972 (S&P 500) and 1985 (Nasdaq-100)."""
    end = pd.Timestamp(end)
    first = rule.segments_of(SET_INDICES)[0].start
    table = read_until(ext_file("index_daily", "daily"), end,
                       (("symbol", "in", list(INDICES)), ("date", ">=", first)))
    table["symbol"] = table["symbol"].astype(str)
    sessions = pd.DatetimeIndex(sorted(set(table.index[table["symbol"] == INDICES[0]])))
    wide = {f: _wide(table, "symbol", INDICES, f, sessions) for f in ("high", "low", "close")}
    return {"prices": wide["close"], "rf": tbill(end, sessions),
            "extra": {"high": wide["high"], "low": wide["low"], "close": wide["close"].copy()}}


# ------------------------------------------------------------------------------ data check
def _stale(close: pd.Series) -> int:
    same = close.diff() == 0
    runs = same.groupby((~same).cumsum()).sum()
    return int(runs.max()) + 1 if len(runs) and runs.max() else 1


def check_daily(panel, names) -> dict:
    """Checks of the daily bars inside the evaluation window: no number of the rule."""
    days = panel.prices.loc[panel.eval_start:panel.eval_end].index
    out = {}
    for name in names:
        price = panel.prices[name].reindex(days)
        high, low, close = (panel.extra[k][name].reindex(days) for k in ("high", "low", "close"))
        has = price.notna()
        moves = price.dropna().pct_change().abs()
        out[name] = {
            "first": price.first_valid_index(), "last": price.last_valid_index(),
            "sessions_with_price": int(has.sum()),
            "missing_inside": int((~has.loc[price.first_valid_index():]).sum()),
            "non_positive": int((price <= 0).sum()),
            "bar_missing": int((has & (high.isna() | low.isna() | close.isna())).sum()),
            "high_below_low": int((high < low).sum()),
            "flat_bars": int((high == low).sum()),
            "close_outside_bar": int(((close > high * (1 + 1e-9)) | (close < low * (1 - 1e-9)))
                                     .sum()),
            "moves_above_10_percent": [str(d.date()) for d in moves.index[moves > JUMP]],
            "longest_run_of_equal_closes": _stale(price.dropna()),
        }
    return out


def check_minute(panel, names) -> dict:
    """Checks of the minute bars against the daily bars and the calendar (two sources: the
    consolidated tape bars and the Yahoo daily bars). No number of the rule."""
    sessions = panel.prices.loc[panel.eval_start:panel.eval_end].index
    bars, closes = panel.extra["bars"], panel.extra["closes"]
    times = bars.index.get_level_values("time")
    day = times.normalize()
    after = int((times + pd.Timedelta(minutes=1) > pd.DatetimeIndex(closes.reindex(day))).sum())
    seen = intraday.day_so_far(bars, closes, stamp="start")
    cutoff = intraday.cutoffs(closes)
    grouped = bars.groupby([bars.index.get_level_values("symbol"), day.rename("date")])
    full = pd.DataFrame({"high": grouped["high"].max(), "low": grouped["low"].min(),
                         "last": grouped["close"].last(), "bars": grouped["close"].size()})
    early = closes.index[(closes - closes.index) < pd.Timedelta("16h")]
    out = {"bars_after_the_scheduled_close": after,
           "early_closes_in_window": int(early.isin(sessions).sum())}
    for name in names:
        own, part = full.xs(name, level="symbol"), seen.xs(name, level="symbol")
        own, part = own.reindex(sessions), part.reindex(sessions)
        gap = cutoff.reindex(sessions) - pd.to_datetime(part["last_time"])
        daily = {k: panel.extra[k][name].reindex(sessions) for k in ("high", "low", "close")}
        official = rule.ibs(daily["high"].to_frame(name), daily["low"].to_frame(name),
                            daily["close"].to_frame(name))[name]
        minute = rule.ibs(own["high"].to_frame(name), own["low"].to_frame(name),
                          own["last"].to_frame(name))[name]
        at_cutoff = rule.ibs(part["high"].to_frame(name), part["low"].to_frame(name),
                             part["last"].to_frame(name))[name]
        raw = panel.extra["close_raw"][name].reindex(sessions)
        both = official.notna() & minute.notna()
        out[name] = {
            "sessions": int(len(sessions)),
            "sessions_without_bars": int(own["bars"].isna().sum()),
            "bar_days_without_daily_price": int(
                len(pd.DatetimeIndex(full.xs(name, level="symbol").index)
                    .difference(panel.prices.index))),
            "bars_a_day_median": float(own["bars"].median()),
            "bars_a_day_minimum": float(own["bars"].min()),
            "holes_at_the_cutoff": int(((gap > rule.HOLE) | part["last"].isna()).sum()),
            "flat_so_far_at_the_cutoff": int((part["high"] == part["low"]).sum()),
            "ibs_correlation_minute_against_daily_bar": float(
                np.corrcoef(official[both], minute[both])[0, 1]),
            "mean_abs_ibs_change_cutoff_to_close": float((minute - at_cutoff).abs().mean()),
            "median_abs_gap_last_bar_to_official_close_bp": float(
                ((own["last"] / raw - 1.0).abs() * 1e4).median()),
            "days_last_bar_over_20bp_from_official_close": int(
                ((own["last"] / raw - 1.0).abs() > 0.002).sum()),
        }
    return out


def check(panel, names=US) -> dict:
    """The data check of the main panel's evaluation window."""
    rf = panel.rf.loc[panel.eval_start:panel.eval_end]
    return {"window": [panel.eval_start, panel.eval_end],
            "duplicate_dates": int(panel.prices.index.duplicated().sum()),
            "daily": check_daily(panel, names), "minute": check_minute(panel, names),
            "tbill": {"mean_a_year": float(rf.mean() * 252), "max_daily": float(rf.max()),
                      "days_without_rate": int((rf == 0).sum())}}


def problems(checked: dict) -> list[str]:
    """What must stop the run."""
    out = []
    if checked["duplicate_dates"]:
        out.append("duplicate dates")
    if checked["minute"]["bars_after_the_scheduled_close"]:
        out.append("minute bars after the scheduled close")
    for name, d in checked["daily"].items():
        for key in ("missing_inside", "non_positive", "bar_missing", "high_below_low"):
            if d[key]:
                out.append(f"{name}: {key} = {d[key]}")
    for name, m in checked["minute"].items():
        if not isinstance(m, dict):
            continue
        for key in ("sessions_without_bars", "bar_days_without_daily_price"):
            if m[key]:
                out.append(f"{name}: {key} = {m[key]}")
        if m["ibs_correlation_minute_against_daily_bar"] < 0.95:
            out.append(f"{name}: minute and daily bars disagree on the IBS")
    return out


def preflight(sets) -> None:
    """Before a one-time read: every file of the chosen sets exists, has its columns and takes
    the date filter. Reads schemas and EMPTY selections only, no data row."""
    nothing = pd.Timestamp("1800-01-01")
    need: list[tuple] = []
    if "locked" in sets:
        need += [(store.daily_path(s, store_dir()),
                  {"high", "low", "close", "close_raw", "date"}, ()) for s in US]
        for symbol in US:
            for year in range(2016, 2027):
                path = store.intraday_dir(symbol, store_dir()) / f"{year}.parquet"
                missing = {*MINUTE_FIELDS, "dt"} - set(pq.read_schema(path).names)
                if missing:
                    raise ValueError(f"{path} lacks {sorted(missing)}")
    if SET_FUNDS in sets:
        need.append((ext_file("etf_daily", "daily"),
                     {"high", "low", "close", "adj_close", "ticker", "date"},
                     (("ticker", "in", list(US)),)))
    if SET_INDICES in sets:
        need.append((ext_file("index_daily", "daily"), {"high", "low", "close", "symbol", "date"},
                     (("symbol", "in", list(INDICES)),)))
    for path, columns, filters in need:
        missing = columns - set(pq.read_schema(path).names)
        if missing:
            raise ValueError(f"{path} lacks {sorted(missing)}")
        if len(read_until(path, nothing, filters)):
            raise AssertionError(f"{path}: the date filter does not filter")
    if not (store.meta_dir(store_dir()) / "rates.csv").exists():
        raise ValueError("no T-bill rates file")

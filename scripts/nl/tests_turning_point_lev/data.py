"""Data of turning_point_lev: the fetch functions that ``bench.guard`` calls, and the data
checks. Nothing here computes a result, and no series from here may be written into the
repository (Yahoo and French data: no redistribution).

``fetch(start, end) -> {"prices", "rf", "extra"}``; every loader is cut at ``end`` before
anything is chained or computed, so a fetch returns nothing after the day it was asked for.

* :func:`fetch_funds` - adjusted closes (total return) of SPY and QQQ from ``ext/etf_daily`` on
  the dates of SPY; rf from DTB3 (the rate known at the previous close, actual days over 360);
  extra ``factors``: the daily French market factor, for the statistics only.
* :func:`fetch_funds_check` - the same with close, dividend and split for :func:`check_funds`.
* :func:`fetch_us_market` - the French daily market (Mkt-RF plus RF) chained to a level, one row
  of 100 before the first return; rf = its RF. The replication set before 1969 and the side read.
* :func:`fetch_indices` - closes of price indices from ``ext/index_daily`` on the union of
  their own dates (NaN where an index has no close); rf from DTB3 on those dates.
"""

from __future__ import annotations

import os
from functools import partial
from pathlib import Path

import loaders_factors
import loaders_xasset as xa
import numpy as np
import pandas as pd
from bench import series

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

FUNDS = (rule.HEADLINE, rule.BESIDE)
FACTORS = ("mkt_rf",)
MARKET = rule.CONFIG["french"]["market"]
SETS = {name: tuple(symbols) for name, symbols in rule.CONFIG["replication"].items()}
SIDE = rule.CONFIG["side_read"]
JUMP = 0.15            # a daily move above this is listed
STALE = 5              # equal closes in a row
GAP_DAYS = 7           # a longer gap between two closes of an index is listed
#: NYSE closures that the holiday rules do not hold (the days after 27 October 1997 are not
#: closures), from memory of the exchange's history, not from a file
CLOSURES = ("1994-04-27", "2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14", "2004-06-11",
            "2007-01-02", "2012-10-29", "2012-10-30", "2018-12-05")
#: days the holiday rules take for holidays although the exchange traded: it has closed on
#: Martin Luther King Day only since 1998 (found by the data check on the development window)
RULE_HOLIDAYS_WITH_A_SESSION = ("1993-01-18", "1994-01-17", "1995-01-16", "1996-01-15",
                                "1997-01-20")
#: the adjusted close reproduces close and dividend up to the digits Yahoo stores (found: 1.5e-6)
DIVIDEND_IDENTITY = 1e-5


def store_dir() -> Path:
    """The price store named by QUANTDESK_STORE (no default: a wrong store must not be read)."""
    if not os.environ.get("QUANTDESK_STORE"):
        raise RuntimeError("set QUANTDESK_STORE to the data store of the main checkout")
    return Path(os.environ["QUANTDESK_STORE"])


def tbill_rates(end) -> pd.Series:
    """DTB3 (percent a year, by observation date) of the store, completed after its end from
    ``ext/fx_rates``, up to ``end``."""
    stored = quant_store.read_rates(store_dir())
    if stored.empty:
        raise RuntimeError("the store holds no T-bill rate")
    newer = xa.load_fred("DTB3", as_of_available=False)["DTB3"].dropna()
    rates = pd.concat([stored, newer[newer.index > stored.index[-1]]])
    return rates.loc[:pd.Timestamp(end)]


def _slice(data: dict, start) -> dict:
    if start is None:
        return data
    day = pd.Timestamp(start)
    return {"prices": data["prices"].loc[day:], "rf": data["rf"].loc[day:],
            "extra": {k: v.loc[day:] for k, v in data["extra"].items()}}


# ----------------------------------------------------------------------------------- funds
def etf_table(names, end) -> pd.DataFrame:
    """The long table of ``names`` up to ``end``; a date that a fund has twice is refused."""
    long = xa.load_etf_daily(list(names), end=str(pd.Timestamp(end).date()))
    twice = long.reset_index().duplicated(["date", "ticker"])
    if twice.any():
        raise ValueError(f"{int(twice.sum())} duplicate fund-days in etf_daily")
    return long


def wide(long: pd.DataFrame, field: str, names, key: str = "ticker") -> pd.DataFrame:
    out = long.pivot(columns=key, values=field).sort_index()[list(names)]
    out.columns.name = None
    return out


def factors(end) -> pd.DataFrame:
    """The pre-registered factor (the market), decimal daily returns."""
    table = loaders_factors.french_us_factors("daily", rule.CONFIG["french"]["model"])
    return table.loc[:pd.Timestamp(end), list(FACTORS)].dropna()


def _fund_data(end, more: tuple[str, ...] = ()) -> dict:
    long = etf_table(FUNDS, end)
    prices = wide(long, "adj_close", FUNDS)
    prices = prices.loc[prices[rule.HEADLINE].first_valid_index():]
    rf = tbill_daily(tbill_rates(end), prices.index).rename("rf")
    extra = {f: wide(long, f, FUNDS).reindex(prices.index) for f in more}
    return {"prices": prices, "rf": rf, "extra": {**extra, "factors": factors(end)}}


def fetch_funds(start, end) -> dict:
    return _slice(_fund_data(end), start)


def fetch_funds_check(start, end) -> dict:
    return _slice(_fund_data(end, ("close", "dividend", "split")), start)


# ----------------------------------------------------------------- French market, daily
def fetch_us_market(start, end) -> dict:
    end = pd.Timestamp(end)
    table = loaders_factors.french_us_factors("daily", rule.CONFIG["french"]["model"])
    table = table.loc[:end, ["mkt_rf", "rf"]].dropna()
    returns = (table["mkt_rf"] + table["rf"]).to_frame(MARKET)
    before = returns.index[0] - pd.Timedelta(days=1)      # a level for the first return to act on
    prices = series.levels(returns.reindex(returns.index.insert(0, before)))
    rf = table["rf"].reindex(prices.index)
    rf.iloc[0] = 0.0
    return _slice({"prices": prices, "rf": rf.rename("rf"), "extra": {}}, start)


# -------------------------------------------------------------------------- price indices
def fetch_indices(start, end, symbols) -> dict:
    end = pd.Timestamp(end)
    long = xa.load_index_daily(list(symbols), end=str(end.date()))
    long = long[long["close"].notna()]
    twice = long.reset_index().duplicated(["date", "symbol"])
    if twice.any():
        raise ValueError(f"{int(twice.sum())} duplicate index-days in index_daily")
    prices = wide(long, "close", symbols, key="symbol")
    rf = tbill_daily(tbill_rates(end), prices.index).rename("rf")
    return _slice({"prices": prices, "rf": rf, "extra": {}}, start)


def fetch_of(name: str):
    """The fetch function of a replication set or of the side read."""
    if name == SIDE or SETS.get(name) == (MARKET,):
        return fetch_us_market
    if name not in SETS:
        raise KeyError(f"no replication set {name!r}: {sorted(SETS)}")
    return partial(fetch_indices, symbols=SETS[name])


def own_calendar(name: str) -> bool:
    """True for a set whose panel is the union of several calendars: each series then runs on
    the dates on which it has a close."""
    return len(SETS.get(name, ())) > 1


# ------------------------------------------------------------------------------ data checks
def nyse_sessions(first, last) -> pd.DatetimeIndex:
    """Weekdays from ``first`` to ``last`` without the holidays of the rules."""
    days = pd.bdate_range(first, last)
    holidays = {d for year in range(days[0].year, days[-1].year + 1)
                for d in rule.exchange_calendar.holidays(rule.FUND_EXCHANGE, year)}
    holidays -= {pd.Timestamp(d).date() for d in RULE_HOLIDAYS_WITH_A_SESSION}
    return days[[d.date() not in holidays for d in days]]


def month_end_disagreements(dates: pd.DatetimeIndex) -> list[str]:
    """Dates (without the last) where the holiday rules and the data do not agree whether a
    session ends a month."""
    by_data = rule.ends_month(dates)[:-1]
    by_rule = np.array([rule.following_session(d, rule.FUND_EXCHANGE).to_period("M")
                        != d.to_period("M") for d in dates[:-1]])
    return [str(d.date()) for d in dates[:-1][by_rule != by_data]]


def _stale(close: pd.Series) -> int:
    same = close.diff() == 0
    runs = same.groupby((~same).cumsum()).sum()
    return int(runs.max()) + 1 if len(runs) and runs.max() else 1


def check_fund(adj: pd.Series, close: pd.Series, dividend: pd.Series, split: pd.Series) -> dict:
    """The checks of protocol section 7 for one fund, from its first price."""
    first = adj.first_valid_index()
    inner_nan = int(adj.loc[first:].isna().sum())
    adj, close = adj.loc[first:].dropna(), close.loc[first:].dropna()
    expected = nyse_sessions(adj.index[0], adj.index[-1])
    ret = adj.pct_change(fill_method=None).dropna()
    jumps = ret[ret.abs() > JUMP]
    paid = dividend.reindex(adj.index).fillna(0.0)
    # Yahoo's adjustment: adj[t] / adj[t-1] = close[t] / (close[t-1] - dividend[t])
    implied = close / (close.shift(1) - paid) - 1.0
    years = len(ret) / 252
    total = float(adj.iloc[-1] / adj.iloc[0]) ** (1 / years) - 1.0
    price = float(close.iloc[-1] / close.iloc[0]) ** (1 / years) - 1.0
    return {
        "first": str(first.date()), "last": str(adj.index[-1].date()), "rows": len(adj),
        "missing_inside": inner_nan,
        "missing_sessions": [str(d.date()) for d in expected.difference(adj.index)
                             if str(d.date()) not in CLOSURES],
        "dates_outside_calendar": [str(d.date()) for d in adj.index.difference(expected)],
        "non_positive": int((adj <= 0).sum() + (close <= 0).sum()),
        "jumps": [{"date": str(d.date()), "return": round(float(r), 4),
                   "dividend": float(paid[d]), "split": float(split.get(d, 0.0) or 0.0)}
                  for d, r in jumps.items()],
        "longest_run_of_equal_closes": _stale(close), "stale": _stale(close) >= STALE,
        "dividends": int((paid > 0).sum()),
        "max_abs_gap_to_dividend_identity": float((ret - implied.reindex(ret.index)).abs().max()),
        "total_return_a_year": total, "price_return_a_year": price,
        "dividend_share_a_year": total - price,
    }


def check_funds(panel) -> dict:
    """The data check of a fund panel (from :func:`fetch_funds_check`)."""
    adj, extra = panel.prices, panel.extra
    funds = {name: check_fund(adj[name], extra["close"][name], extra["dividend"][name],
                              extra["split"][name]) for name in adj.columns}
    closed = [d for d in CLOSURES if adj.index[0] <= pd.Timestamp(d) <= adj.index[-1]]
    return {
        "window": [str(adj.index[0].date()), str(adj.index[-1].date())], "sessions": len(adj),
        "duplicates": 0,           # etf_table refuses a duplicate fund-day
        "closure_days_with_a_price": [d for d in closed if pd.Timestamp(d) in adj.index],
        "month_end_disagreements": month_end_disagreements(adj.index),
        "rf_mean_a_year": float(panel.rf.mean() * 252), "rf_missing": int(panel.rf.isna().sum()),
        "funds": funds,
    }


def fund_problems(checked: dict) -> list[str]:
    """What must stop a run. Jumps are listed in the check, not judged here."""
    odd = checked["month_end_disagreements"]
    out = [f"{len(odd)} month ends differ from the calendar: {odd[:5]}"] if odd else []
    if checked["closure_days_with_a_price"] or checked["rf_missing"]:
        out.append("a price on a day the exchange was closed, or a missing T-bill return")
    for name, fund in checked["funds"].items():
        for key in ("missing_inside", "missing_sessions", "dates_outside_calendar",
                    "non_positive", "stale"):
            if fund[key]:
                out.append(f"{name}: {key} {fund[key]}")
        if not (fund["dividends"] > 0 and fund["dividend_share_a_year"] > 0
                and fund["max_abs_gap_to_dividend_identity"] < DIVIDEND_IDENTITY):
            out.append(f"{name}: the adjusted close does not carry the dividends")
    return out


def check_series(panel) -> dict:
    """What can be said about a replication panel without a second source: per series its first
    and last date, rows, missing rows inside (own-calendar sets: not counted), non-positive
    levels, daily moves above 15%, the longest run of equal levels and gaps above a week."""
    out = {}
    for name in panel.prices.columns:
        column = panel.prices[name]
        own = column.dropna()
        ret = own.pct_change(fill_method=None).dropna()
        gaps = pd.Series(own.index[1:] - own.index[:-1]).dt.days
        out[name] = {
            "first": str(own.index[0].date()), "last": str(own.index[-1].date()), "rows": len(own),
            "panel_dates_without_a_level": int(column.loc[own.index[0]:].isna().sum()),
            "non_positive": int((own <= 0).sum()),
            "moves_above_15_percent": [str(d.date()) for d in ret[ret.abs() > JUMP].index],
            "longest_run_of_equal_levels": _stale(own),
            "gaps_above_a_week": int((gaps > GAP_DAYS).sum()),
        }
    return out


def coverage(name: str, end) -> dict:
    """Dates and shapes of a replication set's loader, for a check that needs no result: first
    and last date and number of levels per series. No return is computed or shown."""
    got = fetch_of(name)(None, pd.Timestamp(end))
    prices, rf = got["prices"], got["rf"]
    if not rf.index.equals(prices.index) or rf.isna().any():
        raise ValueError(f"{name}: rf is not complete on the price dates")
    return {"set": name, "panel_dates": len(prices),
            "series": {c: {"first": str(prices[c].first_valid_index().date()),
                           "last": str(prices[c].last_valid_index().date()),
                           "levels": int(prices[c].notna().sum())} for c in prices.columns}}

"""Data of tech_energy_barbell: the fetch functions that ``bench.guard`` calls, and the data
check. Nothing here computes a result, and no series from here may be written into the repository
(Yahoo and French data: no redistribution).

``fetch(start, end) -> {"prices", "rf", "extra"}``; every loader is cut at ``end`` before
anything is chained or computed, so a fetch returns nothing after the day it was asked for.

* :func:`fetch` - adjusted closes (total return) of the nine sector funds, SPY and QQQ from
  ``ext/etf_daily``; rf from DTB3 (the rate known at the previous close, actual days over 360);
  extra ``factors``: the six daily French factors, for the statistics only.
* :func:`fetch_side` - XLK, XLE and SPY (the side read ``after_the_claim``).
* :func:`fetch_check` - as :func:`fetch`, with close, dividend and split for :func:`check`
  (the development data check, and the one read of the locked period).
* :func:`fetch_french` - the replication set: levels chained from the monthly value-weighted
  returns of the French 12 industries and of the market (Mkt-RF plus RF); rf = RF. One row is put
  before the first return so that the first month can be earned.
"""

from __future__ import annotations

import os
from pathlib import Path

import loaders_factors
import loaders_xasset as xa
import numpy as np
import pandas as pd
from bench import series

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

FUNDS = (*rule.SECTORS, rule.BENCHMARK, rule.SHOWN)
SIDE_FUNDS = (*rule.PAIR, rule.BENCHMARK)
FACTORS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")
FRENCH = rule.CONFIG["french"]
JUMP = 0.15            # a daily move above this is listed
STALE = 5              # equal closes in a row
IDENTITY = 1e-4        # largest daily gap allowed between the adjusted return and the return
#                        rebuilt from close and dividend (rounding of the source is about 1e-6)
#: NYSE closures that the holiday rules do not hold (11 September 2001, the days of mourning for
#: Reagan, Ford, Bush and Carter, hurricane Sandy), from memory of the exchange's history, not
#: from a file
CLOSURES = ("2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14", "2004-06-11", "2007-01-02",
            "2012-10-29", "2012-10-30", "2018-12-05", "2025-01-09")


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


def wide(long: pd.DataFrame, field: str, names) -> pd.DataFrame:
    out = long.pivot(columns="ticker", values=field).sort_index()[list(names)]
    out.columns.name = None
    return out


def factors(end) -> pd.DataFrame:
    """The six pre-registered factors, decimal daily returns, days with all six."""
    table = loaders_factors.french_us_factors("daily", "all")[list(FACTORS)]
    return table.loc[:pd.Timestamp(end)].dropna()


def _fund_data(names, end, more: tuple[str, ...] = ()) -> dict:
    long = etf_table(names, end)
    prices = wide(long, "adj_close", names)
    rf = tbill_daily(tbill_rates(end), prices.index).rename("rf")
    return {"prices": prices, "rf": rf, "extra": {f: wide(long, f, names) for f in more}}


def fetch(start, end) -> dict:
    data = _fund_data(FUNDS, end)
    data["extra"]["factors"] = factors(end)
    return _slice(data, start)


def fetch_side(start, end) -> dict:
    return _slice(_fund_data(SIDE_FUNDS, end), start)


def fetch_check(start, end) -> dict:
    data = _fund_data(FUNDS, end, ("close", "dividend", "split"))
    data["extra"]["factors"] = factors(end)
    return _slice(data, start)


# ------------------------------------------------------------------------ French replication
def french_levels(returns: pd.DataFrame) -> pd.DataFrame:
    """Levels chained from monthly returns, with a row of 100 one month before the first."""
    first = returns.index[0] - pd.offsets.MonthEnd(1)
    return series.levels(returns.reindex(returns.index.insert(0, first)))


def fetch_french(start, end) -> dict:
    end = pd.Timestamp(end)
    names = list(FRENCH["industries"])
    returns = loaders_factors.load_french(FRENCH["file"], FRENCH["table"]).loc[:end, names]
    ff3 = loaders_factors.french_us_factors("monthly", "ff3").loc[:end]
    if not returns.index.isin(ff3.index).all():
        raise ValueError("the monthly factor file misses months of the industry file")
    ff3 = ff3.loc[returns.index]
    returns = returns.assign(**{FRENCH["market"]: ff3["mkt_rf"] + ff3["rf"]})
    prices = french_levels(returns)
    rf = ff3["rf"].reindex(prices.index)
    rf.iloc[0] = 0.0                       # the added first row: nothing is held before it
    return _slice({"prices": prices, "rf": rf.rename("rf"), "extra": {}}, start)


# ------------------------------------------------------------------------------ data check
def nyse_sessions(first, last) -> pd.DatetimeIndex:
    """Weekdays from ``first`` to ``last`` without the holidays of the rules."""
    days = pd.bdate_range(first, last)
    holidays = {d for year in range(days[0].year, days[-1].year + 1)
                for d in rule.exchange.holidays("XNYS", year)}
    return days[[d.date() not in holidays for d in days]]


def month_end_disagreements(dates: pd.DatetimeIndex) -> list[str]:
    """Dates (without the last) where the holiday rules and the data do not agree whether a
    session ends a month: a reset would be decided on the wrong day there."""
    by_rule = rule.ends_month(dates[:-1])
    by_data = np.asarray(dates[1:].to_period("M") != dates[:-1].to_period("M"))
    return [str(d.date()) for d in dates[:-1][by_rule != by_data]]


def _stale(close: pd.Series) -> int:
    same = close.diff() == 0
    runs = same.groupby((~same).cumsum()).sum()
    return int(runs.max()) + 1 if len(runs) and runs.max() else 1


def check_fund(adj: pd.Series, close: pd.Series, dividend: pd.Series, split: pd.Series,
               sessions: pd.DatetimeIndex) -> dict:
    """The checks of protocol section 7 for one fund on ``sessions`` (from its first price);
    ``first`` is its first price in the data, also where that lies before the sessions."""
    first = adj.first_valid_index()
    adj = adj.dropna().loc[sessions[0]:]
    close = close.dropna().loc[sessions[0]:]
    expected = sessions[(sessions >= adj.index[0]) & (sessions <= adj.index[-1])]
    gaps = expected.difference(adj.index)
    ret = adj.pct_change(fill_method=None).dropna()
    jumps = ret[ret.abs() > JUMP]
    paid = dividend.reindex(adj.index).fillna(0.0)
    # Yahoo's adjustment: adj[t] / adj[t-1] = close[t] / (close[t-1] - dividend[t])
    implied = close / (close.shift(1) - paid) - 1.0
    years = len(ret) / 252
    total = float(adj.iloc[-1] / adj.iloc[0]) ** (1 / years) - 1.0
    price = float(close.iloc[-1] / close.iloc[0]) ** (1 / years) - 1.0
    return {
        "first": str(first.date()), "checked_from": str(adj.index[0].date()),
        "last": str(adj.index[-1].date()), "rows": len(adj),
        "missing_sessions": [str(d.date()) for d in gaps if str(d.date()) not in CLOSURES],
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


def check(panel) -> dict:
    """The data check of ``panel`` (from :func:`fetch_check`), from the first day on which all
    sector funds have a price: the day of the first decision."""
    extra = panel.extra
    start = rule.first_day(panel.prices, rule.SECTORS)
    adj = panel.prices
    days = adj.index[adj.index >= start]
    sessions = nyse_sessions(days[0], days[-1])
    funds = {name: check_fund(adj[name], extra["close"][name], extra["dividend"][name],
                              extra["split"][name], sessions) for name in adj.columns}
    closed = [d for d in CLOSURES if days[0] <= pd.Timestamp(d) <= days[-1]]
    return {
        "window": [str(days[0].date()), str(days[-1].date())], "sessions": len(days),
        "duplicates": 0,           # etf_table refuses a duplicate fund-day
        "special_closures_in_window": closed,
        "closure_days_with_a_price": [d for d in closed if pd.Timestamp(d) in days],
        "month_end_disagreements": month_end_disagreements(days),
        "nan_in_sectors": int(adj.loc[start:, list(rule.SECTORS)].isna().to_numpy().sum()),
        "rf_mean_a_year": float(panel.rf.loc[start:].mean() * 252),
        "funds": funds,
    }


def problems(checked: dict) -> list[str]:
    """What must stop a run. Jumps are listed in the check, not judged here."""
    out = [f"{len(checked['month_end_disagreements'])} month ends differ from the calendar"] \
        if checked["month_end_disagreements"] else []
    if checked["nan_in_sectors"] or checked["closure_days_with_a_price"]:
        out.append("missing sector prices, or a price on a day the exchange was closed")
    for name, fund in checked["funds"].items():
        for key in ("missing_sessions", "dates_outside_calendar", "non_positive", "stale"):
            if fund[key]:
                out.append(f"{name}: {key} {fund[key]}")
        if not (fund["dividends"] > 0 and fund["dividend_share_a_year"] > 0
                and fund["max_abs_gap_to_dividend_identity"] < IDENTITY):
            out.append(f"{name}: the adjusted close does not carry the dividends")
    return out


def check_french(panel) -> dict:
    """The shape of the replication panel: months without a hole, no missing level."""
    prices = panel.prices
    months = prices.index.to_period("M")
    returns = prices.pct_change(fill_method=None).iloc[1:]
    return {"first_return": str(prices.index[1].date()), "last": str(prices.index[-1].date()),
            "months": len(prices) - 1,
            "missing_months": int(len(pd.period_range(months[0], months[-1], freq="M"))
                                  - len(months)),
            "duplicates": int(prices.index.duplicated().sum()),
            "nan": int(prices.isna().to_numpy().sum()),
            "returns_above_25_percent": int((returns.abs() > 0.25).to_numpy().sum()),
            "columns": list(prices.columns)}

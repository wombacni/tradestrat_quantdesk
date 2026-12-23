"""Data of season_sectors: the fetch functions that ``bench.guard`` calls, and the data check.
Nothing here computes a result, and no series from here may be written into the repository
(Yahoo and French data: no redistribution).

``fetch(start, end) -> {"prices", "rf", "extra"}``; every loader is cut at ``end`` before
anything is chained or computed, so a fetch returns nothing after the day it was asked for.

* :func:`fetch` - adjusted closes (total return) of the nine sector funds of 1998 and SPY from
  ``ext/etf_daily``; rf from DTB3 (the rate known at the previous close, actual days over 360);
  extras: ``factors`` (the six daily French factors, for the statistics only) and ``french12``
  (monthly value-weighted returns of the nine mapped French industries with an ``available``
  date two months after the month, for the same-month rotation of comparison 6).
* :func:`fetch_check` - as :func:`fetch`, with close, dividend and split for :func:`check`.
* :func:`fetch_french_49` - replication set ``french_49_paper_lists``: levels chained from the
  monthly returns of the paper's ten industries and of the market (Mkt-RF plus RF); rf = RF.
* :func:`fetch_french_17` - replication set ``french_17_named_sectors``: the same from the daily
  file for the six sectors the paper names.
* :func:`fetch_global` - replication set ``global_sector_funds``: six iShares global sector
  funds and SPY.

The French fetches put one row before the first return, so that the first period can be earned.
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

CFG = rule.CONFIG
FUNDS = (*CFG["funds"]["nine"], CFG["funds"]["benchmark"])
GLOBAL_FUNDS = (*CFG["global"]["winter"][CFG["global"]["start_months"]], *CFG["global"]["summer"],
                CFG["global"]["benchmark"])
FACTORS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")
JUMP = 0.15            # a daily move above this is listed
STALE = 5              # equal closes in a row
#: largest allowed gap between the daily return of the adjusted close and the return rebuilt
#: from close and dividend. The source rounds prices, which leaves about 1e-6 (measured on
#: the development window: all ten funds at 1e-6); a missing dividend is 30 basis points or more
IDENTITY = 1e-5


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


def french12(end) -> pd.DataFrame:
    """Monthly returns of the nine mapped industries up to ``end``, with ``available``: the
    month end two months after the month (the data sheet's assumption)."""
    rot = CFG["rotation"]
    table = loaders_factors.load_french(rot["file"], rot["table"])[list(rot["map"].values())]
    table = loaders_factors.add_available(table.loc[:pd.Timestamp(end)],
                                          loaders_factors.FRENCH_LAG_MONTHS)
    return table[table["available"] <= pd.Timestamp(end)]


def _fund_data(names, end, more: tuple[str, ...] = ()) -> dict:
    long = etf_table(names, end)
    prices = wide(long, "adj_close", names)
    rf = tbill_daily(tbill_rates(end), prices.index).rename("rf")
    return {"prices": prices, "rf": rf, "extra": {f: wide(long, f, names) for f in more}}


def fetch(start, end) -> dict:
    data = _fund_data(FUNDS, end)
    data["extra"]["factors"] = factors(end)
    data["extra"]["french12"] = french12(end)
    return _slice(data, start)


def fetch_check(start, end) -> dict:
    return _slice(_fund_data(FUNDS, end, ("close", "dividend", "split")), start)


def fetch_global(start, end) -> dict:
    return _slice(_fund_data(GLOBAL_FUNDS, end), start)


# ------------------------------------------------------------------------ French replication
def with_base_row(returns: pd.DataFrame, before: pd.Timestamp) -> pd.DataFrame:
    """Levels chained from ``returns``, with a row of 100 dated ``before`` ahead of the first."""
    if not before < returns.index[0]:
        raise ValueError("the base row must lie before the first return")
    return series.levels(returns.reindex(returns.index.insert(0, before)))


def _french(cfg: dict, freq: str, end) -> dict:
    end = pd.Timestamp(end)
    names = [*cfg["winter"], *cfg["summer"]]
    returns = loaders_factors.load_french(cfg["file"], cfg["table"]).loc[:end, names]
    ff3 = loaders_factors.french_us_factors(freq, "ff3").loc[:end]
    if not returns.index.isin(ff3.index).all():
        raise ValueError("the factor file misses dates of the industry file")
    ff3 = ff3.loc[returns.index]
    returns = returns.assign(**{cfg["market"]: ff3["mkt_rf"] + ff3["rf"]})
    first = returns.index[0]
    before = first - pd.offsets.MonthEnd(1) if freq == "monthly" else first - pd.Timedelta(days=1)
    prices = with_base_row(returns, before)
    rf = ff3["rf"].reindex(prices.index)
    rf.iloc[0] = 0.0                       # the added first row: nothing is held before it
    return {"prices": prices, "rf": rf.rename("rf"), "extra": {}}


def fetch_french_49(start, end) -> dict:
    return _slice(_french(CFG["french_49"], "monthly", end), start)


def fetch_french_17(start, end) -> dict:
    return _slice(_french(CFG["french_17"], "daily", end), start)


# ------------------------------------------------------------------------------ data check
def nyse_sessions(first, last) -> pd.DatetimeIndex:
    """Weekdays from ``first`` to ``last`` without the holidays of the rules and without the
    special closures."""
    days = pd.bdate_range(first, last)
    closed = {d for year in range(days[0].year, days[-1].year + 1)
              for d in rule.exchange.holidays("XNYS", year)}
    closed |= {pd.Timestamp(d).date() for d in rule.SPECIAL_CLOSURES}
    return days[[d.date() not in closed for d in days]]


def month_end_disagreements(dates: pd.DatetimeIndex) -> list[str]:
    """Dates (without the last) where the calendar rules and the data do not agree whether the
    NEXT session is the last of its month: a switch would be decided on the wrong day there."""
    by_rule = []
    for day in dates[:-1]:
        fill = rule.nyse_following(day)
        by_rule.append(fill.month != rule.nyse_following(fill).month)
    ahead = dates.append(pd.DatetimeIndex([rule.nyse_following(dates[-1])]))
    by_data = np.asarray(ahead[1:-1].to_period("M") != ahead[2:].to_period("M"))
    return [str(d.date()) for d in dates[:-1][np.asarray(by_rule) != by_data]]


def _stale(close: pd.Series) -> int:
    same = close.diff() == 0
    runs = same.groupby((~same).cumsum()).sum()
    return int(runs.max()) + 1 if len(runs) and runs.max() else 1


def check_fund(adj: pd.Series, close: pd.Series, dividend: pd.Series, split: pd.Series,
               sessions: pd.DatetimeIndex) -> dict:
    """The checks of protocol section 7 for one fund on ``sessions`` (from its first price)."""
    first = adj.first_valid_index()
    adj = adj.dropna().loc[sessions[0]:]
    close = close.dropna().loc[sessions[0]:]
    expected = sessions[(sessions >= adj.index[0]) & (sessions <= adj.index[-1])]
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
        "missing_sessions": [str(d.date()) for d in expected.difference(adj.index)],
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


def check(panel, names=None) -> dict:
    """The data check of ``panel`` (from :func:`fetch_check`), from the first day on which all
    of ``names`` (default: the nine sector funds) have a price: the day of the first decision."""
    names = list(CFG["funds"]["nine"] if names is None else names)
    extra, adj = panel.extra, panel.prices
    start = rule.first_day(adj, names)
    days = adj.index[adj.index >= start]
    sessions = nyse_sessions(days[0], days[-1])
    funds = {name: check_fund(adj[name], extra["close"][name], extra["dividend"][name],
                              extra["split"][name], sessions) for name in adj.columns}
    return {
        "window": [str(days[0].date()), str(days[-1].date())], "sessions": len(days),
        "duplicates": 0,           # etf_table refuses a duplicate fund-day
        "month_end_disagreements": month_end_disagreements(days),
        "nan_in_funds": int(adj.loc[start:, names].isna().to_numpy().sum()),
        "rf_mean_a_year": float(panel.rf.loc[start:].mean() * 252),
        "funds": funds,
    }


def problems(checked: dict) -> list[str]:
    """What must stop a run. Jumps are listed in the check, not judged here."""
    out = [f"{len(checked['month_end_disagreements'])} month ends differ from the calendar"] \
        if checked["month_end_disagreements"] else []
    if checked["nan_in_funds"]:
        out.append("missing fund prices")
    for name, fund in checked["funds"].items():
        for key in ("missing_sessions", "dates_outside_calendar", "non_positive", "stale"):
            if fund[key]:
                out.append(f"{name}: {key} {fund[key]}")
        if not (fund["dividends"] > 0 and fund["dividend_share_a_year"] > 0
                and fund["max_abs_gap_to_dividend_identity"] < IDENTITY):
            out.append(f"{name}: the adjusted close does not carry the dividends")
    return out

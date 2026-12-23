"""Data of ndx_gold_mix: the fetch functions that ``bench.guard`` calls, and the data checks.
Nothing here computes a result, and no series from here may be written into the repository
(Yahoo, French, Bundesbank and pysystemtrade data: no redistribution).

``fetch(start, end) -> {"prices", "rf", "extra"}``; every loader is cut at ``end`` before
anything is chained or computed, so a fetch returns nothing after the day it was asked for.

* :func:`fetch` - adjusted closes (total return) of QQQ, GLD, SPY, TLT, XLK and XLE from
  ``ext/etf_daily``, from the first day all six have a price (18 November 2004); rf from DTB3
  (the rate known at the previous close, actual days over 360); extra ``factors``: the six daily
  French factors, for the statistics only.
* :func:`fetch_check` - as :func:`fetch`, with close, dividend and split for :func:`check`.
* :func:`fetch_nasdaq_gold`, :func:`fetch_market_gold` - the two replication sets: month-end
  levels of INDEX and GOLD from 31 August 1971 to 31 October 2004, rf = French monthly RF.
  INDEX: the Nasdaq Composite to October 1985 and the Nasdaq-100 from November 1985 (price
  indices), or the French market return (Mkt-RF plus RF). GOLD: the last Frankfurt fixing of each
  month in dollars to December 1998, then the same-contract gold futures return of the month plus
  RF. Rows before the first month end of the set are not returned: the set starts there.
"""

from __future__ import annotations

import os
from pathlib import Path

import loaders_factors
import loaders_long
import loaders_xasset as xa
import numpy as np
import pandas as pd

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

FUNDS = tuple(dict.fromkeys((*rule.MIX, rule.SECOND, *rule.SIXTY_FORTY, *rule.THIRDS)))
NO_DIVIDENDS = tuple(rule.CONFIG["funds"]["no_dividends"])
FACTORS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")
LONG = rule.CONFIG["long"]
LONG_START, LONG_END = pd.Timestamp(LONG["start"]), pd.Timestamp(LONG["end"])
INDEX, GOLD = LONG["names"]["index"], LONG["names"]["gold"]
JUMP = 0.15            # a daily move above this is listed
STALE = 5              # equal closes in a row
MIN_FIXINGS = 10       # a month with fewer gold fixings is listed
#: largest daily gap between the adjusted return and close/(previous close - dividend) - 1 that
#: counts as rounding of the stored prices (seen: 2e-6); a dividend left out is 1e-4 or more
IDENTITY_GAP = 1e-5
#: NYSE closures that the holiday rules do not hold (the funerals of Reagan, Ford and Bush,
#: hurricane Sandy), from memory of the exchange's history, not from a file
CLOSURES = ("2004-06-11", "2007-01-02", "2012-10-29", "2012-10-30", "2018-12-05")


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
    prices = prices.loc[rule.first_day(prices, names):]     # from the first day all are listed
    rf = tbill_daily(tbill_rates(end), prices.index).rename("rf")
    return {"prices": prices, "rf": rf,
            "extra": {f: wide(long, f, names).loc[prices.index[0]:] for f in more}}


def fetch(start, end) -> dict:
    data = _fund_data(FUNDS, end)
    data["extra"]["factors"] = factors(end).loc[data["prices"].index[0]:]
    return _slice(data, start)


def fetch_check(start, end) -> dict:
    return _slice(_fund_data(FUNDS, end, ("close", "dividend", "split")), start)


# ------------------------------------------------------------------ the two monthly sets
def month_ends(series: pd.Series) -> pd.Series:
    """The last value of each calendar month, dated by the month end."""
    s = series.dropna()
    last = s.groupby(s.index.to_period("M")).last()
    last.index = last.index.to_timestamp(how="start") + pd.offsets.MonthEnd(0)
    return last


def month_returns(daily_returns: pd.Series) -> pd.Series:
    """Daily returns compounded by calendar month, dated by the month end."""
    r = daily_returns.dropna()
    out = (1.0 + r).groupby(r.index.to_period("M")).prod() - 1.0
    out.index = out.index.to_timestamp(how="start") + pd.offsets.MonthEnd(0)
    return out


def spliced(first: pd.Series, second: pd.Series, from_month) -> pd.Series:
    """Monthly returns: ``first`` before ``from_month``, ``second`` from it on."""
    day = pd.Timestamp(from_month)
    return pd.concat([first.loc[first.index < day], second.loc[second.index >= day]])


def nasdaq_returns(composite: pd.Series, hundred: pd.Series) -> pd.Series:
    """Monthly price returns: the Composite to October 1985, the Nasdaq-100 from November 1985
    (daily closes in, month ends out)."""
    return spliced(month_ends(composite).pct_change(), month_ends(hundred).pct_change(),
                   LONG["first_hundred_month"])


def gold_returns(fixing: pd.Series, future: pd.Series, rf: pd.Series) -> pd.Series:
    """Monthly gold returns in dollars: the change of the last fixing of each month to December
    1998; after that the month's same-contract futures return plus the T-bill return."""
    after = pd.Timestamp(LONG["last_fixing_month"]) + pd.offsets.MonthEnd(1)
    held = month_returns(future)
    held = held + rf.reindex(held.index)
    return spliced(month_ends(fixing).pct_change(), held, after)


def chained(returns: pd.DataFrame, start, end) -> pd.DataFrame:
    """Levels of 100 at ``start`` chained with the returns of the following months; every month
    to ``end`` must be there."""
    months = pd.date_range(start, min(pd.Timestamp(end), LONG_END), freq="ME")
    if not len(months) or months[0] != pd.Timestamp(start):
        raise ValueError(f"no month end from {pd.Timestamp(start).date()} to the end asked for")
    own = returns.reindex(months[1:])
    if own.isna().to_numpy().any():
        gaps = own.index[own.isna().any(axis=1)]
        raise ValueError(f"{len(gaps)} months without a return, first {gaps[0].date()}")
    growth = pd.concat([pd.DataFrame(0.0, index=months[:1], columns=own.columns), own])
    return 100.0 * (1.0 + growth).cumprod()


def monthly_set(index_returns: pd.Series, gold: pd.Series, rf: pd.Series, end) -> dict:
    """The panel input of one set from its monthly returns."""
    prices = chained(pd.DataFrame({INDEX: index_returns, GOLD: gold}), LONG_START, end)
    cash = rf.reindex(prices.index)
    if cash.isna().any():
        raise ValueError("the monthly T-bill return misses months of the set")
    return {"prices": prices, "rf": cash.rename("rf"), "extra": {}}


def _french_monthly(end) -> pd.DataFrame:
    return loaders_factors.french_us_factors("monthly", "ff3").loc[:pd.Timestamp(end)]


def _gold(end, rf: pd.Series) -> pd.Series:
    end = pd.Timestamp(end)
    fixing = loaders_long.load_gold_daily(end=end)["usd_per_oz"]
    future = xa.load_futures_returns(LONG["future"]).loc[:end]
    return gold_returns(fixing, future, rf)


def _index_closes(end) -> dict[str, pd.Series]:
    names = [LONG["composite"], LONG["hundred"]]
    table = xa.load_index_daily(names)
    table = table[table.index <= pd.Timestamp(end)]
    return {name: table.loc[table["symbol"] == name, "close"].sort_index() for name in names}


def fetch_nasdaq_gold(start, end) -> dict:
    ff3 = _french_monthly(end)
    closes = _index_closes(end)
    index = nasdaq_returns(closes[LONG["composite"]], closes[LONG["hundred"]])
    return _slice(monthly_set(index, _gold(end, ff3["rf"]), ff3["rf"], end), start)


def fetch_market_gold(start, end) -> dict:
    ff3 = _french_monthly(end)
    return _slice(monthly_set(ff3["mkt_rf"] + ff3["rf"], _gold(end, ff3["rf"]), ff3["rf"], end),
                  start)


LONG_FETCH = {"nasdaq_gold_1971_2004": fetch_nasdaq_gold,
              "market_gold_1971_2004": fetch_market_gold}


def long_coverage(fixing_days: pd.DatetimeIndex, future_days: pd.DatetimeIndex,
                  index_days: dict[str, pd.DatetimeIndex], rf_months: pd.DatetimeIndex) -> dict:
    """Dates only, no price: does every month of the two sets have its inputs? Fixings per month
    and the day of the last one; futures days per month from January 1999; index closes per
    month; RF months."""
    months = pd.date_range(LONG_START, LONG_END, freq="ME").to_period("M")
    cut = pd.Timestamp(LONG["last_fixing_month"]).to_period("M")
    turn = pd.Timestamp(LONG["first_hundred_month"]).to_period("M")

    def per_month(days):
        return pd.Series(1, index=days.to_period("M")).groupby(level=0).sum()

    fix, fut = per_month(fixing_days), per_month(future_days)
    last_fix = pd.Series(fixing_days, index=fixing_days.to_period("M")).groupby(level=0).max()
    early, late = months[months <= cut], months[months > cut]
    wanted = {LONG["composite"]: months[months < turn],
              LONG["hundred"]: months[months >= turn - 1]}
    return {
        "months": len(months),
        "months_without_fixing": [str(m) for m in early if fix.get(m, 0) == 0],
        "months_with_few_fixings": {str(m): int(fix[m]) for m in early
                                    if 0 < fix.get(m, 0) < MIN_FIXINGS},
        "last_fixing_more_than_7_days_before_month_end": [
            str(m) for m in early
            if m in last_fix.index and (m.end_time.normalize() - last_fix[m]).days > 7],
        "months_without_futures_days": [str(m) for m in late if fut.get(m, 0) == 0],
        "months_without_index_close": {
            name: [str(m) for m in need if per_month(index_days[name]).get(m, 0) == 0]
            for name, need in wanted.items()},
        "months_without_rf": [str(m) for m in months.difference(rf_months.to_period("M"))],
    }


def real_long_coverage() -> dict:
    """:func:`long_coverage` of the files in the store (dates only)."""
    closes = _index_closes(LONG_END)
    return long_coverage(
        loaders_long.load_gold_daily(end=LONG_END).index,
        xa.load_futures_returns(LONG["future"]).dropna().loc[:LONG_END].index,
        {name: s.dropna().index for name, s in closes.items()},
        _french_monthly(LONG_END).index)


def coverage_problems(found: dict) -> list[str]:
    out = [f"{key}: {found[key]}" for key in ("months_without_fixing",
                                               "months_without_futures_days", "months_without_rf")
           if found[key]]
    out += [f"{name} misses {gaps}" for name, gaps in found["months_without_index_close"].items()
            if gaps]
    return out


def gold_against_average(month_end_fixing: pd.Series, average: pd.Series) -> dict:
    """FOR THE READER, at the read: the month-end fixing against the World Bank monthly average
    of the same month (levels). A fixing far from its month's average is listed; the average
    itself is never used as a price."""
    both = pd.concat({"fixing": month_end_fixing, "average": average}, axis=1).dropna()
    both = both.loc[LONG_START:pd.Timestamp(LONG["last_fixing_month"])]
    ratio = both["fixing"] / both["average"] - 1.0
    far = ratio[ratio.abs() > float(LONG["gold_check_tolerance"])]
    return {"months": len(both), "median_abs_gap": float(ratio.abs().median()),
            "largest_abs_gap": float(ratio.abs().max()),
            "months_outside_tolerance": {str(d.date()): float(v) for d, v in far.items()},
            "tolerance": float(LONG["gold_check_tolerance"])}


def real_gold_against_average(end=LONG_END) -> dict:
    fixing = month_ends(loaders_long.load_gold_daily(end=pd.Timestamp(end))["usd_per_oz"])
    average = loaders_long.load_gold_monthly(end=pd.Timestamp(end))["usd_per_oz"]
    average.index = average.index + pd.offsets.MonthEnd(0)
    return gold_against_average(fixing, average)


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
    """The checks of protocol section 7 for one fund on ``sessions``."""
    adj, close = adj.dropna().loc[sessions[0]:], close.dropna().loc[sessions[0]:]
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
        "first": str(adj.index[0].date()), "last": str(adj.index[-1].date()), "rows": len(adj),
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
        "dividend_share_a_year": total - price,
    }


def check(panel) -> dict:
    """The data check of ``panel`` (from :func:`fetch_check`) over all its rows."""
    adj, extra, days = panel.prices, panel.extra, panel.prices.index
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
        "nan": int(adj.isna().to_numpy().sum()),
        "rf_mean_a_year": float(panel.rf.mean() * 252),
        "funds": funds,
    }


def problems(checked: dict) -> list[str]:
    """What must stop a run. Jumps are listed in the check, not judged here."""
    out = [f"{len(checked['month_end_disagreements'])} month ends differ from the calendar"] \
        if checked["month_end_disagreements"] else []
    if checked["nan"] or checked["closure_days_with_a_price"]:
        out.append("missing prices, or a price on a day the exchange was closed")
    for name, fund in checked["funds"].items():
        for key in ("missing_sessions", "dates_outside_calendar", "non_positive", "stale"):
            if fund[key]:
                out.append(f"{name}: {key} {fund[key]}")
        if fund["max_abs_gap_to_dividend_identity"] >= IDENTITY_GAP:
            out.append(f"{name}: the adjusted close does not follow close and dividend")
        pays = fund["dividends"] > 0 and fund["dividend_share_a_year"] > 0
        if name in NO_DIVIDENDS and fund["dividends"]:
            out.append(f"{name}: a dividend where none is expected")
        if name not in NO_DIVIDENDS and not pays:
            out.append(f"{name}: the adjusted close does not carry the dividends")
    return out

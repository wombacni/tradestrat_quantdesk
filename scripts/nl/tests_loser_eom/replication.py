"""Replication sets of ``loser_eom`` (C5.12). FOR THE READER: the developer never runs the return
computations on real data.

Both sets give one daily series in which POSITIVE SUPPORTS THE IDEA (the losers fall behind in
the window):

``emerging_and_canada``  JKP ``ret_12_1`` (winners minus losers) per country. Per country and
    month, tau = the last date of the month in that country's file, window tau-9 .. tau-4 (no
    settlement shift). On window days: factor minus the mean of the factor on the other days of
    that month; 0 on other days. A country counts in a month if it had at least 100 stocks on
    its last date of the calendar month before and the month has at least 10 dates (so that
    tau-9 exists). Pooled: on each date of the counting countries' files, the sum of their values
    (0 for a country without a row that day) over the NUMBER OF COUNTRIES COUNTING IN THAT
    MONTH. Clarification C13: the count that decides is the factor file's ``n_stocks``; the same
    series with the country's count from the market table comes out of the same read and is
    information, no evidence.
``us_before_1980``       French market (mkt_rf + rf) minus the lowest prior-return decile (D1,
    value weighted), one market, same construction.

Test: Newey-West t of the daily mean. Cross-check: one number per month (mean on window days
minus mean on the other days, averaged over the counting countries).

    ... replication.py --check-only   names, dates, stock counts, missing values. No return
                                      statistic is computed or printed.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p not in sys.path:
        sys.path.append(_p)

from bench import series as bench_series  # noqa: E402
from bench import stats  # noqa: E402

CONF = yaml.safe_load((ROOT / "config" / "research" / "loser_eom.yaml").read_text())["replication"]
SETS = tuple(CONF)


# ------------------------------------------------------------------------- the construction
def month_contrast(x: pd.Series, window: tuple[int, int]) -> tuple[pd.Series, pd.DataFrame]:
    """One market. ``x``: daily values on the market's own dates, without missing values.

    Returns the daily series (value minus the mean of the month's other days on window days, 0 on
    other days) and one row per usable month: inside, outside, difference, days, last date.
    A month with fewer than ``window[0] + 1`` dates is left out.
    """
    k_first, k_last = window
    if x.isna().any() or not (x.index.is_monotonic_increasing and x.index.is_unique):
        raise ValueError("one value per date, sorted, without missing values")
    month = x.index.to_period("M")
    daily, rows = [], {}
    for m, part in x.groupby(month, sort=True):
        n = len(part)
        if n < k_first + 1:
            continue
        inside = np.zeros(n, dtype=bool)
        inside[n - 1 - k_first : n - 1 - k_last + 1] = True
        if inside.all():
            continue
        v = part.to_numpy(dtype=float)
        out_mean, in_mean = v[~inside].mean(), v[inside].mean()
        daily.append(pd.Series(np.where(inside, v - out_mean, 0.0), index=part.index))
        rows[m] = {"inside": in_mean, "outside": out_mean, "difference": in_mean - out_mean,
                   "days": n, "window_days": int(inside.sum()), "last": part.index[-1]}
    if not rows:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([])), pd.DataFrame()
    return pd.concat(daily), pd.DataFrame.from_dict(rows, orient="index")


def counting_months(n_stocks: pd.Series, minimum: int) -> set[pd.Period]:
    """The months in which a market counts: at least ``minimum`` stocks on its last date of the
    calendar month before."""
    last = n_stocks.groupby(n_stocks.index.to_period("M")).last()
    return {m + 1 for m, n in last.items() if n >= minimum}


def pooled(markets: dict[str, tuple[pd.Series, pd.DataFrame, set]], first: pd.Period,
           last: pd.Period) -> tuple[pd.Series, pd.DataFrame]:
    """Equal mean over the markets counting in each month. ``markets``: name -> (daily series,
    month table, months that count). Returns the daily series and one row per month:
    difference (mean over the counting markets), markets (their number)."""
    by_month: dict[pd.Period, list[str]] = {}
    for name, (_, table, counts) in markets.items():
        for m in table.index:
            if m in counts and first <= m <= last:
                by_month.setdefault(m, []).append(name)
    split = {name: dict(tuple(d.groupby(d.index.to_period("M")))) if len(d) else {}
             for name, (d, _, _) in markets.items()}
    daily, rows = [], {}
    for m in sorted(by_month):
        names = by_month[m]
        total = pd.concat([split[n][m] for n in names], axis=1, sort=True)
        series = total.fillna(0.0).sum(axis=1) / len(names)
        daily.append(series.sort_index())
        rows[m] = {"difference": float(np.mean([markets[n][1].at[m, "difference"]
                                                for n in names])),
                   "markets": len(names), "date": series.index.max()}
    if not rows:
        raise ValueError("no market counts in any month")
    return pd.concat(daily).rename_axis("date"), pd.DataFrame.from_dict(rows, orient="index")


def emerging_series(table: pd.DataFrame, conf: dict | None = None
                    ) -> tuple[pd.Series, pd.DataFrame]:
    """``table``: JKP rows of one factor (date index; location, ret, n_stocks)."""
    c = conf or CONF["emerging_and_canada"]
    markets = {}
    for country in c["countries"]:
        part = table[table["location"] == country].sort_index()
        if not len(part):
            raise ValueError(f"no rows for {country}")
        counts = counting_months(part["n_stocks"], c["min_stocks"])
        daily, months = month_contrast(part["ret"].dropna().astype(float), tuple(c["window"]))
        markets[country] = (daily, months, counts)
    return pooled(markets, pd.Period(c["start"], "M"), pd.Period(c["end"], "M"))


def us_series(losers: pd.Series, market: pd.Series, conf: dict | None = None
              ) -> tuple[pd.Series, pd.DataFrame]:
    """``losers``: daily total return of D1; ``market``: daily total return of the market."""
    c = conf or CONF["us_before_1980"]
    both = pd.concat({"market": market, "losers": losers}, axis=1, sort=True).dropna()
    x = (both["market"] - both["losers"]).loc[c["start"]:c["end"]]
    daily, months = month_contrast(x, tuple(c["window"]))
    out = pd.DataFrame({"difference": months["difference"], "markets": 1,
                        "date": months["last"]})
    return daily.rename_axis("date"), out


def statistics(daily: pd.Series, monthly: pd.DataFrame) -> dict:
    """Newey-West t of the daily mean; beside it one number per month."""
    d = monthly["difference"].astype(float)
    newey = stats.mean_t(d, ppy=12)
    return {"daily": stats.mean_t(daily), "monthly": {
        "mean": float(d.mean()), "t_newey_west": newey["t"],
        "t_plain": float(d.mean() / d.std(ddof=1) * np.sqrt(len(d))), "months": int(len(d))},
        "markets_per_month": {"min": int(monthly["markets"].min()),
                              "mean": float(monthly["markets"].mean()),
                              "max": int(monthly["markets"].max())},
        "days": int(len(daily)), "first": str(daily.index[0].date()),
        "last": str(daily.index[-1].date()),
        "positive_supports": True,
        "passes_t_1_5": bool(daily.mean() > 0 and stats.mean_t(daily)["t"] >= 1.5)}


# ------------------------------------------------------------------------------- the files
def _day(end) -> str | None:
    return None if end is None else str(pd.Timestamp(end).date())


def load_jkp_factor(end=None, conf: dict | None = None) -> pd.DataFrame:
    """The factor rows; their ``n_stocks`` is the factor's own count."""
    import loaders_factors

    c = conf or CONF["emerging_and_canada"]
    return loaders_factors.load_jkp(c["table"], location=c["countries"], name=c["factor"],
                                    end=_day(end))


def load_jkp_market(end=None, conf: dict | None = None) -> pd.DataFrame:
    """The rows of the JKP market table; their ``n_stocks`` is the country's count."""
    import loaders_factors

    c = conf or CONF["emerging_and_canada"]
    return loaders_factors.load_jkp(c["market_table"], location=c["countries"], end=_day(end))


def counted(table: pd.DataFrame, how: str, end=None, conf: dict | None = None) -> pd.DataFrame:
    """``table`` (factor rows) with the ``n_stocks`` the 100-stock rule reads."""
    if how == "factor":
        return table
    if how != "market":
        raise ValueError(f"the stock count must be factor or market, got {how!r}")
    return with_market_count(table, load_jkp_market(end, conf))


def with_market_count(table: pd.DataFrame, market: pd.DataFrame) -> pd.DataFrame:
    """``table`` with ``n_stocks`` taken from ``market`` for the same country and date (missing
    where the market table has no row)."""
    counts = pd.Series(market["n_stocks"].to_numpy(), index=pd.MultiIndex.from_arrays(
        [market["location"].astype(str), market.index]))
    keys = pd.MultiIndex.from_arrays([table["location"].astype(str), table.index])
    return table.assign(n_stocks=counts.reindex(keys).to_numpy())


def load_french_sides(end=None, conf: dict | None = None) -> tuple[pd.Series, pd.Series]:
    """(D1 total return, market total return), daily."""
    import loaders_factors

    c = conf or CONF["us_before_1980"]
    losers = loaders_factors.load_french(c["deciles"], c["table"])[c["losers"]]
    ff = loaders_factors.french_us_factors("daily", "ff3")
    market = ff["mkt_rf"] + ff["rf"]
    if end is not None:
        losers, market = losers.loc[:pd.Timestamp(end)], market.loc[:pd.Timestamp(end)]
    return losers, market


def fetch(name: str):
    """``fetch(start, end)`` for ``guard.replication_panel``: the series of set ``name`` as price
    levels, T-bill 0 (it is a spread), and the series and monthly numbers as extras. The set
    ``emerging_and_canada`` also carries the information series of clarification C13, from the
    same factor rows: ``series_information`` and ``monthly_information``."""
    if name not in SETS:
        raise ValueError(f"set must be one of {SETS}, got {name!r}")

    def stamped(monthly: pd.DataFrame) -> pd.DataFrame:
        return monthly.set_index(pd.DatetimeIndex(monthly["date"], name="date"))[
            ["difference", "markets"]].astype(float)

    def inner(start, end):
        information = {}
        if name == "emerging_and_canada":
            c = CONF[name]
            table = load_jkp_factor(end)
            daily, monthly = emerging_series(counted(table, c["stock_count"], end))
            other, other_monthly = emerging_series(
                counted(table, c["information_stock_count"], end))
            information = {"series_information": other.rename("information"),
                           "monthly_information": stamped(other_monthly)}
        else:
            daily, monthly = us_series(*load_french_sides(end))
        prices = bench_series.levels(daily.rename(name)).to_frame().rename_axis("date")
        rf = pd.Series(0.0, index=prices.index, name="rf")
        return {"prices": prices, "rf": rf,
                "extra": {"series": daily.rename(name), "monthly": stamped(monthly),
                          **information}}

    return inner


# ------------------------------------------------------------------------------ check only
def check(end_emerging: str | None = None, end_us: str | None = None) -> dict:
    """Names, dates, stock counts and missing values of both sets. No return statistic."""
    c = CONF["emerging_and_canada"]
    table = load_jkp_factor(end_emerging or c["end"])
    first, last = pd.Period(c["start"], "M"), pd.Period(c["end"], "M")
    countries = {}
    per_month: dict[pd.Period, int] = {}
    for country in c["countries"]:
        part = table[table["location"] == country].sort_index()
        month = part.index.to_period("M")
        counts = counting_months(part["n_stocks"], c["min_stocks"])
        days = part.groupby(month).size()
        lasts = part.index.to_series().groupby(month).max()
        inside = [m for m in days.index if first <= m <= last and m in counts]
        used = [m for m in inside if days[m] >= c["window"][0] + 1]
        for m in used:
            per_month[m] = per_month.get(m, 0) + 1
        early = [str(m) for m in used
                 if (m.end_time.normalize() - lasts[m]).days > 5]
        countries[country] = {
            "first": str(part.index.min().date()), "last": str(part.index.max().date()),
            "rows": int(len(part)), "duplicate_dates": int(part.index.duplicated().sum()),
            "missing_ret": int(part["ret"].isna().sum()),
            "weekend_dates": int((part.index.day_of_week >= 5).sum()),
            "months_counting": len(used),
            "first_counting": str(min(used)) if used else None,
            "months_counting_but_too_short": len(inside) - len(used),
            "months_last_date_over_5_days_before_month_end": early,
            "days_with_under_half_the_months_median_stocks": int(
                (part["n_stocks"] < 0.5 * part.groupby(month)["n_stocks"]
                 .transform("median")).sum())}
    numbers = pd.Series(per_month).sort_index()
    by_count = {}
    for how in (c["stock_count"], c["information_stock_count"]):
        rows = counted(table, how, end_emerging or c["end"])
        total = 0
        for country in c["countries"]:
            part = rows[rows["location"] == country].sort_index()
            days = part.groupby(part.index.to_period("M")).size()
            counts = counting_months(part["n_stocks"], c["min_stocks"])
            total += sum(first <= m <= last and m in counts and days[m] >= c["window"][0] + 1
                         for m in days.index)
        by_count[how] = int(total)
    u = CONF["us_before_1980"]
    losers, market = load_french_sides(end_us or u["end"])
    losers, market = losers.loc[u["start"]:], market.loc[u["start"]:]
    both = losers.index.intersection(market.index)
    days = pd.Series(1, index=both).groupby(both.to_period("M")).size()
    return {
        "emerging_and_canada": {
            "country_months_by_stock_count": by_count,
            "countries": countries,
            "markets_per_month": {"months": int(len(numbers)), "min": int(numbers.min()),
                                  "mean": float(numbers.mean()), "max": int(numbers.max()),
                                  "first": str(numbers.index.min()),
                                  "last": str(numbers.index.max())}},
        "us_before_1980": {
            "columns": [u["losers"], "mkt_rf + rf"], "days": int(len(both)),
            "first": str(both.min().date()), "last": str(both.max().date()),
            "months": int(len(days)), "shortest_month_days": int(days.min()),
            "missing_losers": int(losers.isna().sum()), "missing_market": int(market.isna().sum()),
            "dates_in_one_file_only": int(len(losers.index.symmetric_difference(market.index)))},
    }


def main(argv=None) -> None:
    import json

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check-only", action="store_true", required=True,
                        help="the only mode here; the real read goes through run_locked.py")
    parser.parse_args(argv)
    print(json.dumps(check(), indent=1))


if __name__ == "__main__":
    main()

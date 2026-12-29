# ruff: noqa: E501
"""Second count for events_flow-r02: October losers, fallen angels, spreads of new listings, index share of the listings. No mean return is printed."""
import os
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd
from r02_count import END, chance, listings

from quantdesk import us_panel

SMALL = ["SMALL LoPRIOR", "ME1 PRIOR2", "ME1 PRIOR3", "ME1 PRIOR4", "SMALL HiPRIOR"]
EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"


def wide(name):
    f = pd.read_parquet(EXT / f"french/clean/{name}.parquet").reset_index()
    return f.pivot_table(index="date", columns="series", values="value").loc[:END]


def seasons(x, months, first):
    """Spread of a window of the year estimated from the other windows of the same length, centred within the year."""
    n = len(months)
    x = x.loc[str(first):]
    lx = np.log1p(x)
    rows = []
    for y in range(first, 2021):
        for s in range(2, 11, n):       # February on; the tested months and January stay out
            ms = [m for m in range(s, s + n)]
            if set(ms) & (set(months) | {1}) or max(ms) > 10:
                continue
            v = lx[(lx.index.year == y) & (lx.index.month.isin(ms))]
            rows.append((y, np.expm1(v["a"].sum()) - np.expm1(v["b"].sum())))
    d = pd.DataFrame(rows, columns=["y", "x"])
    m = d.groupby("y").x.transform("size")
    c = d.x - d.groupby("y").x.transform("mean")
    return sqrt((c**2).sum() / (1 - 1 / m).sum()), 2021 - first + 1


def spread_ar(h, low, c):
    """Abdi and Ranaldo's estimate from daily high, low and close, a stock and month, negative months set to zero."""
    e = (np.log(h) + np.log(low)) / 2
    x = 4 * (np.log(c) - e) * (np.log(c) - e.shift(-1))
    return np.sqrt(x.rolling(21, min_periods=15).mean().clip(lower=0))


def main():
    print("== Losers of the year held from the end of October (funds close their tax year then); one case a year")
    ff = wide("f-f_research_data_factors__factors_monthly")
    mkt = ff[[c for c in ff if "Mkt" in c][0]] + ff["RF"]
    d10 = wide("10_portfolios_prior_12_2__vw_returns_monthly")
    d25 = wide("25_portfolios_me_prior_12_2__vw_returns_monthly")
    print("  columns:", list(d10.columns), list(d25.columns)[:6])
    lo = d10[[c for c in d10 if "lo" in c.lower()][0]]
    small = [c for c in d25 if "small" in c.lower() and "lo" in c.lower()][0]
    big = [c for c in d25 if "big" in c.lower() and "lo" in c.lower()][0]
    for nm, a, b in (("lowest tenth - market", lo, mkt), ("small losers - all five small groups", d25[small], d25[SMALL].mean(axis=1)), ("big losers - market", d25[big], mkt)):
        for months in ([11], [11, 12], [11, 12, 1]):
            for first in (1987, 2000):
                x = pd.DataFrame({"a": a, "b": b}).dropna()
                sd, n = seasons(x, [m for m in months if m != 1] or months, first) if len(months) < 3 else seasons3(x, first)
                se = sd / sqrt(n)
                print(f"  {nm:38s} {len(months)} months, {first} to 2021, {n} cases: scatter {sd:5.1%}, error {se:5.2%}, 80 of 100 see {2.487 * se:4.1%} | chance at 2%: {chance(.02, se):.0f}, 3%: {chance(.03, se):.0f}, 1.5%: {chance(.015, se):.0f}")

    print("\n== Fallen angels: fund ANGL against funds of all junk bonds, a month")
    e = pd.read_parquet(EXT / "etf_daily/clean/daily.parquet").reset_index()
    sym, day = ("symbol" if "symbol" in e else "ticker"), "date"
    adj = [c for c in e if "adj" in c.lower() or c == "tr_close"][0]
    e[day] = pd.to_datetime(e[day])
    c = e[e[sym].isin(["ANGL", "HYG", "JNK", "SPY"]) & (e[day] <= END)].pivot_table(index=day, columns=sym, values=adj).loc["2012-04-30":].resample("ME").last().pct_change().dropna()
    for a, b in ((["ANGL"], ["HYG", "JNK"]), (["ANGL"], ["SPY"])):
        x = c[a].mean(axis=1) - c[b].mean(axis=1)
        y = x - x.groupby(x.index.year).transform("mean")
        sd = sqrt((y**2).sum() / (1 - 1 / x.groupby(x.index.year).transform("size")).sum() * 12)
        se = sd / sqrt(len(x) / 12)
        print(f"  ANGL less {b}: {len(x)} months, scatter {sd:.1%} a year, error {se:.2%} a year, chance at 3 points: {chance(.03, se):.0f}, at 1.5: {chance(.015, se):.0f}")
    print("\n== Spread of new listings, Abdi and Ranaldo from daily bars, whole round trip")
    k = pd.read_parquet(EXT / "us_smid_universe/clean/membership.parquet")
    k = k[k.date <= END]
    p = us_panel.load(["sp400", "sp600", "r1000", "r2000"], start="2017-01-04", end="2021-12-31", fields=["high", "low"])
    cal = p.close.index
    n = listings(k)
    n = n[n.label.isin(p.close.columns) & (n.gap >= 0) & (n.gap <= 165) & ~n.spun]
    s = spread_ar(p.more["high"][n.label], p.more["low"][n.label], p.close[n.label])
    dv = p.dollar_volume[n.label].rolling(20, min_periods=10).median()
    rows = []
    for r in n.itertuples():
        for tag, day in (("quarter end", r.fm), ("day 180", r.first + pd.Timedelta(days=180))):
            i = int(cal.searchsorted(day))
            if i < len(cal):
                rows.append((tag, cal[i].year, dv[r.label].iat[i - 1], s[r.label].iat[i - 1], p.price[r.label].iat[i - 1]))
    t = pd.DataFrame(rows, columns=["when", "year", "dv", "spread", "price"]).dropna()
    t["band"] = pd.cut(t.dv / 1e6, [0, 1, 5, 20, 1e6], labels=["under 1m", "1 to 5m", "5 to 20m", "over 20m"])
    print(t.groupby(["when", "band"], observed=True).agg(cases=("dv", "size"), spread_median=("spread", "median"), spread_mean=("spread", "mean")).round(4).to_string())


def seasons3(x, first):
    lx = np.log1p(x)
    rows = []
    for y in range(first, 2021):
        for ms in ((2, 3, 4), (5, 6, 7), (8, 9, 10)):
            v = lx[(lx.index.year == y) & (lx.index.month.isin(ms))]
            rows.append((y, np.expm1(v["a"].sum()) - np.expm1(v["b"].sum())))
    d = pd.DataFrame(rows, columns=["y", "x"])
    c = d.x - d.groupby("y").x.transform("mean")
    return sqrt((c**2).sum() / (len(d) * 2 / 3)), 2021 - first + 1


if __name__ == "__main__":
    main()

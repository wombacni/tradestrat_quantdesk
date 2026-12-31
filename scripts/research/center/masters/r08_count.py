# ruff: noqa
"""masters-r08: counts for the judge of 2022 to 2026, size of the closing auction, bills and chances. No return is computed:
prices are read only for the entry rules of the list (from 5 dollars, traded money), 8-K times and auction sizes are counted.
Errors come from the saved rows (lead / t) and are carried to five years with the root of the time."""
from __future__ import annotations
import glob, os
from math import sqrt
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

S = Path(os.environ["QUANTDESK_STORE"]) / "ext"
N = NormalDist()


def results():
    m = pd.read_parquet(S / "us_smid_universe/clean/membership.parquet", columns=["index", "cik", "date"]).dropna()
    m["cik"] = m.cik.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(10)
    m = m[m["index"].astype(str).str.contains("400|600")]
    who = m.assign(y=pd.to_datetime(m.date).dt.year).groupby("y").cik.agg(set)
    o = []
    for p in sorted(glob.glob(str(S / "sec_fundamentals/raw/ZipLime__sec-8k-events/data/items/*.parquet"))):
        for b in pq.ParquetFile(p).iter_batches(50000, columns=["cik", "item_code", "is_amendment", "accepted_at"], use_threads=False):
            x = b.to_pandas(); x = x[x.item_code.astype(str).str.contains("2.02", regex=False) & ~x.is_amendment.astype(bool)]
            o.append(x[["cik", "accepted_at"]])
    x = pd.concat(o); x["cik"] = x.cik.astype(str).str.zfill(10)
    t = pd.to_datetime(x.accepted_at, utc=True).dt.tz_convert("America/New_York"); x["y"], x["d"], x["h"] = t.dt.year, t.dt.date, t.dt.hour + t.dt.minute / 60
    x = x[(x.h >= 16) | (x.h < 9.5)].drop_duplicates(["cik", "d"])
    print("Results (8-K item 2.02, evening or before the open) of S&P 400 and 600 companies, by year: reports, days")
    for y in range(2017, 2027):
        w = who.get(y, who.iloc[-1]); z = x[(x.y == y) & x.cik.isin(w)]
        print(f"  {y}: {len(z):6d} {z.d.nunique():4d}" + ("   members of the last quarter on file" if y not in who.index else ""))


def shares():
    p = pd.read_parquet(S / "us_panel/price.parquet"); v = pd.read_parquet(S / "us_panel/volume.parquet")
    money = (p * v).rolling(63, min_periods=40).median()
    ok = (p >= 5) & (money >= 3e6)
    n = ok.sum(axis=1)
    print("Shares of us_panel from 5 dollars and 3 million dollars a day, middle day of the year; sessions")
    for y, g in n.groupby(n.index.year):
        if y >= 2017:
            print(f"  {y}: {int(g.median()):5d} {len(g):4d}")
    c = pd.read_parquet(S / "alpaca_minutes/coverage.parquet"); c["last"] = pd.to_datetime(c["last"]); c["first"] = pd.to_datetime(c["first"])
    for g, z in c.groupby("group"):
        print(f"  minute bars, group {g}: {len(z)} series, alive in 2022 {int(((z['first'] < '2022-12-31') & (z['last'] >= '2022-01-03')).sum())}, reaching December 2026 {int((z['last'] >= '2026-12-01').sum())}")


def auctions():
    o = []
    for p in glob.glob(str(S / "alpaca_auctions/raw/*.parquet")):
        x = pd.read_parquet(p, columns=["label", "date", "side", "p", "s", "c"]); x = x[x.c == "6"]
        x["usd"] = x.p * x.s; o.append(x.groupby(["label", "date"]).usd.max().reset_index())
    a = pd.concat(o); a["date"] = pd.to_datetime(a.date)
    m = pd.read_parquet(S / "us_smid_universe/clean/membership.parquet", columns=["index", "label", "date"]); m["y"] = pd.to_datetime(m.date).dt.year
    print("Closing auction in dollars, 2017 to 2021: tenth from below, middle; 2,500 dollars in 10,000 of it (middle)")
    for k in ("400", "600"):
        w = set(m[m["index"].astype(str).str.contains(k)].label); z = a[a.label.isin(w)].usd
        print(f"  S&P {k}: {z.quantile(.1):12,.0f} {z.median():12,.0f}   {2500 / z.median() * 1e4:.1f}")


def bills():
    print("Cost of a case there and back, both fills in an auction, bp (commission 0.35 cents a share, at least 0.35 dollars an order, share of 30 dollars, SEC and FINRA fee 0.4)")
    for usd in (1000, 2500, 5000, 10000):
        print(f"  {usd:6d} dollars: broker with commission {2 * max(.35, .0035 * usd / 30) / usd * 1e4 + .4:4.1f}; without 0.4; the desk's floor for auctions 7")
    print("Chance in 100 to see a lead in five years (one-sided, 5 in 100), error carried from the saved row")
    print(f"  {'row':46s} {'lead':>6s} {'error':>6s} {'5 years':>8s} {'full':>5s} {'half':>5s}  need for 80 at half (years)")
    for nm, lead, t, yrs in (("NC08 A peers of a reporter, three sessions", 13.4, 2.3, 4.92), ("year_ago_next5 losers, first period", 18.7, 3.93, 2.74),
                             ("year_ago_next5 losers, second period", 17.17, 1.64, 1.5), ("year_ago_next5 winners sold, first period", 24.2, 5.05, 2.74),
                             ("V_air_above ten sessions", 45.75, 2.05, 5), ("V_break sold ten sessions", 53.84, 2.72, 5), ("IN01 A 18 funds, against all days", 10.9, 3.23, 5.9),
                             ("IN01 A alpha a year at 2 bp, points", 5.64, 1.31, 5.9), ("NC09 C winners that open lower, sold", 54.9, 2.8, 4.92), ("ev12 C repeat winners at results", 30.2, 2.17, 6)):
        se = lead / t; s5 = se * sqrt(yrs / 5); pw = lambda x: 100 * (1 - N.cdf(1.645 - x / s5)); need = ((1.645 + .8416) * s5 / (lead / 2)) ** 2 * 5
        print(f"  {nm:46s} {lead:6.1f} {se:6.1f} {s5:8.1f} {pw(lead):5.0f} {pw(lead / 2):5.0f}  {need:5.0f}")


def first_look():
    """Shares and sessions of the span proposed for the first look (Sharadar panel, price and traded money only) and its chances."""
    print("Sharadar panel, shares from 5 dollars and 3 million dollars a day (median of 63 sessions), middle day; sessions")
    x = pd.concat(pd.read_parquet(S / f"sharadar/panel/days/{y}.parquet", columns=["date", "sec", "price", "usd", "primary"]) for y in range(2011, 2017))
    x = x[x.primary.astype(bool)]; u = x.pivot_table(index="date", columns="sec", values="usd", aggfunc="last"); p = x.pivot_table(index="date", columns="sec", values="price", aggfunc="last")
    n = ((p >= 5) & (u.rolling(63, min_periods=40).median() >= 3e6)).sum(axis=1); n.index = pd.to_datetime(n.index); n = n[(n.index >= "2012-01-01") & (n.index < "2016-04-01")]
    for y, g in n.groupby(n.index.year):
        print(f"  {y}: {int(g.median()):5d} {len(g):4d}")
    # variance of the mean times years, both periods weighted by their length
    v = (4.76 ** 2 * 2.74 * 2.74 + 10.47 ** 2 * 1.5 * 1.5) / 4.24
    print("Losers of the same week a year ago: error of the mean carried from both saved periods, bp; chance in 100 at 18, 9 and 5 bp (one-sided, 5 in 100)")
    for nm, yrs in (("2012 to March 2016", 4.25), ("July 2020 to 2021", 1.5), ("both", 5.75), ("2022 to 2026", 5.0)):
        s = sqrt(v / yrs); print(f"  {nm:20s} {s:4.1f}   " + " ".join(f"{100 * (1 - N.cdf(1.645 - x / s)):4.0f}" for x in (18, 9, 5)))


if __name__ == "__main__":
    results(); shares(); auctions(); bills(); first_look()

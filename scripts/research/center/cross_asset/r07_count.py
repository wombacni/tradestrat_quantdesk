# ruff: noqa: E501
"""Arrivals at a won exchange with a Binance perpetual at least 30 days old: counts by year. No price is read.

An arrival is the first won notice of a coin at Upbit or at Bithumb. Two notices about one coin within
seven days are one case. Needs web3coverage.csv of r07_sources.py in the scratch folder. "First won market" keeps only the first of the two exchanges.
"""

import pickle
import sys

import pandas as pd
from bithumb_dates import OUT, STORE, firsts, perps, state, upbit_first

SCRATCH = sys.argv[1]
d = pd.read_parquet(OUT / "dates.parquet")
perp = perps()

# Bithumb: the function of round 1. Upbit: first won notice, or the first won bar where no notice is listed.
b = firsts(d)[["coin", "day"]].assign(venue="bithumb")
u = d[(d.venue == "upbit") & d.kind.isin(["listing", "trading-start", "pair-added"])]
# from the end of November 2026 Upbit's titles often name no market; such a coin counts only if web3coverage has it as won
w = pd.read_csv(SCRATCH + "/web3coverage.csv")
w = set(w[w.exchange.str.lower() == "upbit"].symbol)
silent = u["quote"].eq("") & (u.first_day_utc >= "2026-06-16") & ~u.coin.isin(w)
print("Upbit, no market named and not confirmed as won, left out:", sorted(u[silent].coin.unique()))
u = u[(u["quote"].str.contains("KRW") | u["quote"].eq("")) & ~silent]
u = u.assign(day=pd.to_datetime(u.first_day_utc)).sort_values("day").drop_duplicates("coin")
bars, _ = upbit_first()
# traded in won since before the file begins (January 2021): a later notice about such a coin is no arrival (ETH)
known = {f.stem for f in (STORE / "upbit_daily_full").glob("*.parquet")} - set(bars)
print("Upbit, old coins with a later notice, left out:", sorted(set(u.coin) & known))
u = u[~u.coin.isin(known)]
first_bar = pd.Series(bars, name="bar") - pd.Timedelta(days=1)  # bars are labelled by the end of their day
both = u.set_index("coin").day.to_frame().join(first_bar, how="outer")
gap = (both.bar - both.day).dt.days.dropna()
print("Upbit, first won bar less notice, days:", gap.value_counts().sort_index().to_dict())
# a coin with a bar long before its notice is not new; a notice for another market of the coin is no arrival
day = both.day.fillna(both.bar)
day = day.where(~(both.bar < both.day - pd.Timedelta(days=3)), both.bar)
u = pd.DataFrame({"coin": day.index, "day": day.values, "venue": "upbit"})

a = pd.concat([b, u], ignore_index=True)
a = a[a.day >= "2020-01-01"].sort_values(["day", "venue"]).reset_index(drop=True)
st = [state(r.coin, r.day, perp) for r in a.itertuples()]
a["state"], a["perp"], a["age"] = zip(*st, strict=True)
a["year"] = a.day.dt.year
old = a[a.state == "old"].copy()
print("\narrivals, perpetual at least 30 days old\n", pd.crosstab(old.year, old.venue).to_string())

prev = old.groupby("coin").day.shift()
sep = old[~((old.day - prev).dt.days <= 7)]
one = old.drop_duplicates("coin")
for name, x in [("separate cases (one coin within 7 days once)", sep), ("first won market anywhere", one)]:
    t = x.groupby("year").agg(cases=("coin", "size"), days=("day", "nunique"))
    t["weeks"] = x.groupby("year").day.agg(lambda s: s.dt.to_period("W").nunique())
    print("\n", name, "\n", t.to_string())
    y = x[x.year == 2026]
    print("2026: to 15 June", int((y.day <= "2026-06-15").sum()), "after", int((y.day > "2026-06-15").sum()))

# how many positions would be open at once: a case is held about three days from the second to the fourth day
for year in (2025, 2026):
    x = sep[sep.year == year]
    span = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    n = pd.Series([((x.day < s) & (x.day >= s - pd.Timedelta(days=3))).sum() for s in span])
    print(year, "open at once: mean", round(n.mean(), 2), "most", n.max(), "days above 5:", int((n > 5).sum()))
print("last day of the list", d.first_day_utc.max())
with open(SCRATCH + "/cases.pkl", "wb") as f:
    pickle.dump(sep, f)

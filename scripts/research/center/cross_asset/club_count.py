# ruff: noqa: E501
"""Club coins: is the kick-off time read right, how many matches can be traded, at what cost, and what could be seen.

    QUANTDESK_STORE=... python club_count.py <matches.csv of club_matches.py>

Binance spot, 5-minute bars to 31 Dec 2024; later files are not opened. No mean return is printed: the scatter of the 48 hours
before a match is centred within each year.
"""

import os
import re
import sys
import zipfile
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(os.environ["QUANTDESK_STORE"], "ext/crypto_archive/raw/data/spot/monthly/klines")
END = pd.Timestamp("2024-12-31 23:59")


def bars(coin):
    out = []
    for f in sorted((BASE / f"{coin}USDT" / "5m").glob("*.zip")):
        if re.search(r"-5m-(\d{4})-", f.name)[1] <= "2024":
            with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as h:
                out.append(pd.read_csv(h, header=None, usecols=[0, 4, 5, 7, 9, 10]))
    x = pd.concat(out)
    x.index = pd.to_datetime(x[0], unit="ms")
    x = x[~x.index.duplicated()].sort_index()
    return x.rename(columns={4: "close", 5: "vol", 7: "usd", 9: "buy", 10: "buy_usd"}).drop(columns=0)


def chance(effect, se):
    return round(50 * (1 + erf((effect / se - 1.645) / sqrt(2))))


m = pd.read_csv(sys.argv[1], parse_dates=["utc", "day"])
m["utc"] = m.utc.dt.tz_localize(None)
m = m[(m.utc <= END) & ~m.off]
data = {c: bars(c) for c in sorted(m.coin.unique())}
cases, cost = [], []

print("== 1. Trading volume around the kick-off as read, against the same hour on days without a match (median of the ratio); the hour with the most")
for (coin, sort), g in m[m.clock.notna()].groupby(["coin", m.sort.where(m.sort == "europe", "home country")]):
    x = data[coin]
    hour = x.usd.resample("h").sum()
    free = ~hour.index.normalize().isin(set(m[m.coin == coin].utc.dt.normalize()))
    usual = hour[free].groupby(hour[free].index.hour).rolling("28D", closed="left").median().droplevel(0).sort_index()
    r = {}
    for k in range(-6, 7):
        t = (g.utc + pd.Timedelta(hours=k)).dt.floor("h")
        u = hour.reindex(t).to_numpy() / usual.reindex(t - pd.Timedelta(days=0), method=None).fillna(usual.reindex(t, method="ffill")).to_numpy()
        r[k] = np.nanmedian(u)
    best = max(r, key=r.get)
    print(f"{coin:6s} {sort:12s} matches {len(g):3d} busiest hour {best:+d} | " + " ".join(f"{k:+d}:{v:.1f}" for k, v in r.items()))

for coin, x in data.items():
    sell, sell_usd = x.vol - x.buy, x.usd - x.buy_usd
    both = (x.buy > 0) & (sell > 0)
    half = ((x.buy_usd / x.buy) / (sell_usd / sell) - 1)[both] / 2 * 1e4
    day = x.usd.resample("D").sum()
    for y, h in half.groupby(half.index.year):
        cost.append({"coin": coin, "year": y, "half": h.mean(), "usd": day[day.index.year == y].median()})
    for r in m[m.coin == coin].itertuples():
        a, b = r.utc - pd.Timedelta(hours=48), r.utc
        if a < x.index[0] + pd.Timedelta(days=7) or b > x.index[-1]:
            continue
        p = x.close.asof(pd.DatetimeIndex([a - pd.Timedelta(minutes=5), b - pd.Timedelta(minutes=5)]))
        n = x.loc[a:b, "usd"]
        cases.append({"coin": coin, "utc": r.utc, "sort": r.sort, "clock": r.clock, "x": np.log(p.iloc[1] / p.iloc[0]), "in": n.iloc[:12].sum(), "out": n.iloc[-12:].sum()})
e = pd.DataFrame(cases)
print("\n== 2. Matches with a tradable coin (first bar at least 9 days earlier)", len(e), "| without a clock", int(e.clock.isna().sum()), "| at least 100,000 dollars traded in the day before kick-off's last hour x 24:", int((e.out * 24 >= 1e5).sum()))
print(e.groupby(["coin", e.utc.dt.year]).size().unstack(fill_value=0).to_string())
print("by year", e.groupby(e.utc.dt.year).size().to_dict(), "Europe's cups", e[e.sort == "europe"].groupby(e.utc.dt.year).size().to_dict())
print("traded in the hour of entry and of exit, dollars, median", round(e["in"].median()), round(e["out"].median()), "lowest tenth", round(e["in"].quantile(0.1)), round(e["out"].quantile(0.1)))
c = pd.DataFrame(cost)
print("\n== 3. Half-spread paid, basis points (mean of 5-minute bars: what buyers paid over what sellers got, halved)")
print(c.pivot(index="coin", columns="year", values="half").round(1).to_string())
print("dollars a day, median, thousands")
print((c.pivot(index="coin", columns="year", values="usd") / 1e3).round().to_string())

print("\n== 4. Scatter of the 48 hours before kick-off, centred within the year")
btc = bars("CHZ").close
grid = pd.DataFrame({k: v.close.resample("h").last().ffill(limit=6) for k, v in data.items()})
lg = np.log(grid)
two = lg - lg.shift(48)
near = pd.DataFrame(False, grid.index, grid.columns)
for r in m.itertuples():
    near.loc[r.utc - pd.Timedelta(hours=48) : r.utc + pd.Timedelta(hours=24), r.coin] = True
rest = two.where(~near).mean(axis=1)
e["against the other clubs"] = e.x - rest.reindex(e.utc.dt.floor("h")).to_numpy()
e["week"] = e.utc.dt.strftime("%G-%V")
e = e.rename(columns={"x": "alone"})
per = e.groupby("coin").utc.size() / 1
half = c.groupby("coin").half.mean()
trip = 2 * (10 + e.coin.map(half))
print("cost of a round trip, 10 bp fee a side and the half-spread of the coin: mean", round(trip.mean()), "bp")
for col in ("alone", "against the other clubs"):
    z = e.dropna(subset=[col])
    d = z[col] - z.groupby(z.utc.dt.year)[col].transform("mean")
    for nm, s in (("all", z.index == z.index), ("Europe's cups", (z.sort == "europe").to_numpy())):
        q = d[s]
        k = q.groupby(z.week[s]).sum()
        se = sqrt((k**2).sum()) / len(q) * 100
        print(f"{col:24s} {nm:14s} cases {len(q):4d} in {len(k):3d} weeks | scatter {q.std() * 100:4.1f}% | error {se:.2f}% | seen in 80 of 100: {2.487 * se:.2f}% | chance at 0.3% {chance(0.3, se)}, 0.5% {chance(0.5, se)}, 1.0% {chance(1.0, se)}, 1.5% {chance(1.5, se)}")

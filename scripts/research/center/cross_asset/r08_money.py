# ruff: noqa: E501, B023, B905
"""cross_asset-r08: chances and accounts of the ban and the tax sales at sizes taken from sources or arithmetic; pay days after 2021 by name only; recheck of pay-day volume from a second vendor."""
import glob
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

STORE = "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext/"
SCR = sys.argv[1]
rng = np.random.default_rng(20261231)


def account(day, x, n, nets, years):
    d = pd.DataFrame({"d": day, "x": x}).sort_values("d", kind="stable").groupby("d").head(n)
    r = (d.x - d.x.mean()).clip(-0.9, 0.9)
    s, c = (r / n).groupby(d.d).sum().to_numpy(), (d.groupby("d").size() / n).to_numpy()
    for net in nets:
        dd = []
        for _ in range(2000):
            a = np.r_[0, np.cumsum(s * rng.choice([-1, 1], len(s)) + c * net / 1e4)]
            dd.append((np.maximum.accumulate(a) - a).max())
        print(f"   {n} places, {len(d) / years:.0f} cases a year, net {net} bp: {len(d) / years / n * net / 100:.1f}% a year, largest loss middle {np.median(dd) * 100:.0f}%, one in ten {np.quantile(dd, 0.9) * 100:.0f}%")


def chance(net, se):
    return round(100 * norm.cdf(net / se - 1.645))


b = pd.read_parquet(SCR + "/ban.parquet")
b = b[b.trig & ((b.day < "2020-02-20") | (b.day > "2020-04-30"))].sort_values(["day", "m0"])
print("ban, bought two minutes after the trigger, sold at the close; error 14.0 bp, cost taken as 20")
for s in (35, 17.5):
    print("  size", s, "chance after cost", chance(s - 20, 14.0), "before", chance(s, 14.0))
account(b.day, b.toclose, 5, (15, -2.5), 4.8)
v = pd.read_parquet(SCR + "/cases_expected.parquet")
v = v[v.date >= "2016-01-01"]
print("tax sales, short from the close before to the close of the expected day; error 4.3 bp, cost taken as 8")
for s in (17, 8.5):
    print("  size", s, "chance after cost", chance(s - 8, 4.3), "before", chance(s, 4.3))
account(v.date, v.x1, 5, (9, 0.5), 6)

li = pd.read_parquet(STORE + "sharadar/panel/lines.parquet")
com = set(li[li.common & ~li.blank_cheque & ~li.unit].symbol)
ca = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(STORE + "alpaca_daily/actions/*.parquet"))])
ca = ca[(ca["type"] == "cash_dividends") & ca.payable_date.notna()].copy()
ca["pay"], ca["ex"] = pd.to_datetime(ca.payable_date), pd.to_datetime(ca.ex_date)
c = ca[ca.symbol.isin(com) & (ca.ex < ca.pay)].drop_duplicates(["symbol", "pay"])
print("pay days of common shares, no price filter:", c.groupby(c.pay.dt.year).size().to_dict(), "| days from ex to pay, median", (c.pay - c.ex).dt.days.median())

# second vendor: volume of the pay day over the mean of the day before and the second day after
f = glob.glob(STORE + "alpaca_minutes/bars/*")
names = {x.split("/")[-1] for x in f}
z = c[(c.pay >= "2020-01-01") & (c.pay <= "2021-12-31") & c.symbol.isin(names)].copy()
hi, lo = [], []
for s, g in z.groupby("symbol"):
    try:
        d = pd.concat([pd.read_parquet(f"{STORE}alpaca_minutes/bars/{s}/{y}.parquet", columns=["ts", "close", "volume"]) for y in (2020, 2021)])
    except FileNotFoundError:
        continue
    k = d.ts.dt.normalize()
    vol, cl = d.groupby(k).volume.sum(), d.groupby(k).close.last()
    for r in g.itertuples():
        i = vol.index.searchsorted(r.pay)
        if 0 < i < len(vol) - 2 and vol.index[i] == r.pay:
            y = float(r.rate) / cl.iloc[i - 1]
            (hi if y >= 0.0107 else lo).append(2 * vol.iloc[i] / (vol.iloc[i - 1] + vol.iloc[i + 2]))
print(f"second vendor, S&P 1500 names: yield from 1.07% {len(hi)} cases, extra {np.median(hi):.3f}; below {len(lo)}, extra {np.median(lo):.3f}")

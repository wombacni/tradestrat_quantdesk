"""Lead's own recount of the Bithumb cases, from the date table and file names only. No price.

The age of a perpetual comes from the month of its first daily file (first of that month), so a
perpetual is taken as old enough only if that month ended 30 days before; the borderline is shown.
"""

import os
import re
from statistics import NormalDist

import pandas as pd

S = os.environ["QUANTDESK_STORE"] + "/ext/"
SAME = {"RENDER": "RNDR", "POL": "MATIC", "S": "FTM", "KAIA": "KLAY"}
SAME |= {"BEAM": "BEAMX", "RON": "RONIN"}

months = {}
for _, _, names in os.walk(S + "crypto_archive/raw/data/futures/um"):
    for n in names:
        m = re.match(r"([A-Z0-9]+)USDT-1d-(\d{4}-\d{2})", n)
        if m:
            months.setdefault(m[1], set()).add(m[2])

d = pd.read_parquet(S + "ca_listing_dates/dates.parquet")
d["day"] = pd.to_datetime(d.first_day_utc)
new = d[d.kind.isin(["listing", "pair-added", "trading-start"])]
won = new["quote"].str.contains("KRW") | (new["quote"].eq("") & ~new.title.str.contains("BTC 마켓"))
b = new[won & new.venue.eq("bithumb") & ~(new.coin.eq("ACE") & (new.day >= "2026-12-01"))]
b = b.sort_values("day").drop_duplicates("coin")
b = b[b.day >= "2020-01-01"]
up = new[won & new.venue.eq("upbit")].groupby("coin").day.min().to_dict()


def age(coin, day):
    names = [k for k in (coin, SAME.get(coin), "1000" + coin, "1000000" + coin) if k in months]
    if not names:
        return None
    a = min(months[names[0]])
    alive = max(x for x in months[names[0]])
    if alive < day.strftime("%Y-%m"):
        return None
    return (day - pd.Timestamp(a + "-01")).days


b["age"] = [age(c, x) for c, x in zip(b.coin, b.day, strict=True)]
sure, edge = b[b.age >= 61], b[(b.age >= 30) & (b.age < 61)]
print("sure", len(sure), "borderline", len(edge))
for t in (sure, edge):
    print(t.groupby(t.day.dt.year).size().to_dict())
wk = [c in up and abs((up[c] - x).days) <= 7 for c, x in zip(sure.coin, sure.day, strict=True)]
print("sure without Upbit's own notice in the same week", len(sure) - sum(wk))

# power: scatter of one trade 15% (from the source's average win, average loss and share of wins)
n = NormalDist()
for label, k in [
    ("99 cases, 89 days", 89),
    ("117 cases, 103 days", 103),
    ("2025-26 without Upbit, 64 cases", 58),
    ("to 2024, 35 cases", 31),
]:
    for share in (1.0, 0.9):
        se = 15 / (k * share) ** 0.5
        p = [round(100 * (1 - n.cdf(1.645 - e / se))) for e in (2.8, 1.4)]
        print(f"{label:34s} entered {share:.0%} se {se:.2f} visible {2.49 * se:.1f} power {p}")
print("trades needed for 80% at 2.8 and 1.4:", [round((2.49 * 15 / e) ** 2) for e in (2.8, 1.4)])

# ruff: noqa: E501, B023, B905
"""cross_asset-r08: payments after a perpetual is switched to hourly funding (funding rows only), and extra volume by size on tax-sale days."""
import sys
import zipfile
from pathlib import Path

import pandas as pd

STORE = "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext/"
RAW = Path(STORE + "crypto_archive/raw/data/futures/um/monthly/fundingRate")
parts = []
for d in sorted(RAW.iterdir()):
    if "SETTLED" in d.name:
        continue
    for z in sorted(d.glob("*.zip")):
        with zipfile.ZipFile(z) as h:
            t = pd.read_csv(h.open(h.namelist()[0]))
        t.columns = ["ms", "hours", "rate"]
        parts.append(t.assign(symbol=d.name))
t = pd.concat(parts)
t["at"] = pd.to_datetime(t.ms, unit="ms").dt.round("1h")
t = t[t["at"] >= "2025-01-01"].sort_values(["symbol", "at"]).drop_duplicates(["symbol", "at"])
rows = []
for s, g in t.groupby("symbol"):
    g = g.reset_index(drop=True)
    gap = g["at"].diff().dt.total_seconds() / 3600
    for i in g.index[(gap == 1) & gap.shift(1).isin([4, 8])]:
        a = g["at"][i]
        w = lambda h: g[(g["at"] >= a) & (g["at"] < a + pd.Timedelta(hours=h))].rate  # noqa: E731,B023
        rows.append((s, a, g.rate[i - 1], w(8).sum(), w(24).sum(), g.rate[i]))
z = pd.DataFrame(rows, columns=["s", "at", "before", "h8", "h24", "first"])
z.to_parquet(sys.argv[1] + "/hourly.parquet")
for y, g in z.groupby(z["at"].dt.year):
    print(y, len(g), "cases; months", g["at"].dt.month.value_counts().sort_index().to_dict())
    print((g[["before", "first", "h8", "h24"]] * 100).quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(2).to_string())
r = pd.read_parquet(sys.argv[1] + "/cases_sale.parquet")
r = r[r.date >= "2016-01-01"]
r["extra"] = 2 * r["v0"] / (r["v-1"] + r["v2"])
r["size"] = pd.cut(r.adv / 1e6, [5, 10, 25, 100, 1e6])
print(r.groupby("size", observed=True).extra.agg(["size", "median", lambda x: (x > 1.5).mean()]).round(3).to_string())

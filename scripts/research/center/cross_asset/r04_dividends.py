# ruff: noqa: E501
"""Round cross_asset-r04, preferred shares, to 31 Dec 2018: are the dividends whole? A series whose dividends are
missing on file seems to lose 6% a year against its sisters, and a rule that buys the cheapest would buy the hole.
Statistics only.

    python r04_dividends.py <scratch folder>
"""
import os
import sys
from pathlib import Path

import pandas as pd
from r04_preferreds import DESIGN, load, whole

t, by = load(Path(sys.argv[1]), clean=False)
t = t[t.kind == "pfd"]
a = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean/actions.parquet")
a = a[(a.action == "dividend") & a.ticker.isin(t.ticker)].copy()
a["date"] = pd.to_datetime(a.date)
paid = a.groupby(["ticker", a.date.dt.year]).value.agg(["size", "sum"])
rows = []
for r in t.itertuples():
    x = by.get(r.ticker)
    if x is None:
        continue
    x = x[x.index <= DESIGN]
    for y, g in x[x.index >= "2015-01-01"].groupby(lambda d: d.year):
        if len(g) < 245 or not 10 <= g.closeunadj.median() <= 35 or (g.close * g.volume).median() < 1e5:
            continue
        n, s = paid.loc[(r.ticker, y)] if (r.ticker, y) in paid.index else (0, 0.0)
        rows.append({"cik": r.cik, "t": r.ticker, "y": y, "n": n, "yield": s / g.closeunadj.median()})
z = pd.DataFrame(rows)
print("whole years of usable series:", len(z), "| by number of dividends on file:", z.n.astype(int).value_counts().sort_index().to_dict())
print("yield of the year, deciles %:", (100 * z["yield"].quantile([.05, .1, .25, .5, .75, .9, .95])).round(1).tolist())
g = z.groupby(["cik", "y"]).n.agg(["min", "max", "size"])
g = g[g["size"] >= 2]
print("issuer-years with two or more:", len(g), "| none paid on any:", int((g["max"] == 0).sum()), "| one series without any while a sister has some:", int(((g["min"] == 0) & (g["max"] > 0)).sum()),
      "| numbers differ by two or more:", int((g["max"] - g["min"] >= 2).sum()))

# does the price fall on the day the file names? raw move around the dates, in shares of the dividend
import numpy as np  # noqa: E402

by = whole(by)
hits = {k: [] for k in (-2, -1, 0, 1, 2)}
for n, g in a[(a.date >= "2015-01-01") & (a.date <= DESIGN)].groupby("ticker"):
    if n not in by:
        continue
    c = by[n].closeunadj
    r = c.diff()
    at = np.searchsorted(c.index.to_numpy(), g.date.to_numpy())
    for i, v in zip(at, g.value, strict=True):
        if 3 <= i < len(c) - 3 and v > 0.2 and c.iloc[i] < 35:
            for k in hits:
                hits[k].append(-r.iloc[i + k] / v)
print("fall of the price in shares of the dividend, two days before the file's date to two after, middle:", {k: round(float(np.median(v)), 2) for k, v in hits.items()}, "cases", len(hits[0]))
print("cases in which the day before fell by more than half of it and the day itself by less than a quarter:", round(float(np.mean((np.array(hits[-1]) > .5) & (np.array(hits[0]) < .25))), 3))

by_all = load(Path(sys.argv[1]), clean=False)[1]
gone = t.set_index("ticker").isdelisted.eq("Y")
k = []
for n, x in by_all.items():
    if n not in gone.index:
        continue
    for y, g in x[x.index >= "2015-01-01"].groupby(lambda d: d.year):
        if len(g) >= 120 and 10 <= g.closeunadj.median() <= 35 and (g.close * g.volume).median() >= 1e5:
            k.append({"y": y, "gone": bool(gone[n]), "none": (n, y) not in paid.index, "cik": t.set_index("ticker").cik[n]})
k = pd.DataFrame(k)
print("\nshare of series-years without any dividend on file, still listed today against ended since, by year")
print(k.groupby(["y", "gone"]).none.agg(["size", "mean"]).unstack().round(2).to_string())
w = k[~k.none].groupby(["y", "cik"]).size()
print("issuers with two or more series that pay on file:", w[w >= 2].groupby("y").size().to_dict(), "their series", w[w >= 2].groupby("y").sum().to_dict())

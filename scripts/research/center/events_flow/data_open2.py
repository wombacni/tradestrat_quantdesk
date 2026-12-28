# ruff: noqa  (exploratory research code)
"""Task 1, part 2: a second source for the open (the daily store, another vendor) and the delayed opening print. To 2021-12-31."""
import os

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from quantdesk import minute_store as ms
from data_open import END, OUT, STORE, limit, load, show, stats

d = load()
EX = pd.read_csv(OUT / "exchange.csv", index_col=0).iloc[:, 0]
d["ex"] = d.label.map(EX)
have = set(pq.ParquetFile(STORE / "daily_wide/open.parquet").schema_arrow.names)
cols = [c for c in d.label.unique() if c in have]
w = {}
for f in ("open", "close"):
    x = pd.read_parquet(STORE / f"daily_wide/{f}.parquet", columns=cols + ["date"], filters=[("date", "<=", END)])
    if "date" in x.columns:
        x = x.set_index("date")
    assert x.index.max() <= END
    w[f] = x
r = (w["open"] / w["close"]).stack().rename("oc").rename_axis(["date", "label"]).reset_index()
d = d.merge(r, on=["date", "label"], how="left")
# implied raw open of the second source: its open/close ratio (free of adjustment) times the raw close
d["s_open"] = d.oc * d.d_close
# only days on which the two sources agree on the close-to-close scale are compared (no other company, no split fault)
base = d[(d.date >= "2017-02-01") & (d.grp > 0) & ~d.early_close & d.s_open.notna()].copy()
print("member-days with a second open:", len(base), "of", int(((d.date >= "2017-02-01") & (d.grp > 0) & ~d.early_close).sum()))

c = ms.read_crosses(start="2018-05-01", end=END, adjusted=False, official_only=True)
c["label"] = c.ticker.replace({"MYL": "VTRS"})
x = base[base.ndx].merge(c[["date", "label", "open_cross"]], on=["date", "label"]).dropna(subset=["open_cross"])
rows = []
for n, col in (("second source", "s_open"), ("alpaca daily", "d_open")):
    rows.append(stats(x[col], x.open_cross, n + " all"))
    for k in (1, 2):
        g = x[x.gapok & (x.open_cross <= limit(x, k))]
        rows.append(stats(g[col], g.open_cross, f"{n} cross<=c-{k}ATR"))
show(rows, "second source against the Nasdaq cross", "t1_second_ndx.csv")

rows = []
for gn, sel in (("500 NYSE", (base.grp == 1) & (base.ex == "NYSE")), ("500 NASDAQ", (base.grp == 1) & (base.ex == "NASDAQ")),
                ("400/600 NYSE", (base.grp > 1) & (base.ex == "NYSE")), ("400/600 NASDAQ", (base.grp > 1) & (base.ex == "NASDAQ")),
                ("400/600 unknown", (base.grp > 1) & (base.ex == "unknown"))):
    y = base[sel]
    rows.append(stats(y.d_open, y.s_open, f"{gn} alpaca daily - second, all"))
    for k in (1, 2):
        for col, tag in (("d_open", "alpaca<=lim"), ("s_open", "second<=lim")):
            z = y[y.gapok & (y[col] <= limit(y, k))]
            rows.append(stats(z.d_open, z.s_open, f"{gn} alpaca daily - second, k={k} {tag}"))
show(rows, "alpaca daily open minus second-source open (bp)", "t1_second.csv")
rows = []
for gn, sel in (("500", base.grp == 1), ("400/600 NYSE", (base.grp > 1) & (base.ex == "NYSE")), ("400/600 NASDAQ", (base.grp > 1) & (base.ex == "NASDAQ")), ("400/600 all", base.grp > 1)):
    y = base[sel & base.gapok]
    for k in (.5, 1, 2, 3):
        a, b = y.d_open <= limit(y, k), y.s_open <= limit(y, k)
        rows.append({"set": gn, "k": k, "alpaca fills": int(a.sum()), "second fills": int(b.sum()), "alpaca yes second no": int((a & ~b).sum()),
                     "second yes alpaca no": int((b & ~a).sum())})
show(rows, "fill decision, alpaca daily open against second source", "t1_second_fills.csv")

# where the large print comes after the first bar ("late auction"): which price does each daily open follow
rows = []
for gn, sel in (("500 NYSE", (base.grp == 1) & (base.ex == "NYSE")), ("400/600 NYSE", (base.grp > 1) & (base.ex == "NYSE")),
                ("400/600 NASDAQ", (base.grp > 1) & (base.ex == "NASDAQ"))):
    y = base[sel & base.gapok]
    late = (y.big_m > y.f_m) & (y.big_volume >= 5 * y.f_volume) & (y.big_volume >= .01 * y.d_volume)
    for tag, z in (("late print", y[late]), ("print in first bar", y[y.big_m == y.f_m])):
        for k in (0, 1, 2):
            q = z if k == 0 else z[z.d_open <= limit(z, k)]
            rows.append(stats(q.d_open, q.big_vwap, f"{gn} {tag} k={k}: alpaca daily - big bar vwap"))
            rows.append(stats(q.s_open, q.big_vwap, f"{gn} {tag} k={k}: second - big bar vwap"))
    print(gn, "share of days with a late print %", round(late.mean() * 100, 2), "; k=1 fill days", round(late[y.d_open <= limit(y, 1)].mean() * 100, 2),
          "; k=2", round(late[y.d_open <= limit(y, 2)].mean() * 100, 2))
show(rows, "late large print", "t1_late.csv")

# candidate conservative fill rule, checked against the official Nasdaq cross: the daily open AND the large print's minute under the limit
y = d[d.ndx].merge(c[["date", "label", "open_cross"]], on=["date", "label"]).dropna(subset=["open_cross", "d_open"])
y = y[y.gapok].copy()
y["mx"] = np.maximum(y.d_open, y.big_vwap)
rows = []
for k in (.5, 1, 2):
    t, a = y.open_cross <= limit(y, k), y.d_open <= limit(y, k)
    b = a & (y.big_vwap <= limit(y, k))
    for n, sel, col in (("daily open alone", a, "d_open"), ("both, fill at the higher", b, "mx")):
        r = stats(y[sel][col], y[sel].open_cross, n)
        r.update({"k": k, "true fills": int(t.sum()), "false": int((sel & ~t).sum()), "missed": int((t & ~sel).sum())})
        rows.append(r)
show(rows, "conservative rule on NDX", "t1_rule.csv")

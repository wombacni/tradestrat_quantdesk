# ruff: noqa: E501
"""events_flow-r05: ceiling of the move against what could be seen, by size of the block and years, from the deposits of the judged days (r05_flows.py). Arithmetic; no later price.
Ceiling = 1.0 x daily swing x root(block / trade of the day at the Binance perpetual). Needed = four trades at 6.6 bp + width of a case 12.5% x what 50 in 100 over four years asks for."""
import numpy as np
import pandas as pd
from r05_flows import OUT

d = pd.read_parquet(OUT / "step2_judged.parquet")
o = d[d.kind == "one-way"].groupby(["day", "coin", "who"], as_index=False).agg(usd=("usd", "sum"), trade=("trade", "first"), bid=("bid", "first"), sd=("sd", "first"), ret=("ret", "first"))
o["part"] = o.usd / o.trade
o["ceil"] = o.sd * np.sqrt(o.part) * 100
D = d.day.nunique()
days = {"2021-24": D, "2023-24": d[d.day.dt.year >= 2023].day.nunique()}
print("cases a week n; ceiling middle and mean; the same with half sold before (x 0.29); needed for 50 in 100 over 4 years, and for a Sharpe ratio of 1.0; % a case")
for span, n in days.items():
    q = o if span == "2021-24" else o[o.day.dt.year >= 2023]
    for name, m in {"10% of trade or bids (headline)": (q.part >= .1) | (q.usd > q.bid), "10% of trade": q.part >= .1, "20% of trade": q.part >= .2, "5% of trade": q.part >= .05, "2% of trade": q.part >= .02, "1% of trade": q.part >= .01}.items():
        g = q[m]
        w = len(g) / n * 7
        if not len(g):
            continue
        u = 12.5 / np.sqrt(w * 52 / 1.105)
        print(f"{span} {name:32s} n {w:5.1f} | {g.ceil.median():.2f} {g.ceil.mean():.2f} | {.293 * g.ceil.median():.2f} {.293 * g.ceil.mean():.2f} | {.264 + .8225 * u:.2f} {.264 + u:.2f} | coins {g.coin.nunique()}, cases {len(g)}, days with none {n - g.day.nunique()}")
r = d[d.kind == "one-way"].groupby(["day", "coin"], as_index=False).agg(usd=("usd", "sum"), trade=("trade", "first"), med=("med", "first"), sd=("sd", "first"))
r["c"], r["y"] = r.sd * np.sqrt(r.usd / r.trade) * 100, r.usd / r.med
r["f"] = r.groupby("day").y.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
t = r[r.f == 4].groupby("day").c.mean().mean() - r[r.f == 0].groupby("day").c.mean().mean()
print(f"ranked, highest less lowest fifth, mean ceiling of a day's deposits: {t:.2f}, half sold {.293 * t:.2f}; needed 0.74 and 0.84 (a week)")

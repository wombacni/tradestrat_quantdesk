# ruff: noqa: E501, B023, B905
"""cross_asset-r08: days on which short sales at the bid are banned (fall of 10%). Counts and scrambled scatter; no signed mean."""
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

STORE = "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext/"
SCR = sys.argv[1]
rng = np.random.default_rng(20261231)


def scatter(z, c):
    w = z.dropna(subset=[c])
    sg = pd.Series(rng.choice([-1, 1], w.day.nunique()), index=np.sort(w.day.unique()))
    r = w[c].clip(-0.9, 0.9) * w.day.map(sg)
    se = np.sqrt((r.groupby(w.day).sum() ** 2).sum()) / len(r)
    return f"n {len(r)}, days {w.day.nunique()}, sd {r.std():.4f}, error of mean {se * 1e4:.1f} bp, 1st pct {r.quantile(0.01):.3f}"


def main():
    d = ds.dataset(STORE + "sharadar/clean/stocks.parquet")
    f = (ds.field("date") >= pc.scalar(pd.Timestamp("2010-12-01").date())) & (ds.field("date") <= pc.scalar(pd.Timestamp("2021-12-31").date()))
    p = d.to_table(columns=["ticker", "date", "low", "close", "volume", "closeunadj"], filter=f).to_pandas()
    tk = pd.read_parquet(STORE + "sharadar/clean/tickers.parquet")
    ok = tk[(tk.table == "stocks") & tk.category.str.contains("Common Stock")].ticker
    p = p[p.ticker.isin(ok)].sort_values(["ticker", "date"])
    p["day"] = pd.to_datetime(p.date)
    g = p.groupby("ticker")
    p["prev"], p["pu"] = g.close.shift(1), g.closeunadj.shift(1)
    p["usd"] = p.close * p.volume
    p["adv"] = g.usd.transform(lambda x: x.rolling(20, min_periods=15).mean().shift(1))
    p["fall"] = p.low / p.prev - 1
    p = p[(p.day >= "2011-03-01") & (p.pu >= 5) & (p.adv >= 5e6)]
    p["trig"] = p.fall <= -0.10
    p["near"] = (p.fall > -0.10) & (p.fall <= -0.09)
    y = p.day.dt.year
    print("shares from USD 5 and USD 5 million a day")
    print(pd.DataFrame({"trigger": p[p.trig].groupby(y).size(), "days": p[p.trig].groupby(y).day.nunique(), "ten busiest days": p[p.trig].groupby(y).day.agg(lambda x: x.value_counts().head(10).sum()), "near miss": p[p.near].groupby(y).size(), "adv_mn": (p[p.trig].groupby(y).adv.median() / 1e6).round(1)}).to_string())
    t = p[(p.trig | p.near) & (p.day >= "2017-01-01")][["ticker", "day", "prev", "close", "closeunadj", "trig", "adv"]]
    have = set(os.listdir(STORE + "alpaca_minutes/bars"))
    t = t[t.ticker.isin(have)]
    out = []
    for (k, yr), e in t.groupby(["ticker", t.day.dt.year]):
        fn = f"{STORE}alpaca_minutes/bars/{k}/{yr}.parquet"
        if not os.path.exists(fn):
            continue
        b = pd.read_parquet(fn, columns=["ts", "open", "low", "close"])
        b["day"] = b.ts.dt.normalize()
        m = b.ts.dt.hour * 60 + b.ts.dt.minute
        b = b[(m >= 570) & (m < 960)].assign(m=m)
        by = dict(tuple(b.groupby("day")))
        ds_ = sorted(by)
        for r in e.itertuples():
            i = by.get(r.day)
            if i is None:
                continue
            j = ds_.index(r.day)
            if j == 0:
                continue
            pc_ = by[ds_[j - 1]].close.iloc[-1]
            if abs(pc_ / (r.prev * r.closeunadj / r.close) - 1) > 0.02:
                continue
            lim = 0.9 if r.trig else 0.91
            h = i[i.low <= pc_ * lim]
            if h.empty:
                continue
            m0 = int(h.m.iloc[0])
            a = i[i.m >= m0 + 2]
            if a.empty:
                continue
            en = a.open.iloc[0]
            nx = by[ds_[j + 1]].close.iloc[-1] if j + 1 < len(ds_) else np.nan
            a30 = i[i.m >= m0 + 32]
            out.append((k, r.day, r.trig, m0, r.adv, i.close.iloc[-1] / en - 1, nx / en - 1, a30.open.iloc[0] / en - 1 if len(a30) else np.nan))
    z = pd.DataFrame(out, columns=["ticker", "day", "trig", "m0", "adv", "toclose", "tonext", "half"])
    z.to_parquet(SCR + "/ban.parquet")
    for name, w in (("trigger", z[z.trig]), ("near miss (9 to 10%)", z[~z.trig])):
        print(f"\n== {name}, with minute bars, 2017 to 2021: {len(w)} cases, {w.ticker.nunique()} shares; by year {w.groupby(w.day.dt.year).size().to_dict()}; adv median {w.adv.median() / 1e6:.0f}m")
        print("minute of the day (first 5, to 10:00, to 12:00, to 15:30, later):", np.histogram(w.m0, [570, 575, 600, 720, 930, 960])[0])
        for c in ("half", "toclose", "tonext"):
            print("  ", c, scatter(w, c), "| without 2020-02-20 to 2020-04-30:", scatter(w[(w.day < "2020-02-20") | (w.day > "2020-04-30")], c))


main()

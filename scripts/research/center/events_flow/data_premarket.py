# ruff: noqa  (exploratory research code)
"""Sections 8 and 9 of the note: what a program could see at 9:27, and how large the auctions are. Counts and sizes only, nothing
after the event. To 2021-12-31. Needs data_build.py and data_open.py (day.parquet, exchange.csv). Run with `build`, then `report`."""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms
from quantdesk.store import ticker_to_file

from data_counts_lib import END, LIM, OUT, STORE, cases_base, load, show


def one(label):
    d = STORE / "ext/alpaca_minutes/bars" / ticker_to_file(label)
    files = [d / f"{y}.parquet" for y in range(2017, 2022) if (d / f"{y}.parquet").exists()]
    if not files:
        return None
    b = pd.concat([pd.read_parquet(f, columns=["ts", "close", "volume", "vwap"], filters=[("ts", "<", LIM)]) for f in files], ignore_index=True)
    assert b.empty or b.ts.max() < LIM
    t = (b.ts.dt.hour * 60 + b.ts.dt.minute).to_numpy()
    b["date"] = b.ts.dt.normalize()
    b["usd"] = b.vwap.astype("float64") * b.volume
    # a bar stamped s holds the trades of minute s and has ended at s+1: up to 9:26 it has ended by 9:27
    early = t <= 9 * 60 + 26
    pre = b[early].copy()
    pre["end"] = t[early] + 1
    g = pre.sort_values("ts").groupby("date")
    r = pd.DataFrame({"pre_last": g.close.last(), "pre_end": g.end.last(), "pre_usd": g.usd.sum()})
    a = b[(t >= 960) & (t <= 964)]
    if len(a):
        r = r.join(a.groupby("date").usd.max().rename("close_usd"), how="outer")
    else:
        r["close_usd"] = np.nan
    r.index.name = "date"
    r["label"] = label
    return r.reset_index()


def build():
    labels = sorted(load().query("grp > 0 and date >= '2017-02-01'").label.unique())
    with ProcessPoolExecutor(4) as ex:
        out = [x for x in ex.map(one, labels, chunksize=4) if x is not None]
    r = pd.concat(out, ignore_index=True)
    assert r.date.max() <= END
    for c in ("pre_last", "pre_usd", "close_usd", "pre_end"):
        r[c] = r[c].astype("float32")
    r.to_parquet(OUT / "pre.parquet", compression="zstd", index=False)
    print("rows", len(r), "labels", r.label.nunique())


def report():
    d, x, days = cases_base()          # x: eligible after the exclusion steps, no results since the last close
    pre = pd.read_parquet(OUT / "pre.parquet")
    x = x.merge(pre, on=["date", "label"], how="left")
    ex = pd.read_csv(OUT / "exchange.csv", index_col=0).iloc[:, 0]
    c = ms.read_crosses(start="2018-05-01", end=END, adjusted=False, official_only=True)
    assert c.date.max() <= END
    c["label"] = c.ticker.replace({"MYL": "VTRS"})
    official = set(c.dropna(subset=["open_cross"]).label)
    x["ex"] = x.label.map(ex).fillna("unknown")
    x.loc[x.label.isin(official) & (x.grp == 1), "ex"] = "NASDAQ"
    nyears = len(days) / 252
    have = x.pre_last.notna()
    x["pre_gap"] = x.pre_last / x.prevc - 1
    G = {1: "500/NDX", 2: "400", 3: "600"}
    groups = ([("list", G[g], x.grp == g) for g in G] + [("all", "all", x.grp > 0)]
              + [("year", str(y), x.date.dt.year == y) for y in range(2017, 2022)]
              + [("exchange", e, x.ex == e) for e in ("NYSE", "NASDAQ", "unknown")])
    cases, orders = [], []
    for k in (.75, 1, 1.25, 1.5):
        marks = {}
        for side, sg in (("down", -1), ("up", 1)):
            lim = x.prevc * (1 + sg * k * x.atr_rel)
            lim = (np.floor(lim * 100 + 1e-6) if sg < 0 else np.ceil(lim * 100 - 1e-6)) / 100
            case = sg * (x.d_open - lim) >= 0
            seen = have & (sg * x.pre_gap >= .75 * k * x.atr_rel)
            both = case & x.big_vwap.notna() & (sg * (x.big_vwap - lim) >= 0)
            marks[side] = (case, seen, both)
        marks["both sides"] = tuple(marks["down"][i] | marks["up"][i] for i in range(3))
        for side, (case, seen, both) in marks.items():
            for kind, name, sel in groups:
                q = x[case & sel]
                mins = 9 * 60 + 27 - q.pre_end
                if side != "both sides":
                    cases.append({"k": k, "side": side, "by": kind, "set": name, "cases": len(q),
                                  "trade before 9:27 %": round(q.pre_last.notna().mean() * 100, 1),
                                  "last >= .75k ATR same way %": round(seen[case & sel].mean() * 100, 1),
                                  "min since last p50": mins.median(), "p90": mins.quantile(.9),
                                  "pre USD p50": round(q.pre_usd.median()), "p25": round(q.pre_usd.quantile(.25))})
                o = seen & sel
                per = x[o].groupby("date").size().reindex(days, fill_value=0)
                if kind == "year":
                    per = per[per.index.year == int(name)]
                orders.append({"k": k, "side": side, "by": kind, "set": name, "orders/yr": round(o.sum() / (len(per) / 252)),
                               "median/day": per.median(), "p90/day": per.quantile(.9), "max/day": per.max(),
                               "filled at k %": round(case[o].mean() * 100, 1), "filled, both rule %": round(both[o].mean() * 100, 1)})
    show(cases, "cases: what was visible at 9:27", "t8_cases.csv")
    show(orders, "orders sent on the pre-market price", "t8_orders.csv")

    # ---------------- section 9: auction sizes
    t = d.sort_values(["label", "date"])
    usd = t.d_close * t.d_volume
    turn = usd.groupby(t.label).transform(lambda s: s.rolling(20, min_periods=10).median().shift(1))
    x = x.merge(t.assign(turn=turn)[["date", "label", "turn"]], on=["date", "label"], how="left")
    cr = c.assign(cx_open=c.open_cross * c.open_size, cx_close=c.close_cross * c.close_size)[["date", "label", "cx_open", "cx_close"]]
    x = x.merge(cr, on=["date", "label"], how="left")
    nd = x.cx_open.notna() & (x.grp == 1)
    x["open_usd"] = x.big_vwap * x.big_volume
    rows = []

    def add(what, side, k, name, v):
        v = v.dropna()
        if not len(v):
            return
        q = v.quantile([.1, .25, .5])
        r = {"what": what, "side": side, "k": k, "set": name, "n": len(v), "p10": round(q[.1]), "p25": round(q[.25]), "p50": round(q[.5])}
        for o in (1000, 10000):
            for p, lab in ((.1, "p10"), (.25, "p25"), (.5, "p50")):
                r[f"{o // 1000}k at {lab} %"] = round(o / q[p] * 100, 3)
        rows.append(r)

    for k in (.75, 1, 1.5):
        for side, sg in (("down", -1), ("up", 1)):
            lim = x.prevc * (1 + sg * k * x.atr_rel)
            case = sg * (x.d_open - lim) >= 0
            for g, name in G.items():
                q = x[case & (x.grp == g)]
                add("open, largest minute 9:30-9:44 (upper bound)", side, k, name, q.open_usd)
                add("close, largest bar 16:00-16:04 (upper bound)", side, k, name, q.close_usd)
                add("median daily turnover, 20 days", side, k, name, q.turn)
            q = x[case & nd]
            add("open, official Nasdaq cross", side, k, "NDX cross", q.cx_open)
            add("close, official Nasdaq cross", side, k, "NDX cross", q.cx_close)
            add("open, largest minute, same days", side, k, "NDX cross", q.open_usd)
            add("close, 16:00 bar, same days", side, k, "NDX cross", q.close_usd)
    show(rows, "auction and turnover, USD", "t9_size.csv")
    z = x[nd]
    print("NDX cross days, upper bound / cross, median: open", round((z.open_usd / z.cx_open).median(), 2), "close",
          round((z.close_usd / z.cx_close).median(), 2))


if __name__ == "__main__":
    {"build": build, "report": report}[sys.argv[1]]()

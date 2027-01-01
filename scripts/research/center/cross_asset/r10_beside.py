# ruff: noqa: E501, B023
"""cross_asset-r10, after the run of the map, deciding nothing but able to bring it down: does it hang on senders who hand out baskets of coins, how long does it last, which coins stand together,
and how much of a coin's trade do its many-coin owners bring to exchanges? No return, no price change. Usage: r10_beside.py <scratch>"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import r10_map as m

scratch = Path(sys.argv[1])
pd.set_option("display.width", 200)


def baskets(x: pd.DataFrame, X: set[int]) -> tuple[set[int], pd.Series]:
    """Senders, no exchange, that gave two or more coins each to at least 20 receivers; and who got what from others than them."""
    g = x[~x.a.isin(X)].groupby(["a", "b"]).coin.nunique()
    n = g[g >= 2].groupby(level=0).size()
    return set(n.index[n >= 20]), n


def senders() -> None:
    c, X = m.lists()
    ws = m.load(scratch, "month")
    rows, kept = [], []
    for w in ws:  # the windows as saved for the run: the load went on meanwhile
        files = [m.NEW / "days" / f"{q:%Y-%m-%d}.parquet" for d in w["d"] for q in (d - m.DAY, d)]
        x = pd.concat([m.one_day(q, c).assign(day=n) for n, q in enumerate(files)], ignore_index=True)
        bad, _ = baskets(x, X)
        y = x[~x.a.isin(bad)]
        got = pd.MultiIndex.from_frame(y[["b", "coin"]].drop_duplicates())
        s = w["s"][w["s"].side < 2]
        inn = s[s.side == 0]
        ok = pd.MultiIndex.from_frame(inn[["who", "coin"]]).isin(got)
        s2 = pd.concat([inn[ok], s[s.side == 1]], ignore_index=True)
        rows.append((len(bad), 1 - ok.mean()))
        kept.append(w | {"s": s2})
    print("senders of baskets a window, mean:", np.mean([r[0] for r in rows]).round(1), "| receipts that came only from them:", f"{np.mean([r[1] for r in rows]):.1%}")
    for name, side in (("without baskets", (0, 1)), ("without baskets, got only", (0,)), ("without baskets, sent only", (1,))):
        t, r = m.judge([w | {"s": w["s"][w["s"].side.isin(side)]} for w in kept], 2, m.APART)
        print(name, {k: round(r[k], 3) for k in ("steady", "use", "same half", "other half", "size of the tilt", "enough coins")}, r["lines"])


def lasting() -> None:
    ws = [m.admit(w) for w in m.load(scratch, "month")]
    rng = np.random.default_rng(3)
    for k in (1, 2, 3, 6, 12, 24):
        p = [m.pair(u, v, rng, shuffles=1, draws=200) for u, v in zip(ws[:-k], ws[k:], strict=True) if len(set(u["coins"]) & set(v["coins"])) >= 12]
        print(f"{k} windows apart (about {k * 44} days): pairs {len(p)}, steady {np.mean([q['steady'] for q in p]):.2f}, of use {np.mean([q['use'] for q in p]):.2f}")
    res, spread = [], []
    for i in range(3, len(ws)):
        pool = ws[i - 1] | {"s": pd.concat([ws[j]["s"].assign(who=ws[j]["s"].who + j) for j in (i - 3, i - 2, i - 1)], ignore_index=True), "coins": sorted(set(ws[i - 1]["coins"]))}
        q = m.pair(pool, ws[i], rng, shuffles=1, draws=200)
        res.append((q["steady"], q["use"], q["size"]))
        b = m.build(pool, pool["coins"])
        z = b["D"] @ rng.standard_normal((len(pool["coins"]), 200))
        n = len(pool["coins"]) // 5
        z = np.sort(z, axis=0)
        spread.append((z[-n:].mean() - z[:n].mean(), len(pool["coins"])))
    print("three windows together against the next: steady, of use, size of the tilt", np.mean(res, axis=0).round(2).tolist())
    print("highest less lowest fifth of what owners lost elsewhere, in swings of a single coin:", round(float(np.mean([s[0] for s in spread])), 2), "| coins, least and middle:", min(s[1] for s in spread), int(np.median([s[1] for s in spread])))


def names() -> None:
    ws = [m.admit(w) for w in m.load(scratch, "month")]
    for i in (3, 16, 28):
        w = ws[i]
        b = m.build(w, w["coins"])
        a, c = np.triu_indices(len(w["coins"]), 1)
        o = np.argsort(-b["R"][a, c])
        f = lambda q: ", ".join(f"{w['coins'][a[j]][:-4]}-{w['coins'][c[j]][:-4]} ({b['O'][a[j], c[j]]:.0f})" for j in q)  # noqa: E731
        print(str(w["mid"].date()), "| strongest:", f(o[:14]), "| weakest:", f(o[-6:]), "| shared owners, quarter, middle, upper quarter:", np.quantile(b["O"][a, c], [.25, .5, .75]).round(1).tolist())


def money() -> None:
    d = pd.read_parquet(m.OLD / "step2_drawn_.parquet", columns=["coin", "who", "kind", "usd", "trade", "sd", "day", "n"])
    d = d[d.kind == "one-way"]
    d["w"] = [m.number(a) for a in d.who]
    out = []
    for w in m.load(scratch, "old"):
        w = m.admit(w)
        q = d[d.day.isin(w["d"]) & d.coin.isin(w["coins"])]
        q = q.assign(many=q.w.isin(w["k"].index))
        g = q.groupby(["day", "coin"]).agg(usd=("usd", "sum"), trade=("trade", "first"), sd=("sd", "first"))
        g["many"] = q[q.many].groupby(["day", "coin"]).usd.sum().reindex(g.index).fillna(0)
        out.append(g)
    g = pd.concat(out)
    print("old blocks: one-way deposits over the coin's trade of the day, middle", f"{(g.usd / g.trade).median():.2%}", "| of them by people with two or more coins, dollars", f"{g.many.sum() / g.usd.sum():.0%}", "middle coin over its trade", f"{(g.many / g.trade).median():.3%}", "upper tenth", f"{(g.many / g.trade).quantile(.9):.2%}",
          "| ceiling of their push, all sold (swing x root of the share): middle", f"{(g.sd * np.sqrt(g.many / g.trade)).median():.2%}", "upper tenth", f"{(g.sd * np.sqrt(g.many / g.trade)).quantile(.9):.2%}")


senders()
lasting()
names()
money()
print(json.dumps({"done": True}))

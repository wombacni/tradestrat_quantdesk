# ruff: noqa  (exploratory research code)
"""events_flow-r07: the bill, the swing of a night and the chance to see an effect. No return of a CASE after the auction is computed or printed.

The swing comes from OTHER shares of the same days: those whose auction price was less than 0.25% under the price of 15:45 (no order of any distance was filled) and
which had no results that evening. For every case one such share of the same day, size group and swing third is drawn; only the scatter of these stand-ins is printed,
never their mean. Run: python r07_bill.py > .../notes/events_flow-r07_bill.txt"""

import glob

import numpy as np
import pandas as pd
from r07_build import LIM, OUT, S
from scipy.stats import norm

import gap_common as g

BP = 1e4
r = pd.read_parquet(OUT / "sound.parquet")
r["med_way"] = r.groupby("date").way.transform("median")
r["own"] = r.way - r.med_way
r["last5"] = r.p1600 / r.p1555 - 1
r["pushed"] = r.push <= .5 * r.way
days = np.sort(r.date.unique())
Y = len(days) / 252
SETS = {"all filled at 0.5%": r.way < -.005, "all filled at 1%": r.way < -.01, "all filled at 2%": r.way < -.02, "pushed at 0.5%": (r.way < -.005) & r.pushed, "pushed at 1%": (r.way < -.01) & r.pushed,
        "pushed at 0.5%, no results": (r.way < -.005) & r.pushed & ~r.res, "own fall of 1% (less the middle share), filled at 1%": (r.way < -.01) & (r.own < -.01),
        "filled at 1%, 25 widest-swinging shares": (r.way < -.01) & (r.rk <= 25)}

print("1. WHAT THE FALL IS MADE OF, mean bp: way; of it the middle share's way that day; own part; last five minutes; push; and what the source's slopes would give back:")
print("   0.85 of the push (0.66 for large ones) and 0.19 of the last five minutes (Bogousslavsky and Muravyev, 2010 to 2018, pooled, before costs). Arithmetic, no measurement.")
for k, m in SETS.items():
    q = r[m]
    print(f"  {k:56s} n {len(q):7d} days {q.date.nunique():5d}  way {q.way.mean() * BP:6.0f}  market {q.med_way.mean() * BP:6.0f}  own {q.own.mean() * BP:6.0f}  last5 {q.last5.mean() * BP:6.0f}  push {q.push.mean() * BP:6.1f}  given back {-(.85 * q.push.mean() + .19 * q.last5.mean()) * BP:5.0f} ({-(.66 * q.push.mean() + .19 * q.last5.mean()) * BP:.0f})")

print("\n2. COST there and back, bp, by the desk's model of ef_gap_auction (floor 7, fees 1, impact 37.5 and 12.5 times the root of the order's share of a day's trade in %): mean over the cases, once (twice)")
print("   fees alone: SEC fee and activity fee on the sale, about 0.1 to 0.4 bp (rates from memory); commission 0 at the broker of the paper books; one dollar an order elsewhere = 20 bp on 1,000, 4 bp on 5,000 there and back")
for k in ("all filled at 0.5%", "all filled at 1%", "pushed at 0.5%", "pushed at 1%"):
    q = r[SETS[k]]; o = []
    for usd in (1000, 2500, 5000):
        c = g.cost_bp(usd, q.adv); raw = 1 + 50 * np.sqrt(usd / q.adv * 100)
        o.append(f"{usd}: {c.mean():.1f} ({2 * c.mean():.1f}), without the floor {raw.mean():.1f}, order as share of the closing auction, median {(usd / q.usd).median() * 100:.2f}%, 95th {(usd / q.usd).quantile(.95) * 100:.1f}%")
    print("  ", k, o)

print("\n3. THE ACCOUNT: 25,000 dollars, fully paid, every open order ties up its stake. Orders go to the shares with the widest swing (known the evening before).")
print("   filled a year; pushed a year; share of the money at work an average night; earned a year in % of the account at 5, 10, 20, 40 bp a case after costs, on all fills | on the pushed ones alone")
for lim in (.005, .01, .02):
    for n, usd in ((25, 1000), (10, 2500), (5, 5000)):
        q = r[(r.way < -lim) & (r.rk <= n)]; f, p = len(q) / Y, q.pushed.sum() / Y
        print(f"  limit {lim:.1%}, {n:2d} orders of {usd}: {f:6.0f} filled, {p:5.1f} pushed, {f * usd / 25000 / 252 * 100:5.2f}% at work;", [round(f * usd * e / BP / 25000 * 100, 2) for e in (5, 10, 20, 40)], "|", [round(p * usd * e / BP / 25000 * 100, 3) for e in (5, 10, 20, 40)])
q = r[r.way < -.01]; n = q.groupby("date").size().reindex(days, fill_value=0)
print(f"   most fills at 1% on one day: {n.max()} of {r.groupby('date').size().max()} shares; days with none {int((n == 0).sum())}; middle day {n.median():.0f}; 95th {n.quantile(.95):.0f}")

print("\n4. SWING AND CHANCE")
o = pd.concat([pd.read_parquet(f, columns=["label", "date", "p", "s", "c"], filters=[("side", "==", "o"), ("c", "in", ["O", "Q"])]) for f in glob.glob(str(S / "ext/alpaca_auctions/raw/*.parquet"))])
o["date"] = pd.to_datetime(o.date).astype("datetime64[ns]"); assert o.date.max() < LIM
o = o.assign(z=o.c == "O").sort_values(["z", "s"], ascending=False).drop_duplicates(["label", "date"])[["label", "date", "p"]].rename(columns={"p": "nxt"})
cal = pd.DatetimeIndex(np.sort(o.date.unique())); i = cal.get_indexer(o.date)
o = o[i > 0].assign(date=cal[i[i > 0] - 1])
r["third"] = r.groupby(["date", "grp"]).sig.rank(pct=True).mul(3).clip(upper=2.999).astype(int)
pool = r[(r.way > -.0025) & ~r.res][["label", "date", "grp", "third", "auc"]].merge(o, on=["label", "date"])
sp = pd.read_parquet(S / "nl_results/center/ef_r01/day.parquet", columns=["label", "date", "split_day"]); sp = sp[sp.split_day]; j = cal.get_indexer(sp.date)
sp = sp[j > 0].assign(date=cal[j[j > 0] - 1])
pool = pool.merge(sp, on=["label", "date"], how="left"); pool = pool[pool.split_day.isna()]
pool["x"] = (pool.nxt / pool.auc - 1).clip(-.3, .3)
pool["e"] = pool.x - pool.groupby("date").x.transform("mean")                    # less the other stand-ins of the night
print(f"   stand-ins {len(pool)}; scatter of one share's night {pool.x.std() * BP:.0f} bp, less the others of the night {pool.e.std() * BP:.0f}; of the mean of all in a night {pool.groupby('date').x.mean().std() * BP:.0f}")
del pool["nxt"]
pool = pool.reset_index(drop=True)
where = pool.groupby(["date", "grp", "third"]).indices
X, E = pool.x.to_numpy(), pool.e.to_numpy()
alld = pool.groupby("date").indices
rng = np.random.default_rng(20261231)
print("   error of the mean of the cases, bp, days as they are (sums by day); chance in 100 to see 5, 10, 20, 40 bp a case at p 0.05 one-sided; in brackets with 1.5 times the scatter (cases swing more than stand-ins)")
for k, m in SETS.items():
    q = r[m]; se = {"x": [], "e": [], "d": []}; lost = 0
    keys = list(zip(q.date, q.grp, q.third, strict=True)); di = q.date.to_numpy()
    for _ in range(20):
        pick = []
        for a in keys:
            c = where.get(a); c = alld.get(a[0]) if c is None else c
            pick.append(-1 if c is None else c[rng.integers(len(c))])
        pick = np.array(pick); ok = pick >= 0; lost = int((~ok).sum())
        for w, V in (("x", X), ("e", E)):
            v = pd.Series(V[pick[ok]]); s = (v - v.mean()).groupby(di[ok]).sum()
            se[w].append(np.sqrt((s ** 2).sum()) / ok.sum())
        dd = pd.Series(E[pick[ok]]).groupby(di[ok]).mean(); se["d"].append(dd.std() / np.sqrt(len(dd)))
    a, b, d = (np.mean(se[w]) * BP for w in ("x", "e", "d"))
    ch = lambda s: [round(norm.cdf(e / s - 1.645) * 100) for e in (5, 10, 20, 40)]
    print(f"  {k:56s} n {len(q):6d}, no stand-in {lost:5d}; error held alone {a:5.1f}, less the others {b:5.1f} -> {ch(b)} {ch(1.5 * b)}; every day the same weight {d:5.1f} -> {ch(d)}")

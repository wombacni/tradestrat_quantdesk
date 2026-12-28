# ruff: noqa: E501
"""Second pass, part 1: where the carry result comes from. No new rule; every figure is a reading of T2 V1."""

import sys

import numpy as np
import pandas as pd
from lib import SCRATCH, F, X, log, monthly, nw_alpha, stats
from p2_lib import P1, P2, Panel

CLS = P1["markets"]
P = Panel(CLS)
old = pd.read_parquet(SCRATCH / "futures_books.parquet")
w = P.weights(P.s_carry)
r, p = P.book(w)
print("same as the first pass, largest difference", float((r - old["T2V1"]).abs().max()))
PER = {"1980-1989": ("1980", "1989"), "1990-1999": ("1990", "1999"), "2000-2008": ("2000", "2008"), "2009-2012": ("2009", "2012"),
       "2013-2021": ("2013", "2021"), "1980-2008": ("1980", "2008"), "2009-2021": ("2009", "2021")}


def say(v, per, y, extra=""):
    s = stats(y)
    txt = f"excess ret {s['ret']:.1%} vol {s['vol']:.1%} SR {s['sr']:.2f} dd {s['dd']:.0%}{extra}"
    print(f"{v:<48}{per}: {txt}")
    log("P2-1", v, per, txt)


passive, pp = P.book(P.weights(P.s_long))
eb = CLS["equity"] + CLS["bond"]
pas_eb, _ = P.book(P.weights(P.s_long, eb))
car_eb, _ = P.book(P.weights(P.s_carry, eb))
rest = [m for m in P.kl.index if m not in eb]
car_rest, _ = P.book(P.weights(P.s_carry, rest))
for k, y in {"carry V1": r, "long every market": passive, "long equity and bonds only": pas_eb, "carry on equity and bonds only": car_eb,
             "carry without equity and bonds": car_rest}.items():
    for per, (a, b) in PER.items():
        say(k, per, y.loc[a:b])

print("\nalpha of carry V1 against the long baskets of each class (monthly, Newey-West)")
cb = pd.DataFrame({c: P.book(P.weights(P.s_long, ms))[0] for c, ms in CLS.items()})
for per in ("1980-2008", "2009-2021", "2013-2021"):
    a, b = PER[per]
    m = pd.concat([monthly(r.loc[a:b])] + [monthly(cb[c].loc[a:b]) for c in ("equity", "bond")], axis=1).dropna()
    al, _, t = nw_alpha(m.iloc[:, 0], m.iloc[:, 1:])
    m2 = pd.concat([monthly(r.loc[a:b])] + [monthly(cb[c].loc[a:b]) for c in CLS], axis=1).dropna()
    al2, _, t2 = nw_alpha(m2.iloc[:, 0], m2.iloc[:, 1:])
    txt = f"alpha over long equity and long bond baskets {al:.1%} (t {t:.1f}); over all six {al2:.1%} (t {t2:.1f}); corr with long equity-bond book {monthly(r.loc[a:b]).corr(monthly(pas_eb.loc[a:b])):.2f}"
    print(per, txt)
    log("P2-1", "alpha against class baskets", per, txt)

print("\nper class: contribution net, long side, short side; class direction and choice within; share of days long")
gross = p * P.R0
c = p.diff().abs() * P.cost + p.abs() * P.roll * 2 * P.cost
s_used = np.sign(p)
for cl, ms in CLS.items():
    for per in ("1980-2008", "2009-2021"):
        a, b = PER[per]
        net = (gross[ms] - c[ms]).loc[a:b]
        lo, sh = net.where(p[ms] > 0, 0).sum(axis=1).mean() * 252, net.where(p[ms] < 0, 0).sum(axis=1).mean() * 252
        # direction: the class average signal on every market of the class; within: the rest. Same leverage as the book
        risk = p[ms].abs()
        avg = p[ms].sum(axis=1) / risk.sum(axis=1).replace(0, np.nan)
        d = (risk.mul(avg, axis=0) * P.R0[ms]).sum(axis=1).loc[a:b].mean() * 252
        g = gross[ms].sum(axis=1).loc[a:b].mean() * 252
        bench = (risk * P.R0[ms]).sum(axis=1).loc[a:b]
        mine = net.sum(axis=1)
        txt = (f"SR {stats(mine)['sr']:.2f}, net {mine.mean() * 252:.1%} a year = long {lo:.1%} + short {sh:.1%}; gross {g:.1%} = class direction {d:.1%} + within {g - d:.1%}; "
               f"long all of the class at the same size {bench.mean() * 252:.1%} (SR {stats(bench)['sr']:.2f}); long share {(p[ms].loc[a:b] > 0).sum().sum() / (p[ms].loc[a:b] != 0).sum().sum():.0%}")
        print(f"{cl:<8}{per} {txt}")
        log("P2-1", f"class {cl}", per, txt)
for per in ("1980-2008", "2009-2021"):
    a, b = PER[per]
    q = p.loc[a:b]
    st = (q.mean() * P.R0.loc[a:b]).sum(axis=1)
    g = gross.loc[a:b].sum(axis=1)
    txt = f"gross {g.mean() * 252:.1%} a year, of which the average position of each market held all the time (known only afterwards) {st.mean() * 252:.1%}, timing {(g - st).mean() * 252:.1%}"
    print(per, txt)
    log("P2-1", "static against timing", per, txt)

print("\nequity carry and the US bill rate by year: share of equity positions long, contribution of equity, of bonds")
bill = F.french_us_factors("daily", "ff3")["rf"].loc[:"2021"]
y = pd.DataFrame({"bill": bill.groupby(bill.index.year).sum(), "eq long": ((p[CLS["equity"]] > 0).sum(axis=1) / (p[CLS["equity"]] != 0).sum(axis=1).replace(0, np.nan)).groupby(p.index.year).mean(),
                  "bond long": ((p[CLS["bond"]] > 0).sum(axis=1) / (p[CLS["bond"]] != 0).sum(axis=1).replace(0, np.nan)).groupby(p.index.year).mean(),
                  "eq": (gross - c)[CLS["equity"]].sum(axis=1).groupby(p.index.year).sum(), "bond": (gross - c)[CLS["bond"]].sum(axis=1).groupby(p.index.year).sum(),
                  "book": (1 + r).groupby(r.index.year).prod() - 1}).loc[1980:]
print(y.round(2).to_string())
hi = y[(y["bill"] > 0.02)]
lo = y[(y["bill"] <= 0.02)]
txt = f"years with bills above 2%: {len(hi)}, book {hi['book'].mean():.1%} (equity {hi['eq'].mean():.1%}, bonds {hi['bond'].mean():.1%}); at or below 2%: {len(lo)}, book {lo['book'].mean():.1%} (equity {lo['eq'].mean():.1%}, bonds {lo['bond'].mean():.1%})"
print(txt)
log("P2-1", "by level of the bill rate", "1980-2021", txt)

print("\nthe three deepest losses")
v, left = (1 + r).cumprod(), None
x = r.copy()
for i in range(3):
    v = (1 + x).cumprod()
    dd = v / v.cummax() - 1
    end = dd.idxmin()
    start = v.loc[:end].idxmax()
    back = v.loc[end:][v.loc[end:] >= v.loc[start]]
    by = {cl: float((gross - c)[ms].loc[start:end].sum(axis=1).sum()) for cl, ms in CLS.items()}
    txt = f"{dd.min():.0%} from {start.date()} to {end.date()}, back {back.index[0].date() if len(back) else 'not by 2021'}; sum by class " + ", ".join(f"{k} {z:.0%}" for k, z in by.items()) + f"; markets ready {int(P.ready.loc[start].sum())} to {int(P.ready.loc[end].sum())}"
    print(txt)
    log("P2-1", f"loss {i + 1}", "1980-2021", txt)
    x = x.drop(x.loc[start:end].index)

print("\ncosts")
sp = pd.read_csv(X.common.dataset_dir("futures_proxies") / "raw/carver/csvconfig/spreadcosts.csv").set_index("Instrument")["SpreadCost"]
ic = pd.read_csv(X.common.dataset_dir("futures_proxies") / "raw/carver/csvconfig/instrumentconfig.csv").set_index("Instrument")
last = P.price.loc[:"2021"].iloc[-1]
rec = pd.Series({m: sp[m] / last[m] + ic.loc[m, "PerBlock"] / (ic.loc[m, "Pointsize"] * last[m]) + ic.loc[m, "Percentage"] for m in P.kl.index})
print("recorded cost a side, bp, median by class", (rec * 1e4).groupby(P.kl).median().round(1).to_dict(), "highest", (rec * 1e4).nlargest(4).round(1).to_dict())
for nm, cost in (("assumed 2/5/8 bp", None), ("recorded half spread and commission", rec)):
    for d in (1, 2):
        yb, _ = P.book(w, double=d, cost=cost)
        for per in ("1980-2008", "2009-2021"):
            a, b = PER[per]
            say(f"cost {nm}, times {d}", per, yb.loc[a:b])
P.cost.to_frame("assumed").assign(recorded=rec).mul(1e4).round(2).to_csv(SCRATCH / "p2/costs.csv")
if "random" not in sys.argv:
    sys.exit()

print("\nrandom lists")
W = Panel(P2["wide_list"])
rng = np.random.default_rng(20261227)
names = {"carry": W.s_carry, "trend": W.s_trend}
allb = {k: W.book(W.weights(s))[0] for k, s in names.items()}
for k, yb in allb.items():
    for per in ("1980-2008", "2009-2021"):
        say(f"wide list, all {len(W.kl)} markets, {k}", per, yb.loc[PER[per][0]:PER[per][1]])


def draw(panel, counts, n, sigs, label):
    out = []
    for _ in range(n):
        ms = [m for cl, z in counts.items() for m in rng.choice(panel.kl.index[panel.kl == cl], z, replace=False)]
        row = {}
        for k, s in sigs.items():
            q, _ = panel.book(panel.weights(s, ms))
            for per in ("1980-2008", "2009-2021"):
                z = q.loc[PER[per][0]:PER[per][1]]
                row[(k, per)] = stats(z)["sr"]
        out.append(row)
    d = pd.DataFrame(out)
    for col in d.columns:
        q = d[col].quantile([0.05, 0.25, 0.5, 0.75, 0.95]).round(2).tolist()
        txt = f"Sharpe of {n} random lists, 5/25/50/75/95%: {q}; share below 0.4: {(d[col] < 0.4).mean():.0%}"
        print(label, col, txt)
        log("P2-1", f"{label}, {col[0]}", col[1], txt)
    return d


n = 300
a = draw(W, {c: len(m) for c, m in CLS.items()}, n, names, "random 52 of the wide list")
ref = {"carry": r, "trend": old["T1V1"]}
for k in names:
    z = stats(ref[k].loc["2009":])["sr"]
    print(k, "own list 2009-21", round(z, 2), "beats share of random lists", round(float((a[(k, "2009-2021")] < z).mean()), 2))
    log("P2-1", f"own list against random lists, {k}", "2009-2021", f"Sharpe {z:.2f} is above {float((a[(k, '2009-2021')] < z).mean()):.0%} of the random lists")
draw(P, {c: len(m) for c, m in P2["tradable"].items()}, n, {"carry": P.s_carry, "trend": P.s_trend}, "random 23 of the 52")

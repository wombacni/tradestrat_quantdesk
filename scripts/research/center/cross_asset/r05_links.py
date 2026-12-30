# ruff: noqa: E501
"""cross_asset-r05, point 3: links and swings of the parts. No return of a joint book."""
import numpy as np
import pandas as pd
from r05_parts import COINS, table

pd.set_option("display.width", 220)
T, C = table()
NAMES = ["SPY", "QQQ", "ndx_gold", "premia", *COINS]
J = T[NAMES].dropna()
print("common sessions", J.index[0].date(), J.index[-1].date(), len(J))

print("\nEACH PART ALONE, its own years (coins by calendar days, the rest by sessions)")
for k in NAMES:
    x = C[k].dropna() if k in COINS else T[k].dropna()
    n = 365 if k in COINS else 252
    e = (1 + x).cumprod()
    print(f"{k:9s} {x.index[0].date()} {x.index[-1].date()} swing a year {x.std()*n**.5:6.1%} | by year", {int(y): f"{g.std()*n**.5:.0%}" for y, g in x.groupby(x.index.year) if y >= 2020},
          f"| worst day {x.min():.1%} worst 5 days {x.rolling(5).sum().min():.1%} largest loss {(e/e.cummax()-1).min():.1%} | worst day in daily swings {x.min()/x.std():.1f}, days below -4 swings {int((x < -4*x.std()).sum())}")

print("\nLINKS BY DAY\n", J.corr().round(2).to_string())
wk = J.groupby(pd.Grouper(freq="W-FRI")).sum()
mo = J.loc["2022-02":"2026-11"].groupby(pd.Grouper(freq="ME")).sum()                  # whole months
print(f"\nLINKS BY WEEK ({len(wk)})\n", wk.corr().round(2).to_string())
print(f"\nLINKS BY MONTH ({len(mo)}; error of a single link about {1/len(mo)**.5:.2f})\n", mo.corr().round(2).to_string())
qu = J.loc["2022-02":"2026-10"].groupby(pd.Grouper(freq="QE-JAN")).sum()
print(f"\nLINKS BY QUARTER ({len(qu)}, few)\n", qu.corr().round(2).to_string())
print("\nLINKS OF THE COIN BOOKS BY YEAR, calendar days")
for y, g in C.dropna().groupby(C.dropna().index.year):
    q = g.corr()
    print(y, len(g), "rank-trend", round(q.loc["rank", "trend"], 2), "rank-america", round(q.loc["rank", "america"], 2), "trend-america", round(q.loc["trend", "america"], 2))

for core in ("SPY", "QQQ"):
    print(f"\nTEN WORST OF {core}: mean of each part on them, in % (and times it fell)")
    for nm, D in (("days, common years", J), ("months, common years", mo), ("days, all years of each part", T[NAMES]), ("months, from April 2021 for two coin books", T[NAMES].loc["2021-05":"2026-11"].groupby(pd.Grouper(freq="ME")).sum(min_count=5))):
        if "all years" in nm:
            for k in COINS + ["premia", "ndx_gold"]:
                d = D[[core, k]].dropna()
                w = d.nsmallest(10, core)
                print(f"  {nm}: {k} from {d.index[0].date()}: {core} {w[core].mean()*100:.1f}, {k} {w[k].mean()*100:.2f}, fell {int((w[k] < 0).sum())} of 10, worst {w[k].min()*100:.1f}")
            continue
        w = D.nsmallest(10, core)
        print(f"  {nm}:", {k: f"{w[k].mean()*100:.2f} ({int((w[k] < 0).sum())})" for k in NAMES})

print("\nBETA AND WHAT IS LEFT OF THE LINK: slope to SPY by day, of the days SPY fell more than 1.5%")
bad = J[J.SPY < -.015]
for k in NAMES[3:]:
    print(k, "all", round(np.polyfit(J.SPY, J[k], 1)[0], 3), f"| on {len(bad)} bad days: slope", round(np.polyfit(bad.SPY, bad[k], 1)[0], 3), "mean", f"{bad[k].mean():.2%}")

print("\nTHE COIN BOOKS ON EACH OTHER'S TEN WORST DAYS (calendar), mean in %")
K = C.dropna()
for k in COINS:
    w = K.nsmallest(10, k)
    print("worst of", k, {j: round(w[j].mean() * 100, 2) for j in COINS})
Z = (K - K.mean()) / K.std()
w = Z.sum(axis=1)
print("days on which all three fell by more than one daily swing:", int((Z < -1).all(axis=1).sum()), "of", len(Z), "; expected if unlinked", round(float((Z < -1).mean().prod() * len(Z)), 1))
print("days on which two or more fell by more than two:", int(((Z < -2).sum(axis=1) >= 2).sum()), "expected", round(float(sum((Z[a] < -2).mean() * (Z[b] < -2).mean() for a, b in (("rank", "trend"), ("rank", "america"), ("trend", "america"))) * len(Z)), 1))

# ruff: noqa: E501
"""cross_asset-r05, point 1: what multi_premium owes to mom_div. Splits a finished record into its parts; no new rule, no joint return."""
import os

import numpy as np
import pandas as pd

R = os.environ["QUANTDESK_STORE"] + "/nl_results/multi_premium/"
PARTS = ["rb_core", "xa_trend", "mom_div", "crypto_trend"]


def avg(period, name, col="excess"):
    d = pd.read_parquet(f"{R}{period}/daily_{name}.parquet")
    d["date"] = pd.to_datetime(d["date"])
    d = d[d["cell"] == "average"] if "cell" in d and (d["cell"] == "average").any() else d
    return d.groupby("date")[col].mean()


def sr(x):
    return x.mean() / x.std() * 252**.5


def alpha(y, x):
    b = np.cov(y, x)[0, 1] / x.var()
    return (y.mean() - b * x.mean()) * 252


for per in ("dev", "locked"):
    book, less, spy, mix = (avg(per, n) for n in ("grid", "without_mom_div", "spy", "sixty_forty"))
    rf = avg(per, "grid", "rf")
    sh = pd.read_parquet(f"{R}{per}/shares_grid.parquet")
    sh["date"] = pd.to_datetime(sh["date"])
    w = sh.sort_values("kind").groupby(["vol", "date"])[PARTS].first().groupby("date").mean().reindex(book.index)   # share after the day's drift or reset
    s = pd.read_parquet(f"{R}{per}/sleeves.parquet").assign(date=lambda d: pd.to_datetime(d["date"])).groupby("date")[PARTS].first().reindex(book.index)
    c = w.shift(1).bfill() * s.sub(rf, axis=0)
    spans = {"dev": [("2009-01-01", "2016-12-31"), ("2017-01-01", "2018-12-31"), ("2009-01-01", "2018-12-31")], "locked": [("2019-01-01", "2026-12-31")]}[per]
    for a, z in spans:
        b, q, m, l0, l2, lx = (v.loc[a:z] for v in (book, less, spy, mix, avg(per, "without_mom_div", "excess_2x"), avg(per, "grid", "excess_2x")))
        print(f"{per} {a[:4]}-{z[:4]}  book above bills {b.mean()*252:.2%} swing {b.std()*252**.5:.2%} Sharpe {sr(b):.2f} (double cost {sr(lx):.2f}) | without mom_div {q.mean()*252:.2%} {q.std()*252**.5:.2%} {sr(q):.2f} (double cost {sr(l2):.2f}) | SPY {sr(m):.2f} 60/40 {sr(l0):.2f}")
        print(f"   alpha to SPY {alpha(b, m):.2%}, without {alpha(q, m):.2%}; to 60/40 {alpha(b, l0):.2%}, without {alpha(q, l0):.2%}")
        print("   mean share", w.loc[a:z].mean().round(3).to_dict(), "most mom_div", round(float(w.loc[a:z, "mom_div"].max()), 3))
        print("   points a year above bills by part (share the day before x its excess)", (c.loc[a:z].mean() * 252 * 100).round(2).to_dict())
        print("   mom_div alone above bills", f"{(s['mom_div'] - rf).loc[a:z].mean()*252:.2%}", "SPY", f"{m.mean()*252:.2%}")
        sb = float(w.loc[a:z, "mom_div"].mean())
        for bias in (1, 2, 4, 6):
            adj = b - bias / 100 * w["mom_div"].reindex(b.index) / 252
            print(f"   if mom_div was flattered by {bias} points a year: book loses {bias*sb:.2f} points, Sharpe {sr(adj):.2f}, alpha to SPY {alpha(adj, m):.2%}, to 60/40 {alpha(adj, l0):.2%}")
        gap = (sr(b) - sr(l0)) * b.std() * 252**.5
        print(f"   flattery of mom_div that would bring the book to the 60/40 Sharpe: {gap*100/sb:.1f} points a year; to SPY's: {(sr(b)-sr(m))*b.std()*252**.5*100/sb:.1f}")

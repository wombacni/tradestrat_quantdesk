# ruff: noqa  (exploratory search code)
"""IS11: learned model on the state at 10:00 (and a second look at IS02, the one lead). Walk-forward by year; target 10:01 to the close less the
mean of the day, divided by the stock's ATR so that calm names are not preferred for being calm."""
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from lib import *

C = ["open", "high", "low", "prevo", "prevh", "prevl", "prevc2", "atr_1", "vr1", "hi60_1", "R_0945", "R_1000", "P_1000", "F1_1000", "F0_1000", "W_1000", "H_1000", "L_1000", "o5", "c5", "P_0945"]


def feats(d):
    a = d.atr; X = pd.DataFrame(index=d.index)
    X["gap"] = (d.open - d.prevc) / a; X["op"] = (d.P_1000 - d.open) / a; X["tot"] = (d.P_1000 - d.prevc) / a; X["last15"] = (d.P_1000 - d.P_0945) / a
    X["c5"] = (d.c5 - d.o5) / a; X["pos"] = (d.P_1000 - d.L_1000) / (d.H_1000 - d.L_1000); X["rng"] = (d.H_1000 - d.L_1000) / a; X["vw"] = (d.P_1000 - d.W_1000) / a
    X["rv"] = np.log(d.R_1000.clip(.05, 50)); X["rv5"] = np.log(d.R_0935.clip(.05, 50)); X["vr1"] = np.log(d.vr1.clip(.05, 50))
    X["y"] = (d.prevc - d.prevc2) / d.atr_1; X["yses"] = (d.prevc - d.prevo) / d.atr_1; X["hi"] = (d.P_1000 - d.hi60_1) / a
    X["vol"] = np.log(a / d.prevc); X["dv"] = np.log(d.dv20); X["price"] = np.log(d.rawprev); X["earn"] = d.earn.astype(float)
    m = X[["gap", "op", "tot", "y"]].groupby(d.date)
    for c in ("gap", "op", "tot", "y"): X[c + "_m"] = m[c].transform("mean")
    return X.astype("float32")


if __name__ == "__main__":
    d = load(C); X = feats(d)
    r = (d.close / d.F1_1000 - 1); r = r - r.groupby(d.date).transform("mean")
    y = (r / (d.atr / d.prevc)).clip(-3, 3); ok = y.notna() & X[["gap", "op", "rv", "y"]].notna().all(axis=1)
    yr = d.date.dt.year; P = pd.DataFrame(index=d.index, columns=["trees", "ridge"], dtype=float)
    for t in (2019, 2020, 2021):
        tr, te = ok & (yr < t), ok & (yr == t)
        P.loc[te, "trees"] = HistGradientBoostingRegressor(max_iter=200, learning_rate=.04, max_leaf_nodes=16, min_samples_leaf=2000, l2_regularization=10, random_state=0).fit(X[tr], y[tr]).predict(X[te])
        mu, sd = X[tr].mean(), X[tr].std(); Z = lambda q: ((q - mu) / sd).fillna(0).clip(-5, 5)
        P.loc[te, "ridge"] = Ridge(alpha=1000).fit(Z(X[tr]), y[tr]).predict(Z(X[te]))
    d["x"] = r * 1e4
    for v, m in (("A", "trees"), ("B", "ridge")):
        k = P[m].notna(); ic = pd.concat([P[m][k], y[k], d.date[k]], axis=1, keys=["p", "y", "d"]).groupby("d").apply(lambda g: g.p.corr(g.y, method="spearman"))
        for sd, l in ((1, "long"), (-1, "short")):
            q = cap(d[k].assign(p=P[m][k]), "p", 20, ascending=sd < 0)
            report("IS11", f"{v} {m}, 20 {l}", q, pd.Series(float(sd), q.index), q.F1_1000, q.close, 31, 385, other=-sd * (q.x - (q.close / q.F1_1000 - 1) * 1e4), note=f"2019-21 only (year figures 2017, 2018 empty; ann and Sharpe over 5 years); rank correlation {ic.mean():.4f} (t {ic.mean() / ic.std() * len(ic)**.5:.1f})")
    print("\n=== second look at IS02 C (earnings, gap down at least 1 ATR, RV 3, under the open at 10:00, sold short 10:01)")
    e = (d.open - d.prevc) / d.atr; q = d[(d.R_1000 >= 3) & (e <= -1) & (d.P_1000 < d.open)].copy(); s = q[q.earn].copy()
    q["g"] = -(q.close / q.F1_1000 - 1) * 1e4; s["g"] = -(s.close / s.F1_1000 - 1) * 1e4; s["net"] = s.g - half(s, 31) - half(s, 385); s["tot"] = s.P_1000 / s.prevc - 1
    s["mkt"] = s.g + s.date.map(((d.close / d.F1_1000 - 1) * 1e4).groupby(d.date).mean())
    show = lambda n, z: print(f"{n:42s} n {len(z):5d} gross {z.g.mean():6.1f} (t {ct(z.g, z.date)[1]:4.1f}) net {z.net.mean():6.1f} (t {ct(z.net, z.date)[1]:4.1f}) less market {z.mkt.mean():6.1f} (t {ct(z.mkt, z.date)[1]:4.1f}) winners {(z.g > 0).mean():.2f}")
    show("all", s); low10 = s.low / s.prevc - 1 <= -.10; l10 = s.L_1000 / s.prevc - 1 <= -.10
    show("fell 10% by 10:00: short only on an uptick", s[l10]); show("not under that rule at 10:00", s[~l10])
    for a, b in (("S&P 500, NDX", 1), ("S&P 400", 2), ("S&P 600", 3)): show(a, s[s.grp == b])
    for a, b, c in (("price 5-20", 5, 20), ("20-60", 20, 60), ("over 60", 60, 1e9)): show(a, s[s.rawprev.between(b, c)])
    for a, b, c in (("gap 1-2 ATR", -2, -1), ("2-3", -3, -2), ("over 3", -99, -3)): show(a, s[e.reindex(s.index).between(b, c)])
    top = s.sort_values("g").tail(int(len(s) * .01)); show("without the best 1% of trades", s.drop(top.index))
    n = q[~q.earn]; print("no earnings session, same rule: gross", round(n.g.mean(), 1), "t", round(ct(n.g, n.date)[1], 1), len(n))
    write("IS02", "C short, second look: groups, uptick rule, without best 1%", f"all net {s.net.mean():.1f}, not under uptick rule net {s[~l10].net.mean():.1f} (t {ct(s[~l10].net, s[~l10].date)[1]:.1f}), without best 1% net {s.drop(top.index).net.mean():.1f}", "12 cuts of one look")

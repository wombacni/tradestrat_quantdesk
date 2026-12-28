# ruff: noqa: E501, F403, F405
"""One book per idea and the signals held together (netted), equal weight per signal, no fit."""
import sys

import numpy as np
import pandas as pd
from futures_signals import *  # noqa: F403

END, PER = sys.argv[1], [tuple(p.split(":")) for p in sys.argv[2].split(",")]
D = load(END)
S, vol, R0 = signals(D)
unit = {}
for k, s in S.items():                       # each signal's weights at the same own risk, by its own past volatility
    w = tranche(directional(s, vol) if k == "trend" else neutral(s, vol))
    g = (w.shift(CFG["lag"]) * R0).sum(axis=1)
    v = g.where(g != 0).ewm(span=252, min_periods=120).std() * 252**.5
    unit[k] = w.div(v.shift(1), axis=0)


def mix(ks):
    n = sum(unit[k].notna().any(axis=1).astype(int) for k in ks).replace(0, np.nan)
    return sum(unit[k].fillna(0) for k in ks).div(n, axis=0)


N7 = [k for k in S if k != "trend"]
sets = {"neutral7": N7, "trend": ["trend"], "trend+neutral7 (half each)": None, "all8": list(S)}
out, rows = {}, {}
for nm, ks in sets.items():
    if ks is None:
        w = mix(["trend"]) + 0
        a = mix(N7)
        ga, gt = [(x.shift(2) * R0).sum(axis=1) for x in (a, w)]
        va, vt = [g.where(g != 0).ewm(span=252, min_periods=120).std().shift(1) for g in (ga, gt)]
        w = w.div(vt, axis=0).fillna(0) + a.div(va, axis=0).fillna(0)
    else:
        w = mix(ks)
    for b in (0, CFG["band"]):
        h = banded(w, vol, b)
        net, p, c = book(h, D, R0)
        n2, nf, l1 = book(h, D, R0, mult=2)[0], book(h, D, R0, flat=True)[0], book(h, D, R0, mult=0)[0]
        out[f"{nm} band {b}"] = net
        for x, y in PER:
            q = net.loc[x:y].dropna()
            eq = (1 + q).cumprod()
            rows[(f"{nm} band {b}", f"{x[:4]}-{y[:4]}")] = {
                "gross": sr(l1.loc[x:y]), "net": sr(q), "net2x": sr(n2.loc[x:y]), "flat2bp": sr(nf.loc[x:y]), "t": tstat(q),
                "ret": q.mean() * 252, "dd": (eq / eq.cummax() - 1).min(), "cost": c.loc[x:y].mean() * 252,
                "gross exp": p.abs().sum(axis=1).loc[x:y].mean()}
print(pd.DataFrame(rows).T.round(2).to_string())
pd.DataFrame(out).to_parquet(sys.argv[3])

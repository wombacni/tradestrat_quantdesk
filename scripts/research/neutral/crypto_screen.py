# ruff: noqa: E501, F403, F405
import sys

import pandas as pd
from crypto_signals import *  # noqa: F403

P = load(sys.argv[1], "2024-12-30")
S, ok, vol, beta, mkt = signals(P)
R = returns(P)
A, Z = "2021-01-15", "2024-12-29"
print("coins a day:", ok.loc[A:Z].sum(axis=1).groupby(lambda d: d.year).mean().round(0).to_dict())
Zs = {k: z(v) for k, v in S.items()}
Zs["ALL8"] = sum(v.fillna(0) for v in Zs.values()).where(ok) / 8
rows, nets = {}, {}
for k, v in Zs.items():
    w = weights(v, vol, beta, ok)
    for nm, rate, band in (("daily", 1, 0), ("slow", .2, .5)):
        h = banded(w, ok, rate, band)
        b = book(h, P, R).loc[A:Z]
        nets[f"{k}_{nm}"] = b.net
        yr = b.net.groupby(b.index.year).apply(sr)
        rows[f"{k} {nm}"] = {"gross SR": sr(b.price + b.funding), "price SR": sr(b.price), "net SR": sr(b.net),
                             "net2x": sr(b.net - b.cost), "t": nwt(b.net), "bp/d price": b.price.mean() * 1e4,
                             "bp/d fund": b.funding.mean() * 1e4, "bp/d cost": b.cost.mean() * 1e4, "turn": b.turn.mean(),
                             "vol": b.net.std() * 365**.5, **{str(y): x for y, x in yr.items()}}
print(pd.DataFrame(rows).T.round(2).to_string())
N = pd.DataFrame(nets)
print(N[[c for c in N if c.endswith("slow")]].corr().round(2).to_string())
N.to_parquet(sys.argv[2])

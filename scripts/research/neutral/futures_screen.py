# ruff: noqa: E501, F403, F405
import sys

import pandas as pd
from futures_signals import *  # noqa: F403

END = sys.argv[1]                       # nothing after this day is loaded
PER = [tuple(p.split(":")) for p in sys.argv[2].split(",")]
D = load(END)
S, vol, R0 = signals(D)
B, B2, G = {}, {}, {}
for k, s in S.items():
    w = tranche(directional(s, vol) if k == "trend" else neutral(s, vol))
    B[k], p, c = book(w, D, R0)
    B2[k] = book(w, D, R0, mult=2)[0]
    G[k] = book(w, D, R0, mult=0)[0]
B, B2, G = map(pd.DataFrame, (B, B2, G))
ls = [k for k in B if k != "trend"]
for f in (B, B2, G):
    f["ALL8"] = f[list(S)].mean(axis=1)
    f["NEUTRAL7"] = f[ls].mean(axis=1)
rows = {}
for a, b in PER:
    rows[f"{a[:4]}-{b[:4]} gross"] = G.loc[a:b].apply(sr)
    rows[f"{a[:4]}-{b[:4]} net"] = B.loc[a:b].apply(sr)
    rows[f"{a[:4]}-{b[:4]} net2x"] = B2.loc[a:b].apply(sr)
    rows[f"{a[:4]}-{b[:4]} t"] = B.loc[a:b].apply(tstat)
print(pd.DataFrame(rows).round(2).to_string())
print(B.loc[PER[0][0]:PER[0][1], list(S)].resample("ME").sum().corr().round(2).to_string())
print({k: int(v.notna().sum(axis=1).loc[PER[0][1][:4]].median()) for k, v in S.items()})
B.to_parquet(sys.argv[3])

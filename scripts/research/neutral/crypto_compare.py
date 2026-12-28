# ruff: noqa: E501, F403, F405
import sys

import numpy as np
import pandas as pd
from crypto_books import *  # noqa: F403

for old, new in (a.split("=") for a in sys.argv[1:]):
    P, Q = load(old, "2024-12-30"), load(new, "2024-12-30")
    for p in (P, Q):
        for f in p.values():
            f.index = f.index.normalize()
    a = pd.read_csv(__import__("os").environ["QUANTDESK_STORE"] + "/nl_results/crypto_base/dev/coins.csv").query("market=='um'").set_index("coin").symbol
    for k in ("close", "fill_last", "quote", "buy", "funding_day", "funding_held", "hs", "oi", "ls_all", "ls_top"):
        x = P[k].rename(columns=a)
        x = x.loc[:, ~x.columns.duplicated(keep="last")]
        y = Q[k]
        c = x.columns.intersection(y.columns)
        d = x.index.intersection(y.index)[40:-1]
        u, v = x.loc[d, c].to_numpy(), y.loc[d, c].to_numpy()
        m = np.isfinite(u) & np.isfinite(v)
        rel = np.abs(u[m] - v[m]) / (np.abs(u[m]) + 1e-12)
        print(f"{k:13s} cells {m.sum():6d} only old {(np.isfinite(u) & ~np.isfinite(v)).sum():5d} only new {(~np.isfinite(u) & np.isfinite(v)).sum():5d} "
              f"differ by more than 0.1%: {(rel > 1e-3).mean():.4f}")
    bx = {}
    for nm, p in (("old", P), ("new", Q)):
        W, _ = raw_weights(p)
        bx[nm] = {k: book(w, p, returns(p)).net for k, w in W.items()}
    for k in ("neutral", "trend"):
        j = pd.concat([bx["old"][k], bx["new"][k]], axis=1).loc["2024-10-15":"2024-12-28"]
        print(k, "daily corr", round(j.corr().iloc[0, 1], 5), "mean bp", (j.mean() * 1e4).round(2).tolist())

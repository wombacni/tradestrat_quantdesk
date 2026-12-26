# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""ev17 diagnostic (one look, no new rule): mean daily return of the long bond by session relative to the 30-year auction,
in blocks of 5 sessions, and the same block mean for a placebo day (the auction date shifted by -10 and +10 sessions)."""
import evlib as e
import numpy as np
import pandas as pd
from bondauction import T, c30, fund, g

for nm, r in (("TLT 2002-2021", fund("TLT")), ("TLT 2009-2021", fund("TLT")["2009":]), ("computed 30y 1985-2002", g[c30].dropna()[:"2002-07-29"])):
    s = r.index.searchsorted(T("30-Year"))
    s = s[(s > 15) & (s < len(r) - 15)]
    v = r.to_numpy()
    row = {}
    for lo in (-14, -9, -4, 1, 6):
        x = np.array([v[i + lo:i + lo + 5].sum() for i in s]) * 1e4
        row[f"{lo}..{lo+4}"] = f"{x.mean():.0f} (t {x.mean()/x.std()*len(x)**.5:.1f})"
    print(nm, len(s), "sum bp per block:", row)
    byday = [round(np.mean([v[i + k] for i in s]) * 1e4, 1) for k in range(-10, 11)]
    print("   by session -10..10", byday)
    e.log("ev17", "diagnostic profile around 30y auctions", nm, str(row))
    m = pd.DatetimeIndex([r.index[i] for i in s])
    x = pd.Series([v[i - 4:i + 1].sum() * 1e4 for i in s], index=m)
    ref = m.month.isin([2, 5, 8, 11])
    print("   refunding months", round(x[ref].mean(), 1), "n", ref.sum(), "; reopenings", round(x[~ref].mean(), 1), "n", (~ref).sum())

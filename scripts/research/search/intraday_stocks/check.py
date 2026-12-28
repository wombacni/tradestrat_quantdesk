# ruff: noqa  (exploratory search code)
"""Independent check of reduce.py: replays random stock-days bar by bar in a plain loop and compares fills and exits."""
import sys
import numpy as np, pandas as pd
from quantdesk import minute_store as ms
from reduce import OUT

d = pd.read_parquet(sorted(OUT.glob("p0_*.parquet"))[0])
rng = np.random.default_rng(1)
n = bad = 0
for t in rng.choice(d.t.unique(), 6, replace=False):
    b = ms.read_bars(t, "2016-01-04", "2021-12-31", source="alpaca")
    g = d[(d.t == t) & d.atr.notna()]
    by = {k: v for k, v in b.groupby(b.index.normalize())}
    for _, r in g.iloc[rng.choice(len(g), 150, replace=False)].iterrows():
        x = by[r.date]; m = (x.index.hour * 60 + x.index.minute - 570).to_numpy(); o, h, l, c = (x[k].to_numpy() for k in ("open", "high", "low", "close"))
        f = m < 5
        if not f.any() or m[0] != 0: continue
        sd = np.sign(np.float32(c[f][-1]) - np.float32(o[0]))
        if sd == 0: continue
        lv = h[f].max() if sd > 0 else l[f].min()
        k = [i for i in range(len(m)) if 5 <= m[i] <= 375 and sd * ((h if sd > 0 else l)[i] - lv) > 0]
        exp = {}
        if k:
            for nm, off, mult in (("B", 1, .1), ("C", 1, .5)):
                i = k[0] + 1
                if i >= len(m) or m[i] - (m[k[0]] + 1) > 5: exp[nm] = (np.nan, np.nan); continue
                px, out = o[i], c[-1]; stp = px - sd * mult * r.atr
                for j in range(i, len(m)):
                    if sd * ((l if sd > 0 else h)[j] - stp) <= 0:
                        out = stp if j == i else (min(stp, o[j]) if sd > 0 else max(stp, o[j])); break
                exp[nm] = (px, out)
        for nm in ("B", "C"):
            e = exp.get(nm, (np.nan, np.nan)); n += 1
            a = (r["orb_in_" + nm], r["orb_out_" + nm])
            if not np.allclose(a, e, rtol=2e-5, equal_nan=True): bad += 1; print(t, r.date, nm, a, e, m[k[0]] if k else None)
        T = r["F1_1200"]; q = [i for i in range(len(m)) if m[i] >= 151 and m[i] - 151 <= 5]
        if not np.isclose(T, o[q[0]] if q else np.nan, rtol=1e-5, equal_nan=True): bad += 1; print("F1", t, r.date)
        if not np.isclose(r["V_1200"], x.volume[m < 150].sum(), rtol=1e-4): bad += 1; print("V", t, r.date)
print("checked", n, "differences", bad)

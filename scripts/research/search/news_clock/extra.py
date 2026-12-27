# ruff: noqa  (exploratory search code)
"""One pass over the minute archive for (a) 8-Ks accepted during the session (NC02), (b) results accepted 16:00 to 17:30 (NC03 after hours: NC09).
CUT 2021-12-31 in the reader. Run: extra.py <part> <parts>."""
import sys
import numpy as np, pandas as pd
from build import OUT, STORE, sessions
from quantdesk import minute_store as ms

part, parts = int(sys.argv[1]), int(sys.argv[2])
d = pd.read_parquet(OUT / "day.parquet", columns=["date", "t", "sess"])
n = pd.read_parquet(OUT / "news.parquet").rename(columns={"label": "t"})
n = n.merge(d[["t", "sess"]], on=["t", "sess"])
S = sessions(); S = S.assign(early=S.close.dt.hour < 16)
a = n[~n.earn & (n.m >= 0) & (n.m <= 330)].sort_values("m").drop_duplicates(["t", "sess"])          # 9:30 to 15:00, first of the day
pv = S.date.to_numpy()[n.sess - 1]
h = (n.kt - pd.Series(pv, n.index)).dt.total_seconds() / 60
e = n[n.earn & (h >= 960) & (h <= 1050) & ~S.early.to_numpy()[n.sess - 1]].sort_values("kt").drop_duplicates(["t", "sess"])
names = sorted(set(a.t) | set(e.t))[part::parts]
print(len(a), len(e), len(names), flush=True)
A, E = [], []
sd = S.date.to_numpy()
for t in names:
    b = ms.read_bars(t, "2016-12-15", "2021-12-31", session="all", source="alpaca")
    assert b.index.max() < pd.Timestamp("2022-01-01")
    day = b.index.normalize(); m = (b.index.hour * 60 + b.index.minute - 570).to_numpy()
    g = {k: v for k, v in pd.Series(np.arange(len(b))).groupby(day.to_numpy()).agg(["min", "max"]).iterrows()}
    O, C, V = b.open.to_numpy(), b.close.to_numpy(), b.volume.to_numpy()
    seg = lambda dt: slice(int(g[dt]["min"]), int(g[dt]["max"]) + 1) if dt in g else None
    for r in a[a.t == t].itertuples():
        s = seg(pd.Timestamp(r.date))
        if s is None: continue
        mm, o, c, v = m[s], O[s], C[s], V[s]; reg = (mm >= 0) & (mm < 390); mm, o, c, v = mm[reg], o[reg], c[reg], v[reg]
        k = r.m
        i, j = np.searchsorted(mm, k), np.searchsorted(mm, k + 30)                 # bars before minute k; bars that ended by k+30
        if j == 0 or not len(mm): continue
        p0 = c[i - 1] if i > 0 else o[0]
        f = np.searchsorted(mm, k + 31); f2 = np.searchsorted(mm, k + 91)
        us = []; pre = []
        for q in range(1, 15):
            z = seg(pd.Timestamp(sd[r.sess - q])) if r.sess - q >= 0 else None
            if z is None: continue
            u, w = m[z], V[z]; us.append(w[(u >= k) & (u < k + 30)].sum()); pre.append(w[(u >= max(k - 30, 0)) & (u < k)].sum())
        A.append((t, r.sess, k, r.items, p0, c[j - 1], v[i:j].sum(), np.mean(us) if us else np.nan, v[(mm >= max(k - 30, 0)) & (mm < k)].sum(), np.mean(pre) if pre else np.nan,
                  o[f] if f < len(mm) and mm[f] <= k + 36 else np.nan, c[f2 - 1] if f2 > f else np.nan))
    for r in e[e.t == t].itertuples():
        s = seg(pd.Timestamp(sd[r.sess - 1])); s1 = seg(pd.Timestamp(r.date))
        if s is None or s1 is None: continue
        mm, o, c, v = m[s], O[s], C[s], V[s]
        ka = (r.kt - pd.Timestamp(sd[r.sess - 1])).total_seconds() / 60 - 570
        q = (mm >= ka) & (mm < 510); f = np.flatnonzero((mm >= 511) & (mm <= 540))
        r0 = mm < 390
        q1 = m[s1] < -5
        E.append((t, r.sess, ka, c[r0 & (mm >= 0)][-1] if (r0 & (mm >= 0)).any() else np.nan, c[q][-1] if q.any() else np.nan, (v[q] * c[q]).sum(), o[f[0]] if len(f) else np.nan,
                  C[s1][q1][-1] if q1.any() else np.nan, (V[s1][q1] * C[s1][q1]).sum()))
pd.DataFrame(A, columns=["t", "sess", "k", "items", "p0", "p30", "v30", "u30", "vb", "ub", "fin", "p90"]).to_parquet(OUT / f"insess_{part}.parquet")
pd.DataFrame(E, columns=["t", "sess", "ka", "c_prev", "ah", "ah_dv", "ah_in", "pm", "pm_dv"]).to_parquet(OUT / f"after_{part}.parquet")

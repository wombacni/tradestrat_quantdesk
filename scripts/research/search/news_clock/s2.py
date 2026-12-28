# ruff: noqa  (exploratory search code)
"""NC02 (8-K during the session), NC08 (industry peers), NC09 (after hours), and a correction of NC01/NC05: gaps less the list's median gap,
because on days when the whole market gaps most stocks 'gap without a filing'."""
from nc import *
d = load()
f10 = (d.m_earn < 30) | (d.m_oth < 30); none10 = ~f10 & ~d.prev8k; none = (d.m_earn >= 360) & (d.m_oth >= 360) & ~d.prev8k
ov = d.P_1000 > d.open
mg = d.gap.groupby([d.date, d.grp]).transform("median"); own = d.gap - mg
print("== NC01/NC05 with the stock's own gap (correction, counted)")
study(d, "NC01", "A2 own gap up held, filing", (own >= 1) & (d.gap >= 1) & ov & f10, "1000"); study(d, "NC01", "B2 own gap up held, no filing", (own >= 1) & (d.gap >= 1) & ov & none10, "1000")
study(d, "NC01", "C2 own gap down, no filing, bought", (own <= -1) & (d.gap <= -1) & none10, "1000")
study(d, "NC01", "D2 own gap down, no filing, over its open at 10:00, bought (cell of the table)", (own <= -1) & (d.gap <= -1) & none10 & ov, "1000")
study(d, "NC05", "A2 own gap up, strong close, no filing", (own >= 1) & (d.gap >= 1) & (d.P_1530 > d.open) & (d.pos1530 >= .8) & (d.R_1530 >= 2) & none)

print("== NC02")
a = pd.concat([pd.read_parquet(p) for p in sorted(OUT.glob("insess_*.parquet"))])
x = a.merge(d, on=["t", "sess"]); x = x[~x.nofile]
x["mv"] = (x.p30 - x.p0) / x.atr; x["vr"] = x.v30 / x.u30
print("events", len(x), "median move in ATR", x.mv.abs().median().round(2), "median volume ratio after", x.vr.median().round(2), "share with move 0.5 ATR and volume 2x", ((x.mv.abs() >= .5) & (x.vr >= 2)).mean().round(3))
# comparison: other stocks from 31 minutes after acceptance: the nearest later clock of the table
clocks = [t for t in ("1000", "1030", "1100", "1200", "1300", "1400", "1500", "1530")]
import pyarrow.parquet as pq
key = pd.read_parquet(il.SCR / "key.parquet"); key = key[key.ok & (key.grp > 0) & key.date.isin(x.date.unique())]
o = []
for p, k in key.groupby("part"):
    z = pd.read_parquet(il.SCR / "parts" / p, columns=["date", "close", "dv20"] + ["F0_" + t for t in clocks]).iloc[k.row.to_numpy()]; z["grp"] = k.grp.to_numpy(); o.append(z[z.dv20 >= 5e6])
o = pd.concat(o); g = pd.concat({il_k: (o.close / o["F0_" + t] - 1) * 1e4 for t, il_k in zip(clocks, (30, 60, 90, 150, 210, 270, 330, 360))}, axis=1); g["date"], g["grp"] = o.date, o.grp
g = g.groupby(["date", "grp"]).mean(); ks = np.array(g.columns, float)
kin = (x.k + 31).to_numpy(float); row = g.reindex(pd.MultiIndex.from_arrays([x.date, x.grp])).to_numpy()
gd = np.array([np.interp(q, ks, r) if q > 30 else r[0] for q, r in zip(np.minimum(kin, 360), row)])
later = {h: (d[f"g{h}"] - 1).groupby([d.date, d.grp]).mean().reindex(pd.MultiIndex.from_arrays([x.date, x.grp])).to_numpy() for h in (1, 2, 3, 5)}
ex, raw = {}, {}
for h in HS:
    raw[h] = ((x.close / x.fin) * (1 if h == 0 else x[f"g{h}"]) - 1) * 1e4
    ex[h] = raw[h] - ((1 + gd / 1e4) * (1 + (0 if h == 0 else later[h])) - 1) * 1e4
x["hr"] = (x.p90 / x.fin - 1) * 1e4
def go(var, q, sg=1):
    y = x[q & x.fin.notna() & raw[3].notna()]; i = y.index
    return stats(d, "NC02", var, y, {h: sg * ex[h][i] for h in HS}, sg * raw[3][i], cost(y, np.minimum(y.k + 31, 385)), 3, sg * y.hr, "xr1530_3", sign=sg)
v = x.vr >= 2
go("A up 0.5 ATR, volume 2x", (x.mv >= .5) & v); go("C as A, S&P 400 and 600", (x.mv >= .5) & v & (x.grp > 1))
q = (x.mv >= 1) & v; print("B events", q.sum()); go("B up 1 ATR", q) if q.sum() >= 30 else write("NC02", "B up 1 ATR", f"only {q.sum()} events")
go("mirror: fall 0.5 ATR sold short", (x.mv <= -.5) & v, -1)

print("== NC08")
m = pd.read_parquet(il.STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "date", "industry", "known_from"]).dropna().sort_values("known_from").drop_duplicates(["label", "known_from"])
m = m.rename(columns={"label": "t"}); m["known_from"] = m.known_from.astype("datetime64[ns]"); d["date"] = d.date.astype("datetime64[ns]")
z = pd.merge_asof(d[["date", "t"]].assign(i=d.index).sort_values("date"), m[["known_from", "t", "industry"]], left_on="date", right_on="known_from", by="t"); d["ind"] = z.set_index("i").industry
rep = d[(d.m_earn < 30)].copy(); rep["q"] = rep.date.dt.to_period("Q").astype(str)
fd = rep.groupby(["ind", "q"]).date.rank(method="min"); rep["early"] = fd <= 3
hit = rep[(rep.gap >= 1) & (rep.R_1000 >= 3) & (rep.P_1000 > rep.open)]; bad = rep[rep.gap <= -1].groupby(["date", "ind"]).size()
def peers(h):
    k = h.groupby(["date", "ind"]).size(); k = k[~k.index.isin(bad.index)]
    return pd.MultiIndex.from_arrays([d.date, d.ind]).isin(k.index) & (d.grp > 1) & none10 & (own.abs() < .25)
print("reporters", len(hit), "industries", d.ind.nunique())
study(d, "NC08", "A small peers of any reporter that gapped up", peers(hit), "1000"); study(d, "NC08", "B of the first three reporters of the quarter", peers(hit[hit.early]), "1000"); study(d, "NC08", "C of a large reporter", peers(hit[hit.grp == 1]), "1000")

print("== NC09, before costs")
e = pd.concat([pd.read_parquet(p) for p in sorted(OUT.glob("after_*.parquet"))]); y = e.merge(d, on=["t", "sess"]); y = y[~y.nofile]
sf = y.c_prev / y.prevc; ok = (sf - 1).abs() < .02; print("after-hours price known", y.ah.notna().mean().round(2), "bought within 30 minutes", y.ah_in.notna().mean().round(2), "scale agrees", ok.mean().round(3)); y = y[ok]
ahm = (y.ah - y.prevc) / y.atr; night = (d.close / d.prevc - 1).groupby([d.date, d.grp]).mean().reindex(pd.MultiIndex.from_arrays([y.date.astype("datetime64[ns]"), y.grp])).to_numpy() * 1e4
for var, q in (("A up 1 ATR at 18:00", ahm >= 1), ("B down 1 ATR at 18:00", ahm <= -1)):
    s = y[q & y.ah_in.notna()]; r = {k: (s[c] / s.ah_in - 1) * 1e4 for k, c in (("open", "open"), ("10:00", "F1_1000"), ("close", "close"))}; ex9 = r["close"] - night[(q & y.ah_in.notna()).to_numpy()]
    mm, t = ct(ex9, s.date); o = dict(n_year=round(len(s) / YEARS), open=round(r["open"].mean(), 1), t_open=round(ct(r["open"], s.date)[1], 1), at_10=round(r["10:00"].mean(), 1), close=round(r["close"].mean(), 1), close_ex=round(mm, 1), t=round(t, 1), median_ex=round(ex9.median(), 1),
             ah_dollars_median_M=round(s.ah_dv.median() / 1e6, 1), by_year="/".join(str(round(v)) for v in ex9.groupby(s.date.dt.year).mean()), by_list="/".join(str(round(v)) for v in ex9.groupby(s.grp).mean()))
    print(var, o); write("NC09", var, o, "gross, no after-hours spread")
k = y[(ahm >= 1) & (y.open < y.ah)][["t", "sess"]]; q = pd.MultiIndex.from_frame(d[["t", "sess"]]).isin(pd.MultiIndex.from_frame(k))
study(d, "NC09", "C up 1 ATR at 18:00, opens lower than that, bought 10:01", q, "1000")

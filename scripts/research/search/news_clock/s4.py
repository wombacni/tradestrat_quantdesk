# ruff: noqa  (exploratory search code)
"""Follow-ups chosen AFTER the first look, counted: NC09 D (after-hours move goes on to the next morning, with worse fills), NC08 D (peers bought at 15:31)."""
from nc import *
from quantdesk import minute_store as ms
from build import sessions
d = load(); S = sessions(); sd = S.date.to_numpy()
e = pd.concat([pd.read_parquet(p) for p in sorted(OUT.glob("after_*.parquet"))]); y = e.merge(d, on=["t", "sess"]); y = y[~y.nofile & y.ah_in.notna()]; y["mv"] = (y.ah - y.prevc) / y.atr
y = y[y.mv.abs() >= 1].reset_index(drop=True); print(len(y))
o = []
for t, g in y.groupby("t"):
    b = ms.read_bars(t, "2017-01-25", "2021-12-31", session="post", source="alpaca"); assert b.index.max() < pd.Timestamp("2022-01-01")
    for r in g.itertuples():
        w = pd.Timestamp(sd[r.sess - 1]); z = b[w + pd.Timedelta("18:01:00"):w + pd.Timedelta("18:30:00")]; pre = b[w + pd.Timedelta("17:30:00"):w + pd.Timedelta("17:59:00")]
        o.append((r.Index, z.high.iloc[0], z.low.iloc[0], z.high.iloc[:3].max(), z.low.iloc[:3].min(), (z.close * z.volume).sum() / z.volume.sum(), (z.close * z.volume).sum(), ((pre.high - pre.low) / pre.close).mean() * 1e4, z.close.pct_change().abs().median() * 1e4))
y = y.join(pd.DataFrame(o, columns=["i", "h1", "l1", "h3", "l3", "vw", "dv", "hl", "jump"]).set_index("i"))
nx = pd.concat([pd.read_parquet(p, columns=["date", "t", "F1_0935", "F1_1000"]) for p in sorted((il.SCR / "parts").glob("*.parquet"))]).rename(columns={"F1_0935": "x0936", "F1_1000": "x1001"}); y = y.merge(nx, on=["date", "t"], how="left")
night = d.assign(r=(d.F1_1000 / d.prevc - 1) * 1e4).groupby(["date", "grp"]).r.mean().reindex(pd.MultiIndex.from_arrays([y.date, y.grp])).to_numpy()
hc = il.half(y, np.full(len(y), 31.))
print("dollars traded 18:01 to 18:30, median M", (y.dv / 1e6).median().round(3), "bar range 17:30-18:00 bp median", y.hl.median(), "median |change| between bars", y.jump.median())
for sg, l in ((1, "up"), (-1, "down (mirror)")):
    q = (y.mv * sg >= 1).to_numpy(); s = y[q]
    for fl, p in (("first price after 18:01", s.ah_in), ("average price 18:01 to 18:30", s.vw), ("worst price of the first bar", s.h1 if sg > 0 else s.l1), ("worst price of the first three bars", s.h3 if sg > 0 else s.l3)):
        r = sg * (s.x1001 / p - 1) * 1e4; ex = r - sg * night[q]; n = ex - hc[q]; m, t = ct(r, s.date); mn, tn = ct(n, s.date); big = s.dv >= 1e5
        o = dict(n_year=round(len(s) / YEARS), gross=round(m, 1), t=round(t, 1), net_ex=round(mn, 1), t_net=round(tn, 1), median_net=round(float(n.median()), 1), no_top1=round(float(n[n < n.quantile(.99)].mean()), 1), by_year="/".join(str(round(v)) for v in n.groupby(s.date.dt.year).mean()), by_list="/".join(str(round(v)) for v in n.groupby(s.grp).mean()), over_100k=f"{n[big].mean():.0f} ({big.sum()})", under_100k=f"{n[~big].mean():.0f} ({(~big).sum()})")
        print(l, fl, o); write("NC09", f"D {l} 1 ATR at 18:00, sold 10:01, {fl}", o, "follow-up after the first look; net = exit half-spread only, entry spread only through the fill")
m = pd.read_parquet(il.STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "date", "industry", "known_from"]).dropna().sort_values("known_from").drop_duplicates(["label", "known_from"]).rename(columns={"label": "t"})
m["known_from"] = m.known_from.astype("datetime64[ns]"); d["date"] = d.date.astype("datetime64[ns]"); z = pd.merge_asof(d[["date", "t"]].assign(i=d.index).sort_values("date"), m[["known_from", "t", "industry"]], left_on="date", right_on="known_from", by="t"); d["ind"] = z.set_index("i").industry
own = d.gap - d.gap.groupby([d.date, d.grp]).transform("median"); rep = d[d.m_earn < 30]; hit = rep[(rep.gap >= 1) & (rep.R_1000 >= 3) & (rep.P_1000 > rep.open)]; bad = rep[rep.gap <= -1].groupby(["date", "ind"]).size(); k = hit.groupby(["date", "ind"]).size(); k = k[~k.index.isin(bad.index)]
study(d, "NC08", "D as A, bought 15:31", pd.MultiIndex.from_arrays([d.date, d.ind]).isin(k.index) & (d.grp > 1) & (d.m_earn >= 360) & (d.m_oth >= 360) & ~d.prev8k & (own.abs() < .25), "1530", note="follow-up after the first look")

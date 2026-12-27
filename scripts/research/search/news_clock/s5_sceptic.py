# ruff: noqa  (exploratory search code)
"""Attack on NC09 D (after-hours move after results goes on to the next morning), and a replay of the clock prices and returns from raw bars. Counted."""
from nc import *
from quantdesk import minute_store as ms
from build import sessions
d = load(); S = sessions(); sd = S.date.to_numpy()
e = pd.concat([pd.read_parquet(p) for p in sorted(OUT.glob("after_*.parquet"))]); y = e.merge(d, on=["t", "sess"]); y = y[~y.nofile & y.ah.notna()].reset_index(drop=True); y["mv"] = (y.ah - y.prevc) / y.atr
y = y[y.mv.abs() >= .5].reset_index(drop=True); o = []
for t, g in y.groupby("t"):
    b = ms.read_bars(t, "2017-01-25", "2021-12-31", session="post", source="alpaca"); assert b.index.max() < pd.Timestamp("2022-01-01")
    for r in g.itertuples():
        w = pd.Timestamp(sd[r.sess - 1]); f = lambda a, z: b.open[w + pd.Timedelta(a):w + pd.Timedelta(z)]
        l = f("18:31:00", "19:00:00"); u = f("19:01:00", "19:55:00"); z = b[w + pd.Timedelta("18:01:00"):w + pd.Timedelta("18:30:00")]
        o.append((r.Index, l.iloc[0] if len(l) else np.nan, u.iloc[0] if len(u) else np.nan, z.high.iloc[0] if len(z) else np.nan))
y = y.join(pd.DataFrame(o, columns=["i", "in1831", "in1901", "h1"]).set_index("i"))
nx = pd.concat([pd.read_parquet(p, columns=["date", "t", "F1_0935", "F1_1000"]) for p in sorted((il.SCR / "parts").glob("*.parquet"))]).rename(columns={"F1_0935": "x0936", "F1_1000": "x1001"}); y = y.merge(nx, on=["date", "t"], how="left")
key = pd.MultiIndex.from_arrays([y.date, y.grp])
lst = {k: d.assign(r=(d[c] / d.prevc - 1) * 1e4).groupby(["date", "grp"]).r.mean().reindex(key).to_numpy() for k, c in (("open", "open"), ("x1001", "F1_1000"), ("close", "close"))}
def one(var, q, ent="h1", ext="x1001", log=True):
    s = y[q & y[ent].notna()]; L = lst.get(ext, lst["open"])[s.index]; r = (s[ext] / s[ent] - 1) * 1e4
    c = il.half(s, np.full(len(s), 31. if ext == "x1001" else 5. if ext != "close" else 385.)); n = r - L - c; m, t = ct(n, s.date); k = n.groupby(s.date.dt.year).mean()
    out = dict(n_year=round(len(s) / YEARS), net_ex=round(m, 1), t=round(t, 1), median=round(float(n.median()), 1), by_year="/".join(str(round(v)) for v in k), by_list="/".join(str(round(v)) for v in n.groupby(s.grp).mean()))
    print(var, out); write("NC09", "D check: " + var, out, "bought at the high of the first bar unless stated; exit half-spread") if log else None
    return s, n, r - c
for lo, hi in ((.5, 1), (1, 2), (2, 99)): one(f"up {lo} to {hi} ATR", (y.mv >= lo) & (y.mv < hi)); one(f"down {lo} to {hi} ATR, buyer's return", (y.mv <= -lo) & (y.mv > -hi))
u = y.mv >= 1
for l, q, a in (("bought 18:31", u, dict(ent="in1831")), ("bought 19:01", u, dict(ent="in1901")), ("sold at the open", u, dict(ext="open")), ("sold 9:36", u, dict(ext="x0936")), ("sold at the close", u, dict(ext="close")), ("at least 1M traded 16:00 to 18:00", u & (y.ah_dv >= 1e6), {}), ("at least 5M traded 16:00 to 18:00", u & (y.ah_dv >= 5e6), {})): one(l, q, **a)
s, n, r = one("headline again", u, log=False)
for sl in (10, 20):
    k = s.assign(r=r).sort_values(["date", "ah_dv"], ascending=[True, False]).groupby("date").head(sl); b = (k.r / 1e4).groupby(k.date).sum().div(sl).reindex(pd.DatetimeIndex(sd[(sd >= np.datetime64("2017-02-01"))]), fill_value=0); q = (1 + b).cumprod()
    o = dict(trades_year=round(len(k) / YEARS), nights_year=round(k.date.nunique() / YEARS), ann=round(b.mean() * 25200, 1), vol=round(b.std() * 1587, 1), sharpe=round(b.mean() / b.std() * 252**.5, 2), loss=round((q / q.cummax() - 1).min() * 100, 1), by_year="/".join(str(round(v * 100, 1)) for v in b.groupby(b.index.year).sum())); print("book", sl, o); write("NC09", f"D check: book of at most {sl} positions, each 1/{sl}", o)
print("half-year means", (n.groupby(s.date.dt.to_period("6M").astype(str) if False else s.date.dt.year.astype(str) + "H" + ((s.date.dt.month > 6) + 1).astype(str)).mean().round(0)).to_dict())
print("== replay"); rng = np.random.default_rng(3); x = d[(d.m_earn < 390) & d.g3.notna()].sample(250, random_state=3); bad = 0; dif = []
for r in x.itertuples():
    b = ms.read_bars(r.t, r.date, r.date + pd.Timedelta(days=9), source="alpaca"); q = b[b.index.normalize() == r.date]; f = q[q.index >= r.date + pd.Timedelta("15:31:00")]
    days = b.index.normalize().unique(); sf = q.split_factor.iloc[0]
    bad += abs(q.close.iloc[-1] / f.open.iloc[0] / (r.close / r.F1_1530) - 1) > 1e-4
    if len(days) > 3: dif.append(b[b.index.normalize() == days[3]].close.iloc[-1] / q.close.iloc[-1] / r.g3 - 1)
print("same-day differences", bad, "of", len(x), "; three-day return against minute closes: median", np.median(np.abs(dif)).round(5), "over 1%:", int((np.abs(dif) > .01).sum()))

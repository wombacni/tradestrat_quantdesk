# ruff: noqa  (exploratory search code)
"""NC10: the avoid list (earnings gap down 1 ATR, RV 3, still under the open at 10:00) laid over two books of the desk.
Additive measurement: gain = - weight x (return of the avoided stock less its list) over the time it is not held. Gain in bp of the book a year."""
from nc import *
d = load(); d["av"] = (d.gap <= -1) & (d.m_earn < 30) & (d.R_1000 >= 3) & (d.P_1000 < d.open) & ~d.nofile; d["av10"] = d.av & (d.P_1000 / d.prevc <= .9)
d["r1000_20"] = (d.close / d.F1_1000 * d.g20 - 1) * 1e4; d["xr1000_20"] = d.r1000_20 - d.groupby(["date", "grp"]).r1000_20.transform("mean")
for l, q in (("A all", d.av), ("C down 10%", d.av10), ("rest (down less than 10%)", d.av & ~d.av10)):
    x = d[q]; o = {f"D+{h}": f"{ct(x[f'xr1000_{h}'], x.date)[0]:.0f} (t {ct(x[f'xr1000_{h}'], x.date)[1]:.1f})" for h in (0, 1, 3, 5, 20)}; o["n_year"] = round(len(x) / YEARS)
    o["D+5 by year"] = "/".join(str(round(v)) for v in x.groupby(x.date.dt.year).xr1000_5.mean()); o["D+5 by list"] = "/".join(str(round(v)) for v in x.groupby("grp").xr1000_5.mean())
    print(l, o); write("NC10", f"avoided stocks after 10:01, {l}, less list", o)
c = pd.read_parquet(il.STORE / "ext/us_panel/close.parquet").loc[:"2021-12-31"]; days = c.index
def growth():                                   # total-return level with ends
    from build import us_panel, CUT
    p = us_panel.load(["sp400", "sp600", "r1000", "r2000"], start="2016-01-04", end=str(CUT.date()), lookback=0, extra=["SPY"], verify=False); pay = p.delisting("by_reason_v1")
    r = c.ffill().pct_change(fill_method=None).fillna(0.0); h = c.notna().to_numpy(); v = r.to_numpy(copy=True)
    for n, x in pay.items():
        if n in c.columns:
            j = c.columns.get_loc(n); k = np.flatnonzero(h[:, j]); k = k[-1] + 1 if len(k) else len(v)
            if k < len(v): v[k, j] = x if x == x else 0
    return pd.DataFrame(np.cumprod(1 + v, 0), days, c.columns)
G = growth()
def momentum():
    m = c.shift(21) / c.shift(252) - 1; ok = d.set_index(["date", "t"]).index; el = pd.DataFrame(False, index=days, columns=c.columns)
    e = d[["date", "t"]].assign(v=True).pivot(index="date", columns="t", values="v").reindex(index=days, columns=c.columns).fillna(False).astype(bool)
    last = [days[i] for i in range(len(days) - 1) if days[i].month != days[i + 1].month and days[i] >= pd.Timestamp("2017-02-01")]
    out = {}
    for s in last:
        s0 = s if e.loc[s].any() else days[days.get_loc(s) - 1]; k = m.loc[s].where(e.loc[s0]).dropna().nlargest(50); out[s] = {n: 1 / 50 for n in k.index}
    return out
u = pd.read_pickle("/private/tmp/claude-501/s/458681496549/scratchpad/search/us_stocks/v2/us23_S_books.pkl"); u = {pd.Timestamp(k): v for k, v in u.items() if k >= pd.Timestamp("2017-01-20")}
E = d[d.av][["date", "t", "grp", "av10", "xr1000_5", "xr1000_20", "F1_1000", "close", "rawprev", "dv20", "atr", "prevc", "R_0935"]].copy(); E["i"] = days.get_indexer(E.date)
E["half2"] = il.half(E, np.full(len(E), 31.)) + il.half(E, np.full(len(E), 385.))
grpG = None
elig = d[["date", "t", "grp"]]
def list_ret(i, j, g, cache={}):
    if (i, j, g) not in cache:
        n = elig[(elig.date == days[i]) & (elig.grp == g)].t; n = [q for q in n if q in G.columns]; cache[(i, j, g)] = float((G.iloc[j][n] / G.iloc[i][n]).mean() - 1)
    return cache[(i, j, g)]
import sys
for nm, bk in (("momentum 12-1, 50 stocks", momentum()), ("US23 c, 40 profitable calm small and mid caps", u)):
    if len(sys.argv) > 1 and not nm.startswith(sys.argv[1]): continue
    sig = sorted(bk); tr = [days.get_loc(s) + 1 for s in sig]; end = tr[1:] + [len(days) - 1]; yrs = (end[-1] - tr[0]) / 252
    buys, skip, held = 0, [], []
    prev = {}
    for k, s in enumerate(sig):
        b, a, z = bk[s], tr[k], end[k]
        new = set(b) - set(prev); buys += len(new)
        x = E[E.t.isin(new) & (E.i <= a) & (E.i > a - 5)]
        for r in x.itertuples():                     # bought at the close of a although on the list: wait until D+5, or skip the month
            e5, e20 = min(r.i + 5, len(days) - 1), min(a + 20, len(days) - 1)
            f = lambda j: (G[r.t].iloc[j] / G[r.t].iloc[a] - 1 - list_ret(a, j, r.grp)) * 1e4 if j > a and G[r.t].iloc[a] > 0 else 0.0
            skip.append((r.date, r.av10, b[r.t], f(e5), f(e20)))
        y = E[E.t.isin(b) & (E.i > a) & (E.i <= z)]
        held += [(r.date, r.av10, b[r.t], r.xr1000_5, r.half2) for r in y.itertuples()]
        prev = b
    S = pd.DataFrame(skip, columns=["date", "av10", "w", "x5", "x20"]); Hh = pd.DataFrame(held, columns=["date", "av10", "w", "x5", "c"]).dropna()
    print("==", nm, "years", round(yrs, 1), "purchases a year", round(buys / yrs))
    for l, q, h in (("A not bought within five sessions", S, None), ("C as A, down 10% only", S[S.av10.astype(bool)], None), ("B holders out for five sessions", None, Hh), ("B down 10% only", None, Hh[Hh.av10.astype(bool)])):
        if len(q if h is None else h) == 0: print("  ", l, "no case"); write("NC10", f"{nm}: {l}", "no case"); continue
        if h is None:
            o = dict(cases=len(q), cases_a_year=round(len(q) / yrs, 1), delay_gain_bp_a_year=round(-(q.w * q.x5).sum() / yrs, 1), skip_month_gain_bp_a_year=round(-(q.w * q.x20).sum() / yrs, 1), mean_x5=round(q.x5.mean(), 0), t=round(ct(q.x5, q.date)[1], 1), mean_x20=round(q.x20.mean(), 0), t20=round(ct(q.x20, q.date)[1], 1))
        else:
            o = dict(cases=len(h), cases_a_year=round(len(h) / yrs, 1), gain_gross_bp_a_year=round(-(h.w * h.x5).sum() / yrs, 1), gain_net_bp_a_year=round((h.w * (-h.x5 - h.c)).sum() / yrs, 1), mean_x5=round(h.x5.mean(), 0), t=round(ct(h.x5, h.date)[1], 1), cost=round(h.c.mean(), 0))
        print("  ", l, o); write("NC10", f"{nm}: {l}", o)

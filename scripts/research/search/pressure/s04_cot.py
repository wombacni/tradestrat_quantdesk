# ruff: noqa
"""P12 crowded speculators: CFTC net non-commercial positions, traded at the first close after the publication day. Cut at 2021-12-31."""
import sys
from lib import *
sys.path.insert(0, str(HERE.parents[2] / "nl" / "data"))
import loaders_xasset as lx
M = {"SPY": "13874A", "IEF": "043602", "GLD": "088691", "USO": "067651", "FXE": "099741"}
px = lx.load_etf_panel("adj_close", sorted(M), start=None, end="2021-12-31"); assert px.index.max() <= CUT
r = px.pct_change(fill_method=None)
tb = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date")["dtb3"][:"2021-12-31"]
bill = tb.reindex(r.index.union(tb.index)).ffill().reindex(r.index).shift(1).bfill() / 100 / 252
d = pd.read_parquet(STORE / "ext/futures_proxies/clean/cot_legacy.parquet").reset_index(); d = d[(d.report_date <= CUT) & (d.available <= CUT)]
W = {k: pd.DataFrame(0., r.index, list(M)) for k in "ABC"}; live = pd.DataFrame(False, r.index, list(M))
for t, c in M.items():
    x = d[d.market_code == c].sort_values("report_date").drop_duplicates("report_date", keep="last")
    s = (x.noncomm_long - x.noncomm_short) / x.open_interest
    z = (s - s.rolling(156, min_periods=104).mean()) / s.rolling(156, min_periods=104).std()
    sig = pd.DataFrame({"A": z < -1, "B": z <= 1.5, "C": s.diff(4) > 0, "ok": z.notna()}).astype(float).set_axis(pd.DatetimeIndex(x.available)).groupby(level=0).last()
    p = sig.reindex(sig.index.union(r.index)).ffill().reindex(r.index).shift(1).fillna(0)     # close of the first session after the publication day
    live[t] = (p.ok > 0) & r[t].notna()
    for k in "ABC": W[k][t] = p[k].where(live[t], 0)
start = live.all(axis=1).idxmax(); n = live.loc[start:].sum(axis=1)
print("from", start.date(), "publication basis", d.basis.value_counts().to_dict())
R, b = r.loc[start:].fillna(0), bill.loc[start:]
ex = R.sub(b, axis=0); yr = len(R) / 252
for k in "ABC":
    w = W[k].loc[start:]; h = w.shift(1).fillna(0); to = w.diff().abs().fillna(0)
    for cst in (5e-4, 1e-3):
        e = (h * ex).sum(axis=1) / 5 - (to * cst).sum(axis=1).shift(1).fillna(0) / 5                    # over T-bills, equal money
        base = (ex * h.mean()).sum(axis=1) / 5                                             # the same average share of each fund, always held
        a = e - base; m, t = nw(a.to_numpy(), 10)
        if cst == 5e-4:
            one = {c: f"{(h[c]*ex[c] - ex[c]*h[c].mean() - to[c].shift(1).fillna(0)*cst).mean()*25200:.1f}" for c in M}
            half = [round(a[a.index < "2014"].mean() * 25200, 2), round(a[a.index >= "2014"].mean() * 25200, 2)]
            o = dict(exposure=round(float(h.mean().mean()), 2), trades_year=round(to.sum().sum() / yr), excess_bills=round(e.mean() * 25200, 2), sharpe=round(e.mean() / e.std() * 252**.5, 2), over_same_exposure=round(m * 25200, 2), t=round(t, 1), halves=half, by_fund=one)
        else: o["over_same_exposure_2x"] = round(m * 25200, 2)
    print("P12", k, o); write("P12", {"A": "A hold if z under -1", "B": "B hold unless z over 1.5", "C": "C hold if 4-week change up"}[k], o, "percent a year", period=f"{start.date()}..2021-12")
q = ex.mean(axis=1); print("always held", round(q.mean() * 25200, 2), round(q.mean() / q.std() * 252**.5, 2))

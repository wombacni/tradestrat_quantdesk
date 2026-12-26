# ruff: noqa: E501
"""EA08, EA10, EA12 long, EA15, EA16: nights, VIX funds, rotating hedge, oil curve, duration."""
import numpy as np
import pandas as pd
from lib import (
    DEV_END,
    bill,
    french_market,
    loaders,
    lx,
    prices,
    rebalance_days,
    report,
    run,
    trial,
    yahoo_index,
)

sel = set(__import__("sys").argv[1:]) or {"8", "10", "12", "15", "16"}
fr = french_market()
mk = fr["mkt_rf"] + fr["rf"]

if "8" in sel:
    n8 = ["GLD", "SLV", "GDX", "EEM", "TLT", "EFA", "IWM", "SPY"]
    c, o = prices(n8), prices(n8, "adj_open")
    rf = bill(c.index)
    night, day, full = o / c.shift(1) - 1, c / o - 1, c.pct_change(fill_method=None)
    print("gross a year, night / session, from 2006-06")
    print(pd.DataFrame({"night": night["2006-06":].mean() * 252, "session": day["2006-06":].mean() * 252}).round(3).T.to_string())
    for nm, s, st in [("V1 GLD nights", ["GLD"], "2004-11-19"), ("V2 mix of five, nights", ["GLD", "SLV", "GDX", "EEM", "TLT"], "2006-05-23")]:
        x = night[s].mean(axis=1).loc[st:]
        b = full[s].mean(axis=1)
        # money is in the fund over night only: one buy at the close, one sale at the open; no bill interest
        o1 = report(nm + " 2bp", x - 4e-4, rf, b, x2=x - 8e-4)
        trial("EA08", nm, o1, "2 bp a side, double 4 bp; open price of the daily bar")
        report(nm + " gross", x, rf, b)

if "10" in sel:
    v = prices(["SVXY", "VIXM", "VIXY"])
    r = v.pct_change(fill_method=None)
    rf = bill(v.index)
    vx = yahoo_index("_iVIX").reindex(v.index)
    v3 = yahoo_index("_iVIX3M").reindex(v.index)
    spy = prices(["SPY"])["SPY"].pct_change(fill_method=None)
    lever = pd.Series(np.where(v.index <= "2018-02-27", -1.0, -0.5), v.index)
    # equity put into the short leg: VIX exposure of 20% of the account; hedge by trailing beta of VIXM on VIXY
    bm = r.VIXM.rolling(63).cov(r.VIXY) / r.VIXY.rolling(63).var()
    t = pd.DataFrame({"SVXY": 0.2 / lever.abs(), "VIXM": 0.2 / bm})
    W = rebalance_days(v.index, "W")
    st = "2012-01-06"
    run("V1 SVXY and VIXM, neutral, weekly", t.where(W).loc[st:], r.loc[st:], rf.loc[st:], spy, "EA10")
    run("V2 only when VIX below VIX3M, daily", t.mul((vx < v3).astype(float), axis=0).where(W | ((vx < v3) != (vx < v3).shift(1))).loc[st:], r.loc[st:], rf.loc[st:], spy, "EA10")

if "12" in sel:
    F = {}
    f = lambda m: lx.load_futures_returns(m).loc[:DEV_END]  # noqa: E731
    com = pd.concat({m: f(m) for m in ["CORN", "WHEAT", "SOYMEAL", "COTTON2", "SUGAR11", "LIVECOW", "HEATOIL", "SILVER", "COPPER", "CRUDE_W"]}, axis=1, sort=True)
    fx = pd.concat({m: f(m) for m in ["CAD", "CHF", "GBP", "JPY"]}, axis=1, sort=True)
    q = pd.DataFrame({"S": mk}).loc["1978-06-05":]
    rf = fr["rf"].reindex(q.index)
    q["BOND"] = f("US20").reindex(q.index).fillna(0) + rf
    q["GOLD"] = f("GOLD").reindex(q.index).fillna(0) + rf
    q["COMM"] = com.mean(axis=1).reindex(q.index).fillna(0) + rf
    q["USD"] = -fx.mean(axis=1).reindex(q.index).fillna(0) + rf
    q["BIL"] = rf
    h = ["BOND", "GOLD", "COMM", "USD", "BIL"]
    P = (1 + q).cumprod()
    fixed = .6 * q.S + .08 * q[h].sum(axis=1)
    m = P / P.shift(63) - 1
    t = ((m[h].rank(axis=1, ascending=False, method="first") <= 2).astype(float) * .2)
    t["S"] = .6
    t = t.where(rebalance_days(q.index, "W")).iloc[64:]
    x, _, _ = run("V1 long history 1978", t, q, rf, mk, "EA12")
    report("   against the fixed hedge mix", x, rf, fixed)
    for a, z in [("1978", "1990"), ("1991", "2005"), ("2006", "2021")]:
        report(f"   fixed mix, {a} to {z}", x.loc[a:z], rf, fixed)
    only = (t[h] / .4)
    x, _, _ = run("   the hedge sleeve alone", only, q, rf, q[h].mean(axis=1), "EA12")

if "15" in sel:
    e = lx.load_eia_futures()
    print(e["series"].unique()[:20]) if "series" in e else None
    k = e.pivot_table(index=e.index, columns="series", values="value").loc[:DEV_END]
    c1, c2 = [c for c in k.columns if "RCLC1" in c][0], [c for c in k.columns if "RCLC2" in c][0]
    p = prices(["USO", "USL"])
    r = p.pct_change(fill_method=None)
    rf = bill(p.index)
    s = (k[c1] > k[c2]).reindex(p.index).ffill().astype(float)
    for nm, u, st in [("V1 USO when the curve pays", "USO", "2006-04-11"), ("V2 USL when the curve pays", "USL", "2007-12-07")]:
        run(nm, pd.DataFrame({u: s}).where(s != s.shift(1)).loc[st:], r.loc[st:], rf.loc[st:], r[u], "EA15")

if "16" in sel:
    y = loaders.load_yield_curve("ust_gsw", "par", end=DEV_END).pivot(index="date", columns="maturity", values="yield_pct")
    b = {m: loaders.load_bond_returns_computed("ust_gsw", m, end=DEV_END) for m in (5, 10)}
    col = [c for c in b[5].columns if "ret" in c][0]
    q = pd.DataFrame({"B5": b[5][col], "B10": b[10][col]}).loc["1962":].fillna(0)
    rf = fr["rf"].reindex(q.index).fillna(0)
    ex = (1 + q.B10).cumprod() / (1 + rf).cumprod()
    slope = (y[10] - y[min(y.columns)]).reindex(q.index).ffill() > 0
    n = slope.astype(int) + (ex > ex.shift(252)).astype(int)
    t = pd.DataFrame({"B10": (n == 2).astype(float), "B5": (n == 1).astype(float)}).where(rebalance_days(q.index, "M")).iloc[252:]
    run("V1 slope and trend, 1963", t, q, rf, q.B10, "EA16")
    p = prices(["TLT", "IEF"])
    r = p.pct_change(fill_method=None)
    g = n.reindex(p.index).ffill()
    t = pd.DataFrame({"TLT": (g == 2).astype(float), "IEF": (g == 1).astype(float)}).where(rebalance_days(p.index, "M")).loc["2002-08-01":]
    run("V2 TLT, IEF, bills", t, r.loc["2002-08-01":], bill(p.index).loc["2002-08-01":], .5 * (r.TLT + r.IEF), "EA16")

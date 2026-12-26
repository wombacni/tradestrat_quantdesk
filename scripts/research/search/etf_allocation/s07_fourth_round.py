# ruff: noqa: E501
"""EA24 V3, EA26 to EA29."""
import sys

import numpy as np
import pandas as pd
from lib import (
    bill,
    french_market,
    loaders,
    lx,
    prices,
    rebalance_days,
    report,
    run,
    simulate,
    yahoo_index,
)
from s06_checks import funds, long_proxies

sel = set(sys.argv[1:]) or {"24", "26", "27", "28", "29"}
fr = french_market()
mk = fr["mkt_rf"] + fr["rf"]
b10 = loaders.load_ust10_computed().loc[:"2021-12-31"]["ret"]

if "24" in sel:
    y = lx.load_fred(["DBAA", "DGS10"], end="2021-12-31", as_of_available=True)
    y = y.pivot_table(index=y.index, columns="series", values="value") if "series" in y else y
    y = y.ffill()
    sp = (y["DBAA"] - y["DGS10"]).dropna()
    s = (sp < sp.rolling(50).mean()).astype(float).where(sp.rolling(50).mean().notna())
    q = pd.DataFrame({"S": mk, "B": b10}).loc["1986-01-01":].dropna(subset=["S"]).fillna(0)
    s = s.reindex(q.index, method="ffill").dropna()
    ch = s != s.shift(1)
    t = pd.DataFrame({"S": s, "B": 1 - s}).where(ch)
    x, _, _ = run("V3 Baa spread, stocks or 10-year", t, q, fr["rf"].reindex(q.index), mk, "EA24")
    for a, z in [("1986", "1997"), ("1998", "2007-08"), ("2007-09", "2021")]:
        report(f"   {a} to {z}", x.loc[a:z], fr["rf"], mk)
    report("   against half and half", x, fr["rf"], .5 * mk + .5 * b10.reindex(mk.index).fillna(0))
    ix = (1 + q.S).cumprod()
    s = (ix > ix.rolling(50).mean()).astype(float).reindex(s.index)
    run("   plain: price 50 days, 10-year", pd.DataFrame({"S": s, "B": 1 - s}).where(s != s.shift(1)), q, fr["rf"].reindex(q.index), mk, "EA24")

if "26" in sel:
    p = prices(["SPY", "VIXY"])
    r = p.pct_change(fill_method=None)
    rf = bill(p.index)
    s = (yahoo_index("_iVIX").reindex(p.index) > yahoo_index("_iVIX3M").reindex(p.index)).astype(float).loc["2011-01-05":]
    ch = s != s.shift(1)
    for nm, z in [("V1 SPY and 10% VIXY when inverted", .10), ("V2 5%", .05)]:
        run(nm, pd.DataFrame({"SPY": 1 - z * s, "VIXY": z * s}).where(ch), r, rf, r.SPY, "EA26")

if "27" in sel:
    q, rf = long_proxies()
    g = lx.load_futures_returns("GOLD").loc[:"2021-12-31"]
    q = pd.DataFrame({"S": mk, "B": b10, "G": g}).loc["1975-04-02":].dropna(subset=["S"]).fillna(0)
    rf = fr["rf"].reindex(q.index)
    q["G"] += rf
    c = q.S.rolling(126).corr(q.B)
    n = (c < 0).astype(float).where(c.notna())
    fixed = .6 * q.S + .4 * q.B
    W = rebalance_days(q.index, "W")
    for nm, k in [("V1 bonds, else gold", "G"), ("V2 bonds, else bills", None)]:
        t = pd.DataFrame({"S": .6, "B": .4 * n, **({k: .4 * (1 - n)} if k else {})}, index=q.index)
        x, _, _ = run(nm, t.where(W & n.notna()).iloc[126:], q, rf, mk, "EA27")
        report("   against 60/40 fixed", x, rf, fixed)
        report("   against 60 stocks, 20 bonds, 20 gold", x, rf, .6 * q.S + .2 * q.B + .2 * q.G)

if "28" in sel:
    ix = (1 + mk).cumprod()
    dd = (ix / ix.cummax() - 1).to_numpy()
    on, st = np.zeros(len(dd)), 0.0
    for i, d in enumerate(dd):
        st = 1.0 if d <= -.20 else (0.0 if d >= 0 else st)
        on[i] = st
    e = pd.Series(1 + .5 * on, mk.index)
    t = e.to_frame("M").where((e != e.shift(1)) | rebalance_days(mk.index, "M"))
    x, ex, _ = run("V1 1.5 times after a 20% fall", t, pd.DataFrame({"M": mk}), fr["rf"], mk, "EA28", spread=.014)
    m = float(ex.M.mean())
    con, _, _ = simulate(pd.DataFrame({"M": m}, index=mk.index).where(rebalance_days(mk.index, "M")), pd.DataFrame({"M": mk}), fr["rf"], spread=.014)
    report(f"   against constant {m:.2f}", x, fr["rf"], con)

if "29" in sel:
    H = ["S", "BOND", "GOLD", "COMM", "USD", "BIL"]
    for nm, (q, rf), st, lev in [("V1 long 1979", long_proxies(), "1979-01-02", 1), ("V2 funds 2008", funds(), "2008-01-31", 1), ("V3 long, 1.5 times", long_proxies(), "1979-01-02", 1.5)]:
        P = (1 + q[H].fillna(0)).cumprod().where(q[H].notna())
        m = P / P.shift(63) - 1
        w = (m.rank(axis=1, ascending=False, method="first") <= 2).astype(float).where(m.notna()) * .5 * lev
        W = rebalance_days(q.index, "W") & w.notna().all(axis=1)
        x, _, _ = run(nm, w.where(W).loc[st:], q, rf, q.S, "EA29", spread=.014)
        report("   against the equal mix of six", x, rf, q[H].mean(axis=1))
        if "long" in nm:
            for a, z in [("1979", "1990"), ("1991", "2005"), ("2006", "2021")]:
                report(f"   {a} to {z}", x.loc[a:z], rf, q.S)

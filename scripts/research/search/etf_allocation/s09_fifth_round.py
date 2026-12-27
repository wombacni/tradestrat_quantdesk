# ruff: noqa: B023, E501
"""EA30, EA33 to EA35, the EA21 replication for foreign investors and the look-back mix."""
import sys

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
    sharpe,
    simulate,
    trial,
)
from s06_checks import H, funds, long_proxies, trend_share

sel = set(sys.argv[1:]) or {"30", "33", "34", "35", "21"}
fr = french_market()
mk = fr["mkt_rf"] + fr["rf"]


def eras(x, rf, b, cuts):
    print("    eras SR rule/bench: " + "  ".join(f"{a}-{z} {sharpe(x.loc[a:z], rf):.2f}/{sharpe(b.reindex(x.index).loc[a:z], rf):.2f}" for a, z in cuts))


if "30" in sel:
    p = prices(["SPY", "UPRO", "TMF"])
    r = p.pct_change(fill_method=None)
    rf = bill(p.index)
    qd = pd.Series(p.index.to_period("Q"), p.index)
    qd = qd != qd.shift(-1)
    t = pd.DataFrame({"UPRO": .55, "TMF": .45}, index=p.index)
    t = t.where(qd | (p.index == "2009-07-01")).loc["2009-06-26":]
    run("V1 UPRO 55, TMF 45", t, r, rf, r.SPY, "EA30")
    b30 = loaders.load_bond_returns_computed("ust_gsw", 30, end=DEV_END)["ret"]
    b10 = loaders.load_bond_returns_computed("ust_gsw", 10, end=DEV_END)["ret"]
    b = b30.reindex(mk.index).fillna(b10.reindex(mk.index)).loc["1962":].fillna(0)
    m, f = mk.loc["1962":], fr["rf"].loc["1962":]
    c = .014 / 252
    q = pd.DataFrame({"U": 3 * m - 2 * (f + c), "T": 3 * b - 2 * (f + c)})
    qd = pd.Series(q.index.to_period("Q"), q.index)
    x, _, _ = run("V2 simulated 1962", pd.DataFrame({"U": .55, "T": .45}, index=q.index).where(qd != qd.shift(-1)), q, f, mk, "EA30")
    eras(x, fr["rf"], mk, [("1962", "1981"), ("1982", "1999"), ("2000", "2021")])

if "33" in sel:
    i = loaders.load_french("49_industry_portfolios_daily", "vw_returns_daily").loc[:DEV_END]
    d = i[["Food", "Drugs", "Util"]].mean(axis=1).reindex(mk.index)
    s = (trend_share(mk) >= .5).astype(float).iloc[200:]
    q = pd.DataFrame({"M": mk, "D": d}).loc[s.index]
    x, _, _ = run("V1 market or defensives 1927", pd.DataFrame({"M": s, "D": 1 - s}).where(rebalance_days(s.index, "W")), q, fr["rf"], mk, "EA33")
    eras(x, fr["rf"], mk, [("1927", "1945"), ("1946", "1969"), ("1970", "1989"), ("1990", "2005"), ("2006", "2021")])
    report("   against defensives always", x, fr["rf"], d)
    report("   against half and half", x, fr["rf"], .5 * d + .5 * mk)
    p = prices(["SPY", "XLP", "XLV", "XLU"])
    r = p.pct_change(fill_method=None)
    s = (trend_share(r.SPY) >= .5).astype(float).loc["1999-01-04":]
    t = pd.DataFrame({"SPY": s, **{k: (1 - s) / 3 for k in ("XLP", "XLV", "XLU")}}).where(rebalance_days(s.index, "W"))
    run("V2 SPY or XLP XLV XLU", t, r, bill(p.index), r.SPY, "EA33")

if "34" in sel:
    def ratio(a, b, st):
        z = ((1 + a.fillna(0)).cumprod() / (1 + b.fillna(0)).cumprod())
        s = (z > z.rolling(100).mean()).astype(float).loc[st:]
        return pd.DataFrame({"A": s, "B": 1 - s}).where(rebalance_days(s.index, "W")), pd.DataFrame({"A": a, "B": b})

    p = prices(["SPY", "QQQ"])
    r = p.pct_change(fill_method=None)
    t, q = ratio(r.QQQ, r.SPY, "1999-08-02")
    x, _, _ = run("V1 QQQ or SPY by ratio", t, q, bill(p.index), r.SPY, "EA34")
    report("   against half and half", x, bill(p.index), .5 * r.SPY + .5 * r.QQQ)
    g = loaders.load_french("6_portfolios_2x3_daily", "vw_returns_daily").loc[:DEV_END]
    print("    ", list(g.columns))
    a, b = g[[c for c in g.columns if "BIG" in c.upper() and ("LOBM" in c.upper() or "BM1" in c.upper())][0]], g[[c for c in g.columns if "BIG" in c.upper() and ("HIBM" in c.upper() or "BM3" in c.upper())][0]]
    t, q = ratio(a, b, "1927-01-03")
    h = .5 * a + .5 * b
    x, _, _ = run("V2 large growth or value 1927", t, q, fr["rf"], h, "EA34")
    eras(x, fr["rf"], h, [("1927", "1945"), ("1946", "1969"), ("1970", "1989"), ("1990", "2005"), ("2006", "2021")])

if "35" in sel:
    y = lx.load_fred(["DTWEXM", "DTWEXAFEGS"], end=DEV_END)
    y = y.ffill(limit=3) if "DTWEXM" in y else y
    d = y["DTWEXM"].dropna()
    n = y["DTWEXAFEGS"].dropna()
    k = d.index.intersection(n.index)[-1]
    d = pd.concat([d, n.loc[n.index > k] * d[k] / n[k]])
    f = loaders.french_intl_factors("developed_ex_us", "daily", "ff3").loc[:DEV_END]
    e = (f["mkt_rf"] + f["rf"]).reindex(mk.loc["1990-07-02":].index).fillna(0)
    low = (d < d.rolling(200).mean()).astype(float)
    s = low.reindex(e.index, method="ffill").loc["1990-07-02":]
    q = pd.DataFrame({"X": e, "U": mk.reindex(e.index)})
    h = .5 * q.X + .5 * q.U
    x, _, _ = run("V1 ex US while the dollar falls", pd.DataFrame({"X": s, "U": 1 - s}).where(rebalance_days(s.index, "W")), q, fr["rf"], mk, "EA35")
    report("   against half and half", x, fr["rf"], h)
    eras(x, fr["rf"], h, [("1990", "2000"), ("2001", "2010"), ("2011", "2021")])
    p = prices(["SPY", "EFA"])
    r = p.pct_change(fill_method=None)
    s = low.reindex(p.index, method="ffill").loc["2001-08-28":]
    x, _, _ = run("V2 EFA or SPY", pd.DataFrame({"EFA": s, "SPY": 1 - s}).where(rebalance_days(s.index, "W")), r, bill(p.index), r.SPY, "EA35")
    report("   against half and half", x, bill(p.index), .5 * r.SPY + .5 * r.EFA)


def rule(q, lev=1.0, looks=(63,), stock_trend=True):
    P = (1 + q[H].fillna(0)).cumprod().where(q[H].notna())
    t = sum((P / P.shift(n)).rank(axis=1, ascending=False, method="first").le(2).astype(float).where(P.shift(n).notna()) for n in looks) * .2 / len(looks)
    t["S"] = .6 * trend_share(q.S) if stock_trend else .6
    return (t * lev).where(rebalance_days(q.index, "W") & t.notna().all(axis=1))


if "21" in sel:
    cu, rfu = long_proxies()
    pol = loaders.load_policy_rates()
    fx = lx.load_fred(["DEXUSUK", "DEXJPUS", "DEXUSEU"], end=DEV_END, as_of_available=False)
    fx = fx.ffill(limit=3)
    base = {"UK": ("^FTSE", "boe_curves", ["GB"], 1 / fx["DEXUSUK"], "1984-04-03"), "Japan": ("^N225", "jgb_mof", ["JP"], fx["DEXJPUS"], "1986-07-08"),
            "Germany": ("^GDAXI", "bund_curve", ["DE", "XM"], 1 / fx["DEXUSEU"], "1999-01-05")}
    for c, (ix, ds, ar, usd, st) in base.items():
        s = lx.load_index_daily([ix], end=DEV_END)["close"].dropna()
        s = s[s.index >= st]
        d = s.index
        g = usd.dropna().reindex(d.union(usd.dropna().index)).ffill().reindex(d).pct_change().fillna(0)  # dollar in local money
        lr = pol[pol.area.isin(ar)].set_index("date")["rate"].sort_index()
        lr = lr[~lr.index.duplicated(keep="last")]
        rf = (lr.reindex(d.union(lr.index)).ffill().reindex(d).shift(1).bfill() / 100 / 365 * pd.Series(d, d).diff().dt.days.fillna(1))
        lvl = lambda z: (1 + z).cumprod().reindex(d.union(z.index)).ffill().reindex(d).pct_change().fillna(0)  # noqa: E731
        q = pd.DataFrame({"S": s.pct_change(), "BOND": lvl(loaders.load_bond_returns_computed(ds, 10, end=DEV_END)["ret"].fillna(0))})
        for k in ("GOLD", "COMM"):
            q[k] = (1 + lvl(cu[k])) * (1 + g) - 1
        q["USD"] = (1 + lvl(rfu)) * (1 + g) - 1
        q["BIL"] = rf
        q = q.iloc[1:]
        rf = rf.iloc[1:]
        for nm, lev in [("unlevered", 1.0), ("1.5 times", 1.5)]:
            x, _, _ = run(f"replication {c}, {nm}", rule(q, lev), q, rf, q.S, "EA21", spread=.014, note="price index without dividends except DAX")
        fixed = .6 * q.S + .08 * q[H].sum(axis=1)
        y, _, _ = simulate(rule(q, 1.0, stock_trend=False), q, rf)
        o = report(f"   EA12 form, {c}, against fixed mix", y, rf, fixed)
        trial("EA12", f"replication {c}", o, "against the fixed hedge mix")
        mb = .6 * q.S + .4 * q.BOND
        x, _, _ = simulate(rule(q, 1.0), q, rf)
        report("   EA21 unlevered against 60/40", x, rf, mb)
    for lab, (q, rf), st in [("long 1980", (cu, rfu), "1979-07-01"), ("funds 2008", funds(), "2008-04-30")]:
        x, _, _ = run(f"look-back mix x1.5, {lab}", rule(q, 1.5, (21, 63, 126, 252)).loc[st:], q, rf, q.S, "EA21", spread=.014)
        if lab.startswith("long"):
            eras(x, rf, q.S, [("1979", "1990"), ("1991", "2005"), ("2006", "2021")])
        y = ((1 + x).groupby(x.index.year).prod() - 1)
        b = ((1 + q.S.reindex(x.index)).groupby(x.index.year).prod() - 1)
        print("    worst five years of the index, rule beside:", {int(k): (round(float(b[k]), 2), round(float(y[k]), 2)) for k in b.nsmallest(5).index}, "worst years of the rule:", {int(k): round(float(v), 2) for k, v in y.nsmallest(3).items()})

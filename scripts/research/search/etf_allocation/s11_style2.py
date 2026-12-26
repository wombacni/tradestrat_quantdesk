# ruff: noqa: B023, E501
"""EA37, EA38 and the neighbours of EA34 and EA36."""
import itertools
import sys

import pandas as pd
from lib import (
    DEV_END,
    bill,
    french_market,
    loaders,
    prices,
    rebalance_days,
    report,
    run,
    sharpe,
    simulate,
    trial,
)
from s06_checks import H, funds, long_proxies
from s08_days import days

fr = french_market()
mk = fr["mkt_rf"] + fr["rf"]
rfl = fr["rf"]


def share(a, b, looks=(100,)):
    d = a.dropna().index.intersection(b.dropna().index)
    z = (1 + a.reindex(d)).cumprod() / (1 + b.reindex(d)).cumprod()
    return sum((z > z.rolling(n).mean()).astype(float) for n in looks).where(z.rolling(max(looks)).mean().notna()) / len(looks)


g = loaders.load_french("6_portfolios_2x3_daily", "vw_returns_daily").loc[:DEV_END]
LG, LV, SG, SV = g["BIG LoBM"], g["BIG HiBM"], g["SMALL LoBM"], g["SMALL HiBM"]
p = prices(["IWF", "IWD", "IWO", "IWN", "SPY", "EEM", "EFA", "EWJ", "EZU", "XLY", "XLP", "XLK", "XLU", "XLE", "XLF", "XLI", "XLV", "GLD", "SLV", "HYG", "LQD", "TLT", "IEF"])
r = p.pct_change(fill_method=None)
rf = bill(p.index)

if "37" in sys.argv:
    for nm, (a, b, c, d), f, cost, m in [("V1 French corners", (LG, LV, SG, SV), rfl, 1e-3, mk), ("V2 IWF IWD IWO IWN", (r.IWF, r.IWD, r.IWO, r.IWN), rf, 5e-4, r.SPY)]:
        big, sm = .5 * a + .5 * b, .5 * c + .5 * d
        z = share(big, sm)
        s1, s2 = share(a, b), share(c, d)
        t = pd.DataFrame({"a": z * s1, "b": z * (1 - s1), "c": (1 - z) * s2, "d": (1 - z) * (1 - s2)}).dropna()
        q = pd.DataFrame({"a": a, "b": b, "c": c, "d": d})
        x, _, _ = run(nm, t.where(rebalance_days(t.index, "W")), q.loc[t.index], f, m, "EA37", cost=cost)
        report("   against the four held", x, f, q.mean(axis=1))

if "38" in sys.argv:
    pairs = [("EEM", "EFA"), ("EWJ", "EZU"), ("XLY", "XLP"), ("XLK", "XLU"), ("XLE", "XLF"), ("XLI", "XLV"), ("GLD", "SLV"), ("HYG", "LQD"), ("TLT", "IEF")]
    X, Hh, rows = [], [], []
    for a, b in pairs:
        s = share(r[a], r[b]).dropna()
        t = pd.DataFrame({a: s, b: 1 - s}).where(rebalance_days(s.index, "W"))
        x, _, _ = simulate(t, r[[a, b]].loc[s.index], rf)
        h = .5 * r[a] + .5 * r[b]
        o = report(f"{a}/{b}", x, rf, h, quiet=True)
        rows.append(f"{a}/{b} {o['start'][:4]} SR {o['sr']:.2f}/{o['b_sr']:.2f} t {o['t']:.1f}")
        X.append(x)
        Hh.append(h.reindex(x.index))
    print("; ".join(rows))
    x, h = pd.concat(X, axis=1).dropna().mean(axis=1), pd.concat(Hh, axis=1).dropna().mean(axis=1)
    trial("EA38", "V1 nine fund pairs", report("V1 nine fund pairs", x, rf, h), "against both halves held")
    i = loaders.load_french("10_industry_portfolios_daily", "vw_returns_daily").loc[:DEV_END]
    w = pd.DataFrame(0.0, i.index, i.columns)
    prs = list(itertools.combinations(i.columns, 2))
    for a, b in prs:
        s = share(i[a], i[b])
        w[a] += s / len(prs)
        w[b] += (1 - s) / len(prs)
    x, _, _ = run("V2 45 industry pairs 1926", w.dropna().where(rebalance_days(w.dropna().index, "W")), i.loc[w.dropna().index], rfl, i.mean(axis=1), "EA38")
    report("   from 2000", x.loc["2000":], rfl, i.mean(axis=1))

if "n" in sys.argv:
    a, b = r.IWF, r.IWD
    for nm, st, looks, wd in [("IWF/IWD from 2004", "2004", (100,), 4), ("IWF/IWD from 2010", "2010", (100,), 4), ("IWF/IWD mean of 50 to 200", "2000", (50, 100, 150, 200), 4)] + [(f"IWF/IWD weekday {w}", "2000", (100,), w) for w in range(4)]:
        s = share(a, b, looks).dropna().loc[st:]
        x, _, _ = simulate(pd.DataFrame({"A": s, "B": 1 - s}).where(days(s.index, wd)), pd.DataFrame({"A": a, "B": b}).loc[s.index], rf)
        o = report(nm, x, rf, .5 * a + .5 * b, quiet=True)
        print(f"{nm:30s} ret {o['ret']:.1%} half {o['b_ret']:.1%} SR {o['sr']:.2f}/{o['b_sr']:.2f} a {o['alpha']:.1%} t {o['t']:.1f} ahead {o['years_ahead']}")
        trial("EA34", "check " + nm, o, "against half and half")
    s = share(LG, LV, (50, 100, 150, 200)).dropna()
    x, _, _ = simulate(pd.DataFrame({"A": s, "B": 1 - s}).where(days(s.index, 4)), pd.DataFrame({"A": LG, "B": LV}).loc[s.index], rfl)
    trial("EA34", "French mean of 50 to 200", report("French mean of 50 to 200", x, rfl, .5 * LG + .5 * LV), "against half and half")

if "36" in sys.argv:
    for lab, (q, f), a, b, st in [("long 1979", long_proxies(), LG, LV, "1979-07-01"), ("funds 2008", funds(), r.IWF, r.IWD, "2008-04-30")]:
        q = q.assign(A=a.reindex(q.index), B=b.reindex(q.index))
        P = (1 + q[H].fillna(0)).cumprod().where(q[H].notna())
        rk = lambda n: (P / P.shift(n)).rank(axis=1, ascending=False, method="first").le(2).astype(float).where(P.shift(n).notna()) * .2  # noqa: E731
        fixed = .6 * q.S + .4 * q.BOND
        for nm, hl, sl, wd, lag in [("mixes", (21, 63, 126, 252), (50, 100, 150, 200), 4, 1)] + [(f"weekday {w}", (63,), (100,), w, 1) for w in range(4)] + [("three days later", (63,), (100,), 4, 4), ("hedge fixed", None, (100,), 4, 1)]:
            w = sum(rk(n) for n in hl) / len(hl) if hl else pd.DataFrame(.08, index=q.index, columns=H)
            s = share(a, b, sl).reindex(q.index)
            w["A"], w["B"] = .6 * s, .6 * (1 - s)
            t = w.where(days(q.index, wd) & w.notna().all(axis=1)).loc[st:]
            x, tn, _ = simulate(t, q, f, lag=lag)
            o = report(nm, x, f, q.S, tn, quiet=True)
            o2 = report(nm, x, f, fixed, quiet=True)
            print(f"{lab} {nm:18s} ret {o['ret']:.1%}/{o['b_ret']:.1%} vol {o['vol']:.1%} SR {o['sr']:.2f}/{o['b_sr']:.2f} dd {o['mdd']:.0%}/{o['b_mdd']:.0%} dSR [{o['dsr_lo']:.2f},{o['dsr_hi']:.2f}] a {o['alpha']:.1%} t {o['t']:.1f}; 60/40 ret {o2['b_ret']:.1%} SR {o2['b_sr']:.2f} dd {o2['b_mdd']:.0%} dSR [{o2['dsr_lo']:.2f},{o2['dsr_hi']:.2f}] t {o2['t']:.1f} turn {o['turn']:.0f}")
            trial("EA36", f"unlevered {lab}, {nm}", o, "no trend share; against stocks")
            if nm == "mixes":
                y, yb = [((1 + z.reindex(x.index)).groupby(x.index.year).prod() - 1) for z in (x, q.S)]
                print("   worst index years, rule beside", {int(k): (round(float(yb[k]), 2), round(float(y[k]), 2)) for k in yb.nsmallest(6).index}, "years ahead", int((y > yb).sum()), "of", len(y))
                print("   eras", {f"{c}-{d}": (round(sharpe(x.loc[c:d], f), 2), round(sharpe(q.S.reindex(x.index).loc[c:d], f), 2)) for c, d in [("1979", "1990"), ("1991", "2005"), ("2006", "2013"), ("2014", "2021")] if len(x.loc[c:d]) > 200})

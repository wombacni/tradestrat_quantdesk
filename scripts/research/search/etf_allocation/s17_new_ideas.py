# ruff: noqa: B023, E501
"""Second agent: first looks at EA39 to EA61 (variants fixed in the area file before the run).

python s17_new_ideas.py 39 40 ...   (no argument: all). ``go`` prints the rule against every comparison named."""
import sys

import numpy as np
import pandas as pd
from lib import (
    DEV_END,
    alpha_t,
    bill,
    cagr,
    french_market,
    loaders,
    lx,
    maxdd,
    prices,
    rebalance_days,
    sharpe,
    simulate,
    trial,
)

sel = set(sys.argv[1:])
fr = french_market()
mk, rfl = fr["mkt_rf"] + fr["rf"], fr["rf"]


def go(idea, nm, t, q, f, vs, freq="W", cost=5e-4):
    t = t.where(rebalance_days(t.index, freq) & t.notna().all(axis=1))
    x, tn, _ = simulate(t, q.loc[t.index], f, cost)
    x2, _, _ = simulate(t, q.loc[t.index], f, 2 * cost)
    s = []
    for k, b in vs.items():
        b = b.reindex(x.index)
        a, tt, be = alpha_t(x, b, f, 21)
        s.append(f"{k} {cagr(b):.1%} {sharpe(b, f):.2f} {maxdd(b):.0%} a {a:+.1%} t {tt:.1f} b {be:.2f}")
    b0 = next(iter(vs.values())).reindex(x.index)
    a, tt, _ = alpha_t(x, b0, f, 21)
    th = " ".join(f"{sharpe(x.iloc[c], f):.2f}/{sharpe(b0.iloc[c], f):.2f}" for c in np.array_split(np.arange(len(x)), 3))
    print(f"{idea} {nm} | {x.index[0].date()} ret {cagr(x):.1%} SR {sharpe(x, f):.2f} (2x {sharpe(x2, f):.2f}) dd {maxdd(x):.0%} turn {tn.mean() * 252:.1f} | " + " | ".join(s) + f" | thirds {th}")
    trial(idea, nm, dict(start=str(x.index[0].date()), end=str(x.index[-1].date()), ret=cagr(x), vol=float(x.std() * 252**.5), sr=sharpe(x, f), mdd=maxdd(x), b_sr=sharpe(b0, f), b_mdd=maxdd(b0), alpha=a, t=tt, turn=float(tn.mean() * 252), sr2=sharpe(x2, f)), "against " + next(iter(vs)))
    return x


def two(s, a, b):
    s = s.astype(float)
    return pd.DataFrame({a: s, b: 1 - s})


def on(s, ix):
    return s.dropna().reindex(ix.union(s.dropna().index)).ffill().reindex(ix)


def above(p, n=100):
    m = p.rolling(n).mean()
    return (p > m).astype(float).where(m.notna())


def R(ts):
    p = prices(ts)
    return p, p.pct_change(fill_method=None), bill(p.index)


def bond_from_yield(y, years=20):
    """Daily return of a par bond held one day, from its yield in percent."""
    y = y.dropna() / 100
    c, z = y.shift(1), y
    n = 2 * years
    px = c / z * (1 - (1 + z / 2) ** -n) + (1 + z / 2) ** -n
    return px - 1 + c * y.index.to_series().diff().dt.days / 365


fred = lambda s: lx.load_fred(s, end=DEV_END)  # noqa: E731
MAIN = sys.argv[0].endswith("s17_new_ideas.py")
want = lambda k: MAIN and (not sel or k in sel)  # noqa: E731

if want("39") or want("40"):
    p, r, f = R(["HYG", "IEF", "SPY"])
    y = fred(["DGS10", "DGS3MO", "DBAA"])
    sl = (y.DGS10 - y.DGS3MO).dropna()
    h = .5 * r.HYG + .5 * r.IEF
    ba = bond_from_yield(lx.load_fred("DBAA", end=DEV_END, as_of_available=False)["DBAA"])
    b10 = loaders.load_bond_returns_computed("ust_gsw", 10, end=DEV_END)["ret"]
    d = mk.loc["1986-01-03":].index
    q = pd.DataFrame({"Baa": ba.reindex(d).fillna(0), "T10": b10.reindex(d).fillna(0)})
    hq = q.mean(axis=1)
    if want("39"):
        go("EA39", "V1 HYG while the slope is above 1", two((on(sl, p.index) > 1).loc["2007-04-12":], "HYG", "IEF"), r, f, {"half": h, "HYG": r.HYG, "IEF": r.IEF})
        go("EA39", "V2 HYG while the slope is above its 200-day average", two(on(above(sl, 200), p.index).loc["2007-04-12":], "HYG", "IEF"), r, f, {"half": h})
        go("EA39", "V3 Baa bond or 10-year 1986, slope above 1", two(on(sl, d) > 1, "Baa", "T10"), q, rfl, {"half": hq, "Baa": q.Baa, "T10": q.T10})
    if want("40"):
        go("EA40", "V1 HYG while SPY is above its 100 days", two(above(p.SPY).loc["2007-04-12":], "HYG", "IEF"), r, f, {"half": h, "SPY": r.SPY, "HYG": r.HYG})
        go("EA40", "V2 Baa bond or 10-year 1986", two(above((1 + mk).cumprod()).reindex(d), "Baa", "T10"), q, rfl, {"half": hq, "stocks": mk, "Baa": q.Baa})

if want("41"):
    pol = loaders.load_policy_rates()
    rate = lambda ar: pol[pol.area.isin(ar)].sort_values("date").drop_duplicates("date", keep="last").set_index("date")["rate"]  # noqa: E731
    d = mk.loc["1999-01-05":].index
    fx = lx.load_fred(["DEXJPUS", "DEXUSEU", "DEXUSUK", "DEXSZUS", "DEXUSAL"], end=DEV_END, as_of_available=False)
    us, dt = on(rate(["US"]), d), d.to_series().diff().dt.days.fillna(1) / 36500
    T, Q = {}, {}
    for c, (ix, ar, col, inv) in {"JP": ("^N225", ["JP"], "DEXJPUS", 1), "DE": ("^GDAXI", ["XM"], "DEXUSEU", 0), "GB": ("^FTSE", ["GB"], "DEXUSUK", 0), "CH": ("^SSMI", ["CH"], "DEXSZUS", 1), "AU": ("^AXJO", ["AU"], "DEXUSAL", 0)}.items():
        lo = on(lx.load_index_daily([ix], end=DEV_END)["close"], d).pct_change().fillna(0)
        z = on(1 / fx[col] if inv else fx[col], d).pct_change().fillna(0)
        loc = on(rate(ar), d)
        Q[c + "h"] = lo + (us - loc).shift(1).fillna(0) * dt
        Q[c + "u"] = (1 + lo) * (1 + z) - 1
        s = (us > loc).astype(float)
        T[c + "h"], T[c + "u"] = s / 5, (1 - s) / 5
    Q, T = pd.DataFrame(Q), pd.DataFrame(T)
    hh, uu = Q.filter(like="h").mean(axis=1), Q.filter(like="u").mean(axis=1)
    x = go("EA41", "V1 five markets hedged by the interest gap", T, Q, rfl, {"half hedged": .5 * hh + .5 * uu, "always hedged": hh, "never": uu, "US": mk})
    p, r, f = R(["DXJ", "EWJ"])
    yen = on(1 / fx.DEXJPUS, p.index)
    s = ((on(rate(["US"]), p.index) > on(rate(["JP"]), p.index)) & (yen < yen.rolling(100).mean())).loc["2010-07-01":]
    go("EA41", "V2 DXJ or EWJ", two(s, "DXJ", "EWJ"), r, f, {"half": r[["DXJ", "EWJ"]].mean(axis=1), "DXJ": r.DXJ, "EWJ": r.EWJ})

if want("42"):
    p, r, f = R(["EMLC", "EMB", "IEF"])
    s = on(1 - above(fred("DTWEXEMEGS")["DTWEXEMEGS"].dropna()), p.index).loc["2010-07-26":]
    go("EA42", "V1 EMLC while the dollar falls, else EMB", two(s, "EMLC", "EMB"), r, f, {"half": r[["EMLC", "EMB"]].mean(axis=1), "EMB": r.EMB})
    go("EA42", "V2 else IEF", two(s, "EMLC", "IEF"), r, f, {"half": r[["EMLC", "IEF"]].mean(axis=1), "IEF": r.IEF})

if want("43"):
    p, r, f = R(["USO", "USL", "UNG", "UNL", "DBC", "BIL"])
    g = lambda a, b: ((p[a] / p[a].shift(63) - p[b] / p[b].shift(63)) > 0).astype(float).where(p[b].shift(63).notna())  # noqa: E731
    t = pd.DataFrame({"USO": .5 * g("USO", "USL"), "UNG": .5 * g("UNG", "UNL")}).loc["2010-04-07":]
    go("EA43", "V1 USO and UNG while the front fund leads", t, r, f, {"held": .5 * r.USO + .5 * r.UNG, "12-month funds held": .5 * r.USL + .5 * r.UNL})
    go("EA43", "V2 DBC while USO leads USL", pd.DataFrame({"DBC": g("USO", "USL")}).loc["2008-03-07":], r, f, {"DBC": r.DBC})

if want("44"):
    u = "EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWU EWW SPY".split()
    p, r, f = R(u)
    dv = prices(u, "dividend").reindex(p.index).fillna(0).rolling(252).sum() / prices(u, "close").reindex(p.index)
    dv = dv.where(p.shift(252).notna())
    m = p.shift(21) / p.shift(252) - 1
    for nm, sc in [("V1 best 4 of 18 countries by dividend yield", dv), ("V2 yield and momentum", dv.rank(axis=1) + m.rank(axis=1))]:
        go("EA44", nm, (sc.rank(axis=1, ascending=False, method="first") <= 4).astype(float).where(sc.notna().all(axis=1), np.nan).div(4).loc["1998-01-01":], r, f, {"equal mix": r[u].mean(axis=1), "SPY": r.SPY}, "M")

if want("45"):
    e = loaders.french_intl_factors("developed_ex_us", "daily", "ff3").loc[:DEV_END]
    d = mk.loc["1990-07-02":].index
    q = pd.DataFrame({"US": mk.reindex(d), "X": (e["mkt_rf"] + e["rf"]).reindex(d).fillna(0)})
    go("EA45", "V1 US or developed ex US 1990", two(above((1 + q.US).cumprod() / (1 + q.X).cumprod()), "US", "X"), q, rfl, {"half": q.mean(axis=1), "US": q.US})
    p, r, f = R(["SPY", "EFA"])
    go("EA45", "V2 SPY or EFA", two(above((p.SPY / p.EFA).dropna()), "SPY", "EFA"), r, f, {"half": r.mean(axis=1), "SPY": r.SPY})

nine = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
i49 = loaders.load_french("49_industry_portfolios_daily", "vw_returns_daily").loc[:DEV_END]
i10 = loaders.load_french("10_industry_portfolios_daily", "vw_returns_daily").loc[:DEV_END]
low = lambda q, n, k: (q.rolling(n).std().rank(axis=1, method="first") <= k).astype(float).where(q.rolling(n).std().notna()) / k  # noqa: E731

if want("46"):
    go("EA46", "V1 3 calmest of 10 industries 1926", low(i10, 63, 3).dropna(), i10, rfl, {"market": mk, "equal mix": i10.mean(axis=1), "NoDur Hlth Utils held": i10[[c for c in i10 if c in ("NoDur", "Hlth", "Utils")]].mean(axis=1)})
    p, r, f = R([*nine, "SPY"])
    go("EA46", "V2 3 calmest of 9 sector funds", low(r[nine], 63, 3).dropna(), r, f, {"SPY": r.SPY, "XLP XLV XLU held": r[["XLP", "XLV", "XLU"]].mean(axis=1)})


def same_month(q, k, years, need):
    mon = np.log1p(q).groupby(q.index.to_period("M")).sum(min_count=15)
    e = mon.sub(mon.mean(axis=1), axis=0)
    sc = e.groupby(e.index.month).transform(lambda v: v.shift(1).rolling(years, min_periods=need).mean())
    M = q.index[rebalance_days(q.index, "M").to_numpy()]
    t = {}
    for d in M:
        n = d.to_period("M") + 1
        if n in sc.index and sc.loc[n].notna().sum() >= .8 * q.shape[1]:
            t[d] = (sc.loc[n].rank(ascending=False, method="first") <= k).astype(float) / k
    return pd.DataFrame(t).T.reindex(q.index).ffill().dropna()


if want("47"):
    q = i49.loc["1930":]
    x = go("EA47", "V1 best 10 of 49 industries, same month", same_month(q, 10, 20, 10).loc["1950":], q.fillna(0), rfl, {"equal mix": q.mean(axis=1), "market": mk}, "M", 1e-3)
    print("     eras against the equal mix:", {a: tuple(round(v, 3) for v in alpha_t(x.loc[a:z], q.mean(axis=1), rfl, 21)[:2]) for a, z in [("1950", "1969"), ("1970", "1989"), ("1990", "2004"), ("2005", "2021")]})
    p, r, f = R([*nine, "SPY"])
    q = r[nine].dropna()
    go("EA47", "V2 best 3 of 9 sector funds, same month", same_month(q, 3, 20, 8), q, f, {"equal mix": q.mean(axis=1), "SPY": r.SPY}, "M")

if want("48"):
    q = i49.dropna(axis=1, thresh=int(.9 * len(i49)))
    P = (1 + q.fillna(0)).cumprod()
    br = (P > P.rolling(100).mean()).mean(axis=1).where(P.rolling(100).mean().notna().all(axis=1))
    v = q.rolling(252, min_periods=200).std().rank(axis=1, pct=True)
    hi, lo = (v > .5).astype(float), (v <= .5).astype(float)
    hi, lo = hi.div(hi.sum(axis=1), axis=0), lo.div(lo.sum(axis=1), axis=0)
    s = (br > .5).astype(float)
    t = hi.mul(s, axis=0) + lo.mul(1 - s, axis=0)
    ok = br.notna() & v.notna().any(axis=1)
    e1, _, _ = simulate(t.mul(0).add(hi * .5 + lo * .5).where(rebalance_days(q.index, "W") & ok).loc["1928":], q.fillna(0), rfl)
    x = go("EA48", "V1 risky or calm half of industries by breadth 1928", t.where(ok).loc["1928":], q.fillna(0), rfl, {"both halves": e1, "market": mk})
    print("     from 1970, 2000:", [tuple(round(k, 3) for k in alpha_t(x.loc[a:], e1, rfl, 21)[:2]) for a in ("1970", "2000")])
    p, r, f = R(nine)
    s = ((p > p.rolling(100).mean()).mean(axis=1) > .5).astype(float).where(p.rolling(100).mean().notna().all(axis=1))
    cy, de = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLY"], ["XLP", "XLU", "XLV"]
    go("EA48", "V2 cyclical or defensive sector funds by breadth", pd.DataFrame({c: s / 6 if c in cy else (1 - s) / 3 for c in nine}).dropna(), r, f, {"both halves": .5 * r[cy].mean(axis=1) + .5 * r[de].mean(axis=1), "defensive": r[de].mean(axis=1)})

if want("49"):
    w = loaders.load_french("10_portfolios_prior_12_2_daily", "vw_returns_daily").loc[:DEV_END]["Hi PRIOR"]
    t = low(i49.fillna(0).where(i49.notna()), 252, 10)
    t = t.where(t.sum(axis=1) > .5)
    calm, _, _ = simulate(t.where(rebalance_days(t.index, "M")).loc["1950":], i49.fillna(0), rfl)
    b10 = loaders.load_bond_returns_computed("ust_gsw", 10, end=DEV_END)["ret"]
    d = mk.loc["1963-07-01":].index
    q = pd.DataFrame({"W": w.reindex(d), "C": calm.reindex(d), "T": b10.reindex(d).fillna(0), "M": mk.reindex(d)})
    a = pd.DataFrame({"W": .5, "C": .5}, index=d)
    hb, _, _ = simulate(pd.DataFrame({"W": .5, "T": .5}, index=d).where(rebalance_days(d, "M")), q, rfl)
    print("     calm industries alone:", f"{cagr(q.C):.1%} SR {sharpe(q.C, rfl):.2f} dd {maxdd(q.C):.0%}, on the market a, t, beta", tuple(round(k, 2) for k in alpha_t(q.C, mk, rfl, 21)))
    x = go("EA49", "V1 half winners, half calm industries 1963", a, q, rfl, {"half Treasuries": hb, "market": mk}, "M")
    print("     Sharpe 1963-81, 1982-99, 2000-21, calm half and Treasury half:", [(round(sharpe(x.loc[s:e], rfl), 2), round(sharpe(hb.loc[s:e], rfl), 2)) for s, e in [("1963", "1981"), ("1982", "1999"), ("2000", "2021")]])
    for nm, cs, st in [("V2 half QQQ, half SDY XLP XLU XLV", ["SDY", "XLP", "XLU", "XLV"], "2006-01-03"), ("V3 half QQQ, half SPLV USMV", ["SPLV", "USMV"], "2011-10-21")]:
        p, r, f = R(["QQQ", "SPY", "IEF", *cs])
        ix = r.loc[st:].index
        hb, _, _ = simulate(pd.DataFrame({"QQQ": .5, "IEF": .5}, index=ix).where(rebalance_days(ix, "M")), r, f)
        go("EA49", nm, pd.DataFrame({"QQQ": .5, **dict.fromkeys(cs, .5 / len(cs))}, index=ix), r, f, {"half IEF": hb, "SPY": r.SPY, "half QQQ, half SPY": .5 * r.QQQ + .5 * r.SPY}, "M")

if want("50"):
    u = ["TLT", "IEF", "LQD", "HYG", "EMB", "TIP", "BIL"]
    p, r, f = R(u)
    m = (p / p.shift(63)).where(p.shift(63).notna().all(axis=1)).dropna()
    t = (m.rank(axis=1, ascending=False, method="first") <= 2).astype(float) / 2
    for nm, fq in [("V1 best 2 of 7 bond funds, weekly", "W"), ("V2 monthly", "M")]:
        x = go("EA50", nm, t, r, f, {"equal mix": r.mean(axis=1), "half LQD, half IEF": .5 * r.LQD + .5 * r.IEF, "HYG": r.HYG}, fq)
        print("     from 2010:", tuple(round(k, 3) for k in alpha_t(x.loc["2010":], r.mean(axis=1), f, 21)[:2]))

if want("52"):
    p, r, f = R(["TIP", "IEF", "DBC"])
    go("EA52", "V1 TIP while commodities rise, else IEF", two(above(p.DBC.dropna()).loc["2006-02-06":], "TIP", "IEF"), r, f, {"half": r[["TIP", "IEF"]].mean(axis=1), "IEF": r.IEF})

if want("54"):
    p, r, f = R(["GLD", "UUP"])
    s = on(1 - above(fred("DFII10")["DFII10"].dropna()), p.index)
    go("EA54", "V1 GLD while the real yield falls, else bills", pd.DataFrame({"GLD": s}).loc["2004-11-19":], r, f, {"GLD": r.GLD})
    go("EA54", "V2 else UUP", two(s.loc["2007-03-02":], "GLD", "UUP"), r, f, {"half": r.mean(axis=1), "GLD": r.GLD})

if want("55"):
    u = ["HYG", "LQD", "EMB", "MUB", "PFF"]
    p, r, f = R([*u, "IEF"])
    e = p[u].div(p.IEF, axis=0)
    e = e / e.shift(20) - 1
    z = (e - e.rolling(252).mean()) / e.rolling(252).std()
    hold = ((z < -2).astype(float).rolling(20).max() > 0).astype(float).where(z.notna().all(axis=1)).dropna()
    t = hold / 5
    t["IEF"] = 1 - t.sum(axis=1)
    x = go("EA55", "V1 credit funds after a 2 sd fall", t, r, f, {"IEF": r.IEF, "equal mix of five": r[u].mean(axis=1)}, "D")
    print("     share invested", round(float(hold.mean().mean()), 2), "active return by year against IEF:", ((x - r.IEF.reindex(x.index)).groupby(x.index.year).sum() * 100).round(1).to_dict())

if want("57"):
    ms = ["CAD", "CHF", "GBP", "JPY", "AUD", "EUR"]
    q = pd.DataFrame({m: lx.load_futures_returns(m) for m in ms}).loc["1977-06-14":DEV_END]
    q["USD"] = -q.mean(axis=1)
    f0 = rfl.reindex(q.index).ffill()
    P = (1 + q.fillna(0)).cumprod().where(q.notna().cummax())
    m = P / P.shift(63)
    t = (m.rank(axis=1, ascending=False, method="first") <= 2).astype(float).where(m.CAD.notna(), np.nan) / 2
    x = go("EA57", "V1 best 2 of 7 currencies 1977, futures", t.dropna(), q.fillna(0).add(f0, axis=0), f0, {"six held": q[ms].mean(axis=1) + f0, "bills": f0 + 1e-9 * mk.reindex(q.index).fillna(0)})
    print("     Sharpe by era:", [round(sharpe(x.loc[a:z], f0), 2) for a, z in [("1977", "1990"), ("1991", "2005"), ("2006", "2021")]])
    u = ["FXC", "FXF", "FXB", "FXY", "FXA", "FXE", "UUP"]
    p, r, f = R(u)
    m = (p / p.shift(63)).where(p.shift(63).notna().all(axis=1)).dropna()
    go("EA57", "V2 funds", (m.rank(axis=1, ascending=False, method="first") <= 2).astype(float) / 2, r, f, {"equal mix": r.mean(axis=1)})

if want("61"):
    g = loaders.load_french("6_portfolios_2x3_daily", "vw_returns_daily").loc[:DEV_END]
    y = fred("DGS10")["DGS10"].dropna()
    s = 1 - above(y)
    d = mk.loc["1962-06-01":].index
    q = pd.DataFrame({"G": g["BIG LoBM"], "V": g["BIG HiBM"]}).reindex(d)
    x = go("EA61", "V1 growth while yields fall 1962", two(on(s, d), "G", "V"), q, rfl, {"half": q.mean(axis=1)})
    from s11_style2 import share
    sw = share(q.G, q.V).dropna()
    print("     share of days on the side of the ratio rule:", round(float((sw == on(s, sw.index)).mean()), 2), "correlation of daily growth-value with the bond by era", [round((q.G - q.V).loc[a:z].corr(loaders.load_bond_returns_computed("ust_gsw", 10, end=DEV_END)["ret"].reindex(d).loc[a:z]), 2) for a, z in [("1962", "1999"), ("2000", "2021")]])
    p, r, f = R(["IWF", "IWD"])
    go("EA61", "V2 IWF while yields fall, else IWD", two(on(s, p.index).loc["2000-05-30":], "IWF", "IWD"), r, f, {"half": r.mean(axis=1)})

# ruff: noqa: B023, E501
"""Second round of the second agent: EA52 and EA40 checks, EA65 to EA68, second looks at EA29 and EA03."""
import sys

import pandas as pd
from lib import (
    DEV_END,
    alpha_t,
    cagr,
    loaders,
    lx,
    maxdd,
    prices,
    rebalance_days,
    sharpe,
    simulate,
    trial,
)
from s06_checks import funds, long_proxies
from s08_days import days
from s14_sceptic import nw
from s17_new_ideas import R, above, bond_from_yield, go, mk, on, rfl, two

sel = set(sys.argv[2:])
want = lambda k: k in sel  # noqa: E731


def log(idea, nm, x, b, f, note):
    a, t, be = alpha_t(x, b, f, 21)
    b = b.reindex(x.index)
    trial(idea, nm, dict(start=str(x.index[0].date()), end=str(x.index[-1].date()), ret=cagr(x), sr=sharpe(x, f), mdd=maxdd(x), b_sr=sharpe(b, f), b_mdd=maxdd(b), alpha=a, t=t), note)
    return f"{nm}: {cagr(x):.1%} SR {sharpe(x, f):.2f} dd {maxdd(x):.0%} against {cagr(b):.1%} {sharpe(b, f):.2f} {maxdd(b):.0%} a {a:+.1%} t {t:.1f} b {be:.2f}"


if want("52"):
    p, r, f = R(["TIP", "IEF", "DBC", "SCHP", "SCHR", "GSG", "SPY", "HYG"])
    oil = lx.load_fred("DCOILWTICO", end=DEV_END)["DCOILWTICO"].dropna()
    h = .5 * r.TIP + .5 * r.IEF
    x = go("EA52", "V2 TIP while crude rises, else IEF", two(on(above(oil), p.index).loc["2003-12-08":], "TIP", "IEF"), r, f, {"half": h, "IEF": r.IEF, "TIP": r.TIP})
    go("EA52", "V3 SCHP or SCHR by GSG", two(above(p.GSG.dropna()).loc["2010-08-06":], "SCHP", "SCHR"), r, f, {"half": r[["SCHP", "SCHR"]].mean(axis=1)})
    s = two(above(p.DBC.dropna()).loc["2006-02-06":], "TIP", "IEF")
    x, _, _ = simulate(s.where(rebalance_days(s.index, "W") & s.notna().all(axis=1)), r, f)
    act = (x - h.reindex(x.index)).loc["2007-04-12":]
    for c in (["SPY"], ["SPY", "HYG"]):
        co, t = nw(act.to_numpy(), r[c].sub(f, axis=0).reindex(act.index).to_numpy())
        print(f"     active return net of {c}: {co[0]:+.1%} t {t[0]:.1f}, betas {co[1:].round(2)}")
    co, t = nw(((r.TIP - r.IEF).loc[act.index]).to_numpy(), r[["SPY", "HYG"]].sub(f, axis=0).loc[act.index].to_numpy())
    print("     TIP minus IEF itself on SPY and HYG: betas", co[1:].round(2))
    for wd, lag in [(0, 1), (1, 1), (2, 1), (3, 1), (4, 4)]:
        y, _, _ = simulate(s.where(days(s.index, wd) & s.notna().all(axis=1)), r, f, lag=lag)
        print("     " + log("EA52", f"check weekday {wd} lag {lag}", y, h, f, "neighbour"))
    print("     active by year %:", (act.groupby(act.index.year).sum() * 100).round(1).to_dict())

if want("40"):
    p, r, f = R(["HYG", "LQD", "IEF", "SPY"])
    q = pd.DataFrame({"C": r[["HYG", "LQD"]].mean(axis=1), "IEF": r.IEF})
    go("EA40", "V3 HYG and LQD or IEF by SPY", two(above(p.SPY).loc["2007-04-12":], "C", "IEF"), q, f, {"half": q.mean(axis=1), "SPY": r.SPY})
    s = two(above(p.SPY).loc["2007-04-12":], "HYG", "IEF")
    x, _, _ = simulate(s.where(rebalance_days(s.index, "W")), r, f)
    print("     " + log("EA40", "check V1 from 2010", x.loc["2010":], r[["HYG", "IEF"]].mean(axis=1), f, "sub-period"))
    ba = bond_from_yield(lx.load_fred("DBAA", end=DEV_END, as_of_available=False)["DBAA"])
    b10 = loaders.load_bond_returns_computed("ust_gsw", 10, end=DEV_END)["ret"]
    d = mk.loc["1986-01-03":].index
    q = pd.DataFrame({"Baa": ba.reindex(d).fillna(0), "T10": b10.reindex(d).fillna(0)})
    s = two(above((1 + mk).cumprod()).reindex(d), "Baa", "T10")
    for lag in (1, 4, 10):
        x, _, _ = simulate(s.where(rebalance_days(d, "W")), q, rfl, lag=lag)
        print("     " + log("EA40", f"check V2 lag {lag}", x, q.mean(axis=1), rfl, "delay"), "| by decade t", [round(alpha_t(x.loc[a:z], q.mean(axis=1), rfl, 21)[1], 1) for a, z in [("1986", "1999"), ("2000", "2009"), ("2010", "2021")]])
    print("     autocorrelation of Baa minus 10-year daily", round((q.Baa - q.T10).autocorr(1), 2), "HYG minus IEF", round((r.HYG - r.IEF).autocorr(1), 2))

if want("65"):
    u = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
    p, r, f = R([*u, "SPY"])
    dv = prices(u, "dividend").reindex(p.index).fillna(0).rolling(252).sum() / prices(u, "close").reindex(p.index)
    dv = dv.where(p[u].shift(252).notna())
    z = dv / dv.rolling(1260).mean()
    go("EA65", "V1 3 of 9 sectors by own yield", (z.rank(axis=1, ascending=False, method="first") <= 3).astype(float).where(z.notna().all(axis=1)).div(3).loc["2004-12-31":], r, f, {"equal mix": r[u].mean(axis=1), "SPY": r.SPY}, "M")

if want("66"):
    y = lx.load_fred("BAA10Y", end=DEV_END)["BAA10Y"].dropna()
    g = loaders.load_french("6_portfolios_2x3_daily", "vw_returns_daily").loc[:DEV_END]
    d = mk.loc["1986-06-02":].index
    q = pd.DataFrame({"S": g[["SMALL LoBM", "ME1 BM2", "SMALL HiBM"]].mean(axis=1), "L": g[["BIG LoBM", "ME2 BM2", "BIG HiBM"]].mean(axis=1)}).reindex(d)
    go("EA66", "V1 small or large by the Baa spread 1986", two(on(1 - above(y), d), "S", "L"), q, rfl, {"half": q.mean(axis=1), "market": mk})
    p, r, f = R(["IWM", "SPY"])
    go("EA66", "V2 IWM or SPY", two(on(1 - above(y), p.index).loc["2000-05-30":], "IWM", "SPY"), r, f, {"half": r.mean(axis=1), "SPY": r.SPY})

if want("67"):
    y = lx.load_fred("DGS10", end=DEV_END)["DGS10"].dropna()
    i = loaders.load_french("49_industry_portfolios_daily", "vw_returns_daily").loc[:DEV_END][["Banks", "Util"]]
    d = mk.loc["1962-06-01":].index
    go("EA67", "V1 banks or utilities 1962", two(on(above(y), d), "Banks", "Util"), i.reindex(d), rfl, {"half": i.mean(axis=1), "market": mk})
    p, r, f = R(["XLF", "XLU"])
    go("EA67", "V2 XLF or XLU", two(on(above(y), p.index).loc["1998-12-23":], "XLF", "XLU"), r, f, {"half": r.mean(axis=1)})

if want("68"):
    oil = lx.load_fred("DCOILWTICO", end=DEV_END)["DCOILWTICO"].dropna()
    oil = oil[oil > 0]
    d = mk.loc["1986-03-03":].index
    s = on((oil < oil.shift(21)).astype(float).where(oil.shift(21).notna()), d)
    c = float(s.mean())
    go("EA68", "V1 stocks after a month of falling oil 1986", pd.DataFrame({"M": s}), pd.DataFrame({"M": mk}).loc[d], rfl, {f"constant {c:.2f}": rfl + c * (mk - rfl), "market": mk})

if want("29"):
    F = lambda m: lx.load_futures_returns(m).loc[:DEV_END]  # noqa: E731
    q0, f0 = long_proxies()
    q1, f1 = funds()
    p, r, _ = R(["EFA", "IEF", "IAU", "GSG", "UUP", "IWM"])
    alt_f = pd.DataFrame({"S": r.EFA, "BOND": r.IEF, "GOLD": r.IAU, "COMM": r.GSG, "USD": r.UUP, "BIL": f1})
    ex = lambda z: z.reindex(q0.index).fillna(0) + f0  # noqa: E731
    noen = pd.concat({m: F(m) for m in ["CORN", "WHEAT", "SOYMEAL", "COTTON2", "SUGAR11", "LIVECOW", "COPPER"]}, axis=1, sort=True).mean(axis=1)
    alt_l = q0.assign(BOND=ex(F("US10")), GOLD=ex(F("SILVER")), COMM=ex(noen)).loc["1982-09-01":]
    H = ["BOND", "GOLD", "COMM", "USD", "BIL"]
    A6 = ["S", *H]

    def rk(q, cols, n, k, each):
        P = (1 + q[cols].fillna(0)).cumprod().where(q[cols].notna())
        m = P / P.shift(n)
        return (m.rank(axis=1, ascending=False, method="first") <= k).astype(float).where(m.notna().all(axis=1)) * each

    def b29(q, f, looks=(63,), wd=4, st=None):
        t = sum(rk(q, A6, n, 2, .5) for n in looks) / len(looks)
        return simulate(t.where(days(q.index, wd) & t.notna().all(axis=1)).loc[st:], q, f)[0]

    def hed(q, f, wd=4, st=None):
        t = rk(q, H, 63, 2, .2).assign(S=.6)
        return simulate(t.where(days(q.index, wd) & t.notna().all(axis=1)).loc[st:], q, f)[0]

    for lab, q, f, st in [("long 1979", q0, f0, "1979-07-01"), ("funds 2008", q1, f1, "2008-04-30"), ("substitutes long 1982", alt_l, f0, "1983-01-01"), ("substitute funds 2008", alt_f, f1, "2008-04-30")]:
        eq, own = q[A6].mean(axis=1), .6 * q.S + .08 * q[H].sum(axis=1)
        x = b29(q, f, st=st)
        print(lab, "correlation with stocks", round(x.corr(q.S), 2))
        print("   " + log("EA29", f"second look {lab}", x, eq, f, "against the equal mix of six"))
        print("   " + log("EA29", f"second look {lab}, look-back mix", b29(q, f, (21, 63, 126, 252), st=st), eq, f, "against the equal mix of six"))
        w = [b29(q, f, wd=k, st=st) for k in range(5)]
        print("   weekday Sharpe", [round(sharpe(v, f), 2) for v in w], "t", [round(alpha_t(v, eq, f, 21)[1], 1) for v in w])
        for k, v in enumerate(w[:4]):
            log("EA29", f"second look {lab}, weekday {k}", v, eq, f, "neighbour")
        print("   " + log("EA12", f"second look {lab}, hedge rotation of EA36", hed(q, f, st=st), own, f, "60% stocks fixed, against its fixed mix"))

if want("03"):
    def trend2(ret):
        ix = (1 + ret.fillna(0)).cumprod()
        a = pd.concat([(ix > ix.rolling(n).mean()).astype(float) for n in (100, 150, 200, 250)], axis=1).mean(axis=1)
        return (2 * a).where(ix.rolling(250).mean().notna()).dropna()

    def bk(ret, f, w, wd=4):
        q = pd.DataFrame({"M": ret.fillna(0)}).loc[w.index]
        x, tn, e = simulate(w.to_frame("M").where(days(w.index, wd)), q, f, spread=.014)
        m = float(e.M.mean())
        c, _, _ = simulate(pd.DataFrame({"M": m}, index=w.index).where(days(w.index, wd)), q, f, spread=.014)
        return x, c, m, float(tn.mean() * 252)

    w = trend2(mk)
    for wd in (4, 0, 1, 2, 3):
        x, c, m, tn = bk(mk, rfl, w, wd)
        print(f"French 1927 weekday {wd} exposure {m:.2f} turnover {tn:.1f} " + log("EA03", f"second look French, share of four averages x2, weekday {wd}", x, c, rfl, "against a constant exposure of the same size"))
    x, c, _, _ = bk(mk, rfl, w)
    print("   by era against constant: ", {a: (round(sharpe(x.loc[a:z], rfl), 2), round(sharpe(c.loc[a:z], rfl), 2), f"{cagr(x.loc[a:z]):.1%}", f"{cagr(mk.loc[a:z]):.1%}", f"{maxdd(x.loc[a:z]):.0%}", round(alpha_t(x.loc[a:z], c, rfl, 21)[1], 1)) for a, z in [("1927", "1945"), ("1946", "1969"), ("1970", "1989"), ("1990", "2005"), ("2006", "2021")]})
    names = ["^GDAXI", "^FTSE", "^FCHI", "^N225", "^HSI", "^AXJO", "^GSPTSE", "^SSMI", "^AEX", "^BVSP", "^KS11", "^TWII"]
    rows = []
    for n in names:
        ret = lx.load_index_daily([n], end=DEV_END)["close"].dropna().pct_change()
        f = rfl.reindex(ret.index).ffill().fillna(0)
        x, c, m, _ = bk(ret, f, trend2(ret))
        a, t, _ = alpha_t(x, c, f, 21)
        log("EA03", f"second look {n}", x, c, f, "against a constant exposure of the same size")
        rows.append(dict(n=n, start=x.index[0].year, exp=m, ret=cagr(x), c_ret=cagr(c), held=cagr(ret.reindex(x.index)), sr=sharpe(x, f), c_sr=sharpe(c, f), dd=maxdd(x), c_dd=maxdd(c), h_dd=maxdd(ret.reindex(x.index)), a=a, t=t))
    print(pd.DataFrame(rows).round(2).to_string())

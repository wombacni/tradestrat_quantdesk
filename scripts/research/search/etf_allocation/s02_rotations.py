# ruff: noqa: E501
"""EA04 to EA07, EA11, EA12, EA14, EA16, EA17: rotations and timing rules on plain funds."""
import numpy as np
import pandas as pd
from lib import DEV_END, bill, french_market, loaders, prices, rebalance_days, report, run

U = ["SPY", "QQQ", "IWM", "EFA", "EEM", "VWO", "VGK", "EWJ", "VNQ", "GSG", "DBC", "GLD", "TLT", "IEF", "SHY", "LQD",
     "HYG", "AGG", "BND", "TIP", "UUP", "XLU", "JNK", "EMB", "PFF", "CWB", "BKLN", "XLE", "XLF", "XLK", "XLV", "XLI",
     "XLB", "XLY", "XLP", "SMH", "IBB", "ITB", "XRT", "KRE", "XME", "XOP", "OIH", "IYT", "IYR", "ITA", "IGV", "GDX"]
p = prices(U)
r = p.pct_change(fill_method=None)
for a, b in [("VWO", "EEM"), ("BND", "AGG"), ("GSG", "DBC")]:
    r[a] = r[a].fillna(r[b])
P = (1 + r.fillna(0)).cumprod().where(r.notna())
rf = bill(p.index)
D, W, M = (rebalance_days(p.index, k) for k in "DWM")
S6040 = 0.6 * r["SPY"] + 0.4 * r["IEF"]


def mom(n):
    return P / P.shift(n) - 1


def go(name, t, idea, st, bench=r["SPY"], second=S6040, **k):
    x, e, _ = run(name, t.loc[st:], r.loc[st:], rf.loc[st:], bench, idea, **k)
    if second is not None:
        o = report("    same against second benchmark", x, rf, second, quiet=True)
        print(f"      second benchmark: ret {o['b_ret']:.1%} SR {o['b_sr']:.2f} dd {o['b_mdd']:.0%} dSR [{o['dsr_lo']:.2f},{o['dsr_hi']:.2f}] a {o['alpha']:.1%} t {o['t']:.1f}")
    return x


def top(score, n, pos=None, frame=None):
    """Equal weight 1/n in the n best scores; ``pos`` False leaves the slot in bills."""
    ok = score.rank(axis=1, ascending=False, method="first") <= n
    if pos is not None:
        ok &= pos
    w = ok.astype(float) / n
    w[score.notna().sum(axis=1) < n] = np.nan
    return w


# EA04
s13612 = (12 * mom(21) + 4 * mom(63) + 2 * mom(126) + mom(252)) / 4
g12 = ["SPY", "QQQ", "IWM", "VGK", "EWJ", "VWO", "VNQ", "GSG", "GLD", "TLT", "HYG", "LQD"]


def daa(when):
    risky = top(s13612[g12], 6)
    bad = (s13612[["VWO", "BND"]] <= 0).sum(axis=1) / 2
    safe = top(s13612[["SHY", "IEF", "LQD"]], 1)
    t = risky.mul(1 - bad, axis=0).add(safe.mul(bad, axis=0), fill_value=0)
    t[risky.isna().any(axis=1)] = np.nan
    return t.where(when)


go("V1 DAA G12 monthly", daa(M), "EA04", "2008-04-30")
go("V2 DAA G12 weekly", daa(W), "EA04", "2008-04-30")
g4 = ["SPY", "EFA", "EEM", "AGG"]
anybad = (s13612[g4] <= 0).any(axis=1).astype(float)
v = top(s13612[g4], 1).mul(1 - anybad, axis=0).add(top(s13612[["LQD", "IEF", "SHY"]], 1).mul(anybad, axis=0), fill_value=0)
go("V3 VAA G4 monthly", v.where(M), "EA04", "2004-10-01")

# EA05
sig = (P["XLU"] / P["XLU"].shift(20) > P["SPY"] / P["SPY"].shift(20)).astype(float)
go("V1 XLU or SPY, 4 weeks", pd.DataFrame({"XLU": sig, "SPY": 1 - sig}).where(W), "EA05", "1999-02-01", second=0.5 * (r.XLU + r.SPY))
go("V2 TLT when XLU leads, else SPY", pd.DataFrame({"TLT": sig, "SPY": 1 - sig}).where(W), "EA05", "2002-08-01", second=0.5 * (r.TLT + r.SPY))
fr = french_market()
mk = fr["mkt_rf"] + fr["rf"]
i49 = loaders.load_french("49_Industry_Portfolios_daily", None) if False else None

# EA06
b10 = loaders.load_ust10_computed().loc[:DEV_END]["ret"]


def xts(s, b, f, when, names):
    ls, lb, lf = ((1 + z.fillna(0)).rolling(252).apply(np.prod, raw=True) for z in (s, b, f))
    up_s, up_b = ls > lf, lb > lf
    st = (up_s & up_b).astype(float)
    bo = (~up_s & up_b).astype(float)
    return pd.DataFrame({names[0]: st, names[1]: bo}).where(when)


go("V1 cross signals SPY IEF monthly", xts(r.SPY, r.IEF, rf, M, ["SPY", "IEF"]), "EA06", "2003-08-01")
go("V2 cross signals weekly", xts(r.SPY, r.IEF, rf, W, ["SPY", "IEF"]), "EA06", "2003-08-01")
q = pd.concat({"S": mk, "B": b10}, axis=1, sort=True).dropna(subset=["S"]).loc["1962-01-03":].fillna(0)
f3 = fr["rf"].reindex(q.index)
run("V3 cross signals 1963 to 2021", xts(q.S, q.B, f3, rebalance_days(q.index, "M"), ["S", "B"]).iloc[252:], q, f3, mk, "EA06")
ts = ((1 + q.S).rolling(252).apply(np.prod, raw=True) > (1 + f3).rolling(252).apply(np.prod, raw=True)).astype(float)
run("plain: stock trend, bonds else, 1963", pd.DataFrame({"S": ts, "B": 1 - ts}).where(rebalance_days(q.index, "M")).iloc[252:], q, f3, mk, "EA06")

# EA07
u14 = ["SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ", "TLT", "IEF", "LQD", "HYG", "GLD", "DBC", "UUP", "TIP"]
sc = ((mom(21) + mom(63) + mom(126) + mom(252)) / 4)[u14]
ew = r[u14].mean(axis=1)
w7 = top(sc, 4, sc > 0)
go("V1 top 4 of 14 weekly", w7.where(W), "EA07", "2008-04-30", second=ew)
go("V2 top 4 of 14 monthly", w7.where(M), "EA07", "2008-04-30", second=ew)
iv = 1 / r[u14].rolling(63).std()
w73 = (w7 > 0) * iv
w73 = w73.div(w73.sum(axis=1).replace(0, np.nan), axis=0).mul((w7 > 0).sum(axis=1) / 4, axis=0).fillna(0)
go("V3 weekly, inverse volatility", w73.where(w7.notna().all(axis=1) & W), "EA07", "2008-04-30", second=ew)

# EA11
c6 = ["HYG", "JNK", "EMB", "PFF", "CWB", "BKLN"]


def credit(s):
    have = r[c6].notna()
    n = have.sum(axis=1)
    on = (s & have).astype(float).div(n, axis=0)
    t = on.copy()
    t["IEF"] = (have.astype(float).div(n, axis=0) - on).sum(axis=1)
    ch = (t.diff().abs().sum(axis=1) > 1e-9)
    ch.loc["2008-04-30"] = True
    return t.where(ch)


hold = r[c6].mean(axis=1)
for nm, s in [("V1 own 20-day average", P[c6] > P[c6].rolling(20).mean()), ("V2 own 50-day average", P[c6] > P[c6].rolling(50).mean()),
              ("V3 SPY 20-day average", pd.DataFrame({c: P.SPY > P.SPY.rolling(20).mean() for c in c6}))]:
    go(nm, credit(s), "EA11", "2008-04-30", bench=hold, second=0.5 * hold + 0.5 * r.IEF)

# EA12
h = ["TLT", "GLD", "DBC", "UUP", "BIL"]
r["BIL"] = rf
P["BIL"] = (1 + rf).cumprod()
fixed = .6 * r.SPY + .08 * r[h].sum(axis=1)
for nm, n, when in [("V1 3-month, weekly", 63, W), ("V2 12-month, monthly", 252, M)]:
    t = top(mom(n)[h], 2) * .4
    t["SPY"] = np.where(t.notna().all(axis=1), .6, np.nan)
    go(nm, t.where(when), "EA12", "2008-03-31", second=fixed)

# EA14
ind = ["XLE", "XLF", "XLK", "XLV", "XLI", "XLB", "XLY", "XLP", "XLU", "SMH", "IBB", "ITB", "XRT", "KRE", "XME", "XOP", "OIH", "IYT", "IYR", "ITA", "IGV", "GDX"]
go("V1 industry funds, 1 month, weekly", top(mom(21)[ind], 5).where(W), "EA14", "2007-01-03", second=r[ind].mean(axis=1))

# EA16
cur = loaders.load_yield_curve("ust_gsw") if False else None

# EA17
mth = pd.Series(p.index.month, p.index)
tom = pd.Series(p.index, p.index).shift(-2).dt.month  # month of the day the position first earns
s = tom.isin([8, 9, 10, 11]).astype(float)
run("V1 TLT August to November", pd.DataFrame({"TLT": s}).where(s != s.shift(1)).loc["2002-08-01":], r.loc["2002-08-01":], rf.loc["2002-08-01":], r.TLT, "EA17")
s2 = pd.Series(q.index, q.index).shift(-2).dt.month.isin([8, 9, 10, 11]).astype(float)
run("V2 10-year August to November 1962", pd.DataFrame({"B": s2}).where(s2 != s2.shift(1)), q, f3, q.B, "EA17")

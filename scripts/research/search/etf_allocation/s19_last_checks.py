# ruff: noqa: B023, E501
"""Which substitute takes the hedge rotation away (one at a time), EA52 without 2008, and the owner's week."""
import numpy as np
import pandas as pd
from lib import DEV_END, alpha_t, cagr, lx, prices, rebalance_days, report, sharpe, simulate, trial
from s06_checks import H, long_proxies
from s08_days import days
from s14_sceptic import nw, sets, weights
from s17_new_ideas import R, above, two

F = lambda m: lx.load_futures_returns(m).loc[:DEV_END]  # noqa: E731
q0, f0 = long_proxies()
ex = lambda z: z.reindex(q0.index).fillna(0) + f0  # noqa: E731
noen = pd.concat({m: F(m) for m in ["CORN", "WHEAT", "SOYMEAL", "COTTON2", "SUGAR11", "LIVECOW", "COPPER"]}, axis=1, sort=True).mean(axis=1)
print("hedge rotation (40%) against its fixed mix, long set, from 1983, one hedge replaced or left out at a time")
base = {"as in EA36": {}, "10-year for 20-year bond": {"BOND": ex(F("US10"))}, "silver for gold": {"GOLD": ex(F("SILVER"))}, "commodities without energy and silver": {"COMM": ex(noen)}, "yen short for the dollar basket": {"USD": ex(-F("JPY"))}, "Swiss franc short": {"USD": ex(-F("CHF"))}}
for nm, ch in base.items():
    q = q0.assign(**ch).loc["1982-09-01":]
    P = (1 + q[H]).cumprod()
    t = (P / P.shift(63)).rank(axis=1, ascending=False, method="first").le(2).astype(float).where(P.shift(63).notna().all(axis=1)) * .2
    t["S"] = .6
    x, _, _ = simulate(t.where(days(q.index, 4) & t.notna().all(axis=1)).loc["1983":], q, f0)
    o = report(nm, x, f0, .6 * q.S + .08 * q[H].sum(axis=1), quiet=True)
    h2 = alpha_t(x.loc["2000":], .6 * q.S + .08 * q[H].sum(axis=1), f0, 21)
    print(f"   {nm:40s} SR {o['sr']:.2f}/{o['b_sr']:.2f} alpha {o['alpha']:+.1%} t {o['t']:.1f}; from 2000 {h2[0]:+.1%} t {h2[1]:.1f}")
    trial("EA12", f"second look, {nm}", o, "60% stocks, long set 1983, against the fixed mix")

p, r, f = R(["TIP", "IEF", "DBC"])
s = two(above(p.DBC.dropna()).loc["2006-02-06":], "TIP", "IEF")
x, tn, _ = simulate(s.where(rebalance_days(s.index, "W") & s.notna().all(axis=1)), r, f)
act = x - (.5 * r.TIP + .5 * r.IEF).reindex(x.index)
for nm, z in [("all", act), ("without 2008", act[act.index.year != 2008]), ("from 2009-07", act.loc["2009-07":])]:
    c, t = nw(z.to_numpy(), np.empty((len(z), 0)))
    print(f"EA52 active {nm}: {c[0]:+.1%} t {t[0]:.1f}")
    trial("EA52", f"check active return {nm}", dict(start=str(z.index[0].date()), end=str(z.index[-1].date()), alpha=c[0], t=t[0]), "against half and half")
print("EA52 switches a year", round(float((s.where(rebalance_days(s.index, "W")).dropna().TIP.diff().abs() > 0).sum() / len(x) * 252), 1), "from 2010 against the half mix", [round(sharpe(v.reindex(x.loc["2010":].index), f), 2) for v in (x, .5 * r.TIP + .5 * r.IEF)], cagr(x.loc["2010":]))

for lab, q, f, a, b, st in sets():
    w = weights(q, a, b)
    D = days(q.index, 4)
    t = w.where(D & w.notna().all(axis=1)).loc[st:].dropna()
    ch = t.diff().abs()
    st_sw, hd = (ch.A > 0), (ch[H].sum(axis=1) > 0)
    y = len(t) / 52
    print(f"{lab}: style switches a year {st_sw.sum() / y:.1f}, hedge changes a year {hd.sum() / y:.1f}, weeks with any change {(st_sw | hd).mean():.0%}, longest quiet run {int((~(st_sw | hd)).astype(int).groupby((st_sw | hd).cumsum()).sum().max())} weeks")
    if lab.startswith("funds"):  # only trade on a change (no weekly trimming)
        t2 = t[(st_sw | hd) | (np.arange(len(t)) == 0)]
        x1, n1, _ = simulate(t.reindex(q.index).loc[st:], q, f)
        x2, n2, _ = simulate(t2.reindex(q.index).loc[st:], q, f)
        print("   every week", round(sharpe(x1, f), 2), f"{cagr(x1):.1%}", "| orders only when a signal changes", round(sharpe(x2, f), 2), f"{cagr(x2):.1%}", round(float(n2.mean() * 252), 1))
        trial("EA36", "sceptic funds 2008: orders only when a signal changes", report("x", x2, f, q.S, quiet=True), "practice, not a new rule")
raw = prices(["IWF", "IWD", "TLT", "GLD", "DBC", "UUP", "BIL", "TIP", "IEF"], "close").iloc[-1]
dv = {"IWF": .6, "IWD": .6, "TLT": .2, "GLD": .2, "DBC": .2, "UUP": .2, "BIL": .2}
print("capital at which half a share is 1% of the book, end of 2021:", {k: int(round(raw[k] * 50, -2)) for k in dv}, "EA52", int(round(max(raw.TIP, raw.IEF) * 50, -2)))

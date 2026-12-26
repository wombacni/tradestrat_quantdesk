# ruff: noqa: E501
"""EA34 follow-up: growth or value by the trend of their ratio, and EA36 (EA21 with that stock sleeve)."""
import sys

import pandas as pd
from lib import (
    DEV_END,
    alpha_t,
    bill,
    french_market,
    loaders,
    prices,
    rebalance_days,
    report,
    run,
    simulate,
    trial,
)
from s06_checks import H, funds, long_proxies, trend_share

fr = french_market()
mk = fr["mkt_rf"] + fr["rf"]
rfl = fr["rf"]


def rule(a, b, n=100, freq="W"):
    d = a.dropna().index.intersection(b.dropna().index)
    a, b = a.reindex(d), b.reindex(d)
    z = (1 + a).cumprod() / (1 + b).cumprod()
    m = z.rolling(n).mean()
    s = (z > m).astype(float).where(m.notna()).dropna()
    return pd.DataFrame({"A": s, "B": 1 - s}).where(rebalance_days(s.index, freq)), pd.DataFrame({"A": a, "B": b}).loc[s.index]


def cell(nm, a, b, rf, log=True, lag=1, cost=5e-4, **k):
    t, q = rule(a, b, **k)
    x, tn, _ = simulate(t, q, rf, cost, lag=lag)
    h = q.mean(axis=1)
    o = report(nm, x, rf, h, tn, quiet=True)
    s = " ".join(f"{p:.2f}/{r:.2f}" for p, r in o["sub"])
    m = mk.reindex(x.index)
    a2, t2, _ = alpha_t(x, m, rf)
    print(f"{nm:36s} {o['start'][:4]} ret {o['ret']:.1%} half {o['b_ret']:.1%} mkt {(1 + m).prod() ** (252 / len(m)) - 1:.1%} | SR {o['sr']:.2f}/{o['b_sr']:.2f} dSR [{o['dsr_lo']:.2f},{o['dsr_hi']:.2f}] a {o['alpha']:.1%} t {o['t']:.1f}; vs market a {a2:.1%} t {t2:.1f} | dd {o['mdd']:.0%}/{o['b_mdd']:.0%} turn {o['turn']:.1f} | thirds {s} | ahead {o['years_ahead']} best {o['best_year']} {o['best_year_rel']:+.0%} of {o['rel_total']:+.0%}")
    if log:
        trial("EA34", nm, o, "against half and half of the pair")
    return x


p = prices(["IWF", "IWD", "IVW", "IVE", "VUG", "VTV", "SPY"])
r = p.pct_change(fill_method=None)
rf = bill(p.index)
g = loaders.load_french("6_portfolios_2x3_daily", "vw_returns_daily").loc[:DEV_END]
LG, LV, SG, SV = g["BIG LoBM"], g["BIG HiBM"], g["SMALL LoBM"], g["SMALL HiBM"]
if "a" in sys.argv:
    for nm, a, b in [("V3 IWF or IWD", "IWF", "IWD"), ("V3 IVW or IVE", "IVW", "IVE"), ("V3 VUG or VTV", "VUG", "VTV")]:
        cell(nm, r[a], r[b], rf)
    cell("French LG or LV from 2000-10", LG.loc["2000-05-26":], LV.loc["2000-05-26":], rfl)
    for n in (20, 50, 100, 150, 200, 252):
        cell(f"French LG or LV, {n} days", LG, LV, rfl, n=n)
    cell("French, monthly check", LG, LV, rfl, freq="M")
    cell("French, three days later", LG, LV, rfl, lag=4)
    cell("French, double cost", LG, LV, rfl, cost=1e-3)
    cell("French small growth or small value", SG, SV, rfl)
    cell("French small or large", g[["SMALL LoBM", "ME1 BM2", "SMALL HiBM"]].mean(axis=1), g[["BIG LoBM", "ME2 BM2", "BIG HiBM"]].mean(axis=1), rfl)
    x = cell("again V2", LG, LV, rfl, log=False)
    t, q = rule(LG, LV)
    h = q.mean(axis=1)
    rel = x - h.reindex(x.index)
    print("rule minus half and half, points a year by decade:", {int(k): round(float(v) * 252 * 100, 1) for k, v in rel.groupby(rel.index.year // 10 * 10).mean().items()})
    z = (LG - LV).loc["1927":]
    print("autocorrelation of growth minus value, lag 1, 2, 3, 5 days by era", {e: [round(float(z.loc[e:f].autocorr(k)), 3) for k in (1, 2, 3, 5)] for e, f in [("1927", "1962"), ("1963", "1999"), ("2000", "2021")]})
if "b" in sys.argv:
    for lab, (q, rf2), a, b, st in [("V1 long 1979", long_proxies(), LG, LV, "1979-07-01"), ("V2 funds 2008", funds(), r.IWF, r.IWD, "2008-03-31")]:
        t, _ = rule(a, b)
        P = (1 + q[H].fillna(0)).cumprod().where(q[H].notna())
        w = (P / P.shift(63)).rank(axis=1, ascending=False, method="first").le(2).astype(float).where(P.shift(63).notna()) * .2
        ts = trend_share(q.S)
        s, _ = rule(a, b, freq="D")
        w["A"], w["B"] = .6 * ts * s["A"], .6 * ts * s["B"]
        q = q.assign(A=a.reindex(q.index), B=b.reindex(q.index))
        x, _, _ = run(f"{lab}, 1.5 times", (w * 1.5).where(rebalance_days(q.index, "W") & w.notna().all(axis=1)).loc[st:], q, rf2, q.S, "EA36", spread=.014)
        w["A"], w["B"] = .6 * s["A"], .6 * s["B"]
        run(f"{lab}, no trend share, unlevered", w.where(rebalance_days(q.index, "W") & w.notna().all(axis=1)).loc[st:], q, rf2, q.S, "EA36", spread=.014)

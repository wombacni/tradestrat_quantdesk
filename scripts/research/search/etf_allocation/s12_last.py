# ruff: noqa: E501
"""Timing test of the simulator, EA36 at 1.3 times, EA32 (same calendar month in commodities)."""
import numpy as np
import pandas as pd
from lib import DEV_END, french_market, lx, rebalance_days, report, run, simulate
from s06_checks import H, funds, long_proxies
from s08_days import days
from s11_style2 import LG, LV, r, share

# timing: a signal that knows r[t+1] must earn nothing extra, one that knows r[t+2] must earn a lot
rng = np.random.default_rng(1)
ix = pd.bdate_range("2000-01-03", periods=3000)
z = pd.DataFrame({"a": rng.normal(0, .01, 3000)}, ix)
zero = pd.Series(0.0, ix)
for k in (0, 1, 2, 3):
    x, _, _ = simulate((z.shift(-k) > 0).astype(float), z, zero, cost=0)
    print(f"signal knows the return of t+{k}: {x.mean() * 252:+.1%} a year")

for lab, (q, f), a, b, st in [("long 1979", long_proxies(), LG, LV, "1979-07-01"), ("funds 2008", funds(), r.IWF, r.IWD, "2008-04-30")]:
    q = q.assign(A=a.reindex(q.index), B=b.reindex(q.index))
    P = (1 + q[H].fillna(0)).cumprod().where(q[H].notna())
    w = (P / P.shift(63)).rank(axis=1, ascending=False, method="first").le(2).astype(float).where(P.shift(63).notna()) * .2
    s = share(a, b).reindex(q.index)
    w["A"], w["B"] = .6 * s, .6 * (1 - s)
    x, _, _ = run(f"V3 no trend share, 1.3 times, {lab}", (w * 1.3).where(days(q.index, 4) & w.notna().all(axis=1)).loc[st:], q, f, q.S, "EA36", spread=.014)
    report("   against 60/40 at 1.3 times", x, f, f.reindex(x.index) + 1.3 * (.6 * q.S + .4 * q.BOND - f).reindex(x.index) - .3 * .014 / 252)

ms = ["CRUDE_W", "GAS_US", "GASOILINE", "CORN", "SOYBEAN", "WHEAT", "SUGAR11", "COPPER", "GOLD", "SILVER", "PLAT", "PALLAD", "COTTON2", "LIVECOW", "COCOA", "OJ", "HEATOIL", "SOYMEAL", "SOYOIL", "LEANHOG"]
R = pd.DataFrame({m: lx.load_futures_returns(m) for m in ms}).loc["1972":DEV_END]
fr = french_market()
rf = fr["rf"].reindex(R.index).fillna(0)
mon = np.log1p(R.fillna(0).clip(lower=-.9)).where(R.notna()).groupby(R.index.to_period("M")).sum(min_count=15)
exc = mon.sub(mon.mean(axis=1), axis=0)
sc = pd.DataFrame({m: exc[m].groupby(exc.index.month).transform(lambda v: v.shift(1).expanding(8).mean()) for m in ms})  # same month, past years only
# the score of month k+1 is known at the end of month k
tgt = {}
M = rebalance_days(R.index, "M")
for d in R.index[M.to_numpy()]:
    k = d.to_period("M") + 1
    if k in sc.index and sc.loc[k].notna().sum() >= 10:
        tgt[d] = (sc.loc[k].rank(ascending=False) <= 5).astype(float) / 5
t = pd.DataFrame(tgt).T
x, _, _ = run("V1 best 5 of 20 commodities, same month", t, R.add(rf, axis=0), rf, R.add(rf, axis=0).mean(axis=1), "EA32", cost=1e-3)
report("   from 2005", x.loc["2005":], rf, R.add(rf, axis=0).mean(axis=1))

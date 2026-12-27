# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Look-ahead, dependence and joint checks of the two candidates (ev20, ev25). No new variant."""
import newsy2 as n2
import numpy as np
import pandas as pd
from batch3 import etf, tb
from bondauction import T

full = n2.hold
bad = 0
for cut in ("1975-06", "1998-11", "2010-03", "2019-09"):
    z = n2.signal(n2.m[:cut])
    h = z.expanding(60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True) > 1 / 3
    bad += int((h != full.reindex(h.index)).sum())
print("newsy: positions that change when later data are cut:", bad)
q = n2.daily(full)["1937":"2021"].fillna(0)
net = q * n2.r["1937":] + (1 - q) * n2.rf["1937":] - q.diff().abs().fillna(0) * 5e-4
f = n2.rf["1937":]
mx = n2.x["1937":]
bl = q.mean() * mx + f                                        # market held at the same average exposure
rel = (net - bl)
y = rel.groupby(rel.index.year).sum()
print("newsy minus market at the same exposure: a year", round(rel.mean() * 25200, 2), "% ; years positive", round((y > 0).mean(), 2),
      "; best five years' share", round(y.nlargest(5).sum() / y.sum(), 2), "; without best 10 months",
      round(rel.groupby(pd.PeriodIndex(rel.index, freq="M")).sum().sort_values()[:-10].sum() / len(y) * 100, 2))
eqb = (1 + bl).cumprod()
print("largest loss of the market at the same exposure", round((eqb / eqb.cummax() - 1).min() * 100))
r = etf("TLT")["adj_close"].pct_change().dropna()["2009":]
ix = r.index
p = np.zeros(len(ix), bool)
me = pd.Series(range(len(ix)), index=ix).groupby(pd.PeriodIndex(ix, freq="M")).max()
for d in T("30-Year")[T("30-Year") >= "2009"]:
    i = ix.searchsorted(d)
    if i < len(ix):
        p[i + 1:me[pd.Period(ix[i], "M")] + 1] = True
t = tb(ix)
b = p * r + ~p * t - pd.Series(p, index=ix).astype(float).diff().abs().fillna(0) * 5e-4
nn = net.reindex(ix)
ex = pd.DataFrame({"bond": b - t, "newsy": nn - t, "SPY-like market": n2.x.reindex(ix), "TLT": r - t}).dropna()
print(ex.corr().round(2).to_string())
mix = ex["bond"] * .5 + ex["newsy"] * .5
hold = ex["TLT"] * .4 + ex["SPY-like market"] * .6
for k, v in {"50/50 of both rules": mix, "60/40 held": hold}.items():
    e_ = (1 + v + t.reindex(v.index)).cumprod()
    print(k, "2009-2021: Sharpe", round(v.mean() / v.std() * 252**.5, 2), "return", round((e_.iloc[-1]**(252 / len(v)) - 1) * 100, 1), "largest loss", round((e_ / e_.cummax() - 1).min() * 100, 1))

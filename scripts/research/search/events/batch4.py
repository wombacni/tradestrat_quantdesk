# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Fourth batch, fixed before running.
ev34 newsy months across industries (Guo says the pattern holds there): 48 French industries, value weights. Signal of an
industry = its return over the market in the last four newsy months, sign turned when the next month is newsy. A: top
fifth against the equal weight of all industries, no delay; B: the same held only from quiet months' signal (plain
continuation, newsy months at equal weight); C: plain 12-month industry momentum, the simple comparison.
ev35 stock-bond switch: TLT from the 30-year auction to month end (ev20 A), SPY in the rest of the month, against 60/40 and SPY."""
import glob

import evlib as e
import numpy as np
import pandas as pd
from batch3 import etf, tb
from bondauction import T

W = pd.read_parquet(glob.glob(str(e.STORE / "ext/french/clean/48_industry_portfolios__vw_returns_monthly.parquet"))[0])
if "series" in W:
    W = W.pivot_table(index=W.index, columns="series", values="value")
W.index = pd.PeriodIndex(pd.to_datetime(W.index), freq="M")
W = W[W.index <= pd.Period("2021-12")].astype(float)
W = W.where(W > -0.99)
if W.abs().max().max() > 5:
    W = W / 100
ew = W.mean(axis=1)
X = W.sub(ew, axis=0)
nw = pd.Series(W.index.month.isin([1, 4, 7, 10]), index=W.index)
s4 = X[nw.to_numpy()].rolling(4).sum().reindex(W.index).ffill().shift(1)
sg = s4.where(~nw, -s4)
mom = (1 + W).rolling(11).apply(np.prod, raw=True).shift(2) - 1
top = lambda s: s.rank(axis=1, pct=True) > .8  # noqa: E731
cells = {"A newsy signal, top fifth": top(sg), "C plain 12-month momentum, top fifth": top(mom)}
for nm, p in cells.items():
    r = X.where(p).mean(axis=1)
    to = (p & ~p.shift(1, fill_value=False)).sum(axis=1) / p.sum(axis=1)
    for lo, hi in (("1930", "1969"), ("1970", "1999"), ("2000", "2021")):
        for lab, y in ((nm, r[lo:hi]), (nm + ", 10 bp a side", (r - 2 * to * 1e-3)[lo:hi])):
            txt = f"{y.mean()*1200:.1f}% a year over equal weight, t {e.tstat(y, 3):.2f}, turnover {to[lo:hi].mean():.2f} a month"
            print(lab, lo, hi, txt)
            e.log("ev34", lab, f"{lo}-{hi}", txt)
b = X.where(top(sg)).mean(axis=1).where(~nw, 0)["1930":]
for lo, hi in (("1930", "1969"), ("1970", "1999"), ("2000", "2021")):
    txt = f"{b[lo:hi].mean()*1200:.1f}% a year, t {e.tstat(b[lo:hi], 3):.2f}"
    print("B quiet months only", lo, hi, txt)
    e.log("ev34", "B quiet months only", f"{lo}-{hi}", txt)

r = etf("TLT")["adj_close"].pct_change().dropna()["2009":]
s = etf("SPY")["adj_close"].pct_change().reindex(r.index).fillna(0)
ix = r.index
p = np.zeros(len(ix), bool)
me = pd.Series(range(len(ix)), index=ix).groupby(pd.PeriodIndex(ix, freq="M")).max()
for d in T("30-Year")[T("30-Year") >= "2009"]:
    i = ix.searchsorted(d)
    if i < len(ix):
        p[i + 1:me[pd.Period(ix[i], "M")] + 1] = True
t = tb(ix)
P = pd.Series(p, index=ix)
sw = P.astype(float).diff().abs().fillna(0)
runs = {"TLT in window, SPY else": s.where(~P, r) - 2 * sw * 5e-4, "SPY": s, "60/40": .6 * s + .4 * r,
        "SPY outside window, bills inside": s.where(~P, t) - sw * 5e-4, "SPY inside window, bills outside": s.where(P, t) - sw * 5e-4}
for lo, hi in (("2009", "2021"), ("2009", "2014"), ("2015", "2021")):
    for nm, y in runs.items():
        y, f = y[lo:hi], t[lo:hi]
        q = (1 + y).cumprod()
        txt = f"{(q.iloc[-1]**(252/len(q))-1)*100:.1f}% Sharpe {(y-f).mean()/(y-f).std()*252**.5:.2f} loss {(q/q.cummax()-1).min()*100:.0f}"
        print("ev35", lo, hi, nm, txt)
        e.log("ev35", nm, f"{lo}-{hi}", txt)

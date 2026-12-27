# ruff: noqa  (exploratory search code)
"""The first three points of the to-do list, one look each: IN14 on daily bars before 2016, IN24 with exposure rising with
the VIX instead of a line at 20, IN24 by the term structure of the VIX."""
from lib import *
from s09_replicate import vix

E = etf(("adj_close", "adj_open"), tick=BIG4)
c, o = E["adj_close"][BIG4], E["adj_open"][BIG4]
ss, nt = c / o - 1, o / c.shift(1) - 1
spy = c["SPY"].pct_change()

z = nt / nt.rolling(60, min_periods=20).std().shift(1)
w = np.sign(z).where(z.abs() > 1, 0) / 4
for a, b in (("2001", "2009"), ("2010", "2015"), ("2016", "2021")):
    q = book(w[a:b], ss[a:b], 1.0, spy[a:b])
    log("IN14", "B on daily bars, open to close, big four", f"{a}..{b}", q, "fill at the open that gives the signal: upper bound; 2016-21 beside it for comparison with 09:36")

f2 = ["SPY", "QQQ"]
sd = ss.rolling(60, min_periods=40).std()
V = vix.reindex(vix.index.union(ss.index)).ffill().reindex(ss.index)
dn = (ss < -.5 * sd)[f2].astype(float)
v3 = cbind("VIX3M").reindex(ss.index).ffill()
forms = {"exposure VIX/40, at most one": dn.mul((V / 40).clip(0, 1), axis=0), "VIX above VIX3M": dn.mul((V > v3), axis=0), "ref VIX over 20": dn.mul(V > 20, axis=0),
         "VIX over 20 and below VIX3M": dn.mul((V > 20) & (V <= v3), axis=0)}
for nm, x in forms.items():
    x = x.shift(1).fillna(0) / 2
    for a, b in (("2001", "2009"), ("2010", "2021")):
        if "3M" in nm and a == "2001":
            continue
        log("IN24", nm + ", SPY QQQ", f"{a}..{b}", book(x[a:b], ss[f2][a:b], 1.0, spy[a:b]))

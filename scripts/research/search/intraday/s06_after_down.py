# ruff: noqa  (exploratory search code)
"""IN23 buy the session after a down session (index funds and sectors), found through IN11 C / IN22.
Decision in the evening from the official bar, bought at the opening auction (A, B, C) or at 09:36 (check on minute
bars from 2016), sold at the closing auction. Flat every night."""
import sys

from lib import *

U = EQ
E = etf(("adj_close", "adj_open", "open", "close"), tick=U + ["BIL"])
c, o = E["adj_close"][U], E["adj_open"][U]
ss = c / o - 1
bps = pd.Series({x: 1.0 if x in BIG4 else 2.0 for x in U})
spy = c["SPY"].pct_change()
sd = ss.rolling(60, min_periods=40).std()
prev, psd = ss.shift(1), sd.shift(1)


def w_a():
    live = ss.notna() & prev.notna()
    return (prev < 0).where(live, False).astype(float).div(live.sum(axis=1), axis=0)


def w_b():
    live = ss.notna() & psd.notna()
    return (prev < -.5 * psd).where(live, False).astype(float).div(live.sum(axis=1), axis=0)


def w_c(k=5, win=500):
    """Each day only the k funds whose own sessions after a down session did best net of cost over the last win days."""
    hist = ss.where(prev < 0).sub(2 * bps / 1e4)
    score = (hist.rolling(win, min_periods=250).apply(lambda x: np.nanmean(x) / np.nanstd(x), raw=True)).shift(1)
    top = score.rank(axis=1, ascending=False) <= k
    return ((prev < 0) & top).astype(float) / k


def run(v, w, a, b, ret=ss, cost=bps, note=""):
    q = book(w[a:b], ret[a:b], cost, spy[a:b])
    g = (w[a:b] * ret[a:b].fillna(0)).sum(axis=1) - (w[a:b] * cost * 2 / 1e4).sum(axis=1)
    q["exposure"] = round(w[a:b].sum(axis=1).mean(), 2)
    q["years"] = (g.groupby(g.index.year).sum() * 100).round(1).to_dict()
    allc = (ret[a:b].mean(axis=1))
    q["always_session_bp"] = round(allc.mean() * 1e4, 1)
    log("IN23", v, f"{a}..{b}", q, note)
    return g


if __name__ == "__main__":
    W = {"A down": w_a(), "B down over 0.5 sd": w_b(), "C best five, two-year walk-forward": w_c()}
    for v, w in W.items():
        for a, b in (("2001", "2009"), ("2010", "2021")):
            run(v, w, a, b)
    F = Funds()
    r = (F.C[U] / F.fill("09:35")[U] - 1)
    r2 = (F.C[U] / F.fill("10:00")[U] - 1)
    ro = (F.C[U] / F.x("open", 0)[U] - 1)
    for v, w in W.items():
        w = w.reindex(F.days)
        cost = pd.Series({x: 1.0 if x in BIG4 else 2.5 for x in U})
        run(v + ", minute bars, first trade", w, "2016", "2021", ro, cost)
        run(v + ", minute bars, 09:36", w, "2016", "2021", r, cost)
        run(v + ", minute bars, 10:01", w, "2016", "2021", r2, cost)

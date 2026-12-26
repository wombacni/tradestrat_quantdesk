# ruff: noqa  (exploratory search code)
"""Checks on IN24 (session after a down session, only with the VIX over 20): what carries it? Development period only."""
import sys

from lib import *
import s06_after_down as d

ss, prev, psd, bps, spy, U = d.ss, d.prev, d.psd, d.bps, d.spy, d.U
vix = cbind("VIX")
V = vix.reindex(vix.index.union(ss.index)).ffill().reindex(ss.index).shift(1)
FULL = "2001..2021"


def line(var, w, cost=bps, a="2001", b="2021", ret=ss):
    q = book(w[a:b], ret[a:b], cost, spy[a:b])
    g = (w[a:b] * ret[a:b].fillna(0)).sum(axis=1) - (w[a:b] * cost * 2 / 1e4).sum(axis=1)
    q["years"] = (g.groupby(g.index.year).sum() * 100).round(1).to_dict()
    q["exposure"] = round(w[a:b].sum(axis=1).mean(), 2)
    s = g.sort_values(ascending=False)
    q["sharpe_without_10_best_days"] = stats(g.drop(s.index[:10]))["sharpe"]
    x = g[~g.index.year.isin([2008, 2020])]
    q["sharpe_without_2008_2020"] = stats(x)["sharpe"]
    log("IN24", var, f"{a}..{b}", q)
    return g


down = prev < -.5 * psd
live = ss.notna() & psd.notna()
full = lambda m, k=4: m.astype(float).div(np.maximum(m.sum(axis=1), k), axis=0)      # invested in the signals, at least 4 slots


def bins():
    m = ss.where(live)
    out = {}
    for lo, hi in ((0, 13), (13, 16), (16, 20), (20, 25), (25, 35), (35, 99)):
        k = (V > lo) & (V <= hi)
        a, b = m.where(down)[k].mean(axis=1), m.where(prev > .5 * psd)[k].mean(axis=1)
        out[f"{lo}-{hi}"] = (int(a.notna().sum()), round(a.mean() * 1e4, 1), round(b.mean() * 1e4, 1), round(tdiff(a, b), 1))
    log("IN24", "check: VIX bins, days / bp after down / bp after up / t", FULL, out)
    for a, b in (("2001", "2009"), ("2010", "2021")):
        k = V[a:b] > 20
        x, y = m.where(down)[a:b][k].mean(axis=1), m.where(prev > .5 * psd)[a:b][k].mean(axis=1)
        log("IN24", "check: VIX over 20, after down against after up", f"{a}..{b}", dict(down=round(x.mean() * 1e4, 1), up=round(y.mean() * 1e4, 1), t=round(tdiff(x, y), 2)))


def forms():
    k = V > 20
    line("base form, 1/18 each", (down & live & True).astype(float).div(live.sum(axis=1), axis=0).mul(k, axis=0))
    line("fully invested in the signals", full(down & live).mul(k, axis=0))
    for c in (["SPY"], ["QQQ"], ["SPY", "QQQ"]):
        m = pd.DataFrame(0.0, ss.index, U)
        m[c] = (down[c] & live[c]).astype(float) / len(c)
        line("plain: " + " ".join(c), m.mul(k, axis=0))
    pc = d.c.pct_change(fill_method=None)
    # held a full day from the opening auction: next open to the open after (session plus night)
    oo = d.o.shift(-1) / d.o - 1
    line("fully invested, open to next open", full(down & live).mul(k, axis=0), ret=oo)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("bins", "forms"):
        globals()[f]()

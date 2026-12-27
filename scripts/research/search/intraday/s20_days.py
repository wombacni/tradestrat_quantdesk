# ruff: noqa  (exploratory search code)
"""Job 4: seven ideas held 2 to 5 days with one decision a day (plan in the area file, written first). Development only."""
import sys

from lib import *

SEC = SECT
U = ["SPY"] + SEC + ["TLT", "BIL"]
E = etf(("adj_close", "adj_open", "volume"), tick=U)
c, o, vol = E["adj_close"], E["adj_open"], E["volume"]
r = c.pct_change(fill_method=None)
bill = r["BIL"].fillna(0)                     # BIL starts 2007; before that idle money earns nothing and is charged nothing
ex = r.sub(bill, axis=0)
T = ["SPY"] + SEC
BPS = pd.Series({x: 2.0 if x == "SPY" else 5.0 for x in T})
sd = lambda x: x.rolling(60).std().shift(1)


def spyw(flag):
    w = pd.DataFrame(0.0, c.index, T)
    w.loc[flag.reindex(c.index).fillna(False).values, "SPY"] = 1.0
    return w


def pick(sel):
    w = pd.DataFrame(0.0, c.index, T)
    s = sel.fillna(False).astype(float)
    w[sel.columns] = s.div(np.maximum(s.sum(axis=1), 3), axis=0)
    return w


def signals():
    up = c.SPY > c.SPY.rolling(200).mean()
    S = {}
    below = (c[SEC] < c[SEC].rolling(10).mean()).sum(axis=1)
    S["N2 A"] = (spyw((below >= 8) & up), 3)
    S["N2 B"] = (spyw(below >= 8), 3)
    S["N2 C"] = (spyw(below == 9), 5)
    rel = (c[SEC] / c[SEC].shift(3) - 1).sub(c.SPY / c.SPY.shift(3) - 1, axis=0)
    lag = rel < -1.5 * sd(rel)
    a = pick(lag.mul(up, axis=0).astype(bool))
    h = a.copy()
    h["SPY"] -= a[SEC].sum(axis=1)
    S["N1 A"], S["N1 B"], S["N1 C"] = (a, 3), (h, 3), (pick(lag), 3)
    fall = r[T] < -1 * sd(r[T])
    heavy = vol[T] > 1.5 * vol[T].rolling(20).median().shift(1)
    S["N5 A"], S["N5 B"] = (pick((fall & heavy)[SEC]), 3), (pick((fall & ~heavy)[SEC]), 3)
    S["N5 C"] = (spyw(fall.SPY & heavy.SPY), 3)
    d = c.index.to_series()
    last = d.dt.to_period("W") != d.shift(-1).dt.to_period("W")     # the calendar is known in advance
    wk = c.SPY / c.SPY.shift(5) - 1
    S["N4 A"] = (spyw(last & (wk < -sd(wk))), 2)
    S["N4 B"] = (spyw(last & (wk > sd(wk))), 2)
    S["N4 C"] = (spyw(last & (wk < -sd(wk))), 5)
    gapsb = (c.SPY / c.SPY.shift(5) - 1) - (c.TLT / c.TLT.shift(5) - 1)
    left = d.groupby(d.dt.to_period("M")).cumcount(ascending=False)  # sessions left in the month (calendar)
    z = gapsb / sd(gapsb)
    S["N7 A"], S["N7 B"], S["N7 C"] = (spyw(z < -1.5), 3), (spyw((z < -1.5) & (left < 8)), 3), (spyw(z > 1.5), 3)
    g = o.SPY / c.SPY.shift(1) - 1
    held = c.SPY > o.SPY
    S["N3 A"], S["N3 B"], S["N3 C"] = (spyw((g < -sd(g)) & held), 3), (spyw((g > sd(g)) & held), 3), (spyw((g < -sd(g)) & ~held), 3)
    m = c / c.shift(3) - 1
    D, Cy = ["XLP", "XLU", "XLV"], ["XLY", "XLI", "XLK", "XLF"]
    diff = m[D].mean(axis=1) - m[Cy].mean(axis=1)
    z = diff / sd(diff)
    sp = pd.DataFrame(0.0, c.index, T)
    sp.loc[z > 1.5, Cy] = .25
    sp.loc[z > 1.5, D] = -1 / 3
    S["N6 A"], S["N6 B"], S["N6 C"] = (spyw(z > 1.5), 3), (sp, 3), (spyw(z < -1.5), 3)
    return S


def run(w, h, lag, a="2001", b="2021", cost=1.0, nxt=None):
    """h overlapping slices; lag 1: the signal of t-1 is filled at the close of t. Returns daily net excess, weights."""
    held = w.shift(lag).rolling(h, min_periods=1).mean().fillna(0)          # held from the close of t
    f = ex[T].shift(-1) if nxt is None else nxt
    g = (held * f.reindex(held.index)[T].fillna(0)).sum(axis=1)
    k = (held.diff().abs().fillna(held.abs()) * BPS / 1e4).sum(axis=1) * cost
    return (g - k).shift(1).fillna(0)[a:b], held.shift(1).fillna(0)[a:b], g.shift(1).fillna(0)[a:b]


def report(idea, var, w, h):
    spy = ex.SPY
    n, held, g = run(w, h, 1)
    expo = held.abs().sum(axis=1)
    net = held.sum(axis=1)
    on = expo > 0
    o1 = stats(n, spy)
    out = dict(days_held=int(on.sum()), exposure=round(expo.mean(), 2), bp_day_held=round(g.sum() / expo.sum() * 1e4, 1),
               spy_bp_all_days=round(spy["2001":"2021"].mean() * 1e4, 1), t_held=round(g[on].mean() / g[on].std() * on.sum()**.5, 2))
    out.update(o1)
    x = n[~n.index.year.isin([2008, 2020])]
    out.update(sharpe_2x=stats(run(w, h, 1, cost=2)[0])["sharpe"], sharpe_wo_2008_2020=stats(x)["sharpe"],
               sharpe_2001_09=stats(n[:"2009"])["sharpe"], sharpe_2010_21=stats(n["2010":])["sharpe"],
               lag0_upper_bound_sharpe=stats(run(w, h, 0)[0])["sharpe"],
               lag0_alpha_t=stats(run(w, h, 0)[0], spy)["alpha_t"])
    log(idea, var, "2001..2021", out, "lag 1; 3 variants fixed")


if __name__ == "__main__":
    S = signals()
    for k, (w, h) in S.items():
        if not sys.argv[1:] or k[:2] in sys.argv[1:]:
            report("IN4" + k[1], k + f" (held {h})", w, h)

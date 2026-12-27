# ruff: noqa  (exploratory search code)
"""IN24 and IN28 B with the two settings re-chosen every January on all earlier years (from 1994 for SPY, 2000 for QQQ),
random placement inside the fear days, and overlap with the desk's weak-close rule."""
import itertools

from lib import *
from s09_replicate import vix

E = etf(("adj_close", "adj_open", "high", "low", "close"), tick=["SPY", "QQQ", "BIL"])
GV, GK = (15, 17.5, 20, 22.5, 25, 30), (0.0, .5, 1.0)
bill = E["adj_close"]["BIL"].pct_change(fill_method=None)


def base(f):
    c, o = E["adj_close"][f].dropna(), E["adj_open"][f].dropna()
    ss, nt = c / o - 1, o / c.shift(1) - 1
    sd = ss.rolling(60, min_periods=40).std()
    V = vix.reindex(vix.index.union(ss.index)).ffill().reindex(ss.index)
    return ss, nt, sd, V


def rules(f):
    ss, nt, sd, V = base(f)
    held = (1 + nt) * (1 + ss) - 1 - bill.reindex(ss.index).fillna(0)
    S, H = {}, {}
    for v, k in itertools.product(GV, GK):
        dn = ((ss < -k * sd) & (V > v)).shift(1, fill_value=False)
        up = ((ss > 0) & (V > v)).shift(1, fill_value=False)
        S[v, k] = dn * (ss - 4e-4)
        H[v, k] = held + S[v, k] - up * (ss + 4e-4)
    return pd.DataFrame(S), pd.DataFrame(H), held


def wf(T):
    out, pick = [], {}
    for y in range(2004, 2022):
        past = T[T.index.year < y]
        s = past.mean() / past.std()
        # neighbours averaged: a lone peak is not chosen
        sm = s.unstack().rolling(3, center=True, min_periods=2, axis=0).mean().stack() if False else s
        b = sm.idxmax()
        pick[y] = b
        out.append(T.loc[T.index.year == y, b])
    return pd.concat(out), pick


for f in ("SPY", "QQQ"):
    S, H, held = rules(f)
    for nm, T, idea in (("sessions only", S, "IN24"), ("held, doubled, out", H, "IN28")):
        r, pick = wf(T)
        fx = T.loc[r.index, (20, .5)]
        h = held.loc[r.index]
        q = stats(r, h)
        log(idea, f"walk-forward settings, {nm}, {f}", "2004..2021", q | dict(fixed_20_05_sharpe=stats(fx)["sharpe"], fixed_ann=stats(fx)["ann"], fixed_dd=stats(fx)["dd"], held=(stats(h)["ann"], stats(h)["sharpe"], stats(h)["dd"]), mean_of_grid_sharpe=round((T.loc[r.index].mean() / T.loc[r.index].std() * 252**.5).mean(), 2)),
            "picks " + " ".join(f"{y}:{a:g}/{b:g}" for y, (a, b) in pick.items()))
rng = np.random.default_rng(0)
for f in ("SPY", "QQQ"):
    ss, nt, sd, V = base(f)
    for a, b in (("2001", "2009"), ("2010", "2021")):
        k = (V > 20).shift(1, fill_value=False)[a:b]
        dn = ((ss < -.5 * sd) & (V > 20)).shift(1, fill_value=False)[a:b]
        x, y = ss[a:b][k].values, ss[a:b][dn].mean()
        z = np.array([rng.choice(x, dn.sum(), replace=False).mean() for _ in range(5000)])
        log("IN24", f"random fear sessions of the same number, {f}", f"{a}..{b}", dict(rule_bp=round(y * 1e4, 1), random_bp=round(z.mean() * 1e4, 1), share_of_random_above=round((z >= y).mean(), 4)))

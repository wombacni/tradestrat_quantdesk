# ruff: noqa: E501
"""Neighbours of EA12, EA21 and EA29: look-back, weekday, one more day of delay, one asset left out.

Every cell is a look and is counted in trials.csv (one row per cell). The fixed variants stay the headline."""
import pandas as pd
from lib import alpha_t, maxdd, sharpe, simulate, trial
from s06_checks import H, funds, long_proxies, trend_share

A6 = ["S", *H]


def ranks(q, cols, n, k, each):
    P = (1 + q[cols].fillna(0)).cumprod().where(q[cols].notna())
    m = P / P.shift(n) - 1
    return (m.rank(axis=1, ascending=False, method="first") <= k).astype(float).where(m.notna()) * each


def days(ix, wd):
    """Decision on the first session of the week at or after weekday ``wd``."""
    wk = ix.to_period("W-FRI")
    ok = pd.Series(ix.weekday >= wd, ix)
    first = ok & (ok.groupby(wk).cumsum() == 1)
    return first


for lab, (q, rf), st in [("long", long_proxies(), "1979-07-01"), ("funds", funds(), "2008-03-31")]:
    fixed = .6 * q.S + .08 * q[H].sum(axis=1)
    ts = trend_share(q.S)

    def cell(kind, n=63, wd=4, lag=1, drop=None, q=q, rf=rf, st=st, ts=ts):
        h = [c for c in H if c != drop]
        if kind == "EA29":
            t = ranks(q, [c for c in A6 if c != drop], n, 2, .5)
        else:
            t = ranks(q, h, n, 2, .2)
            t["S"] = .6 if kind == "EA12" else .6 * ts
        t = t * (1.5 if kind == "EA21" else 1)
        x, tn, _ = simulate(t.where(days(q.index, wd) & t.notna().all(axis=1)).loc[st:], q, rf, spread=.014, lag=lag)
        return x

    for kind, ref in [("EA12", fixed), ("EA21", q.S), ("EA29", q[A6].mean(axis=1))]:
        print(f"== {lab} {kind}; reference Sharpe {sharpe(ref.loc[st:], rf):.2f}")
        cells = [(f"look-back {n}", dict(n=n)) for n in (21, 42, 63, 84, 126, 189, 252)] + [(f"weekday {w}", dict(wd=w)) for w in range(4)] \
            + [("one day later", dict(lag=2)), ("three days later", dict(lag=4))] + [(f"without {d}", dict(drop=d)) for d in H]
        line = []
        for nm, kw in cells:
            x = cell(kind, **kw)
            a, t, _ = alpha_t(x, ref, rf)
            sr = sharpe(x, rf)
            line.append(f"{nm}: {sr:.2f} dd {maxdd(x):.0%} a {a:.1%} t {t:.1f}")
            trial(kind, f"neighbour {lab} {nm}", dict(start=str(x.index[0].date()), end=str(x.index[-1].date()), sr=sr, mdd=maxdd(x), alpha=a, t=t), "neighbour; alpha against " + {"EA12": "fixed hedge mix", "EA21": "stocks", "EA29": "equal mix of six"}[kind])
        print("\n".join(line))

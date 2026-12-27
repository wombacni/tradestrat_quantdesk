# ruff: noqa: E501
"""Checks on BG06 v1, written AFTER its first figure (so no new choice, only attempts to break it):
 (a) a control without breadth: the same override after a 10-day index rally, threshold set so that it starts as many clusters;
 (b) sub-periods and the gain without its best calendar year;
 (c) the quarter days of the underlying filter moved by 1 to 4 sessions;
 (d) years it never saw: advancers among 49 (30) French industries, same thresholds, US market 1927-2000;
 (e) the override 63 or 252 sessions instead of 126."""

import bg
import lit
import numpy as np
import pandas as pd
import s2_gates as g2
from breadth import daily_members
from stagger import ANCH, stagger

pl = bg.pl


def clusters(t, ix):
    first = []
    for d in t[t].index:
        if not first or ix.get_loc(d) - ix.get_loc(first[-1]) > 63:
            first.append(d)
    return first


def run(tag, spy, t, a, z, hold=126, shift=0, bps=2):
    anch = tuple((k - shift) if k else (20 - shift if shift else 0) for k in ANCH)
    base = stagger(1.0 - lit.price_under(spy).astype(float), anch)
    on = t.reindex(spy.index).fillna(False).astype(float).rolling(hold, min_periods=1).max().shift(2).fillna(0)
    e = np.maximum(base, on).loc[a:z]
    b = spy.loc[a:z]
    rf = pl.tbill(b.index)
    r, rt = lit.run(b, rf, e, bps), lit.run(b, rf, base.loc[a:z], bps)
    d = r - rt
    by = d.groupby(d.index.year).sum() * 100
    win = pd.Series(((b.index.year - 1900) // 3).to_numpy(), b.index)
    o = dict(cagr=round(pl.cagr(r) * 100, 1), trend_cagr=round(pl.cagr(rt) * 100, 1), mdd=round(pl.max_dd(r) * 100), trend_mdd=round(pl.max_dd(rt) * 100), avg=round(float(e.mean()), 2), trend_avg=round(float(base.loc[a:z].mean()), 2),
             less_trend=round(float(d.mean() * 25200), 2), ci=g2.boot_sum(d, win), best_year=f"{by.idxmax()} {by.max():.1f} of {by.sum():.1f}", years_up=f"{(by > 0.05).sum()}/{(by.abs() > 0.05).sum()}",
             clusters=len(clusters(t.reindex(b.index).fillna(False).astype(bool), b.index)))
    bg.log("BG06", f"check: {tag}", f"{a}..{z}", o, "check")
    print(f"{tag:45s} {a}..{z}", o)


def main():
    px = bg.etf(tick=["SPY"]).loc[:"2021"]
    spy = px.SPY.pct_change().dropna()
    t = g2.thrusts(daily_members("sp500"))["BG06 v1 Zweig"].reindex(spy.index).fillna(False).astype(bool)
    a, z = "2001-02-01", "2021-12-31"
    run("breadth thrust", spy, t, a, z)
    lv = (1 + spy).cumprod()
    r10 = lv / lv.shift(10) - 1
    n = len(clusters(t.loc[a:z], spy.loc[a:z].index))
    for q in np.arange(0.999, 0.90, -0.001):
        p = r10 > r10.loc[a:z].quantile(q)
        if len(clusters(p.loc[a:z], spy.loc[a:z].index)) >= n:
            break
    print("price control quantile", round(float(q), 3), "10-day return above", round(float(r10.loc[a:z].quantile(q)), 3))
    run("control: index rally instead of breadth", spy, p, a, z)
    for aa, zz in ((a, "2009-12-31"), ("2010-01-01", z), ("2001-02-01", "2008-12-31"), ("2011-01-01", z)):
        run("breadth thrust, sub-period", spy, t, aa, zz)
        run("control: index rally, sub-period", spy, p, aa, zz)
    for s in (1, 2, 3, 4):
        run(f"quarter days moved by {s}", spy, t, a, z, shift=s)
    for h in (63, 252):
        run(f"override {h} sessions", spy, t, a, z, hold=h)
    mk = pl.market().mkt
    for k in (49, 30):
        ind = pl.french(f"{k}_industry_portfolios_daily__vw_returns_daily")
        up, dn = (ind > 0).sum(axis=1), (ind < 0).sum(axis=1)
        zz = (up / (up + dn)).ewm(span=10, adjust=False).mean()
        ti = (zz > 0.615) & (zz.shift(1) <= 0.615) & (zz.rolling(10).min() < 0.40)
        for aa, bb in (("1927-07-01", "2000-12-31"), ("1927-07-01", "1962-12-31"), ("1963-01-01", "2000-12-31"), ("2001-02-01", "2021-12-31")):
            run(f"{k} industries in place of members", mk, ti, aa, bb, bps=5)


if __name__ == "__main__":
    main()

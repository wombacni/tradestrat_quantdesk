# ruff: noqa: E501
"""cross_fund, N24 to N27, one form each (plan in bg.py, written first). To 2021-12-31. `python s4_cross.py`."""

import bg
import numpy as np
import pandas as pd

pl = bg.pl
ASSETS = "SPY QQQ IWM EFA EEM TLT IEF LQD HYG GLD SLV DBC USO UUP VNQ XLE XLF XLK XLU XLV".split()
SEC = "XLK XLF XLE XLV XLY XLP XLI XLB XLU".split()
PAIRS = [("GDX", "GLD"), ("XLE", "USO"), ("COPX", "CPER")]


def show(idea, tag, n, n2, bench, w, extra=None):
    x = bench.reindex(n.index).fillna(0)
    o = bg.stats(n, x)
    by = n.groupby(n.index.year).sum()
    o.update(sharpe_2x=bg.stats(n2)["sharpe"], avg_gross=round(float(w.abs().sum(axis=1).mean()), 2), years_up=f"{(by > 0).sum()}/{(by != 0).sum()}",
             best_year_share=round(float(by.max() / by.sum()), 2) if by.sum() > 0 else None, **(extra or {}))
    bg.log(idea, tag, f"{n.index[0].date()}..{n.index[-1].date()}", o)
    print(idea, tag, n.index[0].date(), n.index[-1].date(), o)


def daily():
    t = sorted(set(ASSETS + SEC + [x for p in PAIRS for x in p] + ["BIL"]))
    c = bg.etf(tick=t).loc["1999":"2021"]
    r = c.pct_change(fill_method=None)
    ex = r.sub(pl.tbill(r.index), axis=0)
    return c, r, ex


def net(w, ex, bps, mult=1):
    cost = (w.diff().abs().fillna(w.abs()) * bps / 1e4).sum(axis=1) * mult
    return (w * ex[w.columns].fillna(0)).sum(axis=1) - cost


def weekly_hold(sig):
    """sig decided on the last session of a week, traded at the close of the next session, held a week."""
    d = sig.index.to_series()
    last = d.dt.to_period("W") != d.shift(-1).dt.to_period("W")
    return sig[last].reindex(sig.index).ffill().shift(2).fillna(0)


def cf24(c, r, ex):
    W, _B = {}, {}
    for p, m in PAIRS:
        rp, rc = r[p], r[m]
        beta = rp.rolling(252).cov(rc) / rc.rolling(252).var()
        gap = (c[m] / c[m].shift(5) - 1) - (c[p] / c[p].shift(5) - 1) / beta
        W[p] = (gap > gap.rolling(252).std()).astype(float).where(beta.notna(), 0)
    w = weekly_hold(pd.DataFrame(W)) / 3
    start = w[w.sum(axis=1) > 0].index[0]
    w = w.loc[start:]
    ex_ = ex.loc[start:]
    held = ex_[[p for p, _ in PAIRS]]
    bench = held.mean(axis=1)
    show("CF24", "producer after its commodity", net(w, ex_, 5), net(w, ex_, 5, 2), bench, w,
         dict(const_same_exposure_ann=bg.stats(w.sum(axis=1).mean() * bench)["ann"], weeks_with_a_position=round(float((w.sum(axis=1) > 0).mean()), 2)))


def cf26(c, r, ex):
    tr = np.sign((1 + ex[ASSETS].fillna(0)).cumprod().where(c[ASSETS].notna()).pct_change(252, fill_method=None))
    d = c.index.to_series()
    last = d[d.dt.to_period("W") != d.shift(-1).dt.to_period("W")]
    nb = pd.DataFrame(np.nan, c.index, ASSETS)
    for day in last:
        x = r[ASSETS].loc[:day].tail(252)
        cm = x.loc[:, x.count() >= 250].corr()
        t = tr.loc[day]
        for a in cm.columns:
            top = cm[a].drop(a).nlargest(3).index
            if t[top].notna().all():
                nb.at[day, a] = t[top].mean()
    n = len(ASSETS)
    for tag, sig in (("neighbour trend", nb), ("control: own trend", tr)):
        w = weekly_hold((sig > 0).astype(float)).loc["2009":] / n
        e = ex.loc["2009":]
        bench = e[ASSETS].mean(axis=1)
        show("CF26", tag, net(w, e, 5), net(w, e, 5, 2), bench, w, dict(const_same_exposure_ann=bg.stats(w.sum(axis=1).mean() * bench)["ann"]))


def cf27(c, ex):
    mom = c[SEC].shift(21) / c[SEC].shift(252) - 1
    rank = mom.rank(axis=1)
    k = rank.count(axis=1)
    long, short = (rank > k.to_numpy()[:, None] - 3).astype(float) / 3, (rank <= 3).astype(float) / 3
    d = c.index.to_series()
    left = d.groupby(d.dt.to_period("M")).cumcount(ascending=False)  # sessions left in the month, known from the calendar
    win = ((left >= 4) & (left <= 8)).astype(float)
    # ranks from two sessions before the day held (signal t-2, filled at the close of t-1); the window is calendar
    for tag, w in (("strong less weak sectors, sessions 8 to 4 before month end", long - short), ("top three sectors in that window", long)):
        ww = w.shift(2).fillna(0).mul(win, axis=0).loc["2000-02":]
        e = ex.loc["2000-02":]
        show("CF27", tag, net(ww, e, 5), net(ww, e, 5, 2), e.SPY, ww)
    ww = (long - short).shift(2).fillna(0).loc["2000-02":]
    show("CF27", "control: strong less weak on all days", net(ww, ex.loc["2000-02":], 5), net(ww, ex.loc["2000-02":], 5, 2), ex.SPY.loc["2000-02":], ww)


def minutes(sym):
    d = pd.concat([pd.read_parquet(bg.EXT / f"alpaca_minutes/bars/{sym}/{y}.parquet", columns=["ts", "open", "close"]) for y in range(2016, 2022)])
    assert d.ts.max() < pd.Timestamp("2022-01-01")
    t = d.ts.dt.hour * 60 + d.ts.dt.minute
    d = d.assign(day=d.ts.dt.normalize(), m=t)[(t >= 570) & (t < 960)]
    g = d.groupby("day")
    am = d[d.m < 720].groupby("day").close.last() / d[d.m < 720].groupby("day").open.first() - 1
    fill = d[d.m >= 725].groupby("day").close.first()
    return am, g.close.last() / fill - 1, g.m.max()


def cf25():
    legs = [("HYG", "XLF", 1), ("CPER", "XLB", 1), ("UUP", "EEM", -1), ("TLT", "XLU", 1)]
    R, G, raw = {}, {}, {}
    for lead, tgt, sign in legs:
        am, _, _ = minutes(lead)
        _, pm, last = minutes(tgt)
        z = am / am.rolling(60, min_periods=40).std().shift(1)
        pos = (np.sign(z) * sign).where(z.abs() > 1, 0.0).reindex(pm.index).fillna(0).where(last >= 955, 0)
        R[tgt], G[tgt] = pos * pm.fillna(0), pos.abs()
        sel = pos != 0
        raw[f"{lead}->{tgt}"] = (round(float((pos * pm)[sel].mean() * 1e4), 1), int(sel.sum()))
    R, G = pd.DataFrame(R).fillna(0).loc["2016-04":], pd.DataFrame(G).fillna(0).loc["2016-04":]
    gross = R.sum(axis=1) / 4
    n = gross - G.sum(axis=1) / 4 * 2 * 3e-4
    n2 = gross - G.sum(axis=1) / 4 * 2 * 6e-4
    spy = bg.etf().SPY.pct_change().reindex(n.index)
    show("CF25", "morning of the leader, target from 12:05 to the close", n, n2, spy, G / 4, dict(gross_ann=bg.stats(gross)["ann"], gross_sharpe=bg.stats(gross)["sharpe"], bp_and_trades_per_leg=raw))


if __name__ == "__main__":
    c, r, ex = daily()
    cf24(c, r, ex)
    cf26(c, r, ex)
    cf27(c, ex)
    cf25()

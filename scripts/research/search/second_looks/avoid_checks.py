# ruff: noqa: E501
"""Added AFTER the overlay had been seen (27 Dec 2026), each once:
1 the one part that stood out (F4 lottery names left out of large-company momentum) on years it was not found on: S&P 500 members
  2005 to 2016, same 40-of-80 rule, lag 1, 5 bp a side; dead members are partly missing before 2016 (both books alike).
2 which name makes the 2021 gap of the S&P 400/600 momentum book, and the overlay without it."""

import gc
import sys

import numpy as np
import pandas as pd
import sl


def large():
    z = np.load("/private/tmp/claude-501/s/458681496549/scratchpad/search/us_stocks/panel_L.npz")
    days = pd.DatetimeIndex(z["days"])
    a = days.searchsorted(pd.Timestamp("2003-06-02"))
    b = days.searchsorted(pd.Timestamp("2016-12-31"))
    days, member, sus = days[a:b], z["member"][a:b], z["suspect"][a:b]
    price, dol = z["price"][a:b], z["dollars"][a:b]
    c = pd.DataFrame(z["close"][a:b], index=days)
    rf = pd.Series(z["rf"][a:b], days)
    spy = pd.Series(z["funds"][a:b, 0], days).pct_change()
    r = np.nan_to_num(c.pct_change(fill_method=None).to_numpy())
    mom = (c.shift(21) / c.shift(252) - 1).to_numpy()
    vol = c.pct_change(fill_method=None).rolling(252, min_periods=200).std().to_numpy()
    adv = pd.DataFrame(dol, days).rolling(63, min_periods=40).median().to_numpy()
    s = pd.Series(days, days)
    sig = [days.get_loc(x) for x in s.groupby(days.to_period("M")).last() if x >= pd.Timestamp("2004-12-31")][:-1]

    def book(avoid, deal=None):
        held, w, out, start = [], np.zeros(c.shape[1]), np.full(len(days), np.nan), sig[0] + 1
        todo = set(sig)
        pend = None
        for t in range(sig[0], len(days)):
            if t > start:
                g = 1 + r[t]
                v = (w * g).sum() + 1 - w.sum()
                out[t] = v - 1
                w = w * g / v
            if pend is not None:
                out[t] = (1 + (out[t] if t > start else 0)) * (1 - np.abs(pend - w).sum() * 5e-4) - 1
                w, pend = pend, None
            if t in todo:
                ok = np.flatnonzero(member[t] & ~sus[t] & (price[t] >= 5) & (adv[t] >= 3e6) & np.isfinite(mom[t]) & np.isfinite(vol[t]))
                m5 = pd.Series(np.sort(r[t - 20 : t + 1][:, ok], axis=0)[-5:].mean(axis=0)).rank(pct=True).to_numpy() > 0.9
                if deal is not None:
                    ter = pd.qcut(pd.Series(vol[t, ok]).rank(method="first"), 3, labels=False).to_numpy()
                    for k in range(3):
                        i = np.flatnonzero(ter == k)
                        m5[i] = m5[deal.permutation(i)]
                no = set(ok[m5]) if avoid else set()
                order = list(ok[np.argsort(-mom[t, ok], kind="stable")])
                stay = [j for j in order[:80] if j in held][:40]
                held = stay + [j for j in order if j not in held and j not in no][: 40 - len(stay)]
                pend = np.zeros(c.shape[1])
                pend[held] = 1 / 40
        return pd.Series(out, days).iloc[start + 1 :]

    month = lambda x: (1 + x).groupby(x.index.to_period("M")).prod() - 1  # noqa: E731
    p, q = book(False), book(True)
    g = month(q) - month(p)
    rng = np.random.default_rng(7)
    pl = np.array([(book(True, rng) - p).mean() * 252 for _ in range(30)])
    h = g.index < pd.Period("2011-01")
    sl.log("AVOID", "check: F4 alone, S&P 500 momentum, years before the find", f"{p.index[0].date()} to {p.index[-1].date()}",
           f"{sl.fmt(sl.line(q, rf))} against {sl.fmt(sl.line(p, rf))}: {g.mean() * 12:+.2%} a year (t {sl.tstat(g, 3):.1f}), 2005-10 {g[h].mean() * 12:+.2%}, 2011-16 {g[~h].mean() * 12:+.2%}, "
           f"years up {(g.groupby(g.index.year).sum() > 0).sum()} of {g.index.year.nunique()}; beats {np.mean((q - p).mean() * 252 > pl):.0%} of 30 placebos (middle {np.median(pl):+.2%}); SPY {sl.fmt(sl.line(spy.reindex(p.index), rf))}")


def one_name():
    import avoid as a

    p = a.v.Panel("S")
    p.f = p.f[p.f["period"] >= "2015-06-30"][a.NEED].copy()
    gc.collect()
    tab = a.flags(p)
    plain, _ = a.build(p, tab, "mom", use=[])
    over, _ = a.build(p, tab, "mom")
    gap = np.zeros(len(p.names))
    ts = sorted(plain)
    for i, t in enumerate(ts):
        e = ts[i + 1] + 1 if i + 1 < len(ts) else len(p.days) - 1
        f = np.prod(1 + p.ret[t + 2 : e + 1], axis=0) - 1
        for b, s in ((plain, -1), (over, 1)):
            for j, w in b[t].items():
                gap[j] += s * w * f[j]
    k = np.argsort(gap)[:3]
    print("largest losses of the overlay by name", [(p.names[j], round(gap[j], 3)) for j in k])
    drop = k[0]
    for t in tab:
        tab[t] = tab[t].drop(index=[drop], errors="ignore")
    x, y = (a.v.run(p, a.build(p, tab, "mom", use=u)[0]) for u in ([], a.FLAGS))
    month = lambda z: (1 + z).groupby(z.index.to_period("M")).prod() - 1  # noqa: E731
    g = month(y) - month(x)
    sl.log("AVOID", f"check: M2 V1 without the one name ({p.names[drop]})", f"{x.index[0].date()} to {x.index[-1].date()}",
           f"{sl.fmt(sl.line(y, p.rf))} against {sl.fmt(sl.line(x, p.rf))}: {g.mean() * 12:+.2%} (t {sl.tstat(g, 3):.1f}), years {g.groupby(g.index.year).sum().round(3).tolist()}")


{"large": large, "one": one_name}[sys.argv[1]]()

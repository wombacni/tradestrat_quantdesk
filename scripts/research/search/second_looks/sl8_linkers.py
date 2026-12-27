# ruff: noqa: E501
"""SL8, EA52 unchanged on bonds outside the US: WIP while DBC is above its 100-day average, else BWX."""

import numpy as np
from sl import bills, fmt, funds, line, log, ols

p = funds(["WIP", "BWX", "DBC", "TIP", "IEF"])
p = p[p.DBC.notna()]
r = p.pct_change(fill_method=None)
rf = bills(p.index)


def rule(a, b, start, cost=5e-4):
    up = (p.DBC > p.DBC.rolling(100).mean()).astype(float).where(p.DBC.rolling(100).mean().notna())
    week = p.index.to_series().groupby(p.index.to_period("W")).transform("max") == p.index
    w = up.where(week).ffill().shift(2)  # filled at the next close, earns from the session after
    x = w * r[a] + (1 - w) * r[b] - w.diff().abs().fillna(0) * 2 * cost
    h = (r[a] + r[b]) / 2
    k = x.notna() & h.notna() & (x.index >= start)
    return x[k], h[k], w[k]


for a, b, s, name in (
    ("TIP", "IEF", "2006-07-03", "SL8 check: the old pair rebuilt"),
    ("WIP", "BWX", "2008-03-25", "SL8 WIP or BWX"),
    ("WIP", "BWX", "2009-01-02", "SL8 WIP or BWX without 2008"),
):
    x, h, w = rule(a, b, s)
    y = x - h
    c, t = ols((x - rf.reindex(x.index)).to_numpy(), (h - rf.reindex(h.index)).to_numpy(), 10)
    n = len(y) // 3
    x2, _, _ = rule(a, b, s, 10e-4)
    log(
        "EA52",
        name,
        f"{x.index[0].date()} to {x.index[-1].date()}",
        f"{fmt(line(x, rf))} against half and half {fmt(line(h, rf))}; difference {y.mean() * 252:+.1%} (t {ols(y.to_numpy(), np.empty((len(y), 0)), 10)[1][0]:.1f}), "
        f"alpha {c[0] * 252:+.1%} (t {t[0]:.1f}), double cost {(x2 - h).mean() * 252:+.1%}; thirds {[round(float(q.mean() * 252), 3) for q in (y[:n], y[n : 2 * n], y[2 * n :])]}; "
        f"switches {w.diff().abs().sum() / len(w) * 252:.1f} a year",
    )

"""US23 c (cash profit among calm companies) taken apart in the three sets of companies: against
the pool it picks from, against 300 random books from that pool, single names, years, delisting
table, fill day, size, sector. And the same rule on S and R together."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from check1 import log, matched
from engine import Sample, against, cagr, drawdown
from signals import Signals

warnings.filterwarnings("ignore")
rng = np.random.default_rng(20261226)

for tag in ("L", "S", "R"):
    s = Sample(tag)
    g = Signals(s)
    w = g.w
    pool = (w(s.vol) <= 0.5) & np.isfinite(w(g.cbop))
    score = np.where(pool, w(g.cbop), np.nan)
    book = s.top(score)
    r = s.run(book)["r"]
    rf = pd.Series(s.rf, index=s.days).reindex(r.index)
    p = s.run(s.equal(pool), free=True)["r"]
    a = against(r, p, rf)
    free = s.run(book, free=True)["r"]
    af = against(free, p, rf)
    x = []
    for _ in range(300):
        u = np.where(pool, rng.random(len(s.names))[None, :], np.nan)
        q = s.run(s.top(u), free=True)["r"]
        x.append(against(q, p, rf)["active"])
    beat = float(np.mean(np.array(x) >= af["active"]))
    txt = (f"pool {pool.sum(1).mean():.0f} names, {cagr(p):.1%} vol {p.std() * 252 ** .5:.1%}; "
           f"book less pool {a['active']:+.1%} (t {a['t']:.1f}), beta {a['beta']:.2f} alpha "
           f"{a['alpha']:+.1%} (t {a['alpha_t']:.1f}); share of 300 random books as good "
           f"{beat:.1%} (their spread {np.std(x):.1%})")
    print(tag, txt)
    log("US23", "check c against its pool", s, txt)
    y = a["d"].groupby(level=0).sum()
    print("   less pool by year", " ".join(f"{k}:{v:+.0%}" for k, v in y.items()))
    # contributions of single names
    n = len(s.days)
    part = np.zeros(len(s.names))
    for i, v in enumerate(book):
        lo = s.rows[i] + 1
        hi = s.rows[i + 1] + 1 if i + 1 < len(s.rows) else n - 1
        c = np.flatnonzero(v)
        part[c] += v[c] * (np.prod(1 + np.nan_to_num(s.ret[lo + 1:hi + 1, c]), axis=0) - 1)
    o = np.argsort(-part)
    years = len(r) / 252
    print("   best names, points a year", " ".join(f"{s.names[k]} {part[k] / years:.1%}"
                                                  for k in o[:8]),
          f"| all {part.sum() / years:.1%}, best five {part[o[:5]].sum() / years:.1%}")
    strict = s.run(book, strict=True)["r"]
    e = against(r, matched(s, book, s.sec), rf)
    print(f"   strict delisting {cagr(strict):.1%} against {cagr(r):.1%}; same sectors active "
          f"{e['active']:+.1%} (t {e['t']:.1f}) alpha {e['alpha']:+.1%} (t {e['alpha_t']:.1f})")
    for k in (20, 30, 60):
        q = s.run(s.top(score, n=k, keep=2 * k), double=2)["r"]
        z = against(q, s.bench, rf)
        print(f"   n {k} double cost: {cagr(q):.1%} loss {drawdown(q):.0%} alpha EW "
              f"{z['alpha']:+.1%} (t {z['alpha_t']:.1f})")
    # grid: volatility half x cash profit third within the sector
    row = []
    for calm in (True, False):
        for k in range(3):
            c = w(g.cbop)
            m = ((w(s.vol) <= 0.5) == calm) & (c > k / 3) & (c <= (k + 1) / 3)
            q = s.run(s.equal(m), free=True)["r"]
            row.append(f"{'calm' if calm else 'wild'} {k + 1}: {cagr(q):.1%}/"
                       f"{q.std() * 252 ** .5:.0%}")
    print("   grid (return/volatility)", ", ".join(row))
    dv = np.concatenate([s.dv63[t][v > 0] for t, v in zip(s.rows, book, strict=True)])
    print(f"   dollar volume of a holding: tenth {np.nanpercentile(dv, 10) / 1e6:.0f}m, median "
          f"{np.nanmedian(dv) / 1e6:.0f}m; last book", " ".join(s.names[book[-1] > 0]))

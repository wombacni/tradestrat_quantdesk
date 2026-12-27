# ruff: noqa: E501
"""What a private account could hold of the R2000-rest winners: 40 names drawn from the best fifth, and the
neighbours split by share. Checks only."""

import warnings

import numpy as np
from lib import Data, blocks, log
from signals import past, top

warnings.filterwarnings("ignore")
d = Data()
Y1 = d.days.get_loc("2017-01-03")
R = d.ok & (d.group == 2)
u = d.book(lambda t: R[t].astype(float), 4, Y1)["gross"].mean(axis=1)
for sh in (0.1, 0.2, 0.33):
    o = []
    for look in (63, 126, 189, 231):
        for skip in (5, 20):
            b = d.book(top(past(d, look, skip), R, sh), 4, Y1)
            a = (b["gross"] - b["cost"]).mean(axis=1) - u
            o.append((a.mean() * 252, a.mean() * 252 / blocks(a.to_numpy(), a.index, 500), a[a.index.year != 2020].mean() * 252))
    o = np.array(o)
    log("SW14", f"R2000 rest, neighbours with the best {sh:.0%}", "2017-02 to 2021-12", f"net active {np.round(100 * o[:, 0], 1).tolist()} points, t {np.round(o[:, 1], 1).tolist()}, without 2020 median {np.median(o[:, 2]):+.1%}", "check")
pick = top(past(d, 231, 20), R)
out = []
for seed in range(60):
    rank = np.random.default_rng(seed).random(R.shape[1])        # a fixed random liking per stock

    def p(t, rank=rank):
        w = pick(t)
        c = np.flatnonzero(w)
        v = np.zeros_like(w)
        v[c[np.argsort(rank[c])][:40]] = 1.0
        return v
    b = d.book(p, 4, Y1, weekdays=[2])
    a = (b["gross"] - b["cost"]).mean(axis=1)
    out.append((a - u.reindex(a.index)).mean() * 252)
q = np.quantile(out, [.05, .5, .95])
log("SW14", "R2000 rest, 40 names drawn at random from the best fifth, Wednesday, 60 draws", "2017-02 to 2021-12",
    f"net active 5%, 50%, 95% of draws: {q[0]:+.1%} {q[1]:+.1%} {q[2]:+.1%}; turnover {b['turn']:.1f}x", "check")

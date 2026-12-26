"""Is the first-round survivor skill or a sector tilt? Book against the equal weight of the same
sectors, of the stocks that could be ranked at all, year by year, with other sizes and timing.
Rows go to trials.csv as checks."""

from __future__ import annotations

import csv
import datetime as dt
import sys
import warnings

import numpy as np
import pandas as pd
from engine import SECTORS, TRIALS, Sample, against, cagr, drawdown, mean_of, monthly, rank
from signals import Signals

warnings.filterwarnings("ignore")


def matched(s, weights, group):
    out = []
    for i, w in enumerate(weights):
        v = np.zeros(len(w))
        for k in np.unique(group[i][w > 0]):
            own = s.ok[i] & (group[i] == k)
            v[own] = w[(group[i] == k)].sum() / own.sum()
        out.append(v)
    return s.run(out, free=True)["r"]


def log(idea, note, s, fig):
    with TRIALS.open("a", newline="") as fh:
        csv.writer(fh).writerow([idea, note, f"{s.tag} to 2021-12-31", fig,
                                 dt.date.today().isoformat()])


def check(s, g, idea, name, score, sizes=(20, 40, 60)):
    rf = pd.Series(s.rf, index=s.days)
    w = s.top(score)
    r = s.run(w)["r"]
    f = rf.reindex(r.index)
    kinds = {"sector": s.sec}
    pool = s.run(s.equal(s.ok & np.isfinite(score)), free=True)["r"]
    third = np.minimum((np.nan_to_num(g.vol_rank) * 3).astype(int), 2)
    kinds["sector x vol third"] = s.sec * 10 + third
    size = np.minimum((np.nan_to_num(rank(np.where(s.ok, s.mcap, np.nan))) * 3).astype(int), 2)
    kinds["size third"] = size
    fig = []
    for k, grp in kinds.items():
        a = against(r, matched(s, w, grp), f)
        fig.append(f"vs same {k} {a['active']:+.1%} (t {a['t']:.1f})")
        if k == "sector":
            y = a["d"].groupby(level=0).sum()
    a = against(r, pool, f)
    fig.append(f"vs all ranked {a['active']:+.1%} (t {a['t']:.1f}) alpha {a['alpha']:+.1%} "
               f"(t {a['alpha_t']:.1f})")
    line = "; ".join(fig)
    print(f"{idea} {name} {s.tag}: {line}")
    print("   sector-matched by year", " ".join(f"{k}:{v:+.0%}" for k, v in y.items()))
    for n in sizes:
        q = s.run(s.top(score, n=n, keep=2 * n), double=2)["r"]
        a = against(q, s.bench, f)
        print(f"   n {n} at double cost: net {cagr(q):.1%} loss {drawdown(q):.0%} vs EW "
              f"{a['active']:+.1%} (t {a['t']:.1f})")
    # fifths of the ranked pool
    q5 = rank(np.where(s.ok, score, np.nan))
    row = []
    for k in range(5):
        b = s.run(s.equal((q5 > k / 5) & (q5 <= (k + 1) / 5)), free=True)["r"]
        row.append(f"{monthly(b).mean() * 12:.1%}")
    print("   fifths low to high, gross mean a year", row)
    mix = sum(x[None, :] * (s.sec[i] == np.arange(15)[:, None]) for i, x in enumerate(w)).sum(1)
    mix = pd.Series(mix / len(w), index=SECTORS).sort_values(ascending=False)
    print("   sectors", " ".join(f"{k} {v:.0%}" for k, v in mix.head(5).items()))
    last = np.argsort(-w[-1])[:40]
    print("   last book", " ".join(sorted(s.names[last])))
    log(idea, f"check {name}", s, line)


if __name__ == "__main__":
    for tag in ("S", "L"):
        s = Sample(tag)
        g = Signals(s)
        only = lambda x: np.where(s.ok, x, np.nan)                               # noqa: E731
        check(s, g, "US12", "R&D / market value", only(g.rdm))
        check(s, g, "US11", "accruals within sector", g.w(g.accr))
        check(s, g, "US02", "cash profit within sector", g.w(g.cbop))
        check(s, g, "US03", "share count", only(g.shrink))

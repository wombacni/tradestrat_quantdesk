# ruff: noqa: E501
"""Round cross_asset-r12: what else could make the lead of look 5? The same cases and the same window; each line changes one
thing in the reckoning of the yardstick near 25, or in the weights. Means only, no single case.

    python r12_look5_faults.py <scratch>
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("ca_r12_look5", Path(__file__).with_name("r12_look5.py"))
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)
B, L = F.B, F.L


def main(out: Path) -> None:
    w = L.World(out)
    c = pd.read_parquet(out / "look5.parquet")
    lastpos = np.array([np.flatnonzero(w.live[:, j])[-1] for j in range(w.live.shape[1])])
    end21 = len(w.s) - 1
    days = w.s.to_numpy()
    rows = []
    for r in c.itertuples():
        y = F.like(w, r.a, r.group)
        x = w.ret(y, r.a, r.b)
        ends = lastpos[y] < r.b
        gap = np.array([(w.paid[w.t.index[j]] > r.a).any() and (days[r.b] - days[w.paid[w.t.index[j]][w.paid[w.t.index[j]] <= r.b][-1]]) <= np.timedelta64(130, "D") for j in y])
        # an ended paper's money goes on with the mean of those still there, from its last day
        z = x.copy()
        for i in np.flatnonzero(ends):
            stay = y[~ends]
            z[i] = (1 + x[i]) * (1 + w.ret(stay, int(lastpos[y[i]]), r.b).mean()) - 1
        soon = (lastpos[y] < min(r.b + 42, end21)) & (lastpos[y] < end21)
        rows.append({"ends": ends.mean(), "soon": soon.mean(), "nopay": (~gap & ~ends).mean(), "moved_on": r.own - z.mean(), "paying": r.own - x[gap | ends].mean(), "without_called": r.own - x[~soon].mean(), "middle_like": r.own - np.median(x)})
    c = pd.concat([c.reset_index(drop=True), pd.DataFrame(rows)], axis=1)

    def say(name: str, x: str, u: pd.DataFrame = c) -> None:
        a, e = B.mean_error(u, x)
        m, f = L.by_paper(u, x, "block")
        print(f"{name}: each month alike {100 * a:+.2f}% (error {100 * e:.2f}); each paper alike {100 * m:+.2f}% (error {100 * f:.2f})")

    print("FAULTS OF LOOK 5, lead over older papers within half a dollar of 25, sessions 20 to 125, before cost; errors over the blocks")
    say("as taken", "like")
    print(f"older papers near 25 that end inside the window: {c.ends.mean():.1%}; that end inside it or within 42 sessions after: {c.soon.mean():.1%}; still there but without a payment in the last 130 days of it: {c.nopay.mean():.1%}")
    say("money of ended papers moves on into the others", "moved_on")
    say("without older papers whose payments stop", "paying")
    say("without older papers that end soon (hindsight, a check only)", "without_called")
    say("against the middle older paper instead of the mean", "middle_like")
    g = c.groupby("month").agg(v=("like", "mean"), n=("like", "size"), block=("block", "first"))
    print(f"months with fewer than five new papers: {(g.n < 5).sum()} of {len(g)}, their mean {100 * g.v[g.n < 5].mean():+.2f}%; the others {100 * g.v[g.n >= 5].mean():+.2f}%")
    b = g.groupby("block").v.mean()
    print(f"blocks above zero {(b > 0).sum()} of {len(b)}; without the best block {100 * g.v[g.block != b.idxmax()].mean():+.2f}%, without the worst {100 * g.v[g.block != b.idxmin()].mean():+.2f}%")
    q = c.like.quantile([.02, .98])
    say("without the two hundredths of cases at either end", "like", c[c.like.between(*q)])


if __name__ == "__main__":
    main(Path(sys.argv[1]))

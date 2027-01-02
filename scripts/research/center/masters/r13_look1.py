# ruff: noqa: E501
"""Round masters-r13, look 1: the seller who did not sell this year, against like shares. Learning half only, before cost.

Sign `silent` of r13_signs.py, like shares and book of r13_like.py: three months held, monthly thirds, each company alike, lag 1.
Beside it, and counted as a second look, `habit_sale`: the same two years of habit, and he sells again. It has no direction. A lead
that both share belongs to the kind of company, not to the choice. The control is not the same seller in all but the choice: more of
them sell every month and by plan, so the difference of the two is a hint at the silence, not the silence itself.

    python r13_look1.py count <scratch>/build            cases, and how like the like shares are; no return
    python r13_look1.py trial <scratch>/build            invented returns with a planted lead: does the machine find it?
    python r13_look1.py run <scratch>/build <commit>     once; refuses unless that commit holds these very programs and the lot
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r13_halves as H  # noqa: E402
import r13_like as L  # noqa: E402

SIGN, CONTROL = "silent", "habit_sale"
COST, FULL = 0.6, 2.0                     # points a year: one side's cost of this sign (r13_sums), and what would make it a pillar
TABLES = "5b055294"                       # first letters of the sum of ground, days and signs as they stood at the commit
FILES = ["r13_forms.py", "r13_ground.py", "r13_signs.py", "r13_halves.py", "r13_halves.csv", "r13_like.py", "r13_look1.py"]


def stamp(out: Path) -> str:
    h = hashlib.sha256()
    for f in ("ground", "days", "signs"):
        x = pd.read_parquet(out / f"{f}.parquet")
        h.update(pd.util.hash_pandas_object(x, index=False).to_numpy().tobytes())
    return h.hexdigest()[:8]


def pairs(g: pd.DataFrame, s: pd.DataFrame, name: str) -> dict:
    return L.like(g, L.state(s, name, 1), L.state(s, name))


def points(x: pd.Series) -> str:
    return f"{1200 * x.mean():+.1f} points a year, error {1200 * L.error(x):.1f}, {len(x)} months, {(x > 0).mean():.0%} above zero"


def word(a: pd.Series, d: pd.Series) -> str:
    """The line, written before the look (round page, section 11)."""
    lead, e, diff = 1200 * a.mean(), 1200 * L.error(a), 1200 * d.mean()
    blocks = a.groupby(a.index // 6).mean()
    rest = 1200 * a[a.index // 6 != blocks.idxmax()].mean()
    if lead >= FULL and lead >= 2 * e and diff >= 1 and rest > 0:
        return "PILLAR"
    if lead >= COST and lead >= e and diff > 0:
        return "BLOCK"
    return "NOT CARRYING"


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    g, s = pd.read_parquet(out / "ground.parquet"), pd.read_parquet(out / "signs.parquet")
    print("tables", stamp(out))
    if what == "count":
        full = g[g.full].set_index(["ticker", "m"])
        for name in (SIGN, CONTROL):
            p = pairs(g, s, name)
            n = pd.Series({m: len(a) for m, (a, _) in p.items()})
            want = pd.MultiIndex.from_frame(g[g.full][["cik", "m"]]).isin(L.state(s, name, 1)).sum()
            print(f"{name}: {n.sum()} cases with like shares of {want}; a decision month fewest {n.min()}, middle {n.median():.0f}, most {n.max()}")
            gap = {}
            for t in L.TRAITS:
                v = full[t]
                own = np.concatenate([v.reindex(pd.MultiIndex.from_product([a, [m]])).to_numpy() for m, (a, _) in p.items()])
                like = np.concatenate([v.reindex(pd.MultiIndex.from_product([b.ravel(), [m]])).to_numpy().reshape(b.shape).mean(1) for m, (_, b) in p.items()])
                gap[t[2:]] = (round(float(own.mean()), 3), round(float(like.mean()), 3), round(float(np.abs(own - like).mean()), 3))
            print("   place of the case, of its like shares, mean distance:", gap)
            use = pd.Series(np.concatenate([b.ravel() for _, b in p.values()])).value_counts()
            print(f"   like shares used: {len(use)} companies; the busiest tenth stands in {use.head(len(use) // 10).sum() / use.sum():.0%} of the places")
        return
    if what == "trial":
        rng = np.random.default_rng(1)
        p, q = pairs(g, s, SIGN), pairs(g, s, CONTROL)
        tick = np.array(sorted(g.ticker.unique()))
        at = {t: i for i, t in enumerate(tick)}
        ind = g.drop_duplicates("ticker").set_index("ticker").industry.reindex(tick).astype("category").cat.codes.to_numpy()
        for lead in (0., .02, .032):
            got, err, words = [], [], []
            for w in range(200):
                m = H.months("learning", H.draw(f"trial {w}"))
                r = rng.normal(0, .09, (len(m), len(tick))) + rng.normal(0, .03, (len(m), 12))[:, ind] + rng.normal(.01, .05, (len(m), 1))
                for i, x in enumerate(m):          # the lead sits on the companies held
                    held = {t for d in (x - 2, x - 1, x) if d in p for t in p[d][0]}
                    r[i, [at[t] for t in held]] += lead / 12
                ret = pd.DataFrame(r, index=m, columns=tick)
                a, b = L.book(p, ret).lead, L.book(q, ret).lead
                got.append(1200 * a.mean())
                err.append(1200 * L.error(a))
                words.append(word(a, (a - b).dropna()))
            print(f"planted {100 * lead:.1f} points a year: found {np.mean(got):+.2f}, scatter of 200 worlds {np.std(got):.2f}, error named by the program {np.mean(err):.2f};", pd.Series(words).value_counts().to_dict())
        return
    here = Path(__file__).resolve().parent
    if what != "run" or len(sys.argv) < 4 or not all(H.committed(sys.argv[3], here / f) for f in FILES):
        raise SystemExit("count, trial, or run <build> <commit that holds all programs and the lot>")
    if stamp(out) != TABLES:
        raise SystemExit("the tables are not those of the plan")
    done = out / "look1.parquet"
    if done.exists():
        raise SystemExit("look 1 has been taken")
    ret = H.returns(out, "learning")
    p, q = pairs(g, s, SIGN), pairs(g, s, CONTROL)
    a, b = L.book(p, ret), L.book(q, ret)
    a.join(b, rsuffix="_control").to_parquet(done)
    d = (a.lead - b.lead).dropna()
    print("LOOK 1. Learning half, three months held, before cost; programs of commit", sys.argv[3])
    print("HEADLINE, silent over like shares:", points(a.lead))
    print("CONTROL, sold again over like shares:", points(b.lead))
    print("first less second:", points(d))
    print("LINE:", word(a.lead, d))
    print("beside it, for the arithmetic of the look")
    print(f"   own return a year {1200 * a.own.mean():.1f}, like shares {1200 * a.peers.mean():.1f}; swing of the lead {100 * a.lead.std() * np.sqrt(12):.1f}% a year; companies held, middle {a.cases.median() :.0f}")
    rng = np.random.default_rng(1)
    fake = [1200 * L.book({m: (y[np.arange(len(y)), rng.integers(0, y.shape[1], len(y))], y) for m, (_, y) in p.items()}, ret).lead.mean() for _ in range(20)]
    print(f"   the same book with one like share, dealt by lot, in place of each case, 20 times: mean {np.mean(fake):+.2f}, scatter {np.std(fake):.2f}")


if __name__ == "__main__":
    main()

# ruff: noqa: E501
"""Round masters-r13, looks 3 to 10: the other eight signs, each alone against like shares. Learning half, three months, before cost.

Signs (r13_signs.py), direction, like shares, fill, book (r13_like.py) and the line stood before the lot; look 1 changed nothing. The
lead is counted in the sign's direction: for a bad sign it is how far its companies FALL BEHIND like shares. One line for all:

    PILLAR         2 points a year and two errors, and above zero without its best half year
    BLOCK          its own cost of one side (r13_sums, usual line) and one error
    NOT CARRYING   else, also when it points the other way. No sign is turned round.

    python r13_looks3to10.py count <scratch>/build          cases and thin months; no return
    python r13_looks3to10.py trial <scratch>/build          invented returns: what chance and a true lead do with the line
    python r13_looks3to10.py run <scratch>/build <commit>   once, all eight; refuses unless that commit holds these very programs
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r13_halves as H  # noqa: E402
import r13_like as L  # noqa: E402
import r13_look1 as K  # noqa: E402

WAY = {"buy": 1, "kept": 1, "free_sale": -1, "sold_early": -1, "gift": -1, "silent_buyer": -1, "short_plan": -1, "quiet": -1}
COST = {"buy": .83, "kept": .77, "free_sale": .62, "sold_early": .60, "gift": .51, "silent_buyer": .92, "short_plan": .66, "quiet": .94}
FULL = 2.0
FILES = [*K.FILES, "r13_looks3to10.py"]


def word(x: pd.Series, cost: float) -> str:
    """x is the monthly lead in the sign's direction."""
    lead, e = 1200 * x.mean(), 1200 * L.error(x)
    half = x.groupby(x.index // 6).mean()
    if lead >= FULL and lead >= 2 * e and x[x.index // 6 != half.idxmax()].mean() > 0:
        return "PILLAR"
    return "BLOCK" if lead >= cost and lead >= e else "NOT CARRYING"


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    g, s = pd.read_parquet(out / "ground.parquet"), pd.read_parquet(out / "signs.parquet")
    if K.stamp(out) != K.TABLES:
        raise SystemExit("the tables are not those of the plan")
    months = H.months("learning")
    if what == "count":
        for k in WAY:
            p = K.pairs(g, s, k)
            n = pd.Series({m: len(a) for m, (a, _) in p.items()})
            tr = pd.DataFrame({j: n.reindex([m - j for m in months]).fillna(0).to_numpy() for j in range(L.HOLD)}, index=months)
            fit = (tr >= 5).sum(axis=1)
            print(f"{k:13s} cases that earn in the learning half {int(n[[m for m in n.index if {m, m + 1, m + 2} & set(months)]].sum()):6d}; positions a month, middle {tr.sum(axis=1).median():.0f}, fewest {tr.sum(axis=1).min():.0f};"
                  f" months with all three tranches {(fit == 3).sum()} of {len(months)}, with none {(fit == 0).sum()}")
        return
    if what == "trial":
        pairs = {k: K.pairs(g, s, k) for k in WAY}
        tick = np.array(sorted(g.ticker.unique()))
        ind = g.drop_duplicates("ticker").set_index("ticker").industry.reindex(tick).astype("category").cat.codes.to_numpy()
        rng = np.random.default_rng(3)
        true, rows, worlds = (0, 2, 4), [], 150
        for w in range(worlds):
            r = rng.normal(0, .09, (len(months), len(tick))) + rng.normal(0, .03, (len(months), 12))[:, ind] + rng.normal(.01, .05, (len(months), 1))
            ret = pd.DataFrame(r, index=months, columns=tick)
            for k, p in pairs.items():
                x = L.book(p, ret).lead * WAY[k]
                rows += [(w, k, t, word(x + t / 1200, COST[k]), 1200 * x.mean(), 1200 * L.error(x)) for t in true]
        d = pd.DataFrame(rows, columns=["world", "sign", "true", "word", "lead", "error"])
        z = d[d.true == 0].groupby("sign")
        t = pd.DataFrame({"scatter": z.lead.std(), "error named": z.error.mean()}).round(1)
        for a in true:
            for name in ("PILLAR", "BLOCK"):
                t[f"true {a}: {name.lower()} in 100"] = (100 * (d[d.true == a].word == name).groupby(d.sign).mean()).round(0).astype(int)
        print(f"{worlds} invented worlds\n" + t.loc[list(WAY)].to_string())
        o = d[d.true == 0].groupby("world").word.agg(list)
        print("eight worthless signs: at least one pillar in", round(100 * o.map(lambda x: "PILLAR" in x).mean()), "of 100 worlds, at least one block or better in", round(100 * o.map(lambda x: any(i != "NOT CARRYING" for i in x)).mean()),
              "; blocks or better on average", round(o.map(lambda x: sum(i != "NOT CARRYING" for i in x)).mean(), 1))
        return
    here = Path(__file__).resolve().parent
    if what != "run" or len(sys.argv) < 4 or not all(H.committed(sys.argv[3], here / f) for f in FILES):
        raise SystemExit("count, trial, or run <build> <commit that holds all programs and the lot>")
    done = out / "looks3to10.parquet"
    if done.exists():
        raise SystemExit("looks 3 to 10 have been taken")
    ret = H.returns(out, "learning")
    books = {k: L.book(K.pairs(g, s, k), ret) for k in WAY}
    pd.concat(books).to_parquet(done)
    print("LOOKS 3 TO 10. Learning half, three months held, before cost, lead in the sign's direction; programs of commit", sys.argv[3])
    for n, (k, w) in enumerate(books.items(), 3):
        x = w.lead * WAY[k]
        half = x.groupby(x.index // 6).mean()
        print(f"{n:3d} {k:13s} {1200 * x.mean():+5.1f} points a year, error {1200 * L.error(x):.1f}; half years above zero {(half > 0).sum()} of {len(half)}, without the best {1200 * x[x.index // 6 != half.idxmax()].mean():+.1f}; own {1200 * w.own.mean():.1f}, like {1200 * w.peers.mean():.1f};"
              f" positions {w.cases.median():.0f}, months {len(x)}   {word(x, COST[k])}")


if __name__ == "__main__":
    main()

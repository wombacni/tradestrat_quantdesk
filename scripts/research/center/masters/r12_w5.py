"""masters-r12: attack on the sum. Are the positions needed? Do its neighbours do the same?"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_door as door
from r12_w3 import COST, ranks
from r12_w4 import bill, book, table


def ratio(x: pd.Series) -> float:
    return float(x.mean() / x.std() * 252**0.5)


def placebo(p: pd.DataFrame, draws: int = 200) -> np.ndarray:
    """The hedgers' change keeps its link to last week's price, the rest is dealt out by lot."""
    rng = np.random.default_rng(12)
    d = p.dropna(subset=["q_s", "past_s"]).copy()
    d["rq"], d["rp"] = ranks(d, "q_s"), ranks(d, "past_s")
    beta = (d.rq * d.rp).sum() / (d.rp**2).sum()
    rest = (d.rq - beta * d.rp).to_numpy()
    groups = list(d.reset_index().groupby("report_date").indices.values())
    out = []
    for _ in range(draws):
        mixed = rest.copy()
        for i in groups:
            mixed[i] = rest[rng.permutation(i)]
        d["f"] = beta * d.rp + mixed
        d["fake"] = ranks(d, "f") + d.rp
        out.append(ratio(book(d, "fake").gross))
    return np.array(out)


def main() -> None:
    p = table()
    q = p[~p.thin].copy()
    real = ratio(book(q, "both").gross)
    f = placebo(q)
    print(
        f"real {real:.2f}; positions dealt by lot: middle {np.median(f):.2f}, 95th in 100 "
        f"{np.quantile(f, 0.95):.2f}, as good or better {np.mean(f >= real):.3f}"
    )
    print("\nneighbours (not thin)")
    by = q.groupby("good")
    q["raw"] = ranks(q, "q") + ranks(q, "past")
    q["rawq"] = ranks(q, "q") + ranks(q, "past_s")
    q["funds"] = -ranks(q.assign(z=q.q_funds), "z") + ranks(q, "past_s")
    q["half"] = 0.5 * ranks(q, "q_s") + ranks(q, "past_s")
    q["twice"] = 2 * ranks(q, "q_s") + ranks(q, "past_s")
    q["two"] = q.past_s + q.past2_s
    q["q2"] = by.q_s.transform(lambda s: s + s.shift(1))
    q["long"] = ranks(q, "q2") + ranks(q, "two")
    q["withsince"] = ranks(q, "q_s") + ranks(q.assign(z=q.past_s + q.since_s), "z")
    for k in ("both", "raw", "rawq", "funds", "half", "twice", "long", "withsince"):
        print(f"{k:10s}", bill(book(q, k)))
    for h in (1, 2, 4, 6):
        print(f"{h} parts   ", bill(book(q, "both", hold=h)))
    for s in (0.1, 0.34, 0.5):
        print(f"share {s:.2f}", bill(book(q, "both", share=s)))
    print("\none unit left out at a time (not thin)")
    for u in sorted({door.GOODS[g]["unit"] for g in q.good}):
        d = q[q.good.map(lambda g: door.GOODS[g]["unit"]) != u].copy()
        d["both"] = ranks(d, "q_s") + ranks(d, "past_s")
        print(f"{u:10s}", bill(book(d, "both")))
    print("\nlong side and short side against the mean of all goods, 10 days, per cent")
    ex = q.d1_10 - q.groupby(level=0).d1_10.transform("mean")
    r = q.groupby(level=0).both.rank(pct=True)
    print("bought", round(ex[r > 0.75].mean(), 2), "sold", round(ex[r <= 0.25].mean(), 2))
    print("cost table:", COST.round_trip_bp.reindex(sorted(set(q.good))).to_dict())


if __name__ == "__main__":
    main()

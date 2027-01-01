"""masters-r12: what a private account keeps of the sum when it can hold whole contracts only.

Contract values and costs are own rounded estimates at today's prices (ma_positions_costs.csv).
Fully paid: every contract, long or short, binds its whole value, so one unit long and one short
need twice the money and the gain on the account is half of the book's.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_door as door
from r12_w3 import COST, ranks
from r12_w4 import table


def wanted(p: pd.DataFrame, hold: int = 3, share: float = 0.25) -> pd.DataFrame:
    """Share of the account per good (sum of sizes = 1), day by day, learning years."""
    days = pd.DataFrame({g: door.returns(g) for g in door.LEARN}).sort_index().index
    got = {}
    for _, d in p.dropna(subset=["both", "entry"]).groupby(level=0):
        k = max(round(len(d) * share), 1)
        o = d.sort_values("both").good.tolist()
        if len(o) < 2 * k + 1:
            continue
        w = pd.Series(0.0, index=door.LEARN)
        w[o[-k:]], w[o[:k]] = 0.5 / k, -0.5 / k
        got[d.entry.max()] = w
    w = pd.DataFrame(got).T.sort_index()
    w = w.groupby(w.index.year).transform(lambda s: s.rolling(hold, min_periods=1).sum() / hold)
    return w.reindex(days).groupby(days.year).ffill().fillna(0)


def held(w: pd.DataFrame, account: float, small: bool) -> pd.DataFrame:
    """Whole contracts nearest to the wish, as shares of the account."""
    size = COST.contract_usd.astype(float)
    if small:
        size = COST.small_contract_usd.fillna(size)
    size = size.reindex(w.columns)
    return (w * account / size).round() * size / account


def line(w: pd.DataFrame) -> str:
    r = pd.DataFrame({g: door.returns(g) for g in door.LEARN}).reindex(w.index).fillna(0)
    before = w.groupby(w.index.year).shift(1).fillna(0)
    cost = ((w - before).abs() * COST.round_trip_bp.reindex(w.columns) / 2e4).sum(axis=1)
    n = (before * r).sum(axis=1) - cost
    ratio = n.mean() / n.std() * 252**0.5 if n.std() > 0 else np.nan
    gross = w.abs().sum(axis=1)
    return (
        f"net {2.52e4 * n.mean():5.1f}% a year, ratio {ratio:5.2f}, money at work middle "
        f"{100 * gross.median():4.0f}% most {100 * gross.max():4.0f}%, goods held "
        f"{(w != 0).sum(axis=1).median():.0f}"
    )


def main() -> None:
    p = table()
    p = p[~p.thin].copy()
    has = COST.small_contract_usd.notna()
    few = p[p.good.map(has)].copy()
    few["both"] = ranks(few, "q_s") + ranks(few, "past_s")
    for name, d in (("11 goods", p), (f"only the {few.good.nunique()} with a small contract", few)):
        for hold in (3, 1):
            w = wanted(d, hold)
            print(f"\n{name}, {hold} part(s); any size: {line(w)}")
            for a in (25_000, 50_000, 100_000, 250_000, 500_000, 1_000_000):
                print(f"{a:>9,} dollars: {line(held(w, a, True))}")


if __name__ == "__main__":
    main()

"""masters-r12: shape of the two parts, conditions joined, a learner with each year left out."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import Ridge

sys.path.insert(0, str(Path(__file__).parent))
from r12_w3 import ranks
from r12_w4 import bill, book, table

FEATURES = ["q_s", "past_s", "past2_s", "since_s", "trend_s", "curve_s", "hp52"]


def left_out(d: pd.DataFrame, make, cols: list[str]) -> pd.Series:
    """Forecast of the excess return of ten days for each year from the ten others."""
    y = d.d1_10_s - d.groupby(level=0).d1_10_s.transform("mean")
    out = pd.Series(np.nan, index=range(len(d)))
    year, x = d.index.year.to_numpy(), d[cols].fillna(0).to_numpy()
    for k in np.unique(year):
        train = (year != k) & y.notna().to_numpy()
        out[np.flatnonzero(year == k)] = (
            make().fit(x[train], y.to_numpy()[train]).predict(x[year == k])
        )
    return pd.Series(out.to_numpy(), index=d.index)


def main() -> None:
    p = table()
    q = p[~p.thin].copy()
    ex = q.d1_10_s - q.groupby(level=0).d1_10_s.transform("mean")
    bins = [-9, -1.5, -1, -0.5, 0, 0.5, 1, 1.5, 9]
    for k in ("past_s", "q_s"):
        g = ex.groupby(pd.cut(q[k], bins))
        print(
            k,
            "-> next 10 days, usual weeks",
            dict(zip(bins[:-1], g.mean().round(3), strict=True)),
            g.size().tolist(),
        )
    calm = q[~q.wild].copy()
    calm["both"] = ranks(calm, "q_s") + ranks(calm, "past_s")
    q["calm"] = q.both.where(~q.wild, 0.0)
    q["clip"] = ranks(
        q.assign(z=q.past_s.where(q.past_s.abs() <= 1, np.sign(q.past_s) * 0.5)), "z"
    ) + ranks(q, "q_s")
    q["curve+"] = q.both + 0.5 * ranks(q, "curve_s").fillna(0) + 0.5 * ranks(q, "trend_s").fillna(0)
    r = pd.DataFrame({f"r_{k}": ranks(q, k) for k in FEATURES})
    for k in r:
        q[k] = r[k].to_numpy()
    two, all_ = ["r_q_s", "r_past_s"], list(r)
    q["ridge2"] = left_out(q, lambda: Ridge(100), two)
    q["ridge7"] = left_out(q, lambda: Ridge(100), all_)
    trees = lambda: GradientBoostingRegressor(  # noqa: E731
        n_estimators=100,
        max_depth=3,
        learning_rate=0.03,
        min_samples_leaf=100,
        subsample=0.5,
        random_state=0,
    )
    q["trees2"], q["trees7"] = left_out(q, trees, two), left_out(q, trees, all_)
    print("\nbooks, not thin")
    print("both      ", bill(book(q, "both")))
    print("calm only ", bill(book(calm, "both")))
    for k in ("calm", "clip", "curve+", "ridge2", "ridge7", "trees2", "trees7"):
        print(f"{k:10s}", bill(book(q, k)))


if __name__ == "__main__":
    main()

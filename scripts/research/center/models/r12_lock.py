"""models-r12, link 5: is more left where the lock is longer? Plan: round page, section 16.

    R12_OUT=<folder of the saved table> python r12_lock.py groups | invented | look

``groups`` and ``invented`` use rewards, trade and names of the saved table and never its funding.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import r12_reward as r
import r12_steady as steady

LONG = {"DOT": 28, "ATOM": 21, "KAVA": 21, "INJ": 21, "TIA": 21}
FREE = {"ADA": 0, "XTZ": 0, "SUI": 1, "POL": 2, "NEAR": 2, "SOL": 2.5}
MEMORY = {"SOL", "XTZ"}  # days known from memory or not confirmed
OWN, NOISE = 5.5, 8.0


def rows(open_funding: bool) -> pd.DataFrame:
    cols = ["quarter", "asset", "kind", "reward", "trade"] + ["funding"] * open_funding
    t = pd.read_csv(Path(os.environ["R12_OUT"]) / "reward_table.csv", usecols=cols)
    t = t[(t.kind == "chain") | t.asset.isin([*LONG, *FREE])].dropna(subset=["reward", "trade"])
    return t.assign(
        long=t.reward.where(t.asset.isin(LONG), 0.0), free=t.reward.where(t.asset.isin(FREE), 0.0)
    ).reset_index(drop=True)


def kept(t: pd.DataFrame) -> tuple[float, float, float, float]:
    """Share of the reward kept: long lock, free coins, the difference and its error by coin."""
    z = r.design(t, True, [])
    x = np.column_stack([t[["long", "free"]].to_numpy(float), z])
    y = t.funding.to_numpy()
    inv = np.linalg.pinv(x.T @ x)
    c = inv @ x.T @ y
    score = pd.DataFrame(x * (y - x @ c)[:, None]).groupby(t.asset.to_numpy()).sum().to_numpy()
    n = len(score)
    v = inv @ (score.T @ score) @ inv * n / (n - 1)
    return 1 + c[0], 1 + c[1], c[0] - c[1], float(np.sqrt(v[0, 0] + v[1, 1] - 2 * v[0, 1]))


if __name__ == "__main__" and sys.argv[1] == "groups":
    t = rows(False)
    for name, g in (("21 days and longer", LONG), ("free within three days", FREE)):
        x = t[t.asset.isin(g)].sort_values("asset")
        print(name)
        for q, y in x.groupby("quarter"):
            print(f"  {q}: {len(y)} coins, reward {y.reward.mean():.1f} | {' '.join(y.asset)}")

if __name__ == "__main__" and sys.argv[1] == "invented":
    t, rng = rows(False), np.random.default_rng(5)
    code = t.asset.astype("category").cat.codes.to_numpy()
    for lose_long, lose_free in ((0.5, 0.5), (0.25, 0.75), (0.0, 1.0)):
        out = []
        for _ in range(2000):
            own = rng.normal(0, OWN, code.max() + 1)[code] + rng.normal(0, NOISE, len(t))
            out.append(kept(t.assign(funding=own - lose_long * t.long - lose_free * t.free))[2:])
        d = np.array(out)
        print(f"long keeps {1 - lose_long:.2f}, free {1 - lose_free:.2f}: difference "
              f"{d[:, 0].mean():+.2f}, scatter {d[:, 0].std():.2f}; 'more by one error' in "
              f"{np.mean(d[:, 0] > d[:, 1]) * 100:.0f} of 100")  # fmt: skip

if __name__ == "__main__" and sys.argv[1] == "look":
    t = steady.quarters("all", LONG)
    print("1. 21 days and longer against the bill")
    print(t.round(1).to_string(index=False))
    print(f"   clears {int((t.over > 0).sum())} of 8, worst {t.over.min():+.1f}")
    x = rows(True).dropna(subset=["funding"])
    for name, y in (("2. kept", x), ("3. kept, without SOL and XTZ", x[~x.asset.isin(MEMORY)])):
        a, b, d, e = kept(y)
        print(f"{name}: long lock {a:.2f}, free {b:.2f}, difference {d:+.2f} (error {e:.2f})")
    t = steady.quarters("all", FREE)
    print("4. beside it: free within three days against the bill")
    print(t.round(1).to_string(index=False))
    print(f"   clears {int((t.over > 0).sum())} of 8, worst {t.over.min():+.1f}")

# ruff: noqa: E501
"""Chance to pass, for the two plans of crypto-r02: whole weeks of centred real cases (r02_plan_numbers.py) drawn again, a true net effect added.

Usage: r02_power.py <centred.pkl>. Every column was centred within year (and kind) before it was stored; a selection of cases is centred again.
The first run on 29 December 2026 left that second step out for the climax and so showed how two selections lie against all cases (trials.csv).
"""

import pickle
import sys

import numpy as np
import pandas as pd

rng = np.random.default_rng(20261229)
DRAWS, READ = 4000, 265                                   # 273 names in 2025 and 2026; of 2024 98 in 100 had the volume


def weeks(d: pd.DataFrame, cols: list) -> list:
    d = d.dropna(subset=cols[:1])
    return [g[cols].to_numpy() for _, g in d.groupby(d.t.dt.to_period("W"))]


def draw(w: list, n: int | None) -> tuple[np.ndarray, np.ndarray]:
    """n cases from whole weeks (n None: as many weeks as there were)."""
    pick, size = [], 0
    while (n is None and len(pick) < len(w)) or (n is not None and size < n):
        k = w[rng.integers(len(w))]
        pick.append(k)
        size += len(k)
    return np.concatenate(pick), np.repeat(np.arange(len(pick)), [len(k) for k in pick])


def p_ok(x: np.ndarray, g: np.ndarray, z: float = 1.645) -> bool:
    m = x.mean()
    e = np.sqrt((np.bincount(g, weights=x - m) ** 2).sum()) / len(x)
    return m / e >= z


def main() -> None:
    d = pickle.load(open(sys.argv[1], "rb"))
    n, c = d["new"], d["climax"]
    dev, late = weeks(n, ["hedged", "less_placebo"]), weeks(n[n.y >= 2023], ["hedged", "less_placebo"])
    cost = 0.0033
    print("NEW PERPETUALS: net a case; development stops at net mean <= 0 (D1), without its three best cases <= 0 (D2), less the same coins four weeks later <= 0 (D3); read: one-sided 5% by week (R1), above zero without the three best (R2); 265 cases")
    print(f"{'true gross':>10s} {'net':>7s} |  D1   D1+D2   D1+D3   all D | R1 alone  R1+R2 | D1 and read   all D and read")
    for gross in (0.039, 0.0195, cost, 0.0):
        net, z = gross - cost, np.zeros(8)
        for _ in range(DRAWS):
            x, _g = draw(dev, None)
            a = x[:, 0] + net
            b = np.nanmean(x[:, 1]) + gross
            d1, d2, d3 = a.mean() > 0, np.sort(a)[:-3].sum() > 0, b > 0
            y, g = draw(late, READ)
            y = y[:, 0] + net
            r1 = p_ok(y, g)
            r2 = r1 and np.sort(y)[:-3].sum() > 0
            z += [d1, d1 and d2, d1 and d3, d1 and d2 and d3, r1, r2, d1 and r2, d1 and d2 and d3 and r2]
        print(f"{gross:10.2%} {net:7.2%} | " + "  ".join(f"{v:5.0f}" for v in 100 * z / DRAWS))
    for f in (1.25, 1.5):
        z = 0
        for _ in range(DRAWS):
            y, g = draw(late, READ)
            z += p_ok(y[:, 0] * f + 0.039 - cost, g)
        print(f"  the later cases scatter {f} times as far: R1 at the full size {100 * z / DRAWS:.0f}")

    print("\nCLIMAX: development stops at net mean <= 0; read one-sided 5% by week, as many cases as in 2023 and 2024")
    forms = {"every case the same stake": c, "first ten of a week": c[c.in_week < 10], "first two of a day": c[c.in_day < 2]}
    for nm, q in forms.items():
        col = "stop 25%, hedged"
        q = q.assign(**{col: q[col] - q.groupby("y")[col].transform("mean")})      # a part of the cases has a mean of its own: centre again
        dv, lt, k = weeks(q, ["stop 25%, hedged"]), weeks(q[q.y >= 2023], ["stop 25%, hedged"]), int((q.y >= 2023).sum())
        for gross in (0.0036, 0.0054, 0.0073, 0.0018, 0.0027):
            net, z = gross - 0.0029, np.zeros(3)
            for _ in range(1500):
                x, _g = draw(dv, None)
                y, g = draw(lt, k)
                a, r = (x[:, 0] + net).mean() > 0, p_ok(y[:, 0] + net, g)
                z += [a, r, a and r]
            print(f"  {nm:26s} gross {gross:.2%}, net {net:+.2%}: development {100 * z[0] / 1500:.0f}, read {100 * z[1] / 1500:.0f}, both {100 * z[2] / 1500:.0f}")


if __name__ == "__main__":
    main()

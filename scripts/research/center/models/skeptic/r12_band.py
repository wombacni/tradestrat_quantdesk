"""Skeptic, models-r12: what the band of Binance's funding rule does to the slope. Invented gaps.

Gap P of a coin, per cent per payment: level of the quarter + coin + slow noise - pass x reward.
Funding = P + clamp(fixed - P, -0.05, 0.05). Set so that five published facts about large coins are
roughly met (S2, S6 in models-r12_sources.md); no gap or funding of ours is read.
"""

from __future__ import annotations

import numpy as np

N, YEAR = 270, 1095  # payments a quarter, a year
NINE = np.array([4, 4, 6, 15, 10, 15, 9, 15, 15], float)
R = np.r_[NINE, np.zeros(30)]
# eight quarters: middle of the gap (per cent of price), invented: two hot, two warm, four calm
LEVEL = np.array([0.11, 0.05, -0.035, -0.045, -0.035, -0.03, 0.02, -0.03])
SWING = np.array([0.11, 0.08, 0.04, 0.05, 0.035, 0.03, 0.06, 0.035])


def rule(p, fixed=0.01):
    return p + np.clip(fixed - p, -0.05, 0.05)


def gaps(passed: float, rng, coin=0.008):
    """coins x quarters x payments"""
    c, q = len(R), len(LEVEL)
    e = rng.standard_normal((c, q, N))
    for t in range(1, N):  # slow noise, half of it shared by all coins
        e[:, :, t] = 0.9 * e[:, :, t - 1] + np.sqrt(0.19) * e[:, :, t]
    e = 0.7 * e + 0.7 * e.mean(0) * np.sqrt(c)
    own = rng.normal(0, coin, c)
    return LEVEL[None, :, None] + SWING[None, :, None] * e + own[:, None, None] - (
        passed * R[:, None, None] / YEAR)


def slope(y):
    y = y - y.mean(0)
    x = R - R.mean()
    return -(x @ y) / (x @ x)


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    p = gaps(0.0, rng)
    f = rule(p)
    print(f"invented market: payments at the fixed part {np.isclose(f, 0.01).mean():.2f}, mean "
          f"funding {f.mean() * YEAR:.1f}% a year, plain gap {p.mean() * YEAR:.1f}%, median gap "
          f"{np.median(p):.3f}%")
    print("published (S2, S6): 0.42-0.50, 15 to 19%, -4 to 5%, -0.032%")
    print("share at the fixed part by quarter", np.isclose(f, 0.01).mean((0, 2)).round(2))
    print("\npass in the gap | slope of funding | slope of gap (x1095) | funding slope by quarter")
    for passed in (0, 0.5, 1, 2):
        a, g, by = [], [], []
        for _ in range(150):
            p = gaps(passed, rng)
            f = rule(p)
            by.append(slope(f.mean(2) * YEAR))
            a.append(by[-1].mean())
            g.append(slope(p.mean(2) * YEAR).mean())
        print(f"{passed:>4} | {np.mean(a):.2f} (scatter {np.std(a):.2f}) | {np.mean(g):.2f} "
              f"({np.std(g):.2f}) |", np.mean(by, 0).round(2))
    print("\n4-hour contract, no division by 2 before September 2025: funding a year at one gap")
    for mid in (-0.08, -0.03, 0.05, 0.1):
        z = mid + 0.05 * rng.standard_normal(200000)
        print(f"  gap {mid:+.2f}%: 8 h {rule(z).mean() * 1095:6.1f}   4 h, same gap "
              f"{rule(z, 0.005).mean() * 2190:6.1f}")

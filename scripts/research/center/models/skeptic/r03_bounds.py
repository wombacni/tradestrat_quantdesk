# ruff: noqa: E501
"""Skeptic, models-r03: own reckoning of the two limits and of the chances of CONFIRMED and AGAINST. Three ways, none of them the
lead's: (a) integral over the first look, (b) drawn normal and fat-tailed days with the bench's t (Newey-West, 10 lags), (c) the
seen days of the form (2022 to 2024, 2025 to November 2026), each period centred and scaled, in blocks of random length."""
import os

import numpy as np
import pandas as pd
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.stats import norm

N1, N2, L, C1, C2 = 358, 724, 10, 2.373, 1.678
F = N1 / N2


def joint(c1, c2, d1=0.0, d2=0.0, floor=-np.inf):
    """P(z1 >= c1, or floor < z1 < c1 and z2 >= c2); drifts d1, d2 of the two t."""
    r = F**.5
    inner = quad(lambda z: norm.pdf(z - d1) * norm.sf((c2 - d2 - r * (z - d1)) / (1 - F)**.5), max(floor, -9 + d1), c1)[0]
    return norm.sf(c1 - d1) + inner


def t_of(x):
    n = x.shape[1]
    u = x - x.mean(1, keepdims=True)
    v = (u * u).sum(1) + 2 * sum((1 - j / (L + 1)) * (u[:, j:] * u[:, :-j]).sum(1) for j in range(1, L + 1))
    return x.mean(1) / (np.sqrt(v * n / (n - 1)) / n)


def row(draw, true, rng, reps=40000):
    got = np.zeros(8)
    for _ in range(reps // 500):
        x = draw(rng, 500) + true / 365**.5
        a, b = t_of(x[:, :N1]), t_of(x)
        one, bad = a >= C1, a <= 0
        got += [one.sum(), bad.sum(), (one | (b >= C2)).sum(), (one | (~bad & (b >= C2))).sum(), (bad | (~one & (b <= 0))).sum(),
                (~one & (b <= 0)).sum(), (a >= 1.645).sum(), (b >= 1.645).sum()]
    return got / reps * 100


def main():
    c = brentq(lambda c: joint(c * F**-.5, c) - .05, 1.5, 2.5)
    print(f"(a) limits at a share of {F:.4f} of the days: {c * F**-.5:.3f} and {c:.3f}; at 2.373 and 1.678 the joint error is {joint(C1, C2):.4f}, "
          f"with AGAINST ending the plan {joint(C1, C2, floor=0):.4f}")
    for s in (0, .5, 1, 1.6):
        d = s * (N1 / 365)**.5, s * (N2 / 365)**.5
        print(f"    true {s}: first {norm.sf(C1 - d[0]):.3f}, in the end {joint(C1, C2, *d):.3f}, binding {joint(C1, C2, *d, floor=0):.3f}")
    p = os.environ["QUANTDESK_STORE"] + "/nl_results/center/ml_coin_week_rank_v2/daily_check_and_read.parquet"
    y = pd.read_parquet(p)
    y = y[(y["form"] == "stakes") & (y["date"] <= "2026-11-30")]
    y = np.concatenate([((g - g.mean()) / g.std()).to_numpy() for _, g in y.groupby("part")["net"]])
    print("days", len(y), "skew", round(float((y**3).mean()), 2), "kurtosis", round(float((y**4).mean()), 1), "autocorrelation 1 to 5",
          [round(float((y[k:] * y[:-k]).mean()), 3) for k in range(1, 6)])

    def seen(rng, m, mean=10):
        i = np.empty((m, N2), int)
        i[:, 0] = rng.integers(len(y), size=m)
        new, at = rng.random((m, N2)) < 1 / mean, rng.integers(len(y), size=(m, N2))
        for k in range(1, N2):
            i[:, k] = np.where(new[:, k], at[:, k], (i[:, k - 1] + 1) % len(y))
        return y[i]
    ways = {"normal days": lambda r, m: r.standard_normal((m, N2)), "t with 4 degrees": lambda r, m: r.standard_t(4, (m, N2)) / 2**.5,
            "seen days, blocks of 10": seen, "seen days, blocks of 40": lambda r, m: seen(r, m, 40)}
    cols = ["1 CONF", "1 AGAINST", "end CONF", "end CONF, AGAINST ends it", "AGAINST as the plan runs", "end AGAINST (lead's row)", "t1>1.645", "t2>1.645"]
    for name, f in ways.items():
        print(name)
        print(pd.DataFrame({s: row(f, s, np.random.default_rng(7)) for s in (0, .5, 1, 1.6)}, index=cols).round(1).to_string())


if __name__ == "__main__":
    main()

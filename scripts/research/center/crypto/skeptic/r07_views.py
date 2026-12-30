# ruff: noqa: E501
"""crypto-r07, skeptic: ARITHMETIC on figures already on the page. What must the edge be in 23 new months, and how likely is it?"""
from math import erf, sqrt

import numpy as np

SD, DAYS, TURN = 22.6 * 100 / sqrt(365), 699, 2.44       # bp a day of the fully paid book
YEAR, ERR = np.array([49.1, 41.4, 14.7]), np.array([12.2, 12.1, 12.8])


def phi(z):
    return .5 * (1 + erf(z / sqrt(2)))


def seen(edge, spread=0.0, c=2.5):
    """Chance of p <= 0.05 when the true edge is drawn from a normal with this mean and spread."""
    se = 2 * SD / sqrt(DAYS)
    return 100 * phi((edge - TURN * c - 1.645 * se) / sqrt(se ** 2 + spread ** 2))


def main():
    se = 2 * SD / sqrt(DAYS)
    print(f"error of the edge over 699 days {se:.1f} bp")
    for c in (2.5, 3.8, 5.0):
        bar = TURN * c + 1.645 * se
        print(f"cost {c}: seen in 50 of 100 at a true {bar:.1f} bp, in 80 at {bar + .842 * se:.1f}; twice the cost {2 * TURN * c:.1f}; at 14.7: edge over cost {14.7 / TURN / c:.2f}, {(14.7 - TURN * c) * 1.825:.1f}% a year, seen {seen(14.7, c=c):.0f}; at 24.0 seen {seen(24.0, c=c):.0f}")
    print(f"twice the cost at 14.7 allows {14.7 / 2 / TURN:.2f} bp a trade; at 24.0 {24 / 2 / TURN:.2f}")
    v = ERR ** 2
    w = 1 / v
    mean = (w * YEAR).sum() / w.sum()
    q = (w * (YEAR - mean) ** 2).sum()
    tau2 = max(0, (q - 2) / (w.sum() - (w ** 2).sum() / w.sum()))
    b = tau2 / (tau2 + v[2])
    print(f"\nyears differ more than chance? Q {q:.2f} on 2 degrees (p {np.exp(-q / 2):.2f}); true swing between years {sqrt(tau2):.1f} bp; 2024 shrunk towards the mean {mean + b * (YEAR[2] - mean):.1f}")
    for step in (5, 10, 15, 20):                               # level that wanders from year to year
        m, p = YEAR[0], v[0]
        for y, e in zip(YEAR[1:], v[1:], strict=True):
            p += step ** 2
            k = p / (p + e)
            m, p = m + k * (y - m), (1 - k) * p
        s = sqrt(p + 1.5 * step ** 2)
        print(f"  level wanders by {step} a year: end of 2024 {m:.1f}, middle of the 23 months the same +- {s:.0f}; seen {seen(m, s):.0f}")
    print("\nviews: name, centre, spread, seen at 2.5, true edge above the cost, true edge above twice the cost; at 3.8 bp seen")
    views = [("nothing fades", 35.0, 7.1), ("judged on the page", 24.0, 8), ("2024 goes on", 14.7, 12.8), ("half of 2024 (use, publication)", 7.4, 8),
             ("straight line goes on", 4.7, 22), ("as coin_neutral kept, 0.45 of 2.42 before costs", 35 * .45 / 2.42, 8), ("as the week ranking's link kept", None, 8)]
    out = {}
    for n, m, s in views:
        if m is None:
            continue
        out[n] = m, s
        print(f"  {n:50s} {m:5.1f} +- {s:4.1f}: {seen(m, s):3.0f}; {100 * phi((m - 6.1) / s):3.0f}; {100 * phi((m - 12.2) / s):3.0f}; {seen(m, s, 3.8):3.0f}")
    weight = {"nothing fades": .05, "judged on the page": .25, "2024 goes on": .35, "half of 2024 (use, publication)": .15, "straight line goes on": .1, "as coin_neutral kept, 0.45 of 2.42 before costs": .1}
    print("  my mixture", weight)
    print(f"  centre {sum(w * out[n][0] for n, w in weight.items()):.1f}; seen {sum(w * seen(*out[n]) for n, w in weight.items()):.0f}; at 3.8 {sum(w * seen(*out[n], 3.8) for n, w in weight.items()):.0f}; pays its cost {sum(w * 100 * phi((out[n][0] - 6.1) / out[n][1]) for n, w in weight.items()):.0f}")


if __name__ == "__main__":
    main()

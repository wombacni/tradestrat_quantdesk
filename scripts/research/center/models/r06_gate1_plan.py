# ruff: noqa: E501
"""models-r06, before any figure: (1) does the netting factor of the rule of gate 1 hold on made-up books, (2) how often does the gate let a true ratio pass.
Made-up numbers only; no market data is read."""
from math import sqrt

import numpy as np

rng = np.random.default_rng(6)
M, N = 2200, 160


def world(common, styles, q, persist, own=0.30, style_vol=0.05):
    """Scores of N signals for M shares: some of each score is shared through a few styles; the styles also move returns."""
    B = rng.normal(size=(M, styles))
    lam = rng.normal(size=(N, styles)) * sqrt(common / styles) + sqrt(common / styles) * 0.5
    keep = np.sqrt(np.clip(1 - (lam ** 2).sum(1), 0.05, None))
    e = rng.normal(size=(M, N))
    e2 = persist * e + np.sqrt(1 - persist ** 2) * rng.normal(size=(M, N))

    def pos(e):
        s = B @ lam.T + e * keep
        k = (q * M).astype(int)
        r = s.argsort(0).argsort(0)
        return (r >= M - k) / k - (r < k) / k
    p, p2 = pos(e), pos(e2)
    def risk(w):
        return np.sqrt((w ** 2).sum(0) * own ** 2 + ((B.T @ w) ** 2).sum(0) * style_vol ** 2)
    v = risk(p)
    a = 0.10 / v
    book, book2 = p @ a / N, p2 @ a / N
    R = risk(book[:, None])[0] / 0.10
    n = 2 * np.mean((q * M).astype(int))
    K = min(1, sqrt(2 / np.pi) * sqrt(M / n) * R)
    gross = np.abs(book).sum() / (2 * a.mean())
    trade = np.abs(book2 - book).sum() / (np.abs(p2 - p).sum(0) * a).mean()
    c = np.corrcoef(p.T)
    return c[np.triu_indices(N, 1)].mean(), v.mean(), R, K, gross, trade


print("Netting on made-up books: mean link of positions, swing of one part, swing of the book over that of its parts, factor K of the rule, true share of the gross left, true share of the trades left")
for common in (0.05, 0.2, 0.4, 0.6):
    for sty in (3, 10):
        q = rng.uniform(0.08, 0.3, N)
        r = rng.uniform(0.3, 0.98, N)
        x = np.mean([world(common, sty, q, r) for _ in range(4)], axis=0)
        print(f"  common {common:.2f} styles {sty:2d}: " + "  ".join(f"{z:.2f}" for z in x))

print("\nCost of the book in units of its ratio: (trades left x trading + K x (fee + lost interest)) / swing of the book; 15% of a side renewed a month, half spread 0.10%, fee 1.2%, bill 1.2%")
for sig in (0.08, 0.10):
    for R in (0.2, 0.3, 0.4):
        for name, z in (("K", 1), ("half of K", .5)):
            k = min(1, 0.8 * sqrt(2200 / 740) * R)
            c = z * (min(k, .35) * 4 * 0.15 * 12 * 0.0010 + k * 0.024)
            print(f"  part swings {sig:.0%}, book over parts {R}, {name}: K {k:.2f}, cost {c:.2%} a year, ratio lost {c / (R * sig):.2f}")

print("\nChance in 100 that the gate opens (17 years of months, last 9 of them read again; ratio 1.0 and 0.75 before, 0.7 after costs)")
T, L, runs = 204, 108, 40000
for lost in (0.2, 0.3, 0.4, 0.5):
    row = []
    for s in (0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
        x = rng.normal(s / sqrt(12), 1, (runs, T))
        f = lambda y: y.mean(1) / y.std(1, ddof=1) * sqrt(12)     # noqa: E731
        g, h = f(x), f(x[:, -L:])
        row.append(f"{s}: {100 * np.mean((g >= 1) & (h >= .75) & (g - lost >= .7)):.0f}")
    print(f"  costs take {lost}: true ratio before costs  " + "   ".join(row))

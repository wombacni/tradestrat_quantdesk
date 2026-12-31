"""models-r10: what the number of passes among twelve looks can say. Made-up numbers, no returns.

A card with y open years and a true Sharpe ratio s (after costs, of the lead that is tested) shows
z = s * sqrt(y) + noise and passes above 1.645. Noise is shared: correlation rho between all looks.
Every world draws twelve of the urn without putting back.
"""

import csv
from math import erf
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
URN = ROOT / "docs/research/center/departments/models/notes/models-r10_urn.csv"
RNG = np.random.default_rng(10)
WORLDS, N, Z = 200_000, 12, 1.645
SPREAD = 0.35  # how far true ratios of single cards are taken to lie apart (sets the weights)

years = np.array([float(r["years"]) for r in csv.DictReader(URN.open()) if r["urn"] == "in"])


def world(share=0.0, size=0.0, bad=0.0, rho=0.1, mined=0.0, tries=5):
    """Passes, weighted mean ratio, its error and the plain mean in each world."""
    m = len(years)
    pick = RNG.random((WORLDS, m)).argsort(1)[:, :N]
    y = years[pick]
    good = RNG.random((WORLDS, m)).argsort(1)[:, :N] < round(share * m)  # exact number in the urn
    true = np.where(good, size, bad)
    own = RNG.normal(size=(WORLDS, N))
    if mined:  # worthless cards whose idea was picked as the best of a few on these very years
        best = RNG.normal(size=(WORLDS, N, tries)).max(2)
        own = np.where(~good & (RNG.random((WORLDS, N)) < mined), best, own)
    z = true * np.sqrt(y) + np.sqrt(rho) * RNG.normal(size=(WORLDS, 1)) + np.sqrt(1 - rho) * own
    w = 1 / (1 / y + SPREAD**2)
    ratio = z / np.sqrt(y)
    mean = (w * ratio).sum(1) / w.sum(1)
    return (z > Z).sum(1), mean, ratio.mean(1)


def line(name, **kw):
    k, mean, plain = world(**kw)
    p = [100 * (k == i).mean() for i in range(4)] + [100 * (k >= 4).mean()]
    lo = 100 * (k <= 1).mean()
    print(
        f"{name:46s} {k.mean():4.1f} |"
        + "".join(f"{v:5.0f}" for v in p)
        + f" | {lo:4.0f} {100 - lo - p[4]:4.0f} {p[4]:4.0f}"
        + f" | {mean.mean():5.2f} {mean.std():4.2f} | {plain.std():4.2f}"
    )


if __name__ == "__main__":
    q = np.percentile(years, [0, 25, 50, 75, 100])
    print(f"{len(years)} cards; open years: least, quarter, middle, three quarters, most: {q}")
    for s in (0.7, 1.0):
        c = np.array([0.5 * (1 + erf((s * y**0.5 - Z) / 2**0.5)) for y in years])
        print(f"a good card of {s} is seen in {100 * c.mean():.0f} of 100 cases on average")
    print("world | mean passes | 0 1 2 3 4+ | 0-1 2-3 4+ | weighted mean, scatter | plain, scatter")
    for rho in (0.0, 0.1, 0.3):
        line(f"nothing, true ratio 0, relation {rho}", rho=rho)
    line("nothing, all lose 0.3 (their costs)", bad=-0.3)
    line("nothing, 3 in 10 best of 5 on these years", mined=0.3)
    for bad in (0.0, -0.3):
        for size in (0.7, 1.0):
            for share in (0.1, 0.2, 0.3):
                line(
                    f"{100 * share:.0f} of 100 good at {size}, the rest {bad}",
                    share=share,
                    size=size,
                    bad=bad,
                )

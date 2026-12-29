"""Chances of the weekend card of cross_asset-r03. No price of any market is read.

Source: Wang and Liu, arXiv 2611.41257, 40 weekends to 23 November 2026, other exchanges.
Between stocks of one day 0.36 (error 0.142) of the weekend move until Sunday 18:00 is
still there at Monday's opening, so 0.64 is given back. Assumed: width of the weekend move
between stocks 0.85% (0.60% beside it), fat tails, a third of the names one group (chips).
The swing of the book is set so that 40 weekends give the paper's error, not from single
stocks alone: that would be three to five times too small. Beside it 1.5 times (lesson 43).
"""

from pathlib import Path
from statistics import NormalDist

import numpy as np

NOTES = Path(__file__).resolve().parents[4] / "docs/research/center/departments/cross_asset/notes"
BACK, ERROR, PAPER = 0.639, 0.142, 40


def chosen_move(width, names=50, side=5, runs=20000):
    """Middle size of the relative weekend move of the ten chosen contracts, in %."""
    rng = np.random.default_rng(20261229)
    chip = rng.random((runs, names)) < 0.35
    own = rng.standard_t(4, (runs, names)) / np.sqrt(2)
    w = width * (np.sqrt(0.2) * rng.standard_normal((runs, 1)) * chip + np.sqrt(0.8) * own)
    w = np.sort(w - w.mean(1, keepdims=True), axis=1)
    return (w[:, -side:].mean() - w[:, :side].mean()) / 2


def main():
    chance = NormalDist()
    out = [
        __doc__.strip(),
        "",
        "Ten contracts, five sold and five bought, each a tenth of all money, one-sided 5%.",
        "round trip %, net a weekend %, swing a weekend %, net a year % (52 weekends),",
        "chance in 100 with 28, 56 (all since December 2025), 26 and 52 weekends to come",
    ]
    for width in (0.85, 0.60):
        move = chosen_move(width)
        out.append(f"\nwidth {width:.2f}%, middle relative move of the ten chosen {move:.2f}%")
        for factor in (1.0, 1.5):
            swing = factor * move * ERROR * np.sqrt(PAPER)
            for share, word in ((1.0, "full"), (0.5, "half"), (0.0, "none")):
                for cost in (0.2, 0.4):
                    net = share * BACK * move - cost
                    p = [
                        100 * (1 - chance.cdf(1.645 - net * np.sqrt(n) / swing))
                        for n in (28, 56, 26, 52)
                    ]
                    out.append(
                        f"{word}  {cost:.1f}  {net:+.2f}  {swing:.2f}  {52 * net:+4.0f}   "
                        + "  ".join(f"{q:3.0f}" for q in p)
                    )
    text = "\n".join(out)
    (NOTES / "cross_asset-r03_power.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()

"""momentum-r12: how often would the test say what? Days drawn in blocks of ten from the learning
years, their mean before cost set to a share of what the workshop saw, five years of 261 days."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from r12_test import SET, account, figures, learning, table

DRAWS, DAYS, BLOCK = 20000, 1305, 10
BILLS = 0.71  # average of the five closed years' three-month bills, % a year, public figures


def main() -> None:
    t = table(learning())
    # Euro Stoxx has no closed files of 2019 and 2020: two fifths of the days without that leg
    full, short = (
        (account(x, times=0.0), account(x), account(x, "dear"))
        for x in (t, t.drop(columns="ETXEUR"))
    )
    rng = np.random.default_rng(20270103)
    line = SET["lines"]
    print("before cost, % a year:", round(figures(full[0])["a year"], 1), "without Euro Stoxx",
          round(figures(short[0])["a year"], 1))  # fmt: skip
    for share in (1.0, 0.75, 0.5, 0.25, 0.0):
        sums, squares, dear = np.zeros(DRAWS), np.zeros(DRAWS), np.zeros(DRAWS)
        for (gross, net, more), days in ((full, DAYS * 3 // 5), (short, DAYS * 2 // 5)):
            shift = (1 - share) * gross.mean()
            n, m = (x.to_numpy() - shift for x in (net, more))
            start = rng.integers(0, len(n) - BLOCK, (DRAWS, days // BLOCK))
            at = (start[:, :, None] + np.arange(BLOCK)).reshape(DRAWS, -1)
            over = n[at] - BILLS / 261
            sums += over.sum(1)
            squares += (over**2).sum(1)
            dear += m[at].sum(1)
        count = (DAYS * 3 // 5 // BLOCK + DAYS * 2 // 5 // BLOCK) * BLOCK
        above, sd = sums / 5, np.sqrt(squares / count - (sums / count) ** 2)
        ratio = sums / count / sd * np.sqrt(261)
        good = (above >= line["above_bills"]) & (ratio >= line["ratio"]) & (dear > 0)
        against = above + BILLS <= 0
        print(f"{share:4.0%} of the workshop's size: confirmed {good.mean():.0%}, against "
              f"{against.mean():.0%}, between {1 - good.mean() - against.mean():.0%}; "
              f"true after cost {above.mean() + BILLS:.1f}% a year")  # fmt: skip


if __name__ == "__main__":
    main()

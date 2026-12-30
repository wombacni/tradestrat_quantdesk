# ruff: noqa: E501
"""momentum-r07: the line of money for the three pairs that have a size in a source. Published figures, a count of days, the
level of the VIX, and the swings of `r07_count.py`. No return of any rule is read.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/center/momentum/r07_money.py
"""
from __future__ import annotations

import os
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

CDF = NormalDist().cdf
rng = np.random.default_rng(7)


def chance(gain: float, error: float) -> int:
    return round(100 * CDF(gain / error - 1.645))


def loss(gain: float, swing: float, years: int = 10) -> str:
    x = rng.normal(gain / 12, swing / 12**.5, (20000, 12 * years)).cumsum(1)
    d = (np.maximum(np.maximum.accumulate(x, 1), 0) - x).max(1)
    return f"-{np.median(d):.0f}%, one in ten -{np.quantile(d, .9):.0f}%"


def fear() -> None:
    v = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/cboe_indices/clean/indices.parquet")
    v = v[v.symbol == "VIX"].close
    v = v[(v.index >= "1999-01-01") & (v.index <= "2021-12-31")]
    square = v**2 / 100
    base = square[(square.index >= "2001-04-09") & (square.index <= "2020-05-31")].mean()
    print("B. Reversal of large shares while the VIX is at 25 or more; per cent a year on the money, both sides fully paid")
    # days a year with a stake, share of the money in use, swing a year and its error: r07_count, weights of the source
    spans = {"1999 to 2009": (90, .82, 8.0, 2.5), "2010 to 2021": (41, .78, 4.7, 1.5), "1999 to 2021": (64, .81, 6.5, 1.4)}
    for name, (days, used, swing, error) in spans.items():
        z = v[(v >= 25) & (v.index >= name[:4]) & (v.index <= name[-4:] + "-12-31")]
        n = z / 250**.5
        # Nagel: blend of five signals, value weighted, closing prices, less the part of the first day (its share taken from the
        # equal weighted quote figures: rest = (5 x blend - first day) / 4)
        blend, first = -.06 + .16 * n, -.41 + .51 * n
        nagel = ((-.14 + .20 * n) * ((5 * blend - first) / 4 / blend)).mean()
        # Drechsler, Moreira, Savov: 0.20% in five days for the largest fifth, +0.0909% for each point of VIX squared over 100
        dms = (.20 + .0909 * (z**2 / 100 - base)).mean() / 5
        for size in (1, .5):
            for who, day in (("Nagel", nagel), ("Drechsler", dms)):
                gross = day * size / 2 * days * used                         # the figures are for one dollar on each side
                for bp in (3, 6):
                    net = gross - .5 * bp / 100 * days * used               # a quarter of the money is bought and a quarter sold a day
                    print(f"   {name}, {who}, size {size}: {day * size:.2f}% a day on a dollar a side; {gross:.1f} before, {net:.1f} after {bp} bp a side; ratio {net / swing:.2f}; seen {chance(net, error)}; loss in ten years {loss(net, swing)}")


def futures() -> None:
    print("\nC. Futures against last week's hurried speculators (Kang, Rouwenhorst, Tang: 26 goods, 1994 to 2014), one dollar a side")
    side = (7 * 5 + 19 * 8) / 26                                           # desk's cost, config/research/neutral.yaml: metals and energy 5, farm goods 8
    trip = 4 * side / 100
    for name, gain, held in (("days 5 to 10", .30, 6), ("days 5 to 20", .45, 16)):
        turns = 252 / held
        print(f"   {name}: {gain:.2f}% a round, costs {trip:.2f}%; {turns:.0f} rounds a year; fully paid {gain * turns / 2:.1f}% before, {(gain - trip) * turns / 2:.1f}% after, {(gain - trip / 2) * turns / 2:.1f}% at half the cost")
    print(f"   ratio before costs from t 3.62 in 20.8 years: {3.62 / 20.8**.5:.2f}; after costs {3.62 / 20.8**.5 * (.30 - trip) / .30:.2f}")
    a = .30 / (.75 + .25 * 21.2 / 8.9)
    print(f"   only after losses of the hedgers (a quarter of the cases, 21.2 against 8.9 bp): {a * 21.2 / 8.9:.2f}% a round, fully paid {(a * 21.2 / 8.9 - trip) * 252 / 6 / 2 / 4:.1f}% a year")


def insiders() -> None:
    print("\nA. Insiders after a fall: ev02 B, +2.94% in 60 sessions beside shares of like size (t 1.06), 0.2% a round trip")
    for n, used in USED.items():
        for size in (1, .5):
            print(f"   stake 1/{n}, {used:.0%} of the money in use, size {size}: {(2.94 * size - .2) * 252 / 60 * used:.1f}% a year")
    print("   the same screen as an account: 4.9% a year BEHIND its group (scripts/research/search/events/trials.csv)")


USED = {}
if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[4] / "docs/research/center/departments/momentum/notes/momentum-r07_count.txt").read_text()
    row = next(x for x in text.splitlines() if "money in use with a fixed stake" in x)
    USED = {int(k): float(v.strip("% '")) / 100 for k, v in (p.split(":") for p in row[row.index("{") + 1:row.index("}")].split(","))}
    fear()
    futures()
    insiders()

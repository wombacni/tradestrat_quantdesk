# ruff: noqa: E501
"""Money and chances of a hedged long-only book of thin US shares (extension of models-r05). Arithmetic; no market data is read.

Size: long leg of 12-month momentum over its own group among the smallest fifth of North American shares, 1990 to 2011, 0.73% a month before costs
(Fama, French 2012, table 2 B, subtraction by the scout). The largest long-leg figure found, taken on purpose. Measured: 7.1% swing of 150 names by lot
against IWM, 15% of the book bought a month (r05_thin.py). Assumed (A) as marked.
"""
from math import sqrt

from scipy.stats import norm

SIZE, KEPT = 12 * .73, .6                       # A: 40% lost after publication, from 2010 on
SPANS = {"2003-2009": (7, 1.0), "2010-2021": (12, KEPT), "2022-2026": (4.9, KEPT)}
COST = {"kind": .18, "careful": .42}            # half spread a side: scaled estimate; the desk's measured mix of 2016 to 2021 (masters-r03_cost.md), weighted roughly by class (A)
ROUND, HEDGE = 12 * .15, .3                     # round trips a year; A: rolling a future on the Russell 2000. Sold as a fund the interest on the proceeds is lost on top
for s, (n, kept) in SPANS.items():
    for name, f in (("full", 1), ("half", .5)):
        for k, h in COST.items():
            net = SIZE * kept * f - 2 * ROUND * h - HEDGE
            t = [f"swing {sw}: seen in {norm.cdf(net / (sw / sqrt(n)) - 1.645):4.0%}, Sharpe {net / sw:+.2f}, 0.75 shown in {norm.cdf((net / sw - .75) * sqrt(n)):4.0%}" for sw in (7.1, 9)]
            print(f"{s} {name} {k:8s} gross {SIZE * kept * f:4.1f} cost {2 * ROUND * h:.1f} hedge {HEDGE} -> {net:+.1f} | " + " | ".join(t))
print("Lead after costs that a Sharpe ratio of 0.75 needs:", {sw: round(.75 * sw, 1) for sw in (7.1, 9)})

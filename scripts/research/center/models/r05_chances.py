# ruff: noqa: E501
"""Cost, money and chances of the two books of models-r05. Arithmetic on sourced and assumed figures; no market data is read.

Measured here (r05_count.py): turnover with a band 10/30, places of the best and worst tenth, spread of random books.
Sourced: size (Li, Rossi, Yan, Zheng 2025, table 7: price-only learned tenths, value weighted, 0.98% a month, 1987 to 2019, before costs), half spreads and
fees (notes/models-r05_costs_borrow.md, spreads interpolated there), T-bills (ext/french). Assumed: everything marked A.
"""
from math import sqrt

from scipy.stats import norm

PERIODS = {"1999-2000": (.20, .35, .60), "2001-02": (.12, .20, .35), "2003-05": (.05, .08, .15), "2006-07": (.035, .055, .12), "2008-09": (.06, .10, .22),
           "2010-15": (.03, .05, .11), "2016-21": (.03, .05, .11)}
BEST, WORST = (.30, .25, .38, .06), (.16, .22, .47, .15)     # places 1-500, -1000, -2000, beyond
BUY = {"best": .18, "worst": .19}                            # of the side a month, band 10/30
BEYOND = 1.5                                                 # A: places beyond 2,000 cost this much more than 1,000-2,000


def half(p, mix):
    a, b, c = PERIODS[p]
    return a * mix[0] + b * mix[1] + c * mix[2] + BEYOND * c * mix[3]


print("Trading cost, % a year, for one dollar in each side: long, short; and round trips a year")
for p in PERIODS:
    print(f"  {p:10s} half spread {half(p, BEST):.2f} / {half(p, WORST):.2f}   cost {24 * BUY['best'] * half(p, BEST):.2f} / {24 * BUY['worst'] * half(p, WORST):.2f}   at 1.5 times {36 * BUY['best'] * half(p, BEST):.2f} / {36 * BUY['worst'] * half(p, WORST):.2f}")
print(f"  round trips a year {12 * BUY['best']:.1f} / {12 * BUY['worst']:.1f}")

spans = {  # years judged, periods with years, T-bill, size of long less short before costs at the source's size after decay (% a year), swing of 1+1
    "2003-2009 (first fit 1999-2002)": (7, {"2003-05": 3, "2006-07": 2, "2008-09": 2}, 2.3),
    "2010-2021": (12, {"2010-15": 6, "2016-21": 6}, 0.46),
    "2022-2026": (4.9, {"2016-21": 1}, 3.84)}
GROSS = 12 * .98
FULL = {"2003-2009 (first fit 1999-2002)": GROSS, "2010-2021": .6 * GROSS, "2022-2026": .6 * GROSS}      # A: 40% off once the papers were out (McLean, Pontiff 2016: 58% after publication, 26% out of sample)
SWING, LEAD_SWING, FEE = 10.0, 6.0, 1.2                                                                    # A, A (desk's record 4.4 to 7.3), A
print("\nNeutral book: per year, above T-bills. 1+1 = a dollar long and a dollar short on one dollar; half = fifty cents each, fully paid")
for s, (n, w, bill) in spans.items():
    tot = sum(w.values())
    c = sum(k * 24 * (BUY["best"] * half(p, BEST) + BUY["worst"] * half(p, WORST)) for p, k in w.items()) / tot
    cl = sum(k * 24 * BUY["best"] * half(p, BEST) for p, k in w.items()) / tot
    se, sl = SWING / sqrt(n), LEAD_SWING / sqrt(n)
    for name, f in (("full", 1), ("half", .5)):
        g = FULL[s] * f
        net = g - c - FEE - bill
        sr = net / SWING
        print(f"  {s:32s} {name}: gross {g:4.1f} cost {c:.1f} fee {FEE} lost interest {bill:.1f} -> 1+1 {net:+5.1f}, half {net / 2:+5.1f}; error {se:.1f}; seen in {norm.cdf(net / se - 1.645):4.0%}; Sharpe {sr:+.2f}, 0.75 shown in {norm.cdf((sr - .75) * sqrt(n)):4.0%}")
    for name, f in (("full", 1), ("half", .5)):
        lead = FULL[s] * f / 2 - cl
        print(f"  {s:32s} {name}: LONG ONLY over the whole list {lead:+.1f} (cost {cl:.1f}); error {sl:.1f}; seen in {norm.cdf(lead / sl - 1.645):4.0%}; over SPY if the list trails it by 2: {lead - 2:+.1f}, error {10 / sqrt(n):.1f}, seen in {norm.cdf((lead - 2) / (10 / sqrt(n)) - 1.645):4.0%}")
for sw in (8, 12):
    n, net = 12, {k: .6 * GROSS * f - .7 - FEE - .46 for k, f in (("full", 1), ("half", .5))}
    print(f"swing {sw}: 2010-2021 seen in", {k: f"{norm.cdf(v / (sw / sqrt(n)) - 1.645):.0%}" for k, v in net.items()})

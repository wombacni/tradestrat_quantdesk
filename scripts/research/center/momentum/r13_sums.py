# ruff: noqa: E501, UP031
"""momentum-r13: the sums behind the long list. Published figures and our own counts only; no price is read."""

from math import erf, log, sqrt


def seen(gain: float, swing: float, years: float, errors: float = 2.0) -> float:
    return 0.5 * (1 + erf((gain / (swing / sqrt(years)) - errors) / sqrt(2)))


def line(name: str, gain: float, swing: float, years: float) -> None:
    print(
        f"  {name}: {100 * gain:.1f}% a year, swing {100 * swing:.0f}%, ratio {gain / swing:.2f}, {years:.0f} years:"
        f" seen at two errors in {100 * seen(gain, swing, years):.0f} of 100; years for 80 of 100: {(2.84 * swing / gain) ** 2:.0f}"
    )


print(
    "A. Insiders who stop selling. Lead over like shares (source: 0.263% a month, equal stakes, 1988 to 2013), cost 0.6"
)
for label, size in (
    ("source", 0.0316),
    ("company-level regression, 0.585% in 3 months", 0.0234),
    ("half of the source", 0.0158),
):
    for rule, swing in (
        ("strict silence, 79 held", 0.042),
        ("the source's silence, 438 held", 0.017),
    ):
        for factor in (1.0, 1.5):
            line(f"{label}, {rule}, swing by lot times {factor}", size - 0.006, swing * factor, 13)

print(
    "\nB. Own Bitcoin, short the many. Foundry Labs, 2018 to September 2026, dead coins in, monthly equal parts"
)
# return a year and ratio give mean and swing: ln(1+r) = m - s*s/2, m = ratio*s
s = 0.28 + sqrt(0.28**2 - 2 * log(1 - 0.094))
m = 0.28 * s
sb = 0.65  # assumed swing of Bitcoin
mb = log(1.235) + sb * sb / 2
d = sqrt(s * s + sb * sb - 2 * 0.75 * s * sb)  # assumed correlation 0.75
print(
    f"  50 coins: compounded -9.4% a year, but mean {100 * m:.0f}% at a swing of {100 * s:.0f}%; Bitcoin compounded 23.5%, mean about {100 * mb:.0f}%"
)
print(
    f"  gap compounded {100 * (0.235 + 0.094):.0f} points, gap of the means {100 * (mb - m):.0f}: the rest is swing, which a short with equal stakes does not earn"
)
line("one dollar each side, two dollars bound, before funding", (mb - m) / 2, d / 2, 8.7)
gaps, ratios = [], []
for swing in (0.55, 0.65, 0.75):
    for link in (0.65, 0.75, 0.85):
        gap = log(1.235) + swing * swing / 2 - m
        ratio = gap / sqrt(s * s + swing * swing - 2 * link * s * swing)
        gaps.append(gap)
        ratios.append(ratio)
print(
    f"  with Bitcoin's swing 55 to 75% and a link of 0.65 to 0.85: gap {100 * min(gaps):.0f} to {100 * max(gaps):.0f} points, "
    f"ratio {min(ratios):.2f} to {max(ratios):.2f}, years {(2.84 / max(ratios)) ** 2:.0f} to {(2.84 / min(ratios)) ** 2:.0f}"
)
line(
    "own record 2022 to 2024: 13 bp a day (error 6.4), two dollars bound",
    0.13 * 3.65 / 2,
    0.064 * 3.65 / 2 * sqrt(3),
    3,
)

print(
    "\nC. Subscription rights bought from holders who must sell, exercised, share sold on delivery"
)
for disc, under, spread in (
    (0.30, 0.15, 0.28),
    (0.30, 0.15, 0.10),
    (0.30, 0.15, 0.05),
    (0.30, 0.075, 0.05),
):
    right = disc  # value of the right for one new share, as part of the share price
    gross = right * under
    cost = (
        right * spread / 2 + 0.01
    )  # half the spread of the right, 1% to sell a small share and fees
    outlay = 1 - right + right * (1 - under)
    net = (gross - cost) / outlay
    print(
        f"  right worth {disc:.0%} of the share, {under:.1%} too cheap, spread {spread:.0%}: before cost {gross / outlay:.1%}, after {net:+.1%} a case"
    )
print(
    f"  a case swings about 14% in three weeks (assumed): error of the mean on 300 cases {0.14 / sqrt(300):.1%}"
)

print(
    "\nD. After large moves of a day (over twice the usual), counts of r13_moves_count.py, quarter stakes, one day held"
)
for name, cases, dates, size, cost in (
    ("large currencies", 100, 64, 107, 1.0),
    ("indices abroad", 76, 52, 209, 1.8),
    ("oil", 29, 29, 326, 3.2),
):
    for part in (0.10, 0.05):
        net = size * part - cost
        print(
            f"  {name}: {part:.0%} of {size} bp less {cost} = {net:.1f} bp a case, {cases * net / 4 / 100:.1f}% a year;"
            f" error over 11 years about {0.8 * size / 2 / sqrt(dates * 11):.1f} bp"
        )

print(
    "\nE. Weekend gaps in large currencies: 19 cases a year of 35 bp (over half a usual day). All of the gap back,"
    f" quarter stakes, no cost: {19 * 35 / 4 / 100:.1f}% a year"
)

print(
    "\nF. German property funds. Discount d, redemption in 2 to 3 years, appraised value falls by f in that time, 2% a year paid out"
)
for d_, f, y in (
    (0.13, 0.05, 2),
    (0.25, 0.10, 3),
    (0.25, 0.25, 4),
    (0.52, 0.40, 5),
    (0.31, 0.31, 4),
):
    r = ((1 - f) / (1 - d_ + 0.01)) ** (1 / y) - 1 + 0.02 / (1 - d_)
    print(f"  discount {d_:.0%}, value down {f:.0%}, paid after {y} years: {r:+.1%} a year")

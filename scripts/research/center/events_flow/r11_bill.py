"""events_flow-r11: money a year from PUBLISHED figures only.

Bessho and others, 2018 to 2020; Ibaraki University, 2010 to 2018.
"""

from math import erf, exp, pi, sqrt


def phi(x: float) -> float:
    return exp(-x * x / 2) / sqrt(2 * pi)


def cdf(x: float) -> float:
    return 0.5 * (1 + erf(x / sqrt(2)))


def mean_from_factor(factor: float) -> float:
    """Mean in units of the swing of a normal move whose gains are ``factor`` times its losses."""
    low, high = -3.0, 3.0
    for _ in range(80):
        m = (low + high) / 2
        gains, losses = phi(m) + m * cdf(m), phi(m) - m * cdf(-m)
        low, high = (m, high) if gains / losses < factor else (low, m)
    return m


# size of a day's move 2018 to 2020 (Federal Reserve): 40, 35, 51;
# the windows' share of it as in 2012 and 2014, the quiet years
DAY = sqrt((40**2 + 35**2 + 51**2) / 3)
SHARE_A = (18.0 / 48 + 19.2 / 49) / 2
SHARE_C = (13.5 / 48 + 12.3 / 49) / 2
a, c = DAY * SHARE_A, DAY * SHARE_C
print(f"swing of A {a:.0f}, of C {c:.0f}")
pay, other, back = (mean_from_factor(f) for f in (1.46, 0.51, 2.09))
print(
    f"A on payment days {pay * a:.1f} after the interbank spread, other days {other * a:.1f}, "
    f"extra {(pay - other) * a:.1f} (own error {a * sqrt(2 / 185):.1f})"
)
print(f"C after a rise until 9:00: {back * c:.1f} on {113 / 3:.0f} days a year")
for label, cost in (
    ("today's cost beyond the interbank spread, 0.8", 0.8),
    ("the same with 1.0 more", 1.8),
):
    year_a = 185 / 3 * (pay * a - cost)
    year_c = 113 / 3 * (back * c - cost)
    swing = sqrt(185 / 3 * a * a + 113 / 3 * c * c)
    print(
        f"{label}: A {year_a / 100:.1f}% a year, A and C {(year_a + year_c) / 100:.1f}%, "
        f"swing of a year {swing / 100:.1f}%"
    )
print(
    f"Ibaraki: up on 58% of days is {0.2019 * 15:.1f} a trade at a swing of 15 from 7:00 to 10:00"
)

# ruff: noqa: E501
"""events_flow-r06: size implied by the source's money figure, cost of Bitcoin and Ether, chances, money and largest loss. No return after 08:00 UTC.

    python r06_chances.py      -> docs/research/center/departments/events_flow/notes/events_flow-r06_chances.txt

Swings are taken from notes/events_flow-r06_power.txt (window 05:35 to 07:00 UTC, Bitcoin), half-spreads from the hourly table of the coin ranking.
"""
import os
from pathlib import Path

import numpy as np
from scipy.stats import norm

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = Path(__file__).resolve().parents[4] / "docs/research/center/departments/events_flow/notes/events_flow-r06_chances.txt"
SWING = {"low, 2024": 54.8, "middle, four years": 66.8, "high, widened by 1.11": 66.8 * 1.11}
YEAR = 36.5
SWING_FRIDAY = 65.7, 67.6                                    # 05:35 to 07:00, four years; 07:00 to 08:00, 2021 to 2023
lines = []


def say(x=""):
    print(x)
    lines.append(str(x))


say("1. SIZE IMPLIED BY THE SOURCE (press article: 500 million dollars and these contracts end on an average day; abstract: about 50 million dollars a year change hands)")
itm, atm, otm = 3150 + 2586, 891 + 715, 3785 + 3117
share = (itm + atm / 2) / (itm + atm + otm)
base = share * 500e6 * 365
low = 1e4 * 50e6 / base
say(f"contracts whose payoff moves with the price: {100 * share:.0f}%, {base / 1e9:.0f} billion dollars a year")
say(f"spread over all days {low:.1f} bp; if half of the contracts end on the strong days {2 * low:.1f}; if 30% do {low / .3:.1f}; if 70% do {low / .7:.1f}")
say(f"the settlement is a mean of the last half hour: with an even fall from 07:00 it holds three quarters of the fall, so the price at 08:00 is off by {2 * low / .75:.1f} in the middle case")
sd_source = np.sqrt((89.7**2 + 75.2**2 + 33.1**2) / 3)
for n, w in ((106, "all strong days of 2021 to 2023"), (53, "half of them, negative sign")):
    say(f"needed to look significant (t 1.96) on {n} days ({w}), swing {sd_source:.0f} bp: {1.96 * sd_source / np.sqrt(n):.1f} bp")
own = 1e4 * 50e6 / (.23 * 7900 * 35000 * 365) * .55 ** -1
say(f"the same with the contracts I count in the samples (7,900 a day, 23% pay out, 55% of these on strong days, 35,000 dollars a coin as a round price): {own * .55:.0f} bp over all days, {own:.0f} on strong days. The source counts 14,244 a day; positions of Deribit are doubled up to 21 September 2021")
sizes = {"low": low, "middle": 2 * low, "high": 1.96 * sd_source / np.sqrt(53)}

say("\n2. COST, basis points a trade")
T = np.load(STORE / "nl_results/center/ml_coin_rank_ls/tables.npz", allow_pickle=True)
for c in ("BTCUSDT", "ETHUSDT"):
    k = [i for i, x in enumerate(T["names"]) if x.startswith(c + "/")]
    h = 1e4 * T["hs"][:, k]
    say(f"{c}: half-spread middle {np.nanmedian(h):.2f}, nine in ten below {np.nanpercentile(h, 90):.2f} ({np.isfinite(h).sum()} days 2022 to 2024); hurried {5 + np.nanmedian(h):.2f}")
hs = np.nanmedian(1e4 * T["hs"][:, [i for i, x in enumerate(T["names"]) if x.startswith("BTCUSDT/")]])
hurried = 2 * (5 + hs)
patient = 2 * 4.5
say(f"Bitcoin there and back: hurried {hurried:.1f}, twice {2 * hurried:.1f}; patient, at the 4.5 measured over all coins (not for Bitcoin alone) {patient:.1f}, twice {2 * patient:.1f}")

say("\n3. WHAT IS LEFT AT 08:05, bp, against twice the hurried cost")
for s, v in sizes.items():
    say(f"size {s:6s} {v:5.1f}: left " + ", ".join(f"{100 * p:.0f}% {v * p:.1f}" for p in (.5, .8, .95)))
say("size needed for twice the hurried cost: " + ", ".join(f"{2 * hurried / p:.0f} bp if {100 * p:.0f}% is left" for p in (.5, .8, .95)))

say("\n4. CHANCES IN 100 to see it against the other days at the same hour (two-sided, 5%), by what is left at 08:05")


def chance(m, sd, years, a_year=YEAR):
    n = a_year * years
    return 100 * norm.cdf(m / (sd * np.sqrt(1 / n + 1 / ((365 - a_year) * years))) - 1.96)


left = [low * .8, 2 * low * .8, sizes["high"] * .8, 2 * hurried, 30., own * .8]
say("left, bp:                " + "".join(f"{x:7.1f}" for x in left))
for w, sd in SWING.items():
    for y in (4, 1):
        say(f"{w:22s} {y} y" + "".join(f"{chance(x, sd, y):7.0f}" for x in left))
say("visible in 50 of 100: " + "; ".join(f"{w}: four years {1.96 * sd * np.sqrt(1 / 146 + 1 / 1314):.0f} bp, one year {1.96 * sd * np.sqrt(1 / 36.5 + 1 / 328.5):.0f}" for w, sd in SWING.items()))

say("\n4b. AGAINST OTHER FRIDAYS (26 of 29 strong days in the samples are Fridays: 33 of 52 a year), Friday swing FRI")
FRI, FRI_BEFORE = SWING_FRIDAY
for y in (4, 1):
    e = FRI * np.sqrt(1 / (33 * y) + 1 / (19 * y))
    say(f"{y} y: visible in 50 of 100: {1.96 * e:.0f} bp; chances " + ", ".join(f"{x:.0f} bp {100 * norm.cdf(x / e - 1.96):.0f}" for x in left))
say("\n4c. STEP 0, the fall from 07:00 to 08:00 alone, 2021 to 2023, about 110 strong days")
for w, e in (("against all other days", 61.3 * np.sqrt(1 / 110 + 1 / 985)), ("against other Fridays", FRI_BEFORE * np.sqrt(1 / 98 + 1 / 58))):
    say(f"{w}: error {e:.1f} bp; gate 23 bp is met by a true fall of 12 in {100 * norm.sf((23 - 12) / e):.0f}, of 16 in {100 * norm.sf((23 - 16) / e):.0f}, of 30 in {100 * norm.sf((23 - 30) / e):.0f}, of 40 in {100 * norm.sf((23 - 40) / e):.0f} of 100")

say("\n5. MONEY, fully paid, 36.5 trades a year, middle swing, four years (20,000 made-up runs, normal law)")
rng = np.random.default_rng(6)
z = rng.standard_normal((20000, 146)) * SWING["middle, four years"]
for x in left:
    p = np.cumsum(z + x - hurried, axis=1)
    p = np.column_stack([np.zeros(len(p)), p])
    fall = (np.maximum.accumulate(p, axis=1) - p).max(1) / 100
    say(f"left {x:5.1f} bp: {YEAR * (x - hurried) / 100:+5.1f}% a year; largest loss middle {np.median(fall):.0f}%, one in ten {np.percentile(fall, 90):.0f}%")
OUT.write_text("\n".join(lines) + "\n")

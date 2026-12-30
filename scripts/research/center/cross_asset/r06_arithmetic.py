# ruff: noqa: E501
"""cross_asset-r06, step 5: what the month-end rule can bring, from figures already printed on the desk's pages.

No price is read. Sources: results/tsy_eom/RESULT.md (all ratios, days in bp, t values), areas/events.md, ev20 scrutiny
(last five sessions in TLT with the whole account: 4.9% above bills, ratio 0.74, 2009 to 2021), the desk's figure for
SPY above bills (5.4 points a year in growth, swing 17.6%; notes/cross_asset-r05_arithmetic.txt), links from
notes/cross_asset-r06_links.txt. Usage: python r06_arithmetic.py
"""

import numpy as np
from scipy.stats import norm

K = np.array([2, 3, 4, 5])
TLT = {"2002 to 2018": [0.92, 0.85, 0.69, 0.71], "2019 to 2026": [0.31, 0.41, 0.34, 0.50]}
SWING5 = 4.9 / 0.74                       # swing a year of TLT, whole account, last five sessions
SWING = SWING5 * np.sqrt(K / 5)           # shorter windows by the root of the days
INDEX, INDEX_SWING = 5.4 + 17.6**2 / 200, 17.6   # mean above bills, swing
SIDES = 0.48                              # 24 sides a year in the index fund at 2 bp (PROTOCOL.md, base case)
SESSIONS = 252 / 12


def deepest(gain: float, swing: float, years: int = 10, n: int = 20000) -> tuple[float, float]:
    """Largest loss in ten years, middle case and one in ten; months drawn with fat tails (t with 5 degrees)."""
    rng = np.random.default_rng(6)
    x = rng.standard_t(5, (n, 12 * years)) * np.sqrt(3 / 5) * swing / 100 / 12**0.5 + gain / 100 / 12
    level = np.cumprod(1 + np.maximum(x, -0.9), axis=1)
    top = np.maximum(np.maximum.accumulate(level, axis=1), 1)
    return tuple(100 * np.quantile((level / top - 1).min(axis=1), q) for q in (0.5, 0.1))


gain = {name: np.array(r) * SWING for name, r in TLT.items()}
gain["all 24.4 years"] = (16.4 * gain["2002 to 2018"] + 8 * gain["2019 to 2026"]) / 24.4
gain["half of 2019 to 2026"] = gain["2019 to 2026"] / 2
lost = INDEX * K / SESSIONS
print(f"TLT whole account, swing a year by window {np.round(SWING, 1)}, mean {SWING.mean():.1f}%")
print(f"check by days, less 24 sides of 2 bp, before bills are taken off: 2002 to 2018 {12.4 * 0.42 - 0.48:.1f}%, 2019 to 2026 "
      f"{7.6 * 0.42 - 0.48:.1f}% (bills on a sixth of the year: about 0.2 and 0.4)")
print(f"index given up on these days {np.round(lost, 2)}, mean {lost.mean():.2f} points a year; sides {SIDES}")
lead_swing = np.sqrt(SWING.mean() ** 2 + INDEX_SWING**2 * K.mean() / SESSIONS)
print(f"swing of the lead of form (b) {lead_swing:.1f} points a year (bond and index taken as unlinked)")
print("\nsize | (a) gain above bills by window, mean, largest loss 10 y middle / 1 in 10 | (b) lead by window, mean | ahead after 1, 5, 10 y")
for name, g in gain.items():
    lead = g - lost - SIDES
    a = deepest(g.mean(), SWING.mean())
    ahead = [norm.cdf(lead.mean() * y**0.5 / lead_swing) for y in (1, 5, 10)]
    print(f"{name}: {np.round(g, 1)} {g.mean():.1f}% {a[0]:.0f}% / {a[1]:.0f}% | {np.round(lead, 1)} {lead.mean():+.1f} | "
          + " ".join(f"{p:.0%}" for p in ahead))
g = gain["2019 to 2026"].mean()
rest = 1 - K.mean() / SESSIONS
total = np.sqrt(INDEX_SWING**2 * rest + SWING.mean() ** 2)
print(f"largest loss in 10 years above bills: index {np.round(deepest(INDEX, INDEX_SWING))}, "
      f"form (b) {np.round(deepest(INDEX * rest + g - SIDES, total))}")
print(f"years until a lead of {g - lost.mean() - SIDES:.1f} has t 1.65: {(1.65 * lead_swing / (g - lost.mean() - SIDES)) ** 2:.0f}")

print("\nform (a), ratios of the pages")
years = {"four markets, before costs": (4.2, 480), "four markets, net": (1.15, 480), "without Switzerland, net": (3.6, 480),
         "Britain": (3.8, 479), "Canada": (4.9, 357), "Japan": (0.8, 253)}
for name, (t, months) in years.items():
    print(f"  {name}: t {t} over {months} months = ratio {t / (months / 12) ** 0.5:.2f}")
keep, link = 0.44 / 0.71, 0.58
abroad = 3.6 / 40**0.5 * keep
print(f"  size kept in the US after 2019: {keep:.2f}; the same abroad: {abroad:.2f}")
print(f"  US and a pool abroad, half and half, link {link}: {(0.44 + abroad) / (2 * (1 + link)) ** 0.5:.2f}; "
      f"for 0.70 the pool abroad must make {0.7 * (2 * (1 + link)) ** 0.5 - 0.44:.2f} net")

print("\nchance to see the pool of the unread markets, t of 2 before costs (ratio before costs of the pool as assumed)")
cases = {"four read markets before costs": 4.2 / 40**0.5, "half of it": 2.1 / 40**0.5, "size kept after 2019": 4.2 / 40**0.5 * keep}
for label, y in {"futures, Dec 2007 to 2021": 169 / 12, "the same to March 2024": 196 / 12, "German curve, Aug 1998 to 2021": 281 / 12}.items():
    print(f"  {label}: " + "; ".join(f"{n} ({s:.2f}) {1 - norm.cdf(2 - s * y**0.5):.0%}" for n, s in cases.items()))
us_t = 0.74 * (169 / 12) ** 0.5
print(f"  nothing of its own abroad, only the link with the US months already read (US t about {us_t:.1f}): expected t "
      f"{link * us_t:.1f}, chance of t 2 {1 - norm.cdf((2 - link * us_t) / (1 - link**2) ** 0.5):.0%}")

print("\ncost of one side by the rule (one full step plus the fee), bp of the price; parent's charge beside it")
table = {"GILT": (0.01, 0.0, 113, 0.005), "CAD10": (0.01, 0.0024, 121, 0.0056), "JGB": (0.01, 0.0005, 143, 0.005),
         "CH10": (0.01, 0.004, 146, 0.25), "BUND": (0.01, 0.002, 147, 0.0052), "BUXL": (0.02, 0.002, 187, 0.01),
         "BTP": (0.01, 0.002, 131, 0.0063), "OAT": (0.01, 0.002, 154, 0.0072), "BONO": (0.01, 0.002, 147, 0.047),
         "KR10": (0.01, 0.0, 126, 0.0065)}
for m, (step, fee, price, spread) in table.items():
    print(f"  {m}: {1e4 * (step + fee) / price:.1f} against {1e4 * (spread + fee) / price:.1f} (ratio {(step + fee) / (spread + fee):.2f})")

# Two books on coin perpetuals, read once on 2025 and 2026: the clever one failed, the simple one held

28 December 2026. Plan: [`coin_neutral.md`](../../prereg/coin_neutral.md), frozen and pushed before the read (commit `ee7a8645`). Perpetuals on Binance, dead coins included, the 60 most traded. After 5 bp and
the half-spread a side, funding charged. Sharpe ratios are a year, idle cash earns nothing.

> **Status, set by the owner on 28 December 2026: first success, kept under observation** (the `trend` book only). This is a decision to watch it, not a new verdict: the test below still reads NOT SHOWN, Tier C. The owner can trade perpetuals; the fee is not on record yet. Observation starts with the first day after the read, 22 December 2026, with the rule unchanged. No paper book was opened.

## The answer

| Book | Development 2021-24 | **Read, January 2025 to December 2026** | 95% interval | p | Verdict |
|---|---|---|---|---|---|
| Both, half and half | 1.70 | **0.37** (3.6% a year, largest loss -11%) | -1.08 to 1.80 | 0.33 | **NOT SHOWN** |
| `neutral`: eight signals between coins | 1.69 | **-0.27** (-3.6%, -20%) | -1.79 to 1.44 | 0.62 | **AGAINST** |
| `trend`: five horizons, long and short | 0.92 | **0.81** (10.9%, -16%) | -0.61 to 2.01 | 0.14 | **NOT SHOWN** |
| Described: score half from boosted trees | 0.99 (2023-24) | -0.82 (-12%, -33%) | -2.22 to 0.67 | | |

- **The neutral book is dead.** Every probe on 2021 to 2024 had looked good: other hours, more liquid coins, a placebo, a second person's code. Before costs it kept 0.45 of 2.42; costs of 9.8% a year took the rest. 2025 +9%, 2026 -16%.
- **The learned book did worst.** Lesson 5 of the desk once more.
- **Trend kept nine tenths of its Sharpe ratio.** Two years could not prove it: a book with a true ratio of 0.9 is confirmed in about 36 of 100 such reads.
- **10 and 11 October 2025** helped all books; without them 0.22, -0.41 and 0.74.
- Trend by year in the read: 2025 -2.3%, 2026 +23.7%. Correlation with the mean coin -0.44.
- **Side figure of the plan** (every price jump booked): the same. All eight jumps after a pause lie in holes of three weeks to four years, which start a new coin anyway; the two panels are identical.

## What stands behind the trend book beyond this read

Description on data already read (`scripts/research/neutral/`: `evidence.py`, `trend_replication.py`, `trend_probe.py`). The rule was not changed.

| Check | Result |
|---|---|
| **Same rule on spot coins, April 2018 to 2020** (7 to 16 coins, 10 bp a side; these years were not used to build it, but the desk had read them for a 28-day trend) | 1.58, t 2.2, each year positive |
| Spot 2018-20 and perpetuals 2021-26 in a row | **1.12, t 2.9**, largest loss -17%, eight of nine years positive (2025 -2.3%) |
| Only the years not used to build it | 1.27, t 2.4; without the ten best days 0.66 |
| Against Bitcoin and the same rule on Bitcoin alone, 2021-26 | alpha 7.9% a year, **t 1.65: not shown to be more than Bitcoin's trend**, though correlated only 0.46 with it (Bitcoin's own 0.74) |
| Same rule on 57 futures markets, 1980 to 2021 | 1.02 before costs, **0.11 after**: the effect exists there, at this speed costs eat it |

One part (00:00) alone, 2021-24 / 2025-26 / all: 0.67 / 0.57 / 0.63. Four parts a day make it 0.88, because the luck of the hour averages out.

| Probe of that one part | All years | |
|---|---|---|
| 10 bp; **25 bp a side** | 0.54; **0.25** | at a retail fee little is left |
| Filled a day later | 0.49 | |
| Gains and losses of a coin capped at 15% a day | 0.35 | it lives on large moves, as trend does |
| Long side; short side | 0.65; 0.22 | the short side paid in 2025-26 only (0.74, before 0.00) |
| Largest 10, 20, 30, 100 coins | 0.70, 0.76, 0.67, 0.64 | |
| Single horizons 7, 14, 28, 56, 112 days | 0.42, 0.42, 0.76, 0.65, -0.02 | 112 days lost in 2025-26 (-0.74) |

**A fair expectation is 0.5 to 0.9 at exchange fees, and little at retail fees.**

## Beside the desk's books that also held after they were built

One third each at equal risk: coin trend, index reversal at 15:40, premia book without its coin part (`three_books.py`). **The three were picked because they held, so these figures flatter.** Above T-bills, July 2019 to December 2026:

| | Sharpe | Largest loss | Alpha to SPY (t) |
|---|---|---|---|
| **Three books** (10.2% volatility) | **1.09** (0.53 to 1.73) | **-10%** | 7.5% (2.7) |
| Without the coin trend | 0.67 | -17% | 2.9% (1.1) |
| SPY | 0.62 | -34% | |

Every year was positive (3.5% in the second half of 2019, 7.5% in 2022). From 2022: 1.04 against 0.39 for SPY. From 2025, after everything was built: 0.76 (-0.04 to 1.76). In SPY's twelve worst months the coin trend made +2.1% on average.

## Limits

- No tier: by the protocol the trend book is Tier C (its development interval includes zero, no alpha with t 2 on the read). It is the desk's best open candidate, not a proof.
- Coins of 2025 and 2026 are now read. Only months to come can test this rule again.
- One exchange. Forced closing, exchange failure, taxes and larger orders are not modelled. Whether the owner may trade perpetuals was not checked.
- The development figures were recomputed by a second agent with own code (1.73, 0.91, 1.72); the read itself was not.

**Open point, 29 December 2026:** by its file names the archive's funding ends with November 2026, while prices go on to 24 December. Funding is probably missing in the last three weeks of this read (about 21 of 720 days). Not checked, so that these days are not opened for it; the effect should be small.

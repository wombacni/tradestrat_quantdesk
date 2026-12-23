# mom_fill: the fill time of the momentum book is not shown to matter, and not shown not to

**Filled on the decision day, a day later or at the next open, the five-name Nasdaq-100 momentum book differs by
amounts that chance explains. No change to the paper account. No difference is large enough to see, or small enough to
rule out.**

A measurement of `mom_rot_ndx100`, not a new rule: return from t-126 to t-21, top five at 20%, month end, 5 bp a
side; 103 rebalances, May 2018 to 11 Dec 2026 (the daily store ends there, not 22 Dec). Not blind. One read; cap B;
no replication possible. Expected: about 2 to 3 points detectable.

- **a** (research headline): ranking of t-1, filled at the closing auction of t.
- **b**: ranking of t, same fill. **c**: names of b at the opening auction of t+1. **d**: names of b at the 15:41 bar.

## Result

| Return a year, net | Levels: whole span | Excess Sharpe | Largest loss |
|---|---|---|---|
| a | 31.3% | 0.79 | -45% |
| b | 36.3% | 0.88 | -42% |
| c | 35.3% | 0.86 | -43% |
| d | 36.0% | 0.88 | -42% |
| QQQ | 17.6% | 0.68 | -35% |

| Difference, points a year (95% interval) | 2018-2022 | From 2023 | Whole span | Outcome |
|---|---|---|---|---|
| b - a | +8.6 (-2.6 to +22.7) | +0.6 (-10.9 to +10.3) | +5.0 (-2.8 to +13.6) | not decided |
| c - a | +7.8 (-3.0 to +21.3) | -0.6 (-11.6 to +10.0) | +4.0 (-3.6 to +12.6) | not decided |
| c - b | -0.7 (-3.8 to +1.9) | -1.2 (-5.2 to +4.0) | -0.9 (-3.4 to +1.6) | not decided |
| d - b | +0.3 (-0.2 to +0.9) | -1.0 (-2.9 to +0.3) | -0.3 (-1.1 to +0.4) | not decided |

At 10 bp a side b - a is +4.9 and c - a +4.0: cost hardly matters, the turnover (about 11.7 a year) is alike.

**The b - a gap is not a reason to expect anything.** By year: -2.5, -9.3, **+60.9 (2020)**, +7.7, +7.6, +4.2, -0.3,
-2.4, +1.2 (2018 to 2026). One year carries it. Ranking a window moved further back instead (t-2 to t-5) gives +6.6,
+3.3, +0.6 and -0.2 points against a: moving the window the other way helps as much, so the result depends on the
exact session, not on fresher information. All four intervals include zero.

**Names and prices.** b and a differ in 49% of months (0.55 names on average). The paper job's computation with the
15:40 price gives b's names on all 103 dates. Store close equals closing auction (median 0 bp). No fill was replaced.

## Falsifier and tier

"Fill timing does not matter for this book" is rejected if b - a or c - a is at least 1 point in size and its
interval excludes zero. **Not fired:** both are above 1 point, both intervals include zero. This is not the outcome
"no difference" either. The rule for opening orders is not met. Tier: none for a measurement (nothing above C could be shown: no replication); the cap B holds.

## A fact that reaches beyond this book

The score skips 21 sessions, so no price of day t enters it: the selection of day t is known before the close and can
be filled at t's close. `docs/RESULTS.md`, "Execution lag", lists "a 6-1 score that includes t" among signals that
need lag 1. That holds for a score using day t, not this one. The wording should say that the lag depends on whether
the whole signal (ranking, filter, sizing) uses day-t data: a skip-month score alone is tradable at lag 0; a trend
filter or volatility through t still needs lag 1 or a 15:40 price.

## What the test does not show

No claim of an edge, nothing about spreads or impact (auctions fill at any size). Delisted stocks are almost absent,
so levels are too good. Differences smaller than several points cannot be told from zero. No second version is named.

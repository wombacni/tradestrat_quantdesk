# When a stock starts to beat its sector and the market: the map

Exploratory, S&P 500 members, signals from January 2005, data to 31 December 2018. No later price was read. Plan:
`../../prereg/x_rs_onset_map.md` (hash d0b9313c39cf). Returns are relative to SPY unless stated, before costs, bought one
close after the signal. Square brackets: 95% intervals from blocks of months.

## The answer

**Buying a stock because it has just begun to beat its sector and the market did not pay more than buying a random
member of the index on the same day.** Waiting for the smoothed line to keep rising added nothing provable. Of 476 tests one "holds", and it has the wrong sign. Both falsifiers of the plan are met.

The owner's observation is right looking backward: 74% of big winners showed a 3-month onset before half of their run was
over. It does not work forward: of the stocks that show it, no more become winners than of all stocks.

## The owner's sentence, with numbers

"After beating both by more than their usual noise over the last ..., having been quiet for 63 sessions before, stocks went
on to beat the market by ..."

| Beat both over | Next 3 months | Random member | Next 6 months | Random member | 6 months, against the same momentum fifth |
|---|---|---|---|---|---|
| 1 month | 0.3% [-0.3, 0.9] | 0.5% | 1.0% [-0.3, 2.6] | 1.1% | -0.6 [-1.5, 0.2] |
| 3 months | 0.5% [-0.1, 1.1] | 0.6% | 0.8% [-0.2, 1.9] | 1.2% | -0.4 [-1.3, 0.4] |
| 6 months | 0.4% [-0.4, 1.2] | 0.6% | 1.3% [0.0, 2.8] | 1.2% | 0.3 [-1.0, 1.5] |
| 12 months | 0.4% [-0.4, 1.2] | 0.6% | -0.1% [-1.5, 1.4] | 1.2% | -0.2 [-1.2, 0.8] |

If the 63-day slope still rose a month after a 3-month onset: 0.4% [-0.3, 1.2] over 3 months, 0.9% [-0.4, 2.3] over 6.
The line fell two monthly noise units from its high after a median of 94 sessions (4.5 months), and 38% of those trades
beat the market. A line started on a **random** day lasts exactly as long: 94 sessions.

A random member beats SPY here, probably because of equal weights and missing failed companies. So the random member is
the yardstick, not SPY.

## What holds, what is noise

| Family | Tests | Holds | Hint | Noise |
|---|---|---|---|---|
| Entry cells against a random member and the momentum fifth | 316 | 1 | 16 | 299 |
| Rising line and acceleration | 22 | 0 | 0 | 22 |
| Picking future big winners | 79 | 0 | 0 | 79 |
| Exits | 56 | 0 | 0 | 56 |

- The one "holds": the 6-month line crossing above its average, then **-0.5%** [-1.0, 0.0] against a random member over 3
  months. Fifteen of the 16 hints are negative too. The positive one (strong for over 126 sessions) has 214 events.
- 3.9% of 2,000 placebo runs contain at least one "holds" (99th percentile 3).
- In the search half 38 entry tests pass on the negative side, 4 on the positive. The held-back half did not repeat it.

**Rising smoothed line** (extra return over 6 months of onsets whose line still rose, against those whose line did not):

| Window | Slope | Average | Exponential average |
|---|---|---|---|
| 10 days | 1.6 [0.3, 2.9] | 1.0 [-0.2, 2.3] | 1.1 [-0.3, 2.5] |
| 21 days | 0.2 [-1.0, 1.5] | 0.4 [-0.8, 1.7] | 0.7 [-0.8, 2.1] |
| 63 days | 0.3 [-2.1, 2.6] | 1.5 [-0.9, 3.5] | 0.1 [-1.2, 1.3] |
| 126 days | 0.8 [-0.9, 2.5] | 0.1 [-1.6, 1.7] | 1.1 [-0.6, 2.8] |

All 14 contrasts after an onset (these 12 and the widening gap) are above zero, but they share events and none passes.
Only this part points the owner's way, most evenly at 10 days.
For stocks already strong over 6 months, a rising line added nothing (-3.2 to -0.2 points).

- **Acceleration:** four contrasts, -0.7 to -0.1. Nothing.
- **Threshold:** no steady improvement from 0.5 to 2.0.
- **Sector and market together, against one alone:** differences of -0.4 to 0.6 points, all intervals include zero.
- **Level instead of onset:** members strong over 6 months, whenever that began, beat their momentum fifth by 0.5 [-0.3,
  1.3] over 6 months; from 2011 by 1.3 [0.5, 2.1]. Unconfirmed, picked with hindsight.
- **Plain momentum** (top fifth, 12-1) trailed a random member by 1.2 [-3.6, 0.5].

## Exits (3-month onset, 3,883 trades)

| Exit | Median sessions held | Gain | Against random member, same days | Share of best gain kept | Against a time exit | 63 sessions after |
|---|---|---|---|---|---|---|
| Below 50-day average | 30 | 0.0% | -0.3 [-1.0, 0.3] | 1% | -0.3 [-0.6, 0.1] | 0.8 [-0.3, 2.2] |
| Below 100-day average | 58 | 0.6% | 0.0 [-0.8, 0.7] | 4% | 0.1 [-0.4, 0.6] | 0.4 [-0.7, 1.7] |
| Falls 1 unit from high | 34 | 0.5% | 0.0 [-0.7, 0.5] | 3% | 0.2 [-0.2, 0.6] | 0.6 [-0.3, 2.0] |
| Falls 2 units | 95 | 1.4% | 0.0 [-1.0, 1.0] | 7% | 0.6 [-0.2, 1.6] | 0.5 [-0.3, 1.3] |
| Falls 3 units | 180 | 1.6% | -0.3 [-1.7, 0.9] | 7% | 0.4 [-0.4, 1.2] | 0.4 [-0.2, 0.9] |
| Gives back half | 121 | 1.7% | 0.2 [-0.9, 1.1] | 9% | 0.9 [0.0, 1.7] | 0.2 [-0.5, 0.8] |
| After 252 sessions | 252 | 1.7% | -0.6 [-2.3, 0.8] | 8% | - | 0.8 [0.0, 1.9] |

No exit turns the entry into a gain over a random member. Wide exits keep more than tight ones. None was clearly too early:
stocks gained 0.2 to 0.8% more in the next 63 sessions, intervals including zero.

## How long it lasts, and whether to adapt

- **Sectors:** by the plan's rule they differ (p 0.001, rank correlation of the two halves 0.17). I would not act on it:
  0.17 over 11 sectors is hardly different from none. Medians: 72 sessions (utilities) to 116 (technology); random starts
  81 to 102.
- **Sector lines against SPY:** 159 onsets, median 92 sessions; too few per sector (11 to 17) to compare.
- **Drift:** none. Mean duration 93 sessions before and after 2012, difference 0.1 [-13.4, 11.5], p 0.98.
- **Do good cells stay good?** No. Rank correlation between past and next-year order -0.03, p 0.62.
- **Yearly, quarterly or monthly updating:** no frequency has a case. From one date to the next the settings move by 0.15
  to 0.53 of their own error (yearly), 0.08 to 0.25 (quarterly), 0.04 to 0.13 (monthly); the limit was 1. Made-up data
  without drift moves as much. Updating would follow noise.

## Winner anatomy (260 yearly winners, best 5%)

| Pattern | Winners showing it before half the run | Other stocks | Share of the run still ahead (median) | Chance of becoming a winner after it fires |
|---|---|---|---|---|
| 3-month onset | 74% | 24% | 60% | 5.0% (lift 0.98) |
| 6-month onset | 47% | 11% | 51% | 4.9% (0.96) |
| 3-month onset, 63-day slope still rising | 48% | 11% | 56% | 5.0% (0.98) |
| 1-month band breakout | 66% | 49% | 73% | 4.8% (0.94) |

Without any pattern the chance is 5.1%. The 63-day average rose on 74% of the days of a winner's run, against 52% for
others. Only the last column is free of hindsight.

**Few winners that pay for the rest?** After a 3-month onset, over 6 months: 50.0% beat the market (random member 50.4%),
mean 0.7%, median 0.0%. The best 10% earn five times the total. Without the best 5% the mean is -1.7% [-2.5, -0.8]; for
random members -1.6%. These stocks have no more large winners than others (skewness 1.0 against 3.8).

## From 2011 only

3-month onset over 6 months: -0.4 [-1.2, 0.3] against a random member. 6-month onset: 0.4 [-0.7, 1.4].

## What cannot be decided

- An edge below about 1 to 2 points in six months. For the 3-month onset the interval excludes more than 0.5 against a
  random member and 0.4 against the momentum fifth; for the 6-month onset it still allows 1.7 and 1.5.
- The direction of the bias from companies missing before 2016 (39% of members in 2005).
- Smaller companies: not in this data.
- The placebo p-values may be too kind: random stocks do not move together as recent winners do. On the bootstrap's
  p-values nothing "holds".

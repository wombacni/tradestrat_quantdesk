# ath_trend: buy a new all-time high, sell only after a large fall (read on 23 Dec 2026)

**Verdict: Tier C, falsified.** Since 2019 the rule earned 7.6% a year against 15.6% for SPY, and buying members at random with the same stop did better in every draw. The new high adds nothing.

## The rule

An S&P 500 member that closes at the highest price it has had in our data (since 2000, or 2011 for delisted stocks) is bought at the next close, at 1/40 of the account, and held until it closes below a trailing stop of 8, 10 or 12 average daily ranges (the headline is the mean of the three books). No leverage; idle cash earns T-bills. Winners grow, so cash runs out at about 33 to 35 positions, before the 40 slots do, and almost all signals are refused for lack of cash. 5 bp a side; turnover about 2 a year, cost about 0.1% a year.

## What was expected

A 0.25 chance of surviving the first falsifier. The sources are two papers on thousands of US stocks, small ones included.

## Results (compound return a year; excess Sharpe)

| | development 2005-2018 | locked 2019 to 11 Dec 2026 |
|---|---|---|
| Rule | 8.6%; 0.59 | 7.6%; 0.36 (-0.21 to 1.00) |
| SPY | 7.5%; 0.41 | 15.6%; 0.70 |
| SPY at the rule's exposure | 6.9%; 0.41 | 15.2%; 0.70 |
| Same book, 3-range stop | 5.4%; 0.45 | 2.0%; 0.00 |
| Random entry, same stop (mean of draws, Sharpe) | 0.47 | 0.60 |
| Equal weight of members | not shown here | 12.9%; 0.57 |

Largest loss since 2019: -25% (SPY -34%). Exposure 96%. 2020: +6% against +18%; 2022: -17% against -18%.

**Development split.** 2005-2015 (survivors only) Sharpe 0.55 against SPY 0.37; 2016-2018 0.77 against 0.66. Development does not judge. Alpha t against SPY was 1.76; deflated Sharpe 0.94.

**Trades since 2019** (stops 8, 10, 12): 525, 372 and 269 trades; 200, 286 and 385 days held; 42%, 47% and 53% winners; the best 5% make 112%, 80% and 65% of the sum of trade returns.

**Foreign set** (five indices, 2011 to 2026, survivors): 7.2% a year, Sharpe 0.66; the same stocks held equally at the same exposure 7.8%, 0.63. The 3-range stop gave 0.44; random entry was 0.02 behind the rule (16 of 30 draws beaten).

## Falsifiers

1. Fired. Return below SPY at the same exposure by 7.7 points a year; Sharpe below SPY by 0.35 (-0.84 to 0.14).
2. Not fired. Wide stops 0.35 against 0.00 for 3 ranges.
3. Fired. Rule minus random entry -0.25; 0 of 30 draws beaten.
4. Fired, on its first part: foreign return 0.6 points a year below the equal weight at exposure. Its second and third comparisons held.

Protocol criteria failed: 3 (alpha) and 4 (trial count). Not shown: 6 (the foreign set cannot confirm), 8 (no whole-share run), 9 (no blind rebuild).

## Checks

Before the reads the reader rebuilt the development books with own code (same data loader): every closed trade, the headline (0.594, 8.6%) and the 3-range book agree. No fault found; each read ran once without error. Other forms since 2019: fills at the next open 0.33; no slots (about 150 names) 0.50; ended series at 0% 0.36, at -100% 0.33.

## What the test does not show

Nothing about small stocks or the 1950s to 2004, where the papers find their effect. The high is not a true all-time high. The delisted-stock set is of doubtful origin. The stocks and years were not blind to the desk. Eight years cannot settle a return difference of a few points, but the random-entry result goes the wrong way in all draws.

**Second version:** none. The registered idea (idle cash in SPY) would change little, since only 4% of the account was idle.

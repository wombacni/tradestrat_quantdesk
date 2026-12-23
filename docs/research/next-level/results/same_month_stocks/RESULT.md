# same_month_stocks: result (23 Dec 2026, reader `reader-same-month`)

**The same-calendar-month signal showed nothing among S&P 500 members from 2005 to 2018, so the test is falsified in development. The years from 2019 were left unread. On long US history the premium did exist, before 1963 and up to 2011, and it has not been there since 2012.**

## Development, fills 2005 to 2018 (net of 5 bp a side, filled a day after the signal)

| Book | Return a year | Excess Sharpe | Turnover a year (buys plus sells) | Cost a year |
|---|---|---|---|---|
| Rule A (50 names), mean of both cells | 7.9% | 0.40 (-0.02 to 0.93) | 19.9 | 0.99% |
| Rule A, 5 years | 6.6% | 0.34 | 20.0 | 1.00% |
| Rule A, 10 years | 9.1% | 0.45 | 19.7 | 0.99% |
| Rule B (20 of the 40 momentum leaders) | 3.4% | 0.21 | 15.9 | 0.79% |
| SPY | 7.7% | 0.42 | 0.1 | none |
| Equal weight of eligible stocks | 9.5% | 0.49 | 0.8 | none |
| Off-season book | 8.5% | 0.41 | 6.5 | 0.32% |
| Plain 12-1 momentum, 20 names | 7.2% | 0.36 | 8.2 | 0.41% |

Monthly rank correlation with the next month's return (167 months): same-month signal -0.003 (t -0.37; 5 years -0.011, t -1.27; 10 years +0.005, t 0.60); off-season signal +0.013 (t 1.45). From 2011: -0.013 (t -1.22). Recomputed outside the engine: same value. Lag 0, whole shares and the run with delisted stocks (2016 to 2018) do not change the picture.

## Long history

Top group minus average, percent a month after 0.10% cost (t in brackets). Portfolios: published seasonality deciles, top minus the mean of ten, three signals. Industries: rule A on 49 industries, top six minus all.

| Series | Before 1963 | 1963 to 2011 | 2012 on |
|---|---|---|---|
| **Published portfolios, value weighted** | **+0.37 (3.9)** | **+0.26 (2.6)** | **-0.20 (-1.3)** |
| signal: year 1 only | +0.34 (1.8) | +0.28 (1.9) | -0.12 (-0.5) |
| signal: years 2 to 5 | +0.47 (3.3) | +0.22 (1.8) | -0.25 (-0.9) |
| signal: years 6 and more | +0.32 (2.3) | +0.28 (2.6) | -0.22 (-1.3) |
| equal weighted | +0.57 (4.2) | +0.31 (3.7) | -0.10 (-0.7) |
| **Industries, mean of both cells** | **+0.34 (3.2)** | **+0.16 (1.7)** | **-0.27 (-1.9)** |
| 5 years | +0.30 (2.7) | +0.07 (0.7) | -0.31 (-1.9) |
| 10 years | +0.38 (3.1) | +0.24 (2.4) | -0.22 (-1.3) |
| off-season sort | -0.22 (-1.7) | -0.28 (-2.3) | -0.12 (-0.6) |

The series start in 1932 and 1931 and end in December 2025 and October 2026. The paper's own industry sort gives 0.71% a month before cost for 1963 to 2011 (published: 0.70%) and -0.81% (t -2.1) from 2012.

The registered bar on unused data before 1963 is met in both sets. The registered condition of a positive mean from 2012 is not.

## Falsifiers (each needed to hold in development and in the locked years)

1. Rank correlation above zero: **no** (-0.003).
2. Rule A above the off-season book: **no** (-0.08% a month, t -0.5).
3. Rule B above plain momentum with 20 names: **no** (Sharpe 0.21 against 0.36).

No locked result could rescue the test. By the lead's ruling 2019 to 2026 stays unread, as an untouched judge for a later version.

**Tier C: falsified.** The tier check is not run on unread periods.

## Limits

- Only stocks that still have a price file: 56% of members in 2005, 87% in 2018. Levels are too high; differences between books of the same members suffer less.
- About 83% of rule A is traded each month.
- The published portfolios are gross of real costs and include the smallest stocks.
- Long rows are entered at the month end where the sort ends; the newest return used is eleven months old.
- Not blind: momentum tests of the desk had read these stocks.

## What a second version could change (amendment A13)

The long history does not support one. The premium was there for eighty years and has been absent for fourteen. It is not only large stocks: the equal-weighted portfolios, where small stocks carry most weight, show zero before cost from 2012. So neither an industry form nor smaller stocks has anything recent to build on, and the listed sell-delay form inside momentum would lean on the same signal. A retest needs new evidence that the premium is back, or a different signal with its own reason, which would be a new idea.

## Files

`result.json`, `probes.json` (development); `replication.json` (long history); daily and monthly paths in `data/store/nl_results/same_month_stocks/`; site record in `history/snapshots/local-2026-12-23/same_month_stocks/`.

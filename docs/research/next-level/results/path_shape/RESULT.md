# path_shape: falsified abroad, nothing shown at home (Tier C)

**No: reading the whole path of the past year did not give a usable ranking. On large US stocks in 2019 to 2026 it could be told apart neither from momentum nor from nothing, and on five foreign indices its US weights did not beat plain 12-1 momentum, which was one of the registered ways to fail.**

Read once on 23 Dec 2026 by `reader-sonnet-path_shape`; frozen hash `3c601a3f04b2...`.

## The rule

At each month end, for S&P 500 members: the return from 12 months ago to the end of each of those months, ranked across stocks, and the squares of the ranks (24 inputs). A ridge regression, refitted each December on months already finished, forecasts next month's ranking. Hold 50 names, keep while in the top 150, fill at the next close, 5 bp a side. It is the desk's own small model, not a replication of the published neural network.

Expected: falsification (0.85), no gain over holding all stocks equally.

## Ranking power (mean monthly rank correlation with the next month's return, t in brackets)

| | Learned | 12-1 momentum | Learned minus momentum |
|---|---|---|---|
| Development 2015 to 2018, 47 months (counts neither way) | +0.012 (0.5) | +0.009 (0.3) | +0.003 (0.2) |
| **Locked 2019 to 2026, 96 months** | **+0.004 (0.3)** | **-0.000 (-0.0)** | **+0.005 (0.3), 95% -0.032 to 0.042** |
| Five foreign indices 2015 to 2026, 142 months | +0.0173 (1.4) | +0.0174 (1.1) | -0.0000 (-0.0) |
| Abroad from 2019, 96 months | +0.022 (1.8) | +0.025 (1.3) | -0.004 (-0.2) |
| 49 US industries 1927 to 2010, context | +0.059 (7.0) | +0.074 (8.4) | -0.016 (-3.2) |

After momentum is taken out, the locked forecast keeps +0.011 (t 0.8, 95% -0.014 to 0.037). Without squares: -0.000, so curvature adds nothing provable.

**What it learned.** The last one and two months count against a stock, months 4 to 11 for it, stably across fits. The book holds recent laggards with fairly good longer returns (position 0.32 on the last month, about 0.64 on months 4 to 9; 0.5 is average) and replaces about half its names every month.

## Books, locked years (return rows cannot be decided by a sample this short)

| | Return a year | Excess Sharpe | Largest loss | One-way turnover a year |
|---|---|---|---|---|
| Learned | 11.3% (10.6% at 10 bp) | 0.49 | -39% | 6.3 |
| 12-1 momentum | 14.3% | 0.54 | -36% | 1.7 |
| Equal weight of all | 13.0% | 0.57 | -40% | 0.4 |
| SPY | 15.6% | 0.70 | -34% | 0.0 |

Costs: 0.63% a year. Other delisting returns: Sharpe 0.51 and 0.45. Abroad: 8.4% a year, equal weight 8.4%, momentum 12.6%.

## Falsifiers, taken literally

1. Momentum again (correlation above +0.9): **not met** (0.60 in the 60-month cell; 0.68 across cells).
2. Locked: not positive, or not above momentum: **not met**, but both figures are noise.
3. Locked: nothing left after momentum: **not met** (positive, not significant).
4. Abroad: not positive, or not above momentum, whole period or from 2019: **met**. From 2019 by 0.004; over the whole period by 0.00005, which is a tie. Neither gap is significant.

Tier C: criteria 1, 2, 3, 4 and 7 fail, 5 holds, 6, 8 and 9 are not shown. Confirmatory p 0.46; deflated Sharpe 0.63 on 8 trials.

## What the test does not show

It does not refute the published result (another model, other history). Not blind. Training months 2012 to 2017 miss failed companies; abroad holds survivors only.

My own code reproduces the fits, the purge (every target ended by the fit day), the development rank correlations and books (5.317% against 5.316% a year). Three registry rows are duplicates from the developer's crashed first run; not deleted.

## A second version

Only the one already named: the small network on the same inputs, **and only if** the paper's documentation, obtained by the owner, shows its gain to come from non-linearity. This result gives no reason of its own for it.

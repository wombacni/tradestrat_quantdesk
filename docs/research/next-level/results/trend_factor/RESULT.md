# trend_factor: falsified in the locked period (Tier C)

**No: a forecast built from eleven price averages did not rank S&P 500 stocks in 2019 to 2026, did no better than plain momentum, and its book earned less than holding all the stocks.**

Read on 23 Dec 2026 by `reader-sonnet-trend_factor`; frozen hash `779cf99eb3ae...`.

## Incident
The first locked read (17:00:56 UTC) stopped at the momentum comparison book: the runner gave the comparison rows registry parameters without a grid cell, which the bench refuses on a locked panel. `locked.json` was not written, so no falsifier figure was seen; I had seen the Sharpe of the two cells (0.44, 0.34). The lead allowed one technical re-read (amendment A14). Only the parameters changed; rule, grid, costs and pre-registration did not. `locked_reads.csv` keeps both rows, the first as `locked_failed_technical`. The re-read gave the same two Sharpes.

## The rule
At the second-to-last session of each month: eleven moving averages (3 to 1,000 days) divided by the price. Two estimators of how much each counts: the paper's monthly regression averaged over 12 months, and a ridge regression on all months so far. The best 50 by forecast, equal weight, filled at the next close, 5 bp a side.

**Expected:** 0.70 falsified, 0.25 tie, 0.05 pass; locked rank correlation 0.00.

## Ranking power (mean monthly rank correlation with next month's return, t in brackets)

| Months | Forecast | Momentum | Forecast minus momentum | Forecast after momentum |
|---|---|---|---|---|
| Development 2005 to 2018 (168) | +0.013 (1.4) | +0.005 (0.3) | +0.008 (0.6) | +0.013 (1.7) |
| **Locked 2019 to 2026 (95)** | **-0.011 (-1.2)** | **-0.002 (-0.1)** | **-0.009 (-0.5)** | **-0.011 (-1.3)** |
| Five foreign indices, US weights, 2010 to 2026 (202) | +0.002 (0.2) | +0.006 (0.4) | -0.004 (-0.3) | +0.002 (0.2) |

The ridge cell (-0.015 locked) mostly bought stocks that had fallen over the past month; its weights on the 3 to 10 day averages kept one sign in all months. The regression's single coefficients changed sign 7 to 20 times in 95 months.

## Books (net, lag 1, excess Sharpe)

| | Development | Locked | Return a year, locked | Largest loss, locked | Turnover a year |
|---|---|---|---|---|---|
| Trend factor (both cells) | 0.44 | 0.42 (-0.11 to 0.99) | 10.6% | -46% | 8.8 |
| Plain momentum | 0.31 | 0.53 | 13.9% | -35% | 3.7 |
| Equal weight of all | 0.46 | 0.57 | 12.9% | -40% | 0.4 |
| SPY | 0.41 | 0.70 | 15.6% | -34% | 0 |

Costs take 0.9 points a year; at double cost the Sharpe is 0.38. Delisting returns of 0% or -100% give 0.44 and 0.37. Abroad (10 bp) the book had 0.50 against 0.72 for the equal weight.

## Falsifiers
1 (locked rank correlation not positive): **fired**. 2 (difference to momentum not positive): **fired**. 3 (nothing after momentum): **fired**. 4 (abroad not positive): not fired, but only +0.002. 5 (OSAP best decile not above the mean of ten, 2015 to 2025): not fired, +0.19% a month (t 0.57, gross, lag 0).

## Verdict
**Tier C.** Failed criteria 2 (development interval includes zero), 3 (alpha t 1.38 against momentum, needed 2.0) and 4 (deflated Sharpe 0.91). Passed 1, 5, 7; 6, 8, 9 not shown.

## What this does not show
Not blind. Development misses failed companies; the delisted set is of doubtful origin. The foreign set holds survivors. The paper's effect sits mostly in small stocks, which were not tested; the journal text was not read. No independent re-implementation; I recomputed the development figures with my own code (agree to 6 decimals), not the locked ones.

No second version: the pre-registration says the line stops if the locked rank correlation is not positive.

# crypto_trend_slow: much cheaper than the parent, not shown better, Tier C

**Dropping the 5 and 10 day channels from the Bitcoin and Ether trend rule cut turnover and cost by more than half without deeper losses. No falsifier fired. The Sharpe ratio is indistinguishable from the parent's, and since 2023 it was far below half of its development value.**

Rule: long or cash, seven channel lengths (20 to 360 days) averaged, sized by volatility (25% target), decided on the daily close and filled one day later, 27.5 bp a side. Second version of `crypto_trend`.

**Not blind.** The parent had read both periods, and the channels were dropped because of that read. Readable are cost, turnover, losses and weekday fills, not return.

## Expected and found

Expected: cost falls (prior 0.9); loss within 3 points of the parent's (0.5); Sharpe about 0.5.

| | Development 2015-22 | | Locked 2023 to Dec 2026 | |
|---|---|---|---|---|
| | New rule | Parent at same exposure | New rule | Parent at same exposure |
| Excess Sharpe | 1.58 (0.73 to 2.33) | 1.57 | 0.57 (-0.50 to 1.46) | 0.54 |
| Same at double cost | 1.54 | | 0.49 | 0.36 |
| Turnover a year | 1.8 | 4.1 | 3.5 | 8.7 |
| Cost a year | 0.50% | 1.12% | 0.97% | 2.39% |
| Largest loss | -14.3% | -13.3% | -13.1% | -14.9% |

The parent as it is (not scaled): 1.57 and 0.54. Difference new minus parent: +0.00 (-0.08 to +0.09) in development, +0.02 (-0.11 to +0.18) locked.

Holding the same coins with the same volatility sizing: Sharpe 1.00 and 0.45, largest loss -40% and -42%. Half the development Sharpe (0.79) was needed in the locked period; 0.57 was reached.

## Replication: 29 smaller coins, 2022 to 2026, not read before

Rule 0.31 (-0.82 to 1.17), 0.22 at double cost; holding -0.07. Difference 0.38 (-0.31 to 0.91). Return a year 6.0% against 0.8%, largest loss -8% against -32%. The t of the mean is 0.64 (1.5 needed). Without its best 10 days the rule lost money, and one year gives all of the growth. Many of these markets are thin: a 5,000 USD order was above 1% of a day's volume on most days for many coins.

Side reads, seen before: Bitcoin 2012-14 2.84, eight old coins 0.65.

## Labelled rows

- Weekday fills (Xetra products): Sharpe +0.03 and +0.02 against seven-day trading; no product fee or spread.
- 50% volatility target: locked Sharpe 0.62, largest loss -22% (parent at that exposure -27%). Not a grid cell.

## Falsifiers

1. Cost not below the parent's at equal exposure: **not met** (both periods).
2. Largest loss more than 3 points deeper: **not met** (1.0 point deeper in development, shallower locked).
3. Replication not above holding: **not met** (0.31 against -0.07, interval of the difference includes zero).
4. Weekday fills lower the Sharpe by more than 0.10 in both periods: **not met**.

## Tier C

Passed 1, 2, 3 (alpha t 3.2 against holding, development), 4 (deflated Sharpe 1.00 on 79 trials of the line; 0.57 against all programme trials), 7. **Failed 5** (locked) and **6** (replication). 8 not shown (no whole-unit run), 9 not shown (no blind re-implementation). Confirmatory p 0.0001, on development data only.

## Check, review, limits

- The reader recomputed the development rule, parent, scaled parent and holding with own code: equal to four decimals. The parent's saved paths were reproduced exactly. No look-ahead found.
- Locked 2025 and 2026 were negative in excess terms (Sharpe -0.21 and -0.79).
- Bitcoin and Ether were chosen knowing they grew. Kraken pairs that ended may lack their last weeks.
- Lower cost is the one solid finding, not proof of future return.

## A second version

The pre-registration names one: orders only on state changes and on the first day of a month. Cost is already about 1% a year and the history is spent, so there is little reason for it.

Figures: JSON files here. Code `scripts/nl/tests_crypto_trend_slow` (`finish_reader.py` added after the reads).

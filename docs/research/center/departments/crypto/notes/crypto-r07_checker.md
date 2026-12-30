# crypto-r07: recomputation (checker)

30 December 2026. Code: `scripts/research/center/crypto/r07_check.py`, written from the plan. Own inputs (volatility,
beta, contract, volume) built first and figures saved before the lead's files were opened. Nothing from 2025 was read.

## Verdict

**The pass holds; all three conditions come out the same way.** The figures differ by 0.7 bp a day on the whole and
2.8 bp in 2024. Daily correlation 0.986 and Sharpe 0.06 apart: **short of the aim (0.99, 0.05) on the first pass.** With
the lead's two input choices the weights are the same on all 1,095 days and the correlation is 0.99995.

## Figures

Spread (long less short), bp a day before trading costs: price + funding = total, one standard error.

| | Checker | Lead |
|---|---|---|
| 2022 to 2024 | 35.0 + 0.8 = **35.8** ± 7.2 | 34.2 + 0.9 = **35.0** ± 7.1 |
| 2022 | 49.4 - 0.9 = 48.5 ± 12.2 | 50.1 - 1.0 = 49.1 ± 12.2 |
| 2023 | 37.1 + 4.2 = 41.3 ± 12.3 | 36.8 + 4.5 = 41.4 ± 12.1 |
| 2024 | 18.4 - 0.9 = **17.5** ± 12.7 | 15.6 - 1.0 = **14.7** ± 12.8 |
| 2023 and 2024 | 29.4 ± 8.8 | 28.0 ± 8.8 |
| Traded a day | 2.44 | 2.44 |
| Swing a year, fully paid | 22.6% | 22.6% |
| Judged edge (x 25.78/37.70) | **24.5** (needed 12.2) | **24.0** |
| Edge over cost, judged; 2023+24 unadjusted | 4.00; 4.76 | 3.92; 4.55 |
| Net seen in 699 days, of 100 | 66 | 64 |
| Net a year, judged; as it ran | 33.5%; 54.1% | 32.6%; 52.8% |
| Largest loss as it ran, fixed stake | **14.5%** | **17.2%** |
| Sharpe, before; after 2.5 bp | 2.89; 2.39 | 2.83; 2.34 |
| Position-days; orders | 15,330; 17,409 | 15,330; 17,402 |
| Correlation with the lead, daily; monthly | 0.986; 0.983 | |

## Where the gap comes from (one change after the other)

| Run | All | 2024 | Largest loss | Daily correlation with lead |
|---|---|---|---|---|
| Checker's own | 35.78 | 17.45 | 14.5% | 0.986 |
| + stored inputs of `tables.npz` (only beta differs) | 35.35 | 16.07 | 16.7% | 0.996 |
| + lead's rule for coins without volatility or beta | 34.97 | 14.68 | 17.2% | 0.99995 |
| Lead | 35.05 | 14.68 | 17.2% | 1 |

1. **Beta.** Volatility (to 3e-7), contract (all the same), volume and "traded in the last 24 hours" agree. Beta does not.
   The builder of `tables.npz` is not in the repository, so this is rebuilt, not read. It fits if (a) the market is the
   468 coins with a forecast (checker: all 480 spot coins) and (b) the covariance over the coin's own days is divided by
   the market's variance over **all** 60 days. (b) matters for coins with 30 to 59 returns, where it is not a regression
   slope (gaps up to 0.89). The rebuilt form is within 0.002 of the stored one in 90 of 100 coin-days, 0.014 in 99, and
   gives 35.34 against 35.35. **On (b) the own form is right; (a) the plan leaves open.** No look-ahead in either. The
   same table fed earlier rounds.
2. **Coins without beta** (under 30 returns, 43 coin-days among the 35): the lead keeps them and gives them the middle
   rank; the checker leaves them out before the 35 are taken. **The plan is silent; neither is wrong.** These few new
   listings move 2024 by 1.4 bp.
3. **One day, 1 April 2022** (+0.07 bp on the whole). The archive itself lacks 1 and 2 April for about 49 perpetuals
   (checked in the raw files of SOL and XRP). **The lead is right:** he books 0. The checker's code enters such a coin at
   the close before the decision, against the plan. Left as run.

## Checks (not variants)

| Check | Spread, bp a day |
|---|---|
| All coins with a perpetual (published 30.0) | 30.5 |
| Forecast of the day after, wrong on purpose | 68.4 (jumps, as it must) |
| Random ranking, 20 draws | -1.1 on average, -13 to +9 |

- **Look-ahead: none found.** Volume, volatility, beta and contract use days up to t-1; the fill is from 01:00. That the
  forecast of 00:00 knows nothing later is taken from the producer's plan (leak tests there), not tested again.
- **Raw values** against the archive: perpetual opens and funding sums (8 contract-months), spot closes and perpetual
  volume (2 coins, June 2023) agree to rounding.

## Unclear in the plan

Which coins make the market for beta; what to do with a coin without volatility or beta; days without trade in the
30-day median (both count them as zero); the price when no trade follows 01:00 or the archive has a hole; funding on the
entry stake or on the mark; turnover with or without price drift.

## Beside

- The judged edge (24 bp) lies above what the 35 coins made in 2024 (15 to 17 ± 13). The pass does not hang on it: 2024
  alone is 2.4 (lead) or 2.9 (checker) times its cost.
- `r07_edge.py` reads `usdc_contracts.json` from a session's scratch folder: it will not run again once that is cleared.
  The look on USDC coins and the drawn-history losses were not recomputed (not asked).

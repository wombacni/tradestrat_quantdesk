# xs_premia: Tier C, falsified

**Market-neutral value, momentum and yield on 40 ETFs lost money: 1.8% a year behind T-bills in development, 1.1% in the locked period, with all eight variants
negative in both.** The pre-registration ends the candidate when the development average is negative after costs (falsifier 2). The same rule on 36 futures markets did earn
a little from 1990 to 2024, but mostly before 2002, and more than half of it is gone at double cost. No paper test.

Excess Sharpe ratios of the grid average, one day of lag, net of costs, 95% intervals:

| Period | Sharpe | At double cost | Excess return a year | Largest loss |
|---|---|---|---|---|
| Development 2009 to 2018, ETFs | **-0.71** (-1.15 to -0.19) | -0.84 | -1.8% | -15% |
| Locked 2019 to Dec 2026, ETFs | -0.42 (-1.19 to 0.50) | -0.53 | -1.1% | -7% |
| Futures 1990 to March 2024 | 0.38 (0.08 to 0.67), t 2.3 | 0.15 | +0.9% | -9% |

## Where the ETF loss comes from

From the saved paths, in % a year:

| Part | Development | Locked | Futures |
|---|---|---|---|
| Price return before costs | -1.08 | +0.81 | +1.39 |
| Trading cost | -0.33 | -0.30 | -0.52 |
| Borrowing the shorts | -0.24 | -0.24 | 0 |
| T-bill interest missed on the short half | -0.18 | -1.37 | 0 |
| **Total** | **-1.83** | **-1.10** | **+0.87** |

- **In development the signals themselves were wrong**, before any cost, mostly in countries and sectors. Better execution would not have saved it.
- In the locked period the prices gave a small gain, and costs, borrow and the interest that a retail account does not get on short sales took more than that.
  With full interest on short proceeds the locked figure would be about +0.3% a year and development still about -1.7%. This is arithmetic, not a tested variant.
- Low volatility (2.6% a year at half a unit a side) leaves little room for about 0.6% of fixed costs.

## The gate and the futures

- **Gate** (AQR value and momentum across asset classes, half each, 2013 to 2018, gross): Sharpe 0.45 (-0.27 to 1.24), threshold 0.2, passed. All of it came from value (0.58), momentum was -0.01. It was a stop sign, not evidence.
- **Futures replication:** falsifier 1 is not met (Sharpe above zero, t 2.3). By thirds of the sample the Sharpe is 0.70 (to June 2001), 0.20 and 0.12 (since October 2012). The m12 cells give 0.47 to 0.52, the blend cells 0.19 to 0.21 and
  about zero at double cost. 1990 to 2012 lies inside the samples of the published papers. Gains came from commodities, currencies and bonds, not from equity indices.
- This fits the prior in the file: the premia are real in broad futures data and weaker since publication. The ETF form with 28 stock funds out of 40 holds the weakest part.

## The nine criteria (bench)

Tier C under both verdicts of amendment A4.

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes, the strongest of the T4 candidates |
| 2 | Net interval above zero | no |
| 3 | Alpha t against SPY at least 2 | no: -2.1 (-1.6% a year). Against market, size, value and momentum: -2.1 (-1.3%) |
| 4 | Trial count | no: deflated Sharpe 0.00 on 10 own trials (the gate and the whole-share run included); PBO 0.40, reported |
| 5 | Locked period | no, negative |
| 6 | Replication | no: the futures are positive, development is negative, so the sign differs |
| 7 | Plateau | no: 0 of 8 cells positive in development, 0 of 8 in the locked period |
| 8 | Tradable | no: whole shares at 100,000 USD give -0.68. The rounding itself is harmless (0.02% a year) |
| 9 | Re-implementation | identical: correlation 1.0000 in all eight cells |

Confirmatory p-value against SPY (A9): 0.98. Smallest Sharpe the locked period could detect: about 1.2.
Daily correlation, locked period: SPY -0.01, IEF -0.19, the six paper books -0.01 to 0.28. Neutral as intended, but a neutral book that loses does not help a portfolio.

## Limits and one bug

- **Bug in the statistics code, found after the read:** the regressions of the futures path on SPY and on the four factors stopped, because 20 dates have no row in the futures calendar. The strategy path was already saved and is untouched. The reader
  computed the two regressions from it (alpha 1.0% a year against SPY, t 2.7; 0.7% against the factors, t 1.9), and a second script confirmed them. The frozen code was not changed.
- The futures form has not been re-implemented independently (the rule asks for the development period only). The reader checked rolls, carry signs and costs by hand, on data before 1990.
- Futures prices are intraday samples, not settlements, and the file lists surviving markets. IBEX has a configured spread of zero.
- Yahoo's distributions may contain capital gains, which the rule wanted excluded. They cannot be separated (C7.8), so the yield signal is noisier than intended.
- The locked ETF period had been read by other candidates before: semi-out-of-sample.

## Judgement

The academic idea may be alive in futures at professional costs. In forty ETFs held by a retail account it is not worth a further attempt. The futures result is weak recent evidence and not a
candidate: choosing it now would be picking the one positive table.

Files: `gate.json`, `dev_*/dev.json`, `read_*/{locked,futures}.json`, `shares_*/shares.json`, `result.json`. Code: `scripts/nl/tests_xs_premia`, `scripts/nl/reimpl_xs_premia`, `scripts/nl/finish_t4`. Daily paths: `data/store/nl_results/xs_premia/` (not in git).

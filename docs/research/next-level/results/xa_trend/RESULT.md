# xa_trend: Tier C, falsified

**A trend rule on 31 funds from four asset classes, long or cash, twelve versions averaged. It earned a small positive excess return in every sample and cut the largest losses by about half.
But it is only a little better per unit of risk than holding the same mix without the trend signal, far too little to tell from chance, and it did not improve a stock portfolio after 2008.**
The pre-registration required that last point (falsifier 2). In the locked period a plain 60/40 portfolio had the higher Sharpe ratio.

Excess Sharpe ratios (return above T-bills per unit of volatility), net of costs, signal on yesterday's close, average of all cells, 95% intervals:

| Period | xa_trend | Same mix, always invested | 60/40 | Stocks alone |
|---|---|---|---|---|
| Development, 2008 to 2018 | 0.56 (0.05 to 1.04) | 0.44 (-0.22 to 1.12) | 0.59 (0.00 to 1.38) | 0.42 |
| Locked, 2019 to 18 Dec 2026 | 0.46 (-0.18 to 1.14) | 0.43 (-0.22 to 1.17) | 0.64 (0.04 to 1.30) | 0.72 |
| 19 futures, Jul 1984 to 2006 | 0.92 (0.47 to 1.41) | 0.83 (0.38 to 1.30) | 0.59 (0.25 to 1.01) | 0.45 |
| 46 futures, 2008 to Mar 2024 | 0.41 (-0.18 to 0.99) | 0.28 (-0.34 to 0.94) | 0.59 (0.16 to 1.11) | 0.51 |

| Difference in Sharpe | against the static mix | Gain when mixed with stocks | Largest loss, trend and static |
|---|---|---|---|
| Development | +0.12 (-0.36 to 0.58) | **-0.03** (-0.39 to 0.26) | -4% and -14% |
| Locked | +0.03 (-0.43 to 0.49) | -0.10 (-0.43 to 0.22) | -6% and -10% |
| 19 futures | +0.09 (-0.16 to 0.33) | +0.44 (0.14 to 0.80) | -7% and -14% |
| 46 futures | +0.13 (-0.28 to 0.55) | -0.10 (-0.41 to 0.21) | -7% and -14% |

## What decided it

- **Falsifier 2** (ruling C2.6: adding it to SPY and T-bills must raise the Sharpe in development and in the first futures set): missed in development, -0.03. The interval is wide, so this shows a missing
  benefit, not a harm. The mixing rule needs one year of data, so 2008, the best year for trend against stocks, does not count. That was accepted before the run and is not corrected afterwards.
  The locked period and the 46 futures point the same way (-0.10 each); neither is part of the falsifier.
- **Falsifier 1** (above the static mix in the two futures sets on average): not met, it was above by 0.11. Neither interval excludes zero.
- **Falsifier 3** (at least 9 of 12 cells positive): not met, all 12 are.

## The nine criteria (bench)

Criteria alone give **Tier B** under both verdicts of amendment A4 (overfitting probability 0.19, limit 0.20); the falsifier makes it C.

| | Criterion | Result |
|---|---|---|
| 1 | Reason and older evidence | yes |
| 2 | Net interval above zero, double cost | yes: 0.05 to 1.04; 0.50 at double cost |
| 3 | Adds something | **no**: alpha t against the static mix 1.26 (needed 2.0); mix with SPY -0.03 |
| 4 | Trial count | **no**: deflated Sharpe 0.63 on 29 own trials (needed 0.95), 0.84 on the 12 cells alone |
| 5 | Locked period | yes: 0.46 against 0.56 |
| 6 | Replication | yes through the 19 futures (t 4.1), not through the 46 (t 1.4). The static mix alone reaches t 3.8 in the first set |
| 7 | Plateau, concentration | all 12 cells positive; largest year 26%; +9% without the best 10 days |
| 8 | Tradable | yes: whole shares on 100,000 USD give 0.57 against 0.56, tracking error 0.07% a year |
| 9 | Re-implementation | identical: correlation 1.0000, Sharpe gap 0.000 (ETFs). The reader rebuilt the futures signals separately: order rows equal to 1e-15 |

- **Little return in absolute terms.** 1.5% a year above T-bills in development, 1.3% in the locked period, at 2.8% volatility, 55% invested on average. Nothing is levered.
- Alpha in development: 1.4% a year against SPY (t 1.7; confirmatory p-value A9: 0.045), 0.4% against SPY and IEF (t 0.6), 1.3% against six stock factors (t 1.6). Locked: 0.4% against SPY (t 0.4).
- It faded: thirds of development 0.99, 0.43, -0.01. The 46 futures earned almost nothing after mid-2013.
- The small set of 12 funds did better than the 31 (locked 0.65 against 0.19), but so did its static mix (0.69 against 0.15). More markets did not help. Slow signals were slightly better than fast ones in all four samples.
- The long-short version, reported only, was worse everywhere (locked -0.16).
- Correlation in the locked period: SPY 0.44, IEF 0.26, GLD 0.55; the six paper books 0.24 (meanrev_etf_opt) to 0.55 (mom_rot_sectors).
- Turnover 3.2 a year; costs could be 9 to 11 times higher before the return is gone. For the 46 futures only 3.6 times.
- Smallest Sharpe that development could detect: 0.70 to 0.85; locked period: 0.95.
- Whole shares, book of 14 December 2026: 24 funds, 33% invested, seven targets too small for one share (SPY, IWM, QQQ, EWJ, EWZ, GLD, FXB); about 1% of the account stays in cash through rounding.

## Judgement

The filter does what the literature says about risk: smaller losses (2022: -1% against -8%), a little more return per unit of risk in all four samples (+0.03 to +0.13). That the sign is the same each time
is worth noting; the size is what the pre-registration expected and called invisible. Per unit of volatility the losses are hardly smaller. After 2008 it did not improve a stock portfolio. That does not justify a paper book of its own. A later
revival by raising risk, choosing core12 or the slow cells would be selection after the fact.

## Limits

- The ETF locked period is "not blind": a public result for a similar universe had been read. The first futures set overlaps published trend samples.
- Currency class: UUP moves against the five foreign-currency funds, so the class basket looks calm and gets a large budget (33% of the static mix). That is the frozen rule.
- Futures: prices are the last sample of the day; currency effects on foreign profits are ignored. In the 46-market set 421 rolls could not be linked (return 0 in the signal) and 436 were made a day late. In a pessimistic case
  (every missed move one standard deviation, all adverse) this is worth 0.06 to 0.07 of Sharpe and changes no verdict; at three standard deviations the lead over the static mix could vanish.
- A move on a date outside the calendar is booked on the next session on which that market has a price (54 cases in the two sets), a detail the text leaves open.
- With all trials of the programme counted, the deflated Sharpe is 0.00.

No bug was found in the rule. Statistics: `result.json`, `*_stats.json`, `falsifiers.json` (roll counts in the replication files include the warm-up years). Code: `scripts/nl/tests_xa_trend`,
`scripts/nl/reimpl_xa_trend`, `scripts/nl/finish_t2`, `scripts/nl/t2_checks`. Daily paths and weights: `data/store/nl_results/xa_trend/`, not in git.

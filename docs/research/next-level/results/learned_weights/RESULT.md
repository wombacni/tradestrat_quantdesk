# learned_weights: stopped at the first check, before any return was read

**The test stopped because in 13 of 14 yearly fits the equal-weight sum of the five metrics, with their published signs, had no positive relation to the next quarter's return among S&P 500 members in the training months, so the model fell back to equal weights and its forecast was the composite itself; this is the registered outcome "learning changes nothing", it is not evidence that learning cannot help, and no return of a forecast or book was read.**

## The stop statistic

Mean rank correlation of the learned forecast with the equal-weight composite, 155 development months. The 60-month cell decides; limit 0.9.

| Prior worth | 60 months | 240 months | 960 months |
|---|---|---|---|
| All 155 months | **0.985** | 0.994 | 0.999 |
| The 12 months of the one fit that learned | 0.82 | 0.92 | 0.99 |

## The one fit that learned (31 Dec 2008)

Weights scaled to sum 1, used December 2008 to November 2009. In the other 13 fits every weight is 0.2 (clause "if b0 <= 0, w = 1").

| Prior worth | 12-1 return | 52-week high | 200-day average | Own move, 126 sessions | Low volatility |
|---|---|---|---|---|---|
| 60 months | 0.61 | 0 | 0 | 0.02 | 0.37 |
| 240 months | 0.41 | 0.14 | 0 | 0.15 | 0.30 |
| 960 months | 0.26 | 0.18 | 0.14 | 0.18 | 0.24 |

## What the fits saw (looked at, not a tested result)

`result.json` holds each fit's inputs: the mean rank correlation of each signed metric with the 63-session forward return over its training months. They were looked at, so the development years are not unseen for a later version. Distance to the 200-day average pointed the wrong way in all 14 fits, the 52-week high and low volatility in 13, the own move in 11, the 12-1 return in 10 (near zero after 2008). Sizes are small (0.00 to -0.03), windows overlap, and before 2011 the panel holds survivors only, which makes fallen and volatile stocks look good afterwards.

## Not computed, data findings, limits

- Not computed: rank correlations with realised returns, what remains after 12-1 momentum, turnover, any book. Locked period, foreign set and OSAP portfolios are unread. Registry: 3 rows without a number.
- Delisted-set names are eligible in only 43 of 210 months: the set has nulled closes on 11 dates and the rule needs full windows. In the locked period they would be missing until about August 2020.
- False moves of about -50% stay in four delisted-set names (CERN, COG, DISCA, DISCK): unrecorded splits the 1% tolerance misses.
- Foreign set, as coded: all five countries are filled on the first day after the month ends on which every exchange is open, not at each next local close.
- One fit of 14 learned anything, so nothing can be said about learned against equal weights. Not blind.

## Second version

Protocol amendment A13: an idea is not closed after one run. For a pre-registration `learned_weights_v2` with this test as parent:

1. **The one change: the estimator.** Signs are learned: w(m) = (S + (m/M) I)^-1 g, ridge shrunk towards zero, no sign constraint, no prior scale b0, so no fallback. Metrics, target, purge, yearly refit, penalties (60, 240, 960) and book stay. A negative weight means the data reverse the published sign.
2. **Baselines, each a registered row:** the fixed-sign equal-weight composite and plain 12-1 momentum under the same book rule; equal weight; SPY.
3. **Stop rule.** Before any return: the mean rank correlation between the 60-month forecast and the fixed-sign composite over the development months; above +0.9 the test stops. Every month has fitted weights, so no clause can produce the stop. A negative correlation is no stop: it is reported with the number of fits in which each weight is negative.
4. **Not in v2: more features.** The dashboard's 5- and 21-session own moves, relative volume and volatility ratio are a second change, for a `learned_weights_v3` if v2 does not stop: each added metric with a free sign adds noise that 50 to 200 training months cannot average out.
5. **A data ruling v2 must state:** keep full windows, or skip the 11 nulled dates in the windows of delisted-set names. I recommend the second, as a named data repair.
6. **Unseen for v2:** locked period, foreign set and OSAP deciles are unread by this line. The development years are not: the fit inputs say a learner with free signs will buy weakness and volatility there, which a panel of survivors produces by itself, so the locked period with complete membership has to be the judge.

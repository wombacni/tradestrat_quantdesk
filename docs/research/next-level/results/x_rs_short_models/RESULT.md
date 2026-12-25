# Learned models on small and mid caps, one and two weeks: no test passes, the line is closed

25 December 2026. Plan: `../../prereg/x_rs_short_models.md`, frozen before the run. Parent: `x_rs_short_map`. Exploratory, no
tier. Members of the S&P MidCap 400 and SmallCap 600, dead companies included. Models learn from 2017 on and are judged on
150 weeks from January 2019 to December 2021. Nothing after 31 December 2021 was read.

## The answer

**None of the twelve tests passes, and all six falsifiers are met.** (A falsifier is a sentence, written before the run, that
says when a claim counts as refuted.)

- **No learned model beats a ridge regression** (a plain weighted sum of the same numbers). All four are behind it.
- **No model earns anything.** The tenth of stocks each model likes best did *worse* than a random stock of the same
  liquidity, by 0.07 to 0.25 points a week before costs and 0.24 to 0.41 points after costs.
- **A larger network, half-hour bars and more frequent updating did not help.**
- By the plan the line of learned models on these companies is closed. No rule is proposed, and 2022 to 2026 stay unopened.

## Words used

- **Rank correlation:** do stocks the model ranks higher later return more? 0 is chance, 1 is perfect. It is computed each
  week and averaged.
- **Neutral:** the forecast after the part explained by the stock's own volatility (how much it swings) is taken out. Without
  this, a model that only prefers calm stocks gets a rank correlation above zero and earns nothing.
- **Top tenth:** the 10% of stocks with the highest forecast. Its result is the return minus that of a random stock of the
  same liquidity third (a third of the stocks by trading volume).
- **Margin:** M3 and M3+ must exceed zero by a small amount, because the noise check could not rule out a small bias in them.
- **p:** how often chance alone would do at least as well. An estimate on the wrong side has p = 1.
- **Interval:** the range that would hold the true value in 95 of 100 repetitions.

| Model | What it is |
|---|---|
| M0 | ridge regression, the baseline |
| M1 | boosted trees (many small decision trees added up) |
| M2 | a fully connected network, 0.8 or 4.3 million weights |
| M3 | a transformer (a network that reads sequences), 1.8 million weights, on half-hour and daily bars |
| M3+ | M2 with the output of M3 as one more input |

## The twelve tests

Fitted once a year, five sessions held. Estimates and intervals are shown before the margin, p after it.

| Test | Model | Estimate | 95% interval | p | Passes |
|---|---|---|---|---|---|
| Neutral rank correlation above zero | M1 | +0.0076 | -0.0111 to +0.0238 | 0.23 | no |
| | M2 | +0.0125 | -0.0038 to +0.0283 | 0.10 | no |
| | M3 (margin 0.003) | +0.0023 | -0.0062 to +0.0128 | 1.00 | no |
| | M3+ (margin 0.005) | +0.0076 | -0.0091 to +0.0256 | 0.39 | no |
| Top tenth after costs above zero, points a week | M1 | -0.41 | -0.76 to -0.13 | 1.00 | no |
| | M2 | -0.27 | -0.64 to -0.01 | 1.00 | no |
| | M3 | -0.24 | -0.39 to -0.08 | 1.00 | no |
| | M3+ | -0.27 | -0.66 to +0.02 | 1.00 | no |
| Better than ridge, difference of the neutral rank correlations | M1 | -0.0086 | -0.0266 to +0.0032 | 1.00 | no |
| | M2 | -0.0036 | -0.0167 to +0.0050 | 1.00 | no |
| | M3 (margin 0.003) | -0.0138 | -0.0285 to -0.0016 | 1.00 | no |
| | M3+ (margin 0.005) | -0.0086 | -0.0191 to -0.0023 | 1.00 | no |

Without the margins the verdicts are the same (M3+ above zero: p 0.20).

## The six falsifiers

| Claim | What the run says |
|---|---|
| There is something to learn | refuted: no model passes "above zero" |
| A learned model adds something to ridge | refuted: all four are behind it |
| What a model learned is more than volatility | refuted for all four: every interval of the neutral rank correlation includes zero |
| The ranking pays | refuted: all four top tenths lose after costs |
| Half-hour bars add something | refuted: M3+ minus M2 is -0.0050 (-0.0159 to +0.0066); it had to be above 0.005 |
| Refitting more often adds something | refuted: quarterly minus yearly 0.0000 (-0.0037 to +0.0041), monthly minus yearly -0.0019 (-0.0074 to +0.0045) |

"Refuted" here means "not shown by this test". How small an effect could hide is under "How much this test could see".

## What the models do (described, no verdicts)

- **They prefer calm stocks.** The forecasts correlate with own volatility at -0.06 (M1), -0.22 (M2), -0.15 (M3) and -0.17
  (M3+). M1, M2 and M3+ also lean towards last month's losers (0.13 to 0.14), M3 towards its winners (0.15).
- **With volatility and last month's return both taken out,** the rank correlations are 0.003 (M1), 0.008 (M2), 0.003 (M3)
  and 0.003 (M3+). All intervals include zero.
- **Ridge itself** has a neutral rank correlation of +0.0162 (+0.0035 to +0.0333, t 1.7; a t of about 2 counts as clear).
  Without last month's return it is 0.011 and the interval includes zero. Its top tenth loses 0.15 points a week before costs
  and 0.27 after. Ridge was the yardstick, not a candidate.
- **By year:** 2020 was the worst year of every model. The top tenth after costs: M1 -0.06, -0.91, -0.22 points a week in 2019,
  2020, 2021; M2 +0.15, -0.90, -0.03; M3 -0.18, -0.37, -0.16; M3+ +0.18, -1.02, +0.05.
- **Both ends:** 8.6% to 10.2% of the picks ended in the best tenth of the week and 8.2% to 11.2% in the worst (chance: 10%).
- **Ten sessions instead of five:** the same picture. Ridge 0.027, M2 0.021, M3+ 0.016, M3 0.005, M1 0.001 (neutral); no top
  tenth is above zero after costs, and none of the four beats ridge.
- **The models hardly found anything to fit.** The number of training steps is chosen on the last fifth of the training years.
  For the test year 2021 that choice was one single tree for M1, two passes over the data for M2 and one for M3 and M3+.
- **One simple rule beside:** buying last month's losers gave +0.36 points a week before costs and +0.27 after (-0.06 to
  +0.81), nearly all of it in 2020 (+0.80). It was a yardstick, was not tested, and nothing may be built on it here.

## The books

The top tenth as a long-only account, replaced every week, traded a day after the signal, after costs, 2019 to 2021. The
comparison is the equal weight of stocks of the same liquidity thirds. Points a year.

| Model | Return a year | Comparison | Difference | 95% interval |
|---|---|---|---|---|
| M0 | 9.0 | 21.5 | -10.4 | -21.6 to +1.7 |
| M1 | 0.8 | 21.1 | -17.3 | -29.4 to -5.6 |
| M2 | 7.6 | 21.2 | -12.0 | -28.5 to +0.5 |
| M3 | 9.7 | 20.5 | -9.8 | -16.6 to -2.2 |
| M3+ | 7.7 | 21.3 | -11.9 | -29.1 to +2.0 |

(The difference is the mean of the monthly differences times twelve, so it is not exactly column two minus column three.)

## How much this test could see

- On made-up panels a planted advantage of 0.8% a week for stocks that lead their sector was found by all four models in all
  four panels. One of 0.3% a week was found in none. These panels had 200 stocks; the real one has about 900, so the real test
  sees somewhat more.
- On the real data a neutral rank correlation needs to be about 0.02 to be told from zero here. A smaller skill could exist.
  The top tenths give no hint that it would pay.
- "Better than ridge" passed on none of the made-up panels, because the planted effects were simple enough for ridge. The
  noise check says nothing about how well this test sees a complicated effect.

## Checks

- **Recomputed with separate code** from the stored forecasts, with own outcomes and own averages:

| Figure | Test | Separate code |
|---|---|---|
| Neutral rank correlation, M2 | +0.01254 | +0.01254 |
| Neutral rank correlation, M3+ | +0.00758 | +0.00758 |
| Top tenth after costs, M2, points a week | -0.2695 | -0.2695 |
| Top tenth after costs, M1, points a week | -0.405 | -0.399 (ties between equal forecasts broken differently) |

- **Log:** no failed fit, no fallback from the graphics chip, no flood of missing values. One harmless warning while loading.
- **Data:** 226,542 rows; half-hour bars on 98.5% to 100% of stock-days in every liquidity third and year. Two weeks are thin,
  because the price panel marks almost every stock as doubtful on a few days when the whole market moved: the signals of 12 August
  2019 (95 stocks) and the purchases of 18 March 2020.

## Differences from the plan

- **The noise check first failed for M3+ and passed with margins added before the plan was frozen** (plan, section 7a). The
  repeated check used the same 20 made-up panels and gave the same figures to the last digit. It passed because of the margin,
  which was itself set partly from these panels, so the second pass is no new evidence. It does not matter for the result:
  nothing passes with or without the margins.
- 150 test weeks instead of "about 155", 226,542 rows instead of "about 240,000". Both were estimates.
- No other difference was found.

## Limits

- Three test years, one of them 2020, and the first model learned from two years only.
- The target rewards being a little right about many stocks. Rare large winners would show in the top tenth; they do not.
- Costs of the least liquid third are an assumption.
- Not blind: earlier maps had read these companies and years.

## What follows

Fixed before the run: **the line of learned models on this universe is closed.** No second set of sizes, features or targets.
Models are refitted once a year where they are used, since nothing showed that more often is better.

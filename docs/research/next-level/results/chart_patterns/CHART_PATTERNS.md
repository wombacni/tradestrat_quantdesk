# Chart patterns, networks that read charts, and an engine that sees patterns coming

25 December 2026. Plan with every definition: `../../prereg/chart_patterns.md`, frozen before the run. Members of the S&P MidCap
400 and SmallCap 600, dead companies included. Rules are judged on 2017 to 2021, networks learn from 2017 on and are judged on
2019 to 2021. Nothing after 31 December 2021 was read. No tier: this was stage 1, a test of single claims.

## The answer

**No pattern, no network and no forecast was shown to say where the price goes next. Of the 86 tests about later prices, none passes.**

**One thing does work: the engine sees patterns coming.** For all four groups of patterns it says better than plain numbers do
which of them will complete in the next 10 sessions. That is knowledge about the shape of the chart, not about the price.
Buying early on that forecast did not clearly beat waiting for the finished pattern, and after costs the early purchases did worse than a random
stock in every group.

Eight of the plan's nine falsifiers are met. The ninth, "patterns cannot be seen coming", is not.

## The owner's hypotheses, one by one

| Hypothesis | Answer | Figure |
|---|---|---|
| Patterns have predictive content | **Not shown.** None of the 55 tests of single patterns and pattern groups passes | best: hammer, +0.87 points over 10 sessions, p 0.046; it would need about 0.001 here |
| Volume confirms a pattern | **Not shown.** | patterns with a volume surge minus those without: +0.40, -0.28, +0.59 points over 5, 10, 21 sessions; best p 0.06 |
| A strong candle confirms it | **Not shown.** | +0.01, -0.05, -0.16 points |
| Price levels say something | **Not shown.** | best: price enters "thin air" above the busy zone, +0.46 over 10 sessions, p 0.026. Breaks of a resistance were followed by *lower* returns |
| A network reads more from the chart than from plain numbers | **Not shown** for pictures, daily bars and half-hour bars | rank correlation above the plain-number model by 0.012, 0.001 and 0.007; best p 0.08 |
| The direction of a break can be forecast | **Yes, but not better than from plain numbers, and it does not pay** | top tenth of forecasts: 84% broke upward; bottom tenth: 24%. Result of the top tenth after costs: -0.01 points a week |
| Recognising a pattern while it forms beats waiting for it | **Recognising: yes. Beating: not shown** | early minus waiting: +0.14, +0.05 and -0.87 points per trade |

"Not shown" is not "disproved". "How much this test could see" below says how large an effect would have been noticed.

## Words used

- **Points:** percentage points of return over the holding time, bought at the close one day after the signal.
- **Against a random stock:** the return minus the average of all eligible stocks of the same day and the same liquidity third (a
  third of the stocks by trading volume). All results below are measured this way.
- **Interval (in brackets):** the range that would hold the true value in 95 of 100 repetitions. If it includes zero, the sign is not settled.
- **p:** how often chance alone would do at least as well. An estimate on the wrong side has p = 1. For the rules
  it is the larger of two: against a random stock, and against stocks with a similar past month.
- **Passes:** still counts after correcting for the number of tests looked at together (a rule that lets at most about 10% of
  the finds be false), and holds without the best year, in two of three liquidity thirds and against stocks of the same volatility.
- **Volatility:** how much a stock swings.
- **Rank correlation:** do stocks a model ranks higher later return more? 0 is chance, 1 is perfect.
- **Neutral:** the forecast after own volatility and last month's return are taken out. Otherwise "buy calm stocks" looks like skill.
- **Top tenth:** the 10% of stocks with the highest forecast that week.
- **Brier score:** the average squared error of a probability. Lower is better.

## Family 1: the 73 hand-written rules

None passes. Points against a random stock, before costs. "Too few" means fewer than 100 events; by the plan that counts as p = 1
(18 tests, among them all of cup with handle, which had 91 events).

| Rule | Events | 5 sessions | 10 sessions | 21 sessions | Smallest p |
|---|---|---|---|---|---|
| **Pattern alone** | | | | | |
| tight base | 22,788 | +0.06 (-0.30 to +0.43) | +0.20 (-0.53 to +0.94) | +0.34 (-0.64 to +1.32) | 0.30 |
| flag | 220 | +0.16 (-1.06 to +1.37) | -0.28 (-1.91 to +1.34) | -0.81 (-3.09 to +1.47) | 0.41 |
| cup with handle | 91 | too few | too few | too few | 1.00 |
| double bottom | 1,906 | -0.22 (-0.71 to +0.27) | -0.15 (-0.85 to +0.55) | -0.46 (-1.29 to +0.37) | 1.00 |
| ascending triangle | 3,560 | -0.19 (-0.51 to +0.13) | -0.37 (-0.78 to +0.04) | -0.66 (-1.28 to -0.04) | 1.00 |
| hammer | 1,356 | +0.52 (-0.32 to +1.36) | +0.87 (+0.24 to +1.49) | +1.12 (-0.13 to +2.36) | 0.046 |
| engulfing | 3,105 | +0.12 (-0.16 to +0.41) | +0.25 (-0.37 to +0.87) | +0.49 (-0.48 to +1.45) | 0.21 |
| **Confirmed by volume** | | | | | |
| tight base | 1,385 | +0.43 (-0.35 to +1.22) | +0.00 (-0.82 to +0.83) | +0.82 (-0.84 to +2.48) | 0.12 |
| flag | 18 | too few | too few | too few | 1.00 |
| cup with handle | 6 | too few | too few | too few | 1.00 |
| double bottom | 119 | -2.29 (-4.16 to -0.42) | -3.19 (-5.84 to -0.54) | -2.83 (-6.23 to +0.56) | 1.00 |
| ascending triangle | 234 | -0.45 (-1.32 to +0.43) | -0.89 (-2.11 to +0.33) | -0.55 (-2.27 to +1.18) | 1.00 |
| **Confirmed by volume and candle** | | | | | |
| tight base | 689 | +0.23 (-0.30 to +0.77) | -0.39 (-1.08 to +0.29) | +0.28 (-0.95 to +1.50) | 0.23 |
| flag | 10 | too few | too few | too few | 1.00 |
| cup with handle | 3 | too few | too few | too few | 1.00 |
| double bottom | 48 | too few | too few | too few | 1.00 |
| ascending triangle | 111 | -1.19 (-2.83 to +0.45) | -1.69 (-3.35 to -0.02) | -0.57 (-3.00 to +1.86) | 1.00 |
| **What the condition adds** | | | | | |
| with volume minus without | 1,505 | +0.40 (-0.15 to +0.95) | -0.28 (-1.02 to +0.45) | +0.59 (-0.39 to +1.58) | 0.064 |
| strong candle minus without | 7,851 | +0.01 (-0.28 to +0.30) | -0.05 (-0.54 to +0.45) | -0.16 (-0.79 to +0.47) | 0.46 |
| **Price levels** | | | | | |
| break of a resistance | 3,272 | -0.30 (-0.57 to -0.04) | -0.54 (-0.93 to -0.15) |  | 1.00 |
| rejection at a resistance (minus expected) | 2,525 | -0.03 (-0.26 to +0.19) | -0.12 (-0.43 to +0.19) |  | 0.37 |
| bounce off a support | 671 | -0.25 (-0.84 to +0.34) | +0.01 (-0.94 to +0.96) |  | 1.00 |
| leaves the busiest price zone | 36,781 | -0.05 (-0.12 to +0.02) | +0.00 (-0.09 to +0.10) |  | 0.50 |
| enters thin air above | 1,706 | +0.36 (-0.05 to +0.76) | +0.46 (+0.02 to +0.90) |  | 0.026 |
| round price, with volume | 11,001 | -0.24 (-0.46 to -0.01) |  |  | 1.00 |
| round price, without volume | 31,517 | -0.04 (-0.15 to +0.06) |  |  | 1.00 |
| **Pattern groups** | | | | | |
| continuation | 5,761 |  | -0.20 (-0.56 to +0.16) |  | 1.00 |
| bullish reversal | 17,743 |  | -0.02 (-0.17 to +0.14) |  | 1.00 |
| range | 27,123 |  | +0.07 (-0.33 to +0.46) |  | 0.42 |
| bearish (minus expected) | 22,244 |  | +0.03 (-0.08 to +0.15) |  | 1.00 |

- **Chance explains the best rows.** 3 of the 55 tests that could be computed have p below 0.05. That is about what luck alone gives.
- **The hammer** (a candle with a long lower shadow after a fall) has the best single figure of the patterns. Months count equally in the test. Counted
  by event, the gain over 10 sessions is only +0.14 points, because the good months had few events.
- **The tight base looks better than it is.** Its +0.20 over 10 sessions rests on two events in March 2020. Without that month
  it is -0.23 (a check made after the run).
- **Some rules point the wrong way.** Seven ranges lie fully below zero: ascending triangle over 21 sessions, double bottom with volume
  (5 and 10), triangle with volume and candle (10), break of a resistance (5 and 10) and round prices with volume. The clearest: a resistance
  broken on volume was followed by 0.54 points *less* over 10 sessions, in every one of the five years. The tests looked only
  upward, so this is an observation and not a finding, and nothing may be built on it.
- **Few large winners?** Without the best tenth of its events every rule has a mean below zero. That holds for almost any set
  of stocks and does not rescue a rule.

## Family 2: the 13 tests about later prices, networks and engine

None passes. L0 is the yardstick for the networks: a plain weighted sum (ridge regression) of six numbers such as past returns, volume and volatility. E0 is
the same kind of model for the engine, with more numbers (for example where the price sits in its range).

| Test | Estimate | 95% interval | p |
|---|---|---|---|
| **L1, pictures of the chart:** top tenth after costs, points a week | -0.17 | -0.41 to +0.06 | 0.95 |
| L1: neutral rank correlation above L0 | +0.0122 | -0.0028 to +0.0272 | 0.08 |
| **L2, daily bars with volume:** top tenth after costs | -0.28 | -0.46 to -0.10 | 1.00 |
| L2: above L0 | +0.0009 | -0.0101 to +0.0119 | 0.45 |
| L2: what price levels add | -0.0038 | -0.0109 to +0.0033 | 0.84 |
| **L3, half-hour bars with volume:** top tenth after costs | -0.27 | -0.42 to -0.11 | 1.00 |
| L3: above L0 | +0.0070 | -0.0001 to +0.0141 | 0.08 |
| L3: what price levels add | -0.0062 | -0.0135 to +0.0010 | 0.96 |
| **Engine, exit from a range:** top tenth by "breaks upward", after costs | -0.01 | -0.32 to +0.30 | 0.53 |
| The same minus all stocks in a range | +0.10 | -0.18 to +0.38 | 0.30 |
| **Engine, early minus waiting,** continuation patterns, points a trade | +0.14 | -0.28 to +0.55 | 0.27 |
| Early minus waiting, bullish reversal patterns | +0.05 | -0.24 to +0.34 | 0.39 |
| Early minus waiting, range patterns | -0.87 | -2.26 to +0.52 | 0.95 |

**Networks** (described, no verdicts)

- **Before costs the top tenths are no better:** L1 0.00, L2 -0.14, L3 -0.10 points a week.
- **No network reads a "shape".** The plan allows that word only for a network that also beats a small network on the same six
  numbers. None does: L1 +0.003, L2 -0.008, L3 -0.002, all intervals include zero.
- **One half of L1 stands out and does not hold up.** The 60-session picture has a neutral rank correlation of +0.011 (0.001 to
  0.022). On made-up prices without any effect this reading came out "positive" in 10% to 15% of cases, so the plan does not
  accept it as evidence. The same network without its earlier training on S&P 500 charts has -0.001 (two seeds instead of
  five), and the top tenth of the first loses 0.12 points a week after costs.
- **What the networks lean on:** L2 prefers calm stocks (-0.28) and last month's losers (-0.33), L3 last month's losers (-0.34).
  The windows L3 ranks highest are, on average, stocks that fell sharply in the last week; its lowest are steady risers.
- Holding 10 or 21 sessions, and refitting L2 every quarter, changed nothing.

**Early against waiting,** each side after a full round trip of costs, held 10 sessions, against a random stock:

| Group | Early: bought on the forecast | Waiting: bought on the finished pattern |
|---|---|---|
| continuation (flag, cup, triangle, pennant, gaps, volume surge) | -0.31 | -0.45 |
| bullish reversal (double bottom, hammer, inverse head and shoulders and others) | -0.21 | -0.26 |
| range (tight base, rectangle, symmetrical triangle) | -0.33 | +0.54 |

- The +0.54 comes from one trade. In March 2020 a single range pattern completed (Luminex, +30% against its peers), and each
  month counts equally. Without that month early minus waiting is -0.09 for this group, +0.12 for continuation and -0.01
  for reversal (a check made after the run). The answer stays the same: no clear difference.
- **Bearish patterns as a warning:** leaving out the tenth of stocks most likely to form a bearish pattern improved an equal-weight
  portfolio by 0.01 points per 10 sessions (-0.02 to +0.05): nothing.

## Family 3: the five geometry tests

The shape of a chart says how near a pattern is to completion and which edge of a range is closer. So these tests can be true
on random prices too, and on made-up ones many were. **They say nothing about later prices.** That is why they stand apart.

| Test | Better than plain numbers by | 95% interval | p | Result |
|---|---|---|---|---|
| Direction of the exit from a range | -0.0032 (worse) | -0.0075 to +0.0010 | 0.95 | no |
| Continuation patterns forming | 1.2% | 0.7% to 1.6% | 0.0005 | **yes** |
| Bullish reversal patterns forming | 3.3% | 2.7% to 4.0% | 0.0005 | **yes** |
| Range patterns forming | 6.8% | 4.8% to 8.7% | 0.0005 | **yes** |
| Bearish patterns forming | 2.6% | 1.8% to 3.3% | 0.0005 | **yes** |

First row: Brier score. Others: Brier score as a share of the error made by always naming the usual frequency.

**How well does it see patterns coming?** The table shows the average precision: go down the day's list from the highest forecast and count the
share of hits on the way. Without any knowledge it equals the usual frequency.

| Pattern completes within 10 sessions | Usual frequency | Plain numbers (E0) | Engine |
|---|---|---|---|
| falling wedge | 4.9% | 16% | 30% |
| symmetrical triangle | 10.4% | 20% | 31% |
| rounding bottom | 5.2% | 21% | 29% |
| ascending triangle | 3.4% | 6% | 14% |
| double bottom | 2.0% | 4% | 11% |
| inverse head and shoulders | 1.1% | 2% | 11% |
| flag | 0.2% | 0.5% | 3% |
| hammer | 1.6% | 4% | 5% |
| volume surge after a quiet stretch | 0.2% | 1% | 1% |

- **Shapes that take weeks can be seen coming, single candles and sudden surges hardly.** That fits the explanation: most of
  a wedge is drawn before it completes.
- The engine also beats boosted trees (many small decision trees added up) on the same plain numbers in all four groups, so this is more than a curved use of those numbers (described, no test).
- **Direction of a break.** The engine's error is 0.206, that of plain numbers 0.203, that of always naming the usual share 0.245. So
  the direction is well forecast, by where the price sits inside its range. A price just under the top breaks upward more often
  because it is close, and that earns nothing.

## The nine falsifiers

A falsifier is a sentence, written before the run, that says when a claim counts as refuted.

| Falsifier | Met? |
|---|---|
| No hand-written pattern beats a random stock of the same day | yes |
| Volume confirmation adds nothing | yes |
| Price levels say nothing | yes |
| The learned reader adds nothing to plain numbers | yes |
| The textbook groups say nothing | yes |
| The engine reads the break of a range no better than plain numbers do | yes |
| Forecasting the break does not pay | yes |
| **Patterns cannot be seen coming** | **no: all four groups can** |
| Early does not beat waiting | yes |

## How much this test could see

- **Rules:** on made-up prices with an extra return planted after a tight base, one of 0.5% was found in 4 of 10 panels, one of 1% in 9 of 10.
  Rarer patterns need more. So a gain of 1 point or more after a common pattern is unlikely; one of 0.3 could be there unseen, and
  a round trip already costs 0.16 to 0.32.
- **Networks:** a planted drift that follows the balance of buyers and sellers in a range (1% a week) let L2 and L3 beat plain
  numbers and the engine's picks pay in 5 of 5 panels, and early beat waiting there in 5 of 5 for reversal and range patterns. So the machinery can find such an effect
  when it is strong. **The picture network L1 beat plain numbers in none of the panels with a planted effect,** so its "not shown" is weak evidence.
- **Noise:** without any effect 0 of 60 rule panels and 0 of 20 network panels had a find; the check at real size 5 of 40 (limit: 6).

## What the engine saw

- **Twelve kinds of chart.** The engine's inner numbers were sorted into twelve groups. One of them, stocks that moved
  sideways for weeks and jumped in the last week, did worse later (-0.62 points over 10 sessions, -0.95 to -0.29). With 36 such figures looked at, one like this is
  expected now and then. A description, no finding.
- **Viewer.** A local page shows 1,286 examples: the bars, the levels, the patterns with their lines, the engine's probabilities, how
  they built up over 20 sessions, which bars moved the forecast, similar charts and, on a click, what happened next. It holds licensed prices, so it stays
  on the owner's machine: `data/store/nl_results/chart_patterns/explain/viewer.html`.

## Checks

- **Recomputed with separate code.** For the rules: own pattern detection from the plan's words, own outcomes, own averages. For the networks: the
  stored networks give the forecast, everything after that is separate code.

| Figure | Test | Separate code |
|---|---|---|
| Tight base, 10 sessions: events, points | 22,738, +0.201 | 22,738, +0.201 |
| Hammer, 10 sessions: events, points | 1,344, +0.867 | 1,345, +0.869 |
| L1 above L0 | +0.01222 | +0.01221 |
| L2 top tenth after costs, points a week | -0.278 | -0.278 |
| Brier score of the exit, engine and E0 | 0.20613, 0.20290 | 0.20613, 0.20290 |
| Early minus waiting, continuation | +0.136 | +0.136 |

- **Log:** one start, no interruption, no resumed fit, no fallback from the graphics chip. The warnings are harmless: averages over
  weeks without data and an announced change in a software library.
- **Half-hour coverage:** companies that later disappeared 97.2% to 100%, survivors 99.8% to 99.9%; largest gap 2.6 points (limit 10).

## Differences from the plan

- None in rules, models, tests or thresholds.
- The files mark the bearish group as "part passes". It has only a geometry test, because the plan gives it no early buying. It is not a
  pass on later prices and is not counted as one here.
- 1,286 viewer records instead of about 1,000; 8.6 hours instead of the projected 11.3.
- Weeks with fewer than 10 stocks in a range (spring 2020) drop out of the exit tests: 141 weeks for the error, 144 for the returns, of 151.

## Limits

- **Five days are nearly blank.** The price panel marks almost every stock as doubtful on 12 August 2019 and on 9, 12, 16 and 18 March 2020, days on which
  the whole market moved. On those days there are about 70 to 95 eligible stocks instead of about 870, and nothing can be bought at their close. The
  hammer lost 112 of 1,468 signals this way; with them its 10-session figure would be +0.91 instead of +0.87. No verdict here depends on it.
- Months count equally, so a month with one or two events weighs as much as one with hundreds.
- Five years for the rules and three for the networks, one of them 2020.
- "A pattern" is what the written definitions say. Someone who draws charts by hand may see others. Thirty of the 37 patterns were tested only
  inside their group.
- Costs of the least liquid third are an assumption.

## What follows

Fixed before the run:

- **Nothing passes, so no book was built, no rule is proposed and 2022 to 2026 stay unopened.**
- The thresholds of the patterns are not tuned on this result. A changed definition is a new version with its own count.
- **A stage 2 starts only on the owner's word.** Candidates are in
  `docs/research/lines/high_return/notes/11_chart_engine_stage2.md`. This result bears on them in one way: the engine already recognises forming
  patterns, so better recognition alone would not help. What is missing is a link from the pattern to the later price.

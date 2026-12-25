# The fourth map: one to four weeks, smaller companies, minute bars

Exploratory, no tier. Members of the S&P MidCap 400 and SmallCap 600, signals 2017 to 2021, nothing after 31 December 2021 was
read. Plan with every definition: `../../prereg/x_rs_short_map.md`. All 135 cells were named before any return of this map was
computed. Returns are in points per holding period (5, 10 or 21 sessions), before costs, bought at the next day's close.

## The answer

**None of the 135 cells passes. All five falsifiers are met.**

- **The owner's claim at short horizons is not shown.** A stock that leads its sector, in a sector that leads the market, did
  not go on leading over the next 5, 10 or 21 sessions. The estimates lie between -0.20 and +0.09 points, and every range
  covers zero.
- **The stock's own lead says nothing either way.** All estimates lie within 0.10 points of zero.
- **How the lead was earned does not matter** as far as this map can tell. No block passes, from daily or from minute bars.
- **The sector's lead went the wrong way.** Stocks of sectors that had just led did worse than stocks of sectors that had just
  lagged. The test looked only upward, so this is an observation and not a finding.

## Words used

- **Lead:** the stock's return minus its sector's (stock line), or the sector's return minus the market's (sector line).
- **Leader:** a stock whose lead over its sector is in the top fifth of the day. **Strong sector:** top third of the sectors.
- **L:** the number of sessions over which the lead is measured. **H:** the number of sessions held afterwards.
- **e1:** the return against a random eligible stock of the same liquidity third on the same day.
- **e2:** the return against stocks with a similar own return over L, so it shows what is left beyond plain short-term moves.
- **Wide range:** the estimate plus and minus about two of the larger of two error measures.
- **p:** the larger of two chance figures. The **placebo p** is the share of 2,000 runs with stocks swapped at random that did as
  well; the other resamples blocks of months. A one-sided test with an estimate on the wrong side has p = 1.
- **False-discovery set:** the cells that remain after correcting for 135 looks at once (Benjamini-Hochberg at 10%).

No cell is in the false-discovery set. One of 135 has p below 0.05 (0.7%), fewer than the 5% that chance alone would give in a
two-sided test; many one-sided cells have p = 1. No cell of any family has a wide range above zero; 11 have one below zero.

## The three line families

Each entry is the estimate and, in brackets, the wide range. Points per holding period. A1 has about 45,000 events a cell, A2
about 11,000 to 12,000. A3 compares all stocks of strong sectors with all stocks of weak sectors (about 250 event days).

| Family, reading | L | 5 sessions | 10 sessions | 21 sessions |
|---|---|---|---|---|
| A1 stock line, e1 | 5 | -0.01 (-0.09 to +0.07) | +0.03 (-0.11 to +0.16) | -0.03 (-0.25 to +0.19) |
| A1 stock line, e1 | 10 | +0.05 (-0.09 to +0.20) | +0.04 (-0.14 to +0.21) | +0.06 (-0.24 to +0.37) |
| A1 stock line, e1 | 21 | +0.03 (-0.09 to +0.15) | +0.01 (-0.17 to +0.18) | -0.03 (-0.32 to +0.27) |
| A1 stock line, e1 | 42 | +0.00 (-0.07 to +0.07) | -0.04 (-0.20 to +0.11) | -0.09 (-0.42 to +0.24) |
| A2 both lines, e1 | 5 | -0.08 (-0.29 to +0.13) | +0.08 (-0.26 to +0.41) | -0.15 (-0.77 to +0.46) |
| A2 both lines, e1 | 10 | +0.06 (-0.22 to +0.34) | +0.02 (-0.38 to +0.41) | +0.03 (-0.76 to +0.82) |
| A2 both lines, e1 | 21 | +0.07 (-0.23 to +0.37) | +0.04 (-0.42 to +0.50) | -0.20 (-1.01 to +0.62) |
| A2 both lines, e1 | 42 | +0.02 (-0.15 to +0.20) | -0.01 (-0.36 to +0.35) | -0.02 (-0.68 to +0.64) |
| A2 both lines, e2 | 5 | -0.01 (-0.18 to +0.15) | +0.09 (-0.16 to +0.35) | -0.13 (-0.53 to +0.28) |
| A2 both lines, e2 | 10 | +0.02 (-0.13 to +0.17) | -0.02 (-0.25 to +0.21) | -0.04 (-0.50 to +0.42) |
| A2 both lines, e2 | 21 | +0.06 (-0.13 to +0.25) | +0.08 (-0.19 to +0.35) | -0.12 (-0.66 to +0.42) |
| A2 both lines, e2 | 42 | +0.04 (-0.10 to +0.18) | +0.06 (-0.20 to +0.33) | +0.08 (-0.43 to +0.59) |
| A3 strong minus weak sectors | 5 | -0.05 (-0.29 to +0.19) | +0.08 (-0.27 to +0.42) | -0.18 (-0.63 to +0.26) |
| A3 strong minus weak sectors | 10 | +0.03 (-0.21 to +0.27) | +0.01 (-0.37 to +0.40) | -0.36 (-0.99 to +0.27) |
| A3 strong minus weak sectors | 21 | -0.09 (-0.32 to +0.13) | -0.41 (-0.76 to -0.05) | -0.91 (-1.54 to -0.29) |
| A3 strong minus weak sectors | 42 | -0.22 (-0.41 to -0.02) | -0.30 (-0.61 to +0.02) | -0.63 (-1.31 to +0.06) |

**This is not simply a lack of data.** Before the run, made-up panels with a planted lead showed what this design finds. A
lead of 0.2 points a week in family A2 was found in 9 of 10 panels, one of 0.3 in all, one of 0.1 in 2 of 10. So a lead of
about 0.2 points a week or more (0.8 over 21 sessions) is not what these data show. A smaller one could be there.

## The sector line: an observation against the expected sign

- After a 21-session lead, strong sectors did 0.91 points worse than weak ones over the next 21 sessions (-1.54 to -0.29).
  After a 42-session lead the figure is -0.63, and that range reaches just above zero (+0.06).
- At L = 21 it is below zero in all three liquidity thirds, against stocks of the same volatility (-0.98) and without the best
  calendar year (-0.69). By year: -1.20, -0.97, -1.13, +0.53 (2020), -1.87. On the S&P 400 it is -1.11, on the S&P 600 -0.80.
- **The mirror rows agree:** stocks of weak sectors did 0.38 points better than the average eligible stock over 21 sessions
  (-0.02 to 0.78).
- The plan tested only "strong goes on", upward. So the cell is "open" with p = 1. It was not tested as a reversal and nothing
  may be built on it.
- A separate simplified check by the lead on the same panel, not in the result files, gave -1.00 (standard error 0.32) for
  strong minus weak sectors: the same reading. Its figure for leaders over 5 sessions after a 21-session lead was -0.03
  (0.06), against +0.03 in the map: both zero.

## How the lead was earned: the ten blocks

Among leaders, "yes" (top third on the measure) minus "no" (bottom third), in e2. Each block has L = 10 or 21 and H = 5, 10
or 21. The table shows its best row: the one furthest in the expected direction, or, where no sign was expected, the one with
the smallest p. Minute blocks are marked M.

| Block | Expected | L | H | Estimate | Wide range | p |
|---|---|---|---|---|---|---|
| steady by days | + | 21 | 21 | -0.05 | -0.59 to +0.49 | 1.00 |
| steady by half-hours (M) | + | 21 | 5 | +0.02 | -0.19 to +0.23 | 0.44 |
| one big jump | - | 21 | 21 | +0.00 | -0.40 to +0.40 | 1.00 |
| heavy trading | + | 21 | 21 | -0.18 | -0.70 to +0.35 | 1.00 |
| earned in the session, not overnight (M) | either | 10 | 10 | -0.17 | -0.47 to +0.13 | 0.12 |
| earned in the last half-hour (M) | + | 10 | 5 | -0.08 | -0.24 to +0.08 | 1.00 |
| earned in the first half-hour (M) | either | 21 | 21 | +0.24 | -0.22 to +0.71 | 0.09 |
| late volume (M) | + | 10 | 10 | +0.19 | -0.04 to +0.43 | 0.035 |
| news (earnings release) | + | 10 | 21 | +0.47 | -0.67 to +1.61 | 0.24 |
| strong sector | + | 21 | 5 | +0.13 | -0.10 to +0.36 | 0.16 |

- **Nothing passes.** The best row is late volume (a larger share of the volume in the last hour than usual): +0.19 points over
  10 sessions, p 0.035, not in the false-discovery set.
- **Two blocks point the wrong way with ranges below zero.** A lead earned in the last half-hour was followed by a *lower*
  return: -0.28 points over 10 sessions at L = 21 (-0.54 to -0.02). A lead that came with heavy trading was too: -0.36 over 10
  sessions at L = 10 (-0.64 to -0.08) and -0.32 at L = 21 (-0.62 to -0.01). Both tests were one-sided upward, so both are
  "open".
- **Steady by days or half-hours, news, session against night: nothing.**
- **Pairs of blocks** (15 cells, "both yes" minus "both no"): none passes; two have ranges below zero, both with the last
  half-hour in them.
- **Minute bars added nothing.** No minute-only block passes, and buying at 15:30 is no better than the headline entry.

## Description (no verdicts)

### After X, on average Y more

Leaders by their lead over the last 21 sessions, then the further lead against a random stock of the same liquidity third:

| Held on | Mean | Median | Middle half of events | Share ahead |
|---|---|---|---|---|
| 5 sessions | +0.03 | -0.05 | -2.5 to +2.4 | 49% |
| 10 sessions | +0.01 | -0.16 | -3.8 to +3.5 | 49% |
| 21 sessions | -0.03 | -0.36 | -6.1 to +5.3 | 48% |
| 42 sessions | +0.12 | -0.66 | -9.2 to +8.0 | 48% |

In words: after a stock had led its sector, on average it gained nothing more, and slightly more than half fell behind. The
same holds for L = 5, 10 and 42. How long the stock had already been a leader shows no steady pattern. By sector, the only
rows with ranges away from zero are in Utilities (negative, about 450 events, 6 of 176 sector rows).

### Exits

Leaders at L = 21. "Against 21" is what the exit left compared with holding 21 sessions.

| Exit | Mean result | Sessions held (mean, median) | Against 21 |
|---|---|---|---|
| hold 5 sessions | +0.03 | 5, 5 | +0.04 (-0.19 to +0.26) |
| hold 10 sessions | +0.02 | 10, 10 | +0.02 (-0.16 to +0.19) |
| hold 21 sessions | -0.00 | 21, 21 | 0 |
| 5-day lead below its 10-day mean | +0.01 | 2.6, 1 | +0.01 (-0.26 to +0.29) |
| gives back 1 usual daily move | +0.10 | 6.4, 4 | +0.10 (-0.10 to +0.31) |
| gives back 2 | +0.07 | 9.1, 6 | +0.08 (-0.10 to +0.25) |
| gives back 3 | +0.14 | 12.6, 9 | +0.14 (-0.02 to +0.30) |

No exit is better than holding by more than chance. The give-back exits have higher means but end above zero less often (39%
to 42%, against 48%).

### Entry forms

Differences to the headline entry (next day's close), families A1 and A2.

- **Signal at 15:30, bought the same close.** The one planned test (average over the 24 cells of A2) is -0.02 points
  (-0.07 to +0.03). Not better.
- **Bought at the next day's first price or at 10:00.** On average 0.04 to 0.07 points *worse* than the next close before
  costs, in many cells beyond chance. Leaders tended to give back a little during that day. After the assumed spreads the gap
  is about 0.6 points for the first price and 0.3 for 10:00.
- No form is better than the headline in any cell beyond chance.

### Few large winners

Leaders at L = 21, held 10 sessions (44,687 events, mean +0.01): the best tenth gained 15.3 points on average, the worst
tenth lost 13.9. Without the best tenth the mean is -1.7. The total gain is so close to zero that the best tenth is 141 times
it (family A2: 83 times), so the share says only that both tails are large and nearly cancel. Leaders of family A2 are later
among the best 5% of the day in 7.3% of cases and among the worst 5% in 8.0%.

### Mirrors, index lists, delisting tables

- **Laggards** (bottom fifth) did not differ clearly from a random stock: -0.05 to +0.21. Laggards in weak sectors reach
  +0.73 over 21 sessions (L = 21, e1, -0.02 to 1.48); one such cell (10 sessions, e2: 0.28, 0.03 to 0.52) has a range above
  zero.
- **By index:** leaders averaged slightly below zero on the S&P 400 and slightly above on the S&P 600 (A2: -0.18 and +0.08).
  No cell on either list has a range above zero.
- **Delisting tables:** under the two other tables no cell of A2 moves by more than about 0.05 points.

## Tradable books and updating

- **No book was run,** because no cell passed.
- **Updating the settings added nothing.** Choosing L and H again yearly, quarterly or monthly was on average 0.10 points
  *behind* the fixed L = 21, H = 10 (-0.30 to +0.09), over 35 months. All nine rows are below the fixed setting, none beyond
  chance. The choice changed 2 to 10 times.

## The data

About 900 eligible stocks a day (864 to 922 by year). Half-hour bars on 98.5% to 100% of eligible stock-days in every
liquidity third and year. One thin event day, 12 August 2019, with 95 stocks. Floor: 5 USD and 2 million USD a day.

## Limits

- Five years, one of them 2020. Short horizons give more periods, not more kinds of market.
- The power figures come from 10 made-up panels for each planted lead. They say what this design finds, not what exists.
- The less liquid third trades at spreads the desk has not measured; its costs are an assumption.
- Minute bars of thin stocks have empty half-hours, so "steady by half-hours" partly measures how often a stock trades.
- Companies that disappeared before July 2020 have delisting reasons inferred from their last prices.
- Not blind: the parent map had read these companies and years at longer horizons. The 135 cells are corrected among
  themselves, not for the earlier maps of the line.
- Observations against an expected sign (sector line, last half-hour, heavy trading) were seen after the run. They are not
  tests.
- All figures are before costs unless stated.

## What follows

The plan fixed this before the run: **nothing passes, so the line is closed for these horizons too, and the locked years stay
unopened.**

- Four maps now cover holding times from one week to one year. Large US stocks were read at months, mid and small US stocks
  at weeks and months.
- What remains is only the hint of the earlier maps: strength over six months against sector and market, beyond plain
  momentum. It is not confirmed.
- The model test `x_rs_short_models` and the chart project `chart_patterns` are separate tests on the same data and are not
  judged here.

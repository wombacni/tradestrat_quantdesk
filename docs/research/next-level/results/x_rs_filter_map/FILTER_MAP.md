# What separates the later winners from the rest: the second map

Exploratory. S&P 500 members, signals 2005 to 2021, prices to 31 December 2021; 2022 on stays unopened. Plan with every
definition: `../../prereg/x_rs_filter_map.md` (hash 3bce7e7e6c83). Returns are in points against members of the same 12-1
momentum fifth, before costs, bought at the next close. Square brackets: 95% intervals from blocks of months; they are
somewhat too narrow. Verdicts rest on 2,000 placebo runs, not on the intervals.

## The answer

**No filter, no intraday pattern and no model found the later winners in a way that pays.** What the models did learn is
that very volatile stocks become big winners more often. They become big losers just as often. All three falsifiers of the plan
are met. No rule is proposed.

## 1. The two hints of the first map, on 2019 to 2021 alone: open

| Hint | Return, 6 months | p | Verdict |
|---|---|---|---|
| 10-day line still rising a month after a 3-month onset, against not rising | 3.1 [0.3, 5.6] | 0.19 | open |
| Strong over 6 months (level) | 2.1 [0.2, 3.8] | 0.24 | open |

Both have the right sign and are larger than before 2019. Random stocks of the same sectors produced gaps this large in about one
run in five, so 30 months cannot confirm them. The plan expected this.

## 2. Filters

"Return" and "winner share" are the "yes" side minus the "no" side. Winner share: part of the events that end among the best 5%
of all members after 12 months. "Best minus worst share" takes off the part that ends among the worst 5%.

| Event | Filter | Return, 6 months | from 2011 | Return, 12 months | Winner share | from 2011 | Best minus worst share | Verdict |
|---|---|---|---|---|---|---|---|---|
| 3-month onset | VOLUME | -0.6 [-2.0, 0.8] | -1.2 | 0.0 [-2.0, 1.9] | 0.6 [-0.7, 1.9] | 0.5 | 1.0 | noise |
| 3-month onset | UPVOL | -0.3 [-2.0, 1.4] | 0.3 | -1.0 [-3.3, 1.3] | 0.1 [-1.6, 1.9] | -0.5 | -1.4 | noise |
| 3-month onset | SMOOTH | -0.5 [-2.2, 1.2] | -0.4 | -2.5 [-4.8, 0.1] | -1.7 [-3.4, -0.1] | -2.2 | -1.6 | **holds** (12 months), against its reason |
| 3-month onset | POSDAYS | 0.1 [-1.1, 1.2] | 0.3 | 0.2 [-1.4, 1.9] | -0.5 [-1.7, 0.8] | -1.4 | -0.4 | noise |
| 3-month onset | OWNVOL | -1.4 [-3.4, 0.6] | 0.2 | -2.2 [-5.2, 0.7] | -6.1 [-8.2, -4.2] | -4.9 | -1.1 | **holds** (winners), against its reason |
| 3-month onset | MAXDAY | -1.0 [-2.7, 0.8] | -0.5 | -1.8 [-4.2, 0.5] | -3.7 [-5.4, -2.0] | -2.7 | -0.6 | noise |
| 3-month onset | EARN | 1.2 [-0.1, 2.6] | 0.8 | 0.6 [-1.5, 2.6] | 0.8 [-1.2, 3.1] | 0.8 | 3.1 | noise |
| 3-month onset | EARNSIZE | 0.8 [-0.4, 1.9] | 0.3 | 1.6 [0.1, 3.2] | 0.6 [-0.8, 2.0] | 0.7 | 1.1 | noise |
| 3-month onset | HIGH52 | 0.1 [-1.3, 1.5] | 0.5 | -1.1 [-2.7, 0.5] | -2.4 [-4.1, -0.7] | -2.5 | -0.6 | noise |
| 3-month onset | ALLHIGH | 0.0 [-1.3, 1.4] | 0.3 | -0.2 [-2.7, 2.3] | -2.0 [-3.6, -0.1] | -2.4 | 0.2 | noise |
| 3-month onset | SECTOR | -1.3 [-2.5, -0.1] | -1.0 | -0.9 [-2.3, 0.6] | 0.5 [-0.9, 2.1] | 0.6 | 0.4 | noise |
| 3-month onset | MARKET | 3.3 | 2.3 | 5.6 | 2.4 | 2.3 | 3.4 | not testable |
| 3-month onset | SMALL | 0.6 [-0.7, 1.9] | -0.1 | 0.7 [-1.9, 3.4] | 1.0 [-0.6, 2.6] | 0.2 | 1.1 | noise |
| 3-month onset | OLDMOM | -0.1 [-1.3, 1.2] | -0.6 | 0.6 [-0.9, 2.1] | 1.4 [-0.2, 3.1] | 1.0 | 2.2 | noise |
| 3-month onset | SALES | -0.2 [-2.2, 1.5] | 0.7 | -1.1 [-3.7, 1.2] | -0.8 [-2.6, 0.8] | 0.0 | -1.4 | noise |
| 3-month onset | INSIDER | 0.0 [-1.4, 1.4] | 0.0 | -0.9 [-3.1, 1.1] | 0.4 [-0.8, 1.6] | 0.3 | -1.8 | noise |
| 3-month onset | BREADTH | -0.8 [-2.6, 0.8] | -0.8 | -0.2 [-2.1, 1.6] | 0.5 [-1.0, 1.8] | 0.5 | 1.5 | noise |
| 6-month onset | VOLUME | -0.5 [-2.4, 1.4] | -0.6 | -0.6 [-2.5, 1.4] | -0.2 [-2.0, 1.6] | 0.7 | -1.0 | noise |
| 6-month onset | UPVOL | -1.3 [-3.4, 0.6] | -0.4 | -1.5 [-3.9, 1.0] | -0.7 [-2.9, 1.5] | 0.0 | -1.0 | noise |
| 6-month onset | SMOOTH | -1.6 [-2.9, -0.1] | -1.4 | -1.6 [-3.3, 0.4] | -0.4 [-2.6, 1.7] | -1.4 | -0.5 | noise |
| 6-month onset | POSDAYS | -0.6 [-2.0, 0.7] | -0.4 | -0.1 [-1.8, 1.6] | -0.8 [-2.5, 1.0] | -0.9 | -1.0 | noise |
| 6-month onset | OWNVOL | -0.9 [-3.2, 1.2] | 0.1 | -0.7 [-3.9, 2.1] | -5.2 [-7.6, -2.9] | -3.4 | 0.3 | **holds** (winners), against its reason |
| 6-month onset | MAXDAY | -1.3 [-3.0, 0.3] | -0.5 | -1.1 [-3.9, 1.4] | -3.7 [-5.0, -2.3] | -2.9 | -0.2 | noise |
| 6-month onset | EARN | 1.0 [-1.0, 3.1] | 1.3 | -0.6 [-3.2, 1.7] | 0.2 [-1.4, 1.7] | 0.5 | -0.6 | noise |
| 6-month onset | EARNSIZE | 0.0 [-1.2, 1.2] | -0.1 | 0.0 [-1.6, 1.7] | 0.5 [-1.5, 2.4] | -0.9 | 0.4 | noise |
| 6-month onset | HIGH52 | -0.7 [-2.7, 1.2] | -0.2 | -0.4 [-3.1, 2.4] | -0.7 [-3.2, 1.4] | 0.1 | 1.3 | noise |
| 6-month onset | ALLHIGH | 1.4 [-0.4, 3.2] | 1.1 | 2.3 [-0.3, 5.1] | -0.1 [-2.2, 2.2] | -0.8 | 2.6 | noise |
| 6-month onset | SECTOR | 1.0 [-1.3, 3.5] | -0.1 | 1.3 [-1.4, 4.5] | 1.6 [0.2, 3.0] | 1.6 | 2.2 | noise |
| 6-month onset | MARKET | 1.7 | -0.5 | -0.3 | 0.9 | -1.3 | -1.2 | not testable |
| 6-month onset | SMALL | -0.1 [-2.4, 2.1] | -1.0 | -0.4 [-2.7, 1.8] | 0.4 [-1.0, 1.9] | 0.5 | 0.3 | noise |
| 6-month onset | OLDMOM | -0.2 [-1.8, 1.3] | -1.5 | 2.8 [0.5, 5.2] | 0.6 [-1.1, 2.4] | -0.6 | 2.8 | noise |
| 6-month onset | SALES | -0.7 [-2.6, 1.0] | -0.4 | -1.9 [-5.2, 1.2] | -1.0 [-5.4, 2.2] | 0.4 | 0.1 | noise |
| 6-month onset | INSIDER | -0.1 [-1.5, 1.5] | -0.3 | 0.6 [-2.1, 3.2] | -0.2 [-1.9, 1.4] | -0.1 | 0.8 | noise |
| 6-month onset | BREADTH | 2.0 [-0.2, 4.6] | 2.0 | 3.6 [1.3, 6.4] | 1.2 [-1.0, 4.0] | 1.2 | 2.1 | noise |
| 6-month level | VOLUME | 0.0 [-1.7, 1.7] | 0.8 | 1.4 [-1.0, 4.2] | 2.3 [0.5, 4.2] | 2.0 | -0.7 | noise |
| 6-month level | UPVOL | -1.1 [-2.5, 0.2] | -1.1 | -0.6 [-2.8, 1.5] | 0.0 [-1.4, 1.4] | -0.7 | -1.0 | noise |
| 6-month level | SMOOTH | -1.2 [-2.5, 0.1] | -1.0 | -1.1 [-2.8, 0.7] | -0.1 [-1.7, 1.7] | -0.2 | -0.7 | noise |
| 6-month level | POSDAYS | -1.1 [-2.2, 0.0] | -1.4 | -0.2 [-1.6, 1.3] | 0.4 [-1.1, 1.9] | -0.4 | 0.1 | noise |
| 6-month level | OWNVOL | 1.4 [-0.7, 3.5] | 1.2 | 3.3 [0.1, 6.5] | -5.0 [-7.3, -2.7] | -4.9 | 3.3 | **holds** (winners), against its reason |
| 6-month level | MAXDAY | -0.4 [-1.8, 1.0] | -1.1 | -0.4 [-3.0, 2.2] | -4.4 [-6.3, -2.7] | -3.4 | 0.3 | **holds** (winners), against its reason |
| 6-month level | EARN | 0.8 [-0.2, 1.7] | 0.3 | 0.5 [-1.1, 2.1] | 1.7 [0.1, 3.5] | 1.4 | 0.9 | noise |
| 6-month level | EARNSIZE | 0.4 [-0.6, 1.5] | 0.7 | 0.9 [-0.5, 2.4] | 0.0 [-1.2, 1.4] | 0.3 | 0.2 | noise |
| 6-month level | HIGH52 | -1.2 [-2.8, 0.3] | -1.6 | -1.6 [-3.8, 0.5] | -1.5 [-3.0, 0.0] | -1.5 | -1.3 | noise |
| 6-month level | ALLHIGH | -0.4 [-2.3, 1.4] | -0.4 | 1.7 [-1.1, 4.7] | -0.8 [-2.9, 1.1] | -2.6 | 1.1 | noise |
| 6-month level | SECTOR | 0.0 [-1.4, 1.6] | 0.2 | 0.0 [-2.7, 2.9] | 1.9 [0.3, 3.5] | 1.6 | 1.3 | noise |
| 6-month level | MARKET | 2.2 | 0.3 | 3.2 | 3.4 | 2.7 | 3.4 | not testable |
| 6-month level | SMALL | -1.1 [-2.8, 0.7] | -1.4 | -2.7 [-5.9, 0.3] | -3.3 [-5.5, -1.3] | -2.9 | -2.8 | **holds** (winners), against its reason |
| 6-month level | OLDMOM | -1.2 [-2.8, 0.2] | -1.4 | 1.1 [-0.8, 3.2] | 0.8 [-1.1, 3.0] | 0.5 | 1.7 | noise |
| 6-month level | SALES | 2.6 [0.9, 4.2] | 2.3 | 4.6 [2.1, 7.4] | 3.0 [0.9, 4.9] | 3.4 | 4.0 | noise |
| 6-month level | INSIDER | -0.1 [-1.8, 1.6] | -0.5 | -1.9 [-4.4, 0.3] | -1.5 [-3.4, 0.3] | -1.8 | -1.0 | noise |
| 6-month level | BREADTH | 1.5 [-0.2, 3.3] | 1.5 | 4.4 [1.8, 7.7] | 1.8 [-1.3, 5.8] | 1.8 | 1.8 | noise |

- **Six of 153 tests hold, every one against its reason.** None can enter a rule.
- **Volatility (four of the six: own volatility at all three events, largest day at the 6-month level).** After a 3-month onset 7.4% of the
  volatile half became winners against 2.9% of the calm half; among the worst 5% it was 6.7% against 2.3%. That is a wider
  spread, not a better pick.
- **Size:** strong stocks with large trading volume became winners more often (6.2% against 3.5%) and losers hardly more (4.9%
  against 4.2%). Their return lead, 1.1 and 2.7 points after 6 and 12 months, is not confirmed.
- **Smooth gains did worse** than jumpy ones after 3-month onsets, by 2.5 points over 12 months. The desk's earlier note on the "frog in
  the pan" idea reported the same sign.
- **MARKET could not be tested:** the search half has fewer than 12 months with SPY below its average.
- **Worth remembering, not a finding:** strong stocks over 6 months whose sales growth is rising led the others by 2.6 [0.9, 4.2]
  points in 6 months and 4.6 [2.1, 7.4] in 12, with more winners and fewer losers, in both halves. The data start in
  2011, the placebo p-values are 0.13 and 0.25, and I picked it from 51 cells after seeing them.

**Pairs:** none, because no filter holds in the direction of its reason.

## 3. Intraday patterns, July 2016 to December 2021

None of 30 tests reached "to confirm", the best verdict possible there.

| Closest cases | Gap | p |
|---|---|---|
| 6-month onset, days that trend instead of swinging: winner share | 4.5 [1.8, 7.2] | 0.007 |
| 6-month level, gains made overnight: winner share | 4.5 [0.0, 9.9] | 0.046 |
| 3-month onset, days that trend: return, 6 months | 1.7 [0.0, 3.6] | 0.093 |

With 30 tests the first would have needed about 0.003. Only gaps of 3 to 5.5 points could show, so this says little.

**When to buy.** After a 3-month onset the close of the next day was cheaper than its first trade by 10 basis points [2, 18] against
SPY, and cheaper than the first half hour by 8 [2, 15]. After a 6-month onset 8 [-2, 19]; at the level zero. Waiting for the close costs nothing.

**Better data.** Alpaca closes replaced the delisted set from July 2017 and added 12 missing members:

| Event | Events before, after | Added, lost | Return, 6 months, before | After |
|---|---|---|---|---|
| 3-month onset | 1,796, 1,806 | 33, 23 | 0.0 | 0.0 |
| 6-month onset | 1,010, 1,015 | 34, 29 | 1.1 | 1.1 |
| 6-month level | 2,110, 2,123 | 18, 5 | 1.9 | 1.8 |

All six contrasts that hold keep sign and size. No conclusion moves.

## 4. Learned models (test years 2011 to 2021, each predicted from earlier years only)

**Trained to find winners.** Chance is 5.1%.

| Model | Winners in its top 5% | Lift | Losers in its top 5% | Minus baseline | p | Shuffled labels, typical range | From 2016 |
|---|---|---|---|---|---|---|---|
| Momentum only (baseline) | 13.1% [9.5, 16.9] | 2.6 | 14.7% | - | - | - | 14.1% |
| Linear | 14.4% [11.2, 17.8] | 2.8 | 15.3% | 1.3 [0.0, 2.7] | 0.06 | -0.1 ± 1.0 | 16.0% |
| Decision trees | 15.2% [11.2, 19.3] | 3.0 | 15.1% | 2.1 [0.2, 4.1] | 0.06 | -0.2 ± 0.9 | 18.2% |
| Small neural net | 15.1% [11.5, 19.1] | 2.9 | 12.0% | 2.0 [-0.6, 4.6] | 0.09 | -0.2 ± 0.8 | 15.4% |
| Sequence net | 11.5% [8.8, 14.5] | 2.2 | 10.6% | -1.6 [-4.3, 0.9] | 0.89 | -0.4 ± 1.0 | 12.8% |

**Trained on the return.**

| Model | Return of its top 5%, 6 months | Rank correlation with the return | Return minus baseline | p | From 2016 |
|---|---|---|---|---|---|
| Momentum only | -0.2 [-1.5, 1.1] | 0.008 | - | - | 0.4 |
| Linear | -0.7 [-2.2, 0.7] | -0.006 | -0.6 [-2.9, 1.8] | 0.64 | -0.7 |
| Decision trees | -0.6 [-1.7, 0.6] | 0.008 | -0.4 [-2.0, 1.3] | 0.61 | 0.0 |
| Small neural net | -1.5 [-3.0, -0.1] | -0.008 | -1.3 [-3.5, 0.9] | 0.83 | -0.6 |
| Sequence net | 0.5 [-0.3, 1.4] | 0.010 | 0.7 [-0.7, 2.0] | 0.21 | 0.6 |

- **None of the 16 comparisons holds.** The lift of 3 looks large, but the top group holds about as many of the worst 5% as of the best.
  For the winner target no model ranks all stocks better than the baseline by more than chance.
- **What they use:** own volatility and almost nothing else. Mixing it up among stocks takes 6 to 9 points off the winner share; every
  other family about 1 point or less. The predicted chance climbs steadily from the calmest to the most volatile stocks; all other curves
  are nearly flat. For returns, trees and net lean slightly towards less traded and against heavily traded stocks, without a stable pattern:
  importance hardly agrees between years (0.05, against 0.3 for winners).
- **Leaving a family out:** none of 20 tests passes. Without volume the trees' top group loses 0.7 points of return [0.0, 1.3], p 0.016,
  short of the correction. Without volatility the winner share falls by 0.8 [-0.5, 2.2], since other features stand in for it.
- **Sequence net:** after the other models are taken out, its score still correlates with later returns: 0.060 [0.028, 0.098] and 0.013 [0.002, 0.026]. The
  shapes are familiar. For returns its favourites rose steadily against sector and market for a year and paused in the last month; its
  rejects fell steadily: ordinary momentum. For winners it favours stocks that fell for a year. It beats the baseline on neither.

## 5. The noise check

On made-up data without any effect 4.0% of the tests came out below 0.05 (limit 8%). With unequal volatility it is 7.8%, and 12% for winner
shares, because volatile stocks fill both ends. The best-minus-worst column guards against that, and here it mattered.

## 6. Falsifiers

| Falsifier | Met? |
|---|---|
| No daily filter holds in the direction of its reason | **yes** |
| Neither hint of the first map is confirmed | **yes** (both open, both positive) |
| No model beats the momentum-only baseline | **yes** |

## 7. What follows

**No rebuilt rule.** With this information the concept adds nothing measurable on large US stocks. I advise against using the locked years on it.
A new attempt needs smaller companies with their dead names; there the level with rising sales, the 10-day line and trading volume
are the questions to ask first, written down before looking.

## 8. What cannot be decided

- Gaps below about 4 points in six months for a filter, 3 to 5.5 for the intraday patterns, and 2 to 3 points of winner share for a model.
- Sales, insider and 13F filters have few search years (from 2011, 2006 and 2014).
- Neighbouring test years share outcomes, so the models' p-values are slightly too small; that does not help them here.
- The first map had already read these stocks to 2018, and 39% of the 2005 members have no price.

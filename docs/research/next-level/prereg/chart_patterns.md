---
id: chart_patterns
title: "The chart engine, stage 1: hand-written chart patterns, learned readers of the chart and a breakout engine on US small and mid caps"
team: "lead (design and code by a test agent), on the owner's orders of 25 Dec 2026; line: technical"
published_evidence:
  - "No paper was opened for this plan. All entries are from memory, marked so, and none was verified here"
  - "Lo, Mamaysky, Wang 2000, Foundations of technical analysis, JF 55 (from memory): FOR. Smoothed local extrema make chart patterns testable; several patterns change the distribution of the next returns, more in Nasdaq stocks; no trading gain after costs was claimed"
  - "Jiang, Kelly, Xiu 2023, (Re-)Imag(in)ing price trends, JF 78 (from memory): FOR part L. A convolutional network on pictures of 5, 20 and 60 days ranks US stocks; strongest over one week, high turnover, much of it in small stocks"
  - "Osler 2003, Currency orders and exchange-rate dynamics, JF 58 (from memory): FOR the round numbers. Take-profit orders sit at round rates and stop-loss orders just beyond them; shown for currencies, within the day"
  - "Bulkowski, Encyclopedia of chart patterns; O'Neil on cups with handles (from memory): descriptions of the patterns, no controlled test"
  - "Models with traders who quote at random around the current price (order-book simulations, from memory): they produce chart shapes. They explain why the shapes are seen, not what follows them"
role: alpha
universe: "members of the S&P MidCap 400 and SmallCap 600 lists public on the day, dead companies included, one share class per company, last price at least 5 USD, median dollar volume of 63 sessions at least 2 million USD on data to the day before: the eligible stocks of x_rs_short_map, by import"
dataset: "ext/us_panel [us_panel@0d9b2563, built from alpaca_daily@57e2efb8 and daily@705ab3f5]; 1-minute bars ext/alpaca_minutes [alpaca_minutes@9d5da84d]; sectors from ext/us_smid_universe; ext/sec_fundamentals [sec_fundamentals@f1dd57c7] is loaded by the shared loader and not used"
dev_start: 2017-01-03
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication: []
side_reads:
  - {name: sp500_pre_training, dataset: "data/store daily stocks and meta/sp500_membership.csv [daily@705ab3f5]", start: 2005-01-03, end: 2016-12-30, ppy: 252, lag: 1}
benchmark: "a random eligible stock of the same liquidity third on the same day (e1), and of the same fifth of own past-month return (e2); for the learned readers the ridge on plain numbers (L0), for the engine E0; for books the equal weight of the same liquidity thirds"
factors: []
headline: grid_average
grid: {}
costs: {bps: 8, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "none in the tests; books of what passes hold the picks at equal weight in overlapping slices, long only"
max_tier: C
falsified_if:
  - "no hand-written pattern beats a random stock of the same day: true if no test of R1, R2 and R3 passes"
  - "volume confirmation adds nothing: true if no volume test of R4 passes"
  - "price levels say nothing: true if none of break, rejection, bounce, leave_zone and air_above passes"
  - "the learned reader adds nothing to plain numbers: true if none of L1, L2, L3 beats L0 inside the false-discovery set"
  - "the textbook groups say nothing: true if none of the four group tests G passes"
  - "the engine reads the break of a range no better than plain numbers do: true if its Brier score is not better than that of E0 inside the geometry set. If it is better, that says nothing about later prices"
  - "forecasting the break does not pay: true if not both price tests of part E are inside the set"
  - "patterns cannot be seen coming: true if for no group the engine's formation forecast beats E0 inside the set"
  - "early does not beat waiting: true if for no group buying on the forecast beats buying on the completed signal inside the set"
---
# chart_patterns: does a chart, read by rules or by a network, say where the price goes next?

**Status.** Draft of 25 December 2026, not frozen. No outcome on real prices was computed for it; the noise check ran on made-up panels only.

**Question.** The owner's hypothesis, in his words (25 Dec): patterns may arise "aufgrund eines wechselnden Regimes" of sellers and buyers, and a given
pattern "breaks" one way with higher probability. And: "die engine muss ja predictive das muster erkennen, wenn es da ist, ist es ja schon zu spät. Es sollte
Wahrscheinlichkeiten ausrechnen wie hoch sich gewisse Muster aktuell bilden könnten" (the engine must recognise the pattern before it is complete; once it is
there it is too late; it should compute how likely certain patterns are forming right now). So four questions, in this order: do the textbook patterns, defined
exactly, beat a random stock (part R); does a network that sees the chart rank stocks better than plain numbers do (part L); can the exit of a range and the
forming of a pattern be forecast (part E); and does acting on that forecast beat waiting for the signal?

**Closest entries.** `path_shape` (twelve monthly points of the past year, S&P 500: rank correlation +0.004, t 0.3), `trend_restart` (close above the last swing
high on futures: 0.85 against 1.09 for the plain trend rule; a level drawn at random did as well), `qm_breakout` (pause and breakout, -0.33), `swing_sp500`,
`qm_episodic_pivot` (gap on volume, -0.21 at lag 1), `tech_momentum`, `orb_in_play` (first range of the day), `short_term_mix` (rank correlation 0.001).
**New here:** small and mid caps with their dead companies; a library of 37 named patterns; volume and candles as separate, tested conditions; half-hour bars; price levels and volume by price;
a network that sees the whole chart next to the hand-written rules on the same days; forecasts of the break and of the forming pattern.

**Prior.** The owner's reasoning: people quote around the current price and around prices traded before, and models in which random traders do just that produce
the same shapes; so the patterns are real. The counterpoint: that shows why the shapes are *seen*. A model without any knowledge of the future produces them too,
so their existence does not say that a shape tells the next move. That is the question here. The desk's record is against it: 98 finished tests, none passed the
bar, and the elaborate version has not beaten the simple one (`KNOWLEDGE_BASE.md`, lesson 5). Small stocks and short horizons are where the literature sees the most.
At least one test of R1 to R3 passes: 0.12. One of the four groups passes: 0.08. Volume confirmation adds: 0.08. A level rule passes: 0.10. A reader has a rank correlation above zero (described, no test): 0.35;
beats L0: 0.15; its top tenth pays after costs: 0.08. The engine beats E0 on the Brier score: 0.40 (curvature is enough for it); both price tests of part E: 0.05. Formation better
than E0 for some group: 0.50 (much of it is mechanical: a stock just under a level completes sooner). Early beats waiting for some group: 0.08.

## Project

A line of its own: technical, chart engine. **Stage 1** is this test: rules, learned readers, breakout engine, and records from which a local viewer can show how
the engine reads a chart. **Stage 2** starts only on the owner's word after stage 1's result: either a second version with one stated change (amendment A13) or one locked
read of one rule. Nothing goes to the site from stage 1 except its statistics.

## 1. Data, universe, period

*Universe, liquidity thirds, delisting returns, entry and outcome* are those of `x_rs_short_map`, by import. Open, high and low come from the same panel. All prices are on the
total-return level and only ratios inside a window are used. Volume is traded dollars over that level, so splits cannot fake a surge; it includes about 1% of trades
outside the session. High and low are widened to hold open and close. The panel, counted on 25 Dec: 1,361 series, 864 to 922 eligible stocks a day from 2017 to 2021 (1.13 million
stock-days), none without open, high, low, close or volume.

*Development:* signals from 3 January 2017, every outcome ends by 31 December 2021. *Locked and unopened:* from 3 January 2022; the loaders refuse a later end before a file is opened.

*Half-hours.* Cut from regular-session minute bars into 13 half-hours with high, low, close and volume; each session is scaled by that day's level over its traded close, so nothing
crosses the night. A session is covered with bars in 7 half-hours. L3 reads a stock with 8 of 10 covered sessions, the last one included. The archive is being
extended: on 25 Dec 377 of 1,361 series had a file (25% of the stock-days). The run waits for the finished archive; an amendment writes its version code and nothing else.

*No survivorship through missing half-hours.* A missing file must not become a sign that a company died. So L3, the engine, E0 and the curved E0 are fitted and read only on stock-days with enough half-hour bars,
and whatever they are compared with (the random stock of the same third, all range stocks, the completed signals) comes from the same stock-days. Before any outcome is read the run stores the share of eligible stock-days with half-hours, by
year, for series that end inside the panel and for series that live on. If in any year the ended ones are covered more than 10 points less, L3 and the engine are reported as "survivorship not excluded" and cannot pass:
their tests count with p = 1, so the families keep their size.

*Pre-training set.* The daily store holds S&P 500 members from 2005. Every stored bar has all five fields and none is out of order, but companies that disappeared are missing:

| | 2005 | 2008 | 2011 | 2014 | 2016 |
|---|---|---|---|---|---|
| member-days on the lists | 122,189 | 123,006 | 123,814 | 125,282 | 127,104 |
| with a complete bar | 69,839 (57%) | 80,272 (65%) | 88,297 (71%) | 96,322 (77%) | 103,692 (82%) |

So it is clean and not complete. It is used to pre-train and never to measure. The bias (survivors recover, so weakness looks good) can make the start of a network worse; it cannot flatter a
result, because every reading is on small and mid caps with their dead companies. The set of delisted names in the store is not used (its data sheet says so).

## 2. Part R: hand-written rules (73 tests)

A signal needs the bar of day t; the body of the pattern ends at t-1. Exact definitions with every threshold: the docstrings of `patterns.py`, `library.py` and `levels.py` and the config. One unit test per rule on a hand-made series.

| Rule | Definition in one line |
|---|---|
| base | range of the last 15, 20, 25, 30, 35 or 40 sessions among the narrowest fifth of the same range over the 126 sessions before; close above its highest high |
| flag | a pole of at least 15% and three usual moves in 10 sessions, then 5 to 15 sessions that give back at most half and do not slope up; close above their highest high |
| cup | cup with handle: rims within 5%, 30 to 120 sessions apart, 12% to 35% deep, round bottom in the middle, 20% advance before; handle of 5 to 15 sessions in the upper half; close above the handle |
| double_bottom | two smoothed lows within 3%, 10 to 50 sessions apart, after a fall of 10%, the high between them 8% above; close above that high |
| triangle | ascending triangle: two smoothed highs within 2%, the low after them at least 2% above the low between them; close above the highs |
| hammer | after a fall of 10%, at a 10-session low: lower shadow twice the body, almost no upper shadow, at least a usual range |
| engulfing | after the same fall: a rising body that covers the falling body of the day before |
| break | close above a resistance with volume above the 50-session mean |
| rejection | the high reaches a resistance, the close is back below it, the upper shadow is half of the range (expected sign: minus) |
| bounce | the low reaches a support, the close is above it, the day is a hammer or engulfing candle |
| leave_zone | the close leaves the busiest price zone of the last 20 sessions upward |
| air_above | the close enters a gap of at least three thin price buckets above that zone, with traded prices beyond it |
| round_surge, round_quiet | the traded close crosses a round price (0.50, 1, 5, 10, 50 ... the smallest step of at least 4% of the price) for the first time in five sessions, with and without a volume surge: the control family |

*Turning points:* closes smoothed with a Gaussian kernel (Lo, Mamaysky and Wang, from memory; bandwidth fixed at 1.5 sessions instead of chosen by cross-validation), local extrema of the smooth line, then the raw extreme within one session.
*Levels:* a price zone at most one median daily range wide, touched from the same side by at least three turning points in 60 sessions, with no close beyond it since the first touch.
*Volume by price:* volume of the half-hours of 20 sessions in buckets of half a median daily range. *Confirmed by volume:* mean volume of the five sessions before t at most 0.8 of the 50-session mean, volume of t at least 1.5 times it.
*Confirmed by the candle:* close in the top quarter of the day's range, and a range of 1.5 usual ones or a gap up that holds.
A rule is silent in a stock for 10 sessions after its signal. The silence comes first and the confirmation second: a signal without volume silences the rule for 10 sessions, also for a later signal with volume (R2 to R4). A group
has a silence of its own. Signals count on every session, not on every fifth: breakouts are rare.

**The library.** The owner (25 Dec): "Ich glaube es gibt auch noch mehr Muster als die von dir beschriebenen". Thirty more patterns are recognised, forecast by the engine and shown in the viewer. They are **not** tested one by one:
thirty more tests would dilute the family. They enter four group tests; a group fires when any member does.

| Group | Members tested one by one | Members from the library |
|---|---|---|
| continuation | flag, cup, ascending triangle | pennant, breakaway gap, high-volume up day after a quiet stretch |
| bullish reversal | double bottom, hammer, engulfing | inverse head and shoulders, triple bottom, rounding bottom, falling wedge, down channel broken upward, morning star, three white soldiers, selling climax |
| range | base (and "in a range" for the engine) | rectangle, symmetrical triangle, both broken upward |
| bearish | none | head and shoulders, double top, triple top, descending triangle, rising wedge, up channel broken downward, bear flag, evening star, shooting star, bearish engulfing, exhaustion gap, buying climax |
| none: they point nowhere | none | filled gap, doji, inside bar, outside bar, narrowest range of seven |

Eleven bearish patterns are the bullish rule read on the inverted chart (1/price). Rectangles, symmetrical triangles, wedges and channels lie between the two tightest straight lines over the highs and under the lows of 20 to 50 sessions,
with six touches. The thresholds were set by how often the patterns occur on made-up prices (at most a few a year and stock), never by what followed. A group speaks mostly for its frequent members; the result gives the count of each.

| Family | Tests | Count |
|---|---|---|
| R1 the pattern alone | 5 shapes and 2 candles, H = 5, 10, 21 | 21 |
| R2 confirmed by volume | 5 shapes, three horizons | 15 |
| R3 confirmed by volume and candle | 5 shapes, three horizons | 15 |
| R4 what the condition adds | all shapes together: confirmed minus not confirmed, volume and candle, three horizons | 6 |
| V price levels | break, rejection, bounce, leave_zone, air_above at H = 5, 10; two round-number rules at H = 5 | 12 |
| G pattern groups | continuation, bullish reversal, range: expected above zero; bearish: below zero, a warning and no short book; H = 10 | 4 |

*Reading.* Bought at the close of t+1. **e1**: return minus the mean of the eligible stocks of the same liquidity third. **e2**: minus the mean of the same fifth of own past-month return. A test's p-value is the larger of the two, so a passing pattern beats
a random stock and is not last month's return in disguise. Each p is itself the larger of a placebo p (2,000 runs; the event keeps its day and takes a random stock of its third; in R4 the marks are dealt again inside the month) and a bootstrap over blocks
of three months. One-sided in the textbook direction. Fewer than 100 events or 24 months: "too few events", p = 1, still counted.

*Passes:* inside the Benjamini-Hochberg set at 10% over the 73, and the same sign without its best year, in two of three liquidity thirds, and against stocks of the same volatility. *Shown beside,* because few large winners are acceptable: share above zero, share
of the gain from the best tenth of events, mean of the rest, mean after a full round trip.

## 3. Part L: learned readers (8 tests)

| Reader | Sees | Network |
|---|---|---|
| L0 | six plain numbers: returns over 5, 21, 60 sessions, volume ratio, volatility, distance to the 60-session high (ranks of the day) | ridge |
| L1 | pictures of the last 20 and 60 sessions: open tick, high-low bar, close tick, moving average, volume bars (recipe of Jiang, Kelly and Xiu, from memory); mean of the two ranks | two convolutional networks, 224,000 and 300,000 weights |
| L2 | open, high, low, close, volume of 60 sessions, scaled by the close of t and the usual volume | 1D convolutions, 577,000 |
| L3 | high, low, close, volume of the 130 half-hours of 10 sessions | 1D convolutions, 577,000 |
| L2, L3 with levels | the same, the distance of every bar to the nearest level, the volume-by-price profile | 580,000 |

*Target:* rank within the day of the return from the close of t+1 over H = 5 (headline), 10 and 21 sessions; one network answers all three. *Pre-training:* L1 and L2 start from networks trained on the S&P 500 set, one per seed; the version without it is shown beside with two
seeds. L3 has no such set. *Beside L0,* described: a small network on the same six numbers. If it does as well as a reader, the reader found curvature in the numbers and not a shape; the word "shape" is used only for a reader that also beats it (difference of the weekly correlations on the same stocks, shown with its interval).

*Walk-forward.* First test year 2019, the window grows, refit yearly (headline); quarterly for L2 with two seeds and for L0, described. An answer enters a fit only if its last price lies before the first test session: for returns a gap of H + 2 sessions, for the exit 21, for the move after it 31.
The last 15% of the training window, behind the same gap, choose the learning rate and stop the training. Five seeds, averaged. Test days: every fifth session.

*The neutral forecast.* On random prices with equal means the more volatile stock has the lower median return. A forecast that says no more than "calm stocks" then has a rank correlation above zero and earns nothing:
on made-up panels of 800 stocks without any effect L0 alone had p below 0.05 in 5 of 6. So every correlation test uses the neutral forecast: its rank within the day after the part explained by the ranks of own volatility and past-month return, their squares and
their product is taken out. This removes most of the bias and not all: on 40 panels of 900 stocks without any effect the neutral correlation itself still had p below 0.05 in 10% to 15% (mean t 0.2 to 0.6; raw 33% to 70%, mean t 1.3 to 2.1).
Its difference to the neutral L0 shows none that could be seen (mean t 0.1 to 0.2). **So "the neutral correlation is above zero" is no test:** it is shown, like the raw one, always with this bias stated.

*Tests,* for each of L1, L2, L3 (H = 5): top tenth by the forecast as it is, e1 after costs of the turnover, above zero; correlation of the neutral forecast above that of the neutral L0 on the same stocks. For L2 and L3 one more: with levels minus without, both neutral. The p-value is the larger of a Newey-West p
and a block-bootstrap p. *Shown:* H = 10, 21; the neutral and the raw correlations; correlation of the forecast with volatility and past-month return; results inside volatility fifths, by third and year; the share of the week's worst tenth among the picks.

## 4. Part E: the breakout engine (10 tests)

**In a range (verbatim from the code).** "A stock is in a range at the close of t if, for an N of 40, 30, 20, 15, 10 (the longest counts), the highest of its last N closes lies at most 2 median daily ranges (60 sessions to t, log) above the lowest."

**Exit (verbatim).** "The exit is the first close after t outside the band that was frozen at the close of t: UP above its top, DOWN below its bottom, NONE if there is none in 21 sessions. NaN where fewer than 21 sessions follow, even if an exit came earlier."
A stock that stops trading within the 21 sessions without having left its band has no answer: it is left out of the exit head's training and readings. The returns keep the delisting return.

One network, four heads, on all eligible stocks with half-hours: (1) up, down or none (for a stock in no range the band of its last 10 closes; read only on stocks in a range); (2) the move in the 5 and 10 sessions after the exit day, as a rank; (3) the target of part L; (4) **formation**: for each of
the seven patterns of R1, the thirty of the library and for "in a range", the probability that its signal comes within 10 (headline) and 21 sessions. A trunk for the days and one for the half-hours, joined into 128 numbers, five seeds.
*Inputs:* those of L2 and L3 with levels and profile; the place of every close in the band; and the balance of buyers and sellers from half-hours: volume of rising minus falling ones, place of the close in each bar's range, the same for the last hour; and the plain numbers of E0, so that the engine knows all that its baseline knows.
*Rare patterns:* the loss is cross entropy over the entropy of the base rate, started at the base rate. A rare pattern then weighs as much as a common one and the probabilities stay honest; re-weighting the cases would break the Brier score. A pattern with fewer than 300 positive stock-days in a training part is "not learnable" and reported so.
*E0:* ridge and logistic regression on the numbers of L0, the place in the range, its width and length, the return into it, the three balances and their change, and where the volume lies.
*Curved E0,* shown beside: boosted trees on exactly the same numbers. On made-up prices without any effect trees beat E0 on the exit in 6 of 6 panels: how a random price leaves a band is a curved function of its place, the band's width and the volatility.
So "better than E0" is no sight of the chart. Engine and curved E0 are therefore compared too, on the Brier scores and on every price reading (top tenth, against all range stocks, early against waiting): described, no test.

| Test | Reading |
|---|---|
| E1 (geometry) | the Brier score of "the exit is upward" is better than that of E0, stocks in a range |
| E2 | the top tenth by that probability, held 5 sessions: e1 after costs above zero |
| E3 | the same minus all range stocks, both after costs |
| F, four groups (geometry) | formation: Brier score better than E0, mean of the group's learnable patterns, each over its base-rate score |
| F, three groups | early minus on signal: the top tenth by P(a pattern of the group completes in 10 sessions) x P(exit upward), against buying the completed signal; both held 10 sessions from their own entry, both charged a full round trip; monthly pairs |

Groups: those of section 2 with all their members; "in a range" gives no buy signal. P(a pattern of the group completes) is put together as if the members were independent; only its order over the day's stocks is used. The bearish group has no early buying; *shown* for it: whether the
equal-weight universe does better without the top tenth by P(a bearish pattern forms). *Shown* too: the top tenth by the engine's probability minus E0's (a close just under the top of the band exits upward more often whatever the engine knows, and that place alone earns nothing), calibration, hit rates of the top and bottom tenth, 10 sessions held, forecasting against waiting for the exit, average precision, base rates.

**Families.** "The break read better than by E0" and the four "formation better than E0" are a family of their own, the geometry. On made-up panels without any effect both were already true, because the shape of a chart says how near it is to completion and to which edge the price is closer. Such near-certain findings would loosen the threshold for the others, and they say nothing about later prices.
Benjamini-Hochberg at 10% over the other 13 tests of parts L and E, and over these five. A reader passes with both of its tests, part E with its two price tests E2 and E3, a group with its two. **Count:** 73 (part R) + 8 (part L) + 10 (part E: 3 + 4 + 3) = **91 tests** in three families of 73, 13 and 5.

## 5. What the models saw (no verdicts)

For the best reader the average picture of its highest and lowest 1% of windows, and how often each hand-written pattern is among them. Twelve clusters of the engine's inner numbers with their average shape and what followed, with intervals: a description, formed on the same windows it describes.
*Explanation records:* for about 1,000 stock-days the bars, levels, range, patterns with their anchor points, all forecasts, the build-up of the formation probabilities over 20 sessions, the weight of each bar (gradient times input) and the nearest neighbours with their bars; what happened next in a separate
file. Store only, format in `EXPLAIN.md`. Gradient times input shows what moved the forecast, not why the price moved.

## 6. Costs and books

8 bp a side at the close (75th percentile of the measured small-stock spreads, `cost_check.md`), twice that in the lowest liquidity third (an assumption), double costs beside. What passes becomes a long-only book through the bench engine and is compared with the equal weight of the same liquidity thirds at the same exposure.
It *survives* if that difference after costs has an interval above zero.

## 7. Noise check and power, before the run

*Rules:* 60 made-up panels of 800 stocks without any effect. *Readers and engine:* 20 panels of 200 stocks with small networks. *Readings at real size:* 40 panels of 900 stocks without any effect, with learners that cost little in the place of the networks: L0, the small network,
boosted trees on L0's and on E0's numbers, the curved E0. A reading with a wrong null shows it only on many stocks: at 200 the raw correlation of L0 had p below 0.05 in 2 of 12 panels, at 800 in 5 of 6. Full-size networks on 900 stocks would take some hours a panel; the learners used know the plain numbers in which such a trap lies. The run starts only if in each of the three parts at most 15% of the panels have a finding (rules: a pass; readers and engine: any of the 13 tests on later prices inside the set; how often forming patterns are "foreseen" there is reported beside).
*Planted effects:* extra return after a tight base; a drift that follows the bulge of the last ten closes, which the plain numbers hold only in part; and the owner's hypothesis, a drift that follows the balance of buyers and sellers while a stock is in a range. Power goes into the result.

*First, smaller checks of 25 Dec (made-up data; the full check is still to be run):*

| Check | Result |
|---|---|
| rules, 20 panels without an effect (69 tests, before the groups) | no panel with a pass; 3.7% of the p-values below 0.05 |
| rules, extra return of 0.5% and 1% after a base, 4 panels each | base found in 2 and in 3 of 4 |
| readers and engine, 8 panels without an effect, small networks | 1 panel with a test on later prices inside the set (levels, L2) |
| readings at real size, 40 panels of 900 stocks without an effect (final code, part of the full check) | 5 panels (12.5%) with a test on later prices inside the set. Geometry tests: p below 0.05 in 48% (exit), 50% (continuation), 100% (reversal, range) of the panels; bearish not exercised by the cheap learners |
| the correlation tests alone, 40 such panels, share of p below 0.05 | raw correlation 33% to 70%; neutral 10% to 15%; neutral minus neutral L0 8% to 13%. That is why the neutral correlation left the family |
| planted bulge, 0.4% a week per standard deviation, 3 panels | L1, L2 and L3 have a correlation in all three; L2 beats L0 in two, L1 and L3 in none |
| planted balance in a range, 1% a week, 2 panels, small engine | the top tenth pays 1.2% to 1.6% after costs and beats waiting in both; **the Brier score is not better than that of E0 in either**, nor with the full-size engine on one of them |
| weekly rank correlation, or difference to L0, a reader needs for 80% power, one test alone at 5% | about 0.02 if the weekly figure varies by 0.10, between 0.01 and 0.02 if by 0.06 (the spread is assumed) |

The readers' figures in the table were made with all 20 tests of then in one family, with raw correlations and before the engine was given E0's numbers; the full check repeats them with the final code. What they warn of: E1 is hard. Which way a range breaks is mostly set by where the close sits in the band, which E0 knows. Its picks can pay although E1 fails, and E1 can hold although nothing pays; that is why E1 is no longer among the price tests.

## 8. What follows, fixed now

- Nothing passes, or nothing survives as a book: reported as such, the locked years stay closed.
- A reader qualifies only with both of its tests, better than L0 and the top tenth after costs; its own correlation, however high, qualifies nothing.
- A rule or a model passes and its book survives: **one** pre-registered strategy from it is proposed, with one read of the locked years. The owner decides.
- The thresholds of the patterns are not tuned on this result. A changed definition is a new version with its own id and count.

## 9. Limits

- Five years, three of them tested, one of them 2020. A falsifier that holds because nothing passed means "not shown at this sample size" where the power is low; the result says which.
- The rules "leaves the volume zone" and "thin air above" need half-hours for the volume by price but are compared with all stocks of the third. The coverage table says whether that matters.
- "A pattern" is what the config says. Someone who draws charts by hand may see others.
- Spreads of the lowest third are assumed. A breakout day may cost more than a usual day.
- The formation forecast is partly mechanical. That is why E0 knows the place in the range and the distance to the high, and why the paying test is separate.
- The exit probability of a stock that is in no range rests on a ten-session band.
- The seeds do not make the networks on this machine's graphics chip repeat to the last digit.

## 10. Trials

One entry of the line `technical`; 91 tests named. The learning rate (two values) is chosen inside the training window. Register: one row per test and book, purpose `dev`; a run that was stopped and goes on writes no row twice.

## 11. Run time (Apple M1 Max, measured on made-up data at the final sizes while other jobs ran)

| Network | Weights | Samples a second, training | One fit (117,000 samples an epoch, 4 epochs assumed) |
|---|---|---|---|
| L1, 20 sessions | 224,000 | 3,300 | 2.4 min |
| L1, 60 sessions | 300,000 | 1,300 | 6 min |
| L2 (with levels) | 577,000 (580,000) | 4,400 (4,200) | 1.8 min |
| L3 (with levels) | 577,000 (580,000) | 3,200 | 2.4 min |
| engine | 990,000 | 2,100 | 3.8 min |

| Part of the run | Projected |
|---|---|
| headline fits: 3 years x (5 seeds + 1 for the second learning rate) x 6 readers, and the engine | 6.1 h, the engine 1.1 of it |
| pre-training: 5 seeds x 4 networks, 5 epochs assumed | 1.8 h |
| beside: L1 and L2 without pre-training, 2 seeds | 1.5 h |
| beside: L2 refitted quarterly, 2 seeds | 1.1 h |
| part R, readings, explanation records, books | 0.5 h |
| the library's detectors, E0 on 38 patterns, the curved E0 (measured on 900 made-up stocks, scaled to 1,400) | 0.3 h |
| **total** | **about 11.3 h** |

That is above the cap of 8 hours and was accepted by the lead on 25 Dec; nothing is cut. The number of epochs is an assumption (early stopping decides; the cap is 12) and other jobs were running. Were it to come to about 8 hours, this would be cut, in this order, by amendment before the run: the quarterly refits of L2 (1.1 h), the 60-session picture
without pre-training (0.9 h), two of the five seeds of the 60-session picture (0.9 h). None of them touches a test but the last, which makes L1 a little noisier. Every finished fit is stored at once, so the run can also be split over two nights. The noise check is separate.

**Counted on the real data before the freeze (25 December 2026; signals only, no outcome was read).** Events that count
(eligible stock, development days, after the cool-down), 2017 to 2021: base 22,904; symmetrical triangle 10,764; rising wedge
10,536; falling wedge 5,398; rounding bottom 4,187; triangle 3,579; break 3,281; engulfing 3,147; rejection 2,541; channel up
2,280; descending triangle 2,237; rectangle 2,124; morning star 2,055; double bottom 1,958; breakaway gap 1,906; double top
1,776; air above 1,710; hammer 1,468; inverse head and shoulders 925; triple bottom 913; head and shoulders 847; triple top 785;
selling climax 720; bounce 671; buying climax 590; quiet surge 306; three soldiers 279; bear flag 238; flag 221; pennant 146;
**cup 91** (below the floor of 100: its tests count as p = 1); the directionless ones: narrowest range of seven 73,060, inside
bar 65,336, outside bar 59,235, doji 22,744, filled gap 9,884; controls: leaves the volume zone 36,968, round number quiet
31,839, with a surge 11,094. Groups: continuation 5,801, reversal 18,146, range 27,366, bearish 22,377. Half-hour bars exist
for 1,358 of 1,361 series and for every eligible stock-day counted. No threshold was changed after this count.

**Code.** `scripts/nl/tests_chart_patterns/`, `config/research/chart_patterns.yaml`.

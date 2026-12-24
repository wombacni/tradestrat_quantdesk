---
id: x_rs_onset_map
title: "Exploratory map: what happens after a stock starts to beat its sector and the market, and whether a relative line that keeps rising adds anything"
team: "lead (design by a test agent), on the owner's order of 24 Dec 2026"
published_evidence:
  - "Novy-Marx 2012, Is momentum really momentum?, JFE 103 (abstract read, https://econpapers.repec.org/RePEc:eee:jfinec:v:103:y:2012:i:3:p:429-453): AGAINST. Momentum comes mainly from months 12 to 7 before formation; recent strength pays less, above all in large liquid stocks"
  - "Goyal, Wahal 2015, Is momentum an echo?, JFQA 50 (abstract read, cambridge.org): the same pattern in the US, driven largely by reversal carried over from month 2; no robust sign of it in 37 other countries"
  - "Ardila, Forro, Sornette, The acceleration effect and Gamma factor in asset pricing, Physica A 569, 2021 (abstract read at ideas.repec.org; summary of the 2015 version at cxoadvisory.com): FOR acceleration, the last return minus the one before: beats momentum in about two thirds of the settings; 12% against 7% a year, long-short, US stocks 1963 to 2013, before costs"
  - "Chen, Yu 2013, Investor attention, visual price pattern, and momentum investing (only the summary at cxoadvisory.com read; the paper's link returned 404): FOR. Winners with a convex 12-month path; three-factor alpha 1.75% a month against 1.23%, long-short, 1962 to 2011, before costs"
  - "Moskowitz, Grinblatt 1999, Do industries explain momentum?, JF 54 (abstract read at econpapers.repec.org): industry momentum accounts for much of stock momentum, which speaks against requiring strength against the sector"
  - "Mansfield relative performance (https://stageanalysis.net/blog/4266/how-to-create-the-mansfield-relative-performance-indicator, read) and relative rotation graphs (https://chartschool.stockcharts.com, page rrg-relative-strength, read; its formula is not published): practitioner tools, no evidence of return"
role: alpha
universe: "S&P 500 members as of each signal day, one share class per company, a sector label, at least 380 closes in the last 385 sessions"
dataset: "data/store daily stocks and meta/sp500_membership.csv; ext/us_stocks_delisted for member intervals without a store series, joined by tests_ndx_leaders/stock_join.py with rules R1 and R2 of learned_weights_v2; sectors from ext/sec_fundamentals (ZipLime industry-classification and security-master); SPY from ext/etf_daily"
dev_start: 2005-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication: []
benchmark: SPY
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "none: an event study, no book is built"
max_tier: C
falsified_if:
  - "onset adds nothing to plain momentum: none of the 16 onset cells of block A has the verdict 'holds' against stocks of the same 12-1 momentum fifth"
  - "the rising line adds nothing to the onset or the level: none of the 18 rising-line contrasts of blocks D and E has the verdict 'holds'"
---
# x_rs_onset_map: exploratory map of relative-strength onsets

**Status.** Exploratory. It can earn no tier: the bench knows only B and C, so C is entered and means "none". It
reads data to 31 Dec 2018 and nothing later. The locked dates above are there because the bench asks for them and
because the later strategy `rs_onset` will use them; **no locked year and no replication set is opened here**, and
there is no locked or replication runner. No return had been computed when this was written.

**Question, in the owner's form.** "Stocks that beat their sector and the market for X went on to beat them for Y
more months before the relative line came back." State 1: the outperformance has begun (onset). State 2: it goes on
growing, that is, the *smoothed* relative line rises. Which smoothing window, from days to months, gives the most
reliable statement, how long do such episodes last, and does any of it say more than plain 12-month momentum?
(The owner corrected "gaining speed" to "went on increasing" on 24 Dec 2026. True acceleration stays as a variant.)

**Closest entries.** `sector_rel_resid_mom`, `sector_rel_high_leaders`, `ndx_leaders`, `tech_momentum`, `path_shape`,
`ath_trend`, `qm_breakout`, `risk_layer`. All tested the level of strength, the shape by a learned model, or absolute
breakouts. New: the date of the onset, the line's rise after it, both lines together, durations, exits on the line.

**Prior.** For: momentum is old and wide; two papers find more in accelerating winners, long-short, all stocks,
before costs. Against: recent strength is the weaker half of momentum in large US stocks; the desk's large-stock
momentum earned the market's return. My odds: a cell of block A "holds" against all members 0.35; against the same
momentum fifth 0.12; a rising-line contrast "holds" 0.15; sectors differ in duration by the test below 0.15.

## 1. Data, universe, sector

*Prices.* P = total-return close from `stock_join.joined_panel("sp500", end)` with second share classes dropped, then
R1 (a hole of at most two sessions in a delisted-set series takes the last level) and R2 (unrecorded splits), both
imported. SPY = adjusted close. Sessions = the store's SPY calendar.

*Eligible on t:* member on t; a close on t; at least 380 closes in the 385 sessions to t, after R1; a sector.

*Sector.* Company number (CIK) of a column on t: `cik_table` of `tests_reversal_lowturn/data.py`, applied to month
ends; between month ends the last month end's value; before the column's first value, that first value. Sector = the
`sector_code` of the CIK's latest classification span with `valid_from` on or before t; before its first span, the
first span's code. These are 11 sectors in use, built from the SIC code in each filing, not GICS.

*Coverage* (average of month ends; eligible names all have a sector):

| Year | Members | With a price | of which delisted set | Eligible | % of members | Sector dated by then |
|---|---|---|---|---|---|---|
| 2005 | 451 | 275 | 0 | 275 | 61 | 0 |
| 2006 | 448 | 290 | 0 | 287 | 64 | 0 |
| 2007 | 442 | 302 | 0 | 298 | 67 | 0 |
| 2008 | 438 | 316 | 0 | 313 | 71 | 0 |
| 2009 | 434 | 331 | 0 | 329 | 76 | 111 |
| 2010 | 432 | 342 | 0 | 342 | 79 | 301 |
| 2011 | 464 | 381 | 30 | 350 | 75 | 347 |
| 2012 | 467 | 395 | 32 | 375 | 80 | 371 |
| 2013 | 465 | 402 | 29 | 398 | 86 | 395 |
| 2014 | 468 | 412 | 31 | 408 | 87 | 405 |
| 2015 | 470 | 426 | 34 | 417 | 89 | 415 |
| 2016 | 473 | 447 | 38 | 440 | 93 | 440 |
| 2017 | 474 | 463 | 38 | 460 | 97 | 459 |
| 2018 | 487 | 486 | 50 | 474 | 97 | 472 |

From 2019 (counts only, for the strategy): 97 to 99% eligible, all but at most two with a sector. The member count is
of labels the store audit can place, less second share classes, so it is below 500.

*Sector labels, alternatives.* `meta/universe.csv` (iShares, GICS names) covers nearly all priced members before 2010
but only 88 to 92% in 2011 to 2018, because dead names have none, and it is today's label for every past date.
`config/member_names.yaml` has names only. The filing labels are therefore used. Before 2009 to 2010 they are the
company's first later label: hindsight, which I judge small. Against iShares they agree broadly; the visible
differences are payment, media and conglomerate companies. Average eligible names per sector: 4 (real estate) to 45
in 2005; 13 (telecom and media) to 78 in 2018.

*Why not sector funds.* The funds follow GICS, the labels do not, and two of the eleven funds started in 2015 and
2018. The sector return is the equal-weight mean of the other eligible members of the sector.

*Alpaca minute archive.* Read on 24 Dec 2026: 650 stocks with data (of about 1,060) and 300 funds, download running;
only 20 series have passed the quality step. 36 of the 39 membership intervals after 2015 that have no price here have
a series there. But it starts in January 2016, so with 380 closes a new name counts from July 2017 at the earliest,
when about 11 of 474 members are missing. **Not used in this map.** Its use is step 2: it can replace the doubtful
delisted set from mid 2017, as a robustness row, once the download and its checks are complete.

*Bias.* Until 2016 the missing members are companies that were later taken over or failed. A rule that buys strength
misses both the later collapses (flatters) and the takeover premiums (hurts). The net direction is not known; I
presume it flatters, most of all the tails and the winners' share. The comparison with other members on the same dates
removes only the part common to all. So every main table also shows 2011 to 2018 alone.

## 2. The lines

r = simple daily return, d^M = ln(1 + r_i) - ln(1 + r_SPY), d^S = ln(1 + r_i) - ln(1 + m_i), m_i = mean of r over the
other eligible stocks of i's sector that day (at least 3 others; otherwise d^S = 0 that day). The sector on day u is
the stock's sector on u; on days before the stock was eligible its peers are the members eligible on u.
**M and S are the running sums of d^M and d^S.** s_X(t) = sample standard deviation of d^X over the 252 sessions to t.
Z = (M + S)/2, with s_Z in the same way. No beta adjustment in the signal (the owner asks for plain outperformance);
section 5 shows a beta-adjusted reading.

## 3. Definitions

Frames L = 21, 63, 126, 252 sessions (1, 3, 6, 12 months). *State* of a line X on day t:

| Type | True when |
|---|---|
| C, average | mean of the last 5 values of X is above the mean of the last L values (the daily form of the Mansfield zero line) |
| H, new high | on at least one of the sessions t-4..t, X was the highest of its last L values, that day included |
| B, band | X(t) is above mean + 2 standard deviations (population) of its last L values |
| R, run | z = (X(t) - X(t-L)) / (s_X(t) sqrt(L)) is at least 1: "beat it over L days by more than one unit of its own noise" |

*Joint state* = the state is true for M and for S on t. *Leg M* or *leg S* = for that line alone.

**Onset (state 1, recently started).** The state is true on t and was false on every one of the G sessions before t.
G is the time the line has been quiet: 63 unless stated, 21 and 126 in block C. The next event of the same stock in the
same cell needs G false sessions again.

**Still increasing (state 2).** Judged 21 sessions after the onset day o, or at a month end for a stock whose level is
high. The condition must be true on **both** lines:

| Measure | True when | Windows w |
|---|---|---|
| AVG | mean of the last w values of X is higher than it was 5 sessions earlier | 10, 21, 63, 126 |
| EMA | exponential average, smoothing 2/(w + 1), started 379 sessions back, higher than 5 sessions earlier | 10, 21, 63, 126 |
| SLP | least-squares slope of X over its last w values is above zero | 10, 21, 63, 126 |
| GAP | mean of the last 5 values of X is above X on the onset day o: the gap has widened since | none |

Why three smoothers: the average weights all days alike and turns late, the exponential one weights recent days, the
slope uses every point and depends least on the two ends. If they disagree at the same window, the finding is noise.

**Acceleration (variant).** Slope now against slope before on X over 126 sessions, n = 63: RAW = [X(t) - X(t-n)] -
[X(t-n) - X(t-2n)]; QUAD = the coefficient on u^2 of the least-squares fit of X on 1, u, u^2 over the last 127 values.
Each is a weighted sum of past d, sum of w_j d(t-j), and is divided by s_X(t) sqrt(sum of w_j^2), so that it has mean 0
and standard deviation 1 on a driftless random line. Accelerating = the mean of the measure on M and on S is at least 1.

**Age of a state** (block G): sessions since the current spell of the joint state began; breaks of up to 5 false
sessions do not end a spell.

## 4. The cells (79 entry cells, 56 exit cells, 135 in all)

| Block | Cells | Count |
|---|---|---|
| A. Joint onset | 4 types x 4 frames, G = 63 | 16 |
| B. One leg only | 4 types x legs M, S; L = 126, G = 63 | 8 |
| C. How recent | 4 types x G = 21, 126; joint, L = 126 | 8 |
| D. Onset, then still increasing: joint R onset, G = 63, signal day t = o + 21 | L = 63: all such onsets (base); AVG, EMA, SLP x 4 windows; GAP; RAW; QUAD (16). L = 126: base; GAP (2) | 18 |
| E. High level and still increasing: month end, joint state R true at L = 126, whatever its age | SLP x 4 windows; RAW; QUAD | 6 |
| F. Level only | month end, joint state R true; 4 frames | 4 |
| G. Age | month end, joint state R true for 1-21, 22-63, 64-126, over 126 sessions; L = 63, 126 | 8 |
| H. Several frames | month end, joint state R true on exactly 0, 1, 2, 3, 4 of the frames | 5 |
| T. Threshold | joint R onset, G = 63, L = 63, 126, with the threshold on z at 0.5, 1.5, 2.0 instead of 1 (1.0 is in block A); the quiet time is judged with the same threshold | 6 |
| X. Exits | 4 entries x 14 exits (section 6) | 56 |

Month end = the last session of a month. Blocks A to C and T are checked on every session, D 21 sessions after each onset
(the stock must be eligible that day). Not counted, shown beside: the top fifth and the top tenth by 12-1 momentum,
P(t-21)/P(t-252) - 1, and the top fifth by P(t)/P(t-126) - 1, at month ends. Nothing else is run. A change after the
first return is a new, counted cell and is marked as such.

## 5. Forward readings and statistics

*Timing.* Signal on closes to t; the fill is the close of t+1 (the desk's lag 1). Horizons h = 21, 42, 63, 126, 189,
252 sessions from the fill. An event counts for h only if t+1+h is in the period used. A stock whose series ends in
the window is valued at its last close and earns SPY's return from then on; the same with -30% on the last close is
shown.

*Per event:* f^M = holding return of the stock minus SPY's; f^S = minus the compounded m_i; f^b = minus beta x SPY's
return, beta from daily returns over the 252 sessions to t.
**Against a random member:** e1 = f^M minus the mean of f^M over all stocks eligible on t.
**Against plain momentum:** e2 = f^M minus the mean over the other eligible stocks in the same fifth by 12-1 momentum on
t. e2 is the heart of the map. Every table prints f^M, f^S, f^b, the unconditional mean on the same dates, e1 and e2.

*Unit of evidence: the month.* For a cell, average e over the events of each calendar month of the signal day; the
estimate is the plain mean of these monthly means over months with an event. The pooled event mean is shown beside it.
Event counts are printed and never used for an interval.

*Interval and p-value.* Circular block bootstrap over the months in time order, 10,000 draws, seed 20261224, block
length h/21 + 1 months. Interval: 2.5 to 97.5 percentiles. Two-sided p: the share of draws whose distance from the
estimate is at least the estimate's distance from zero, plus one draw in numerator and denominator.

*Two halves, fixed now, two-year blocks.* **Search half:** 2005-06, 2009-10, 2013-14, 2017-18. **Held-back half:**
2007-08, 2011-12, 2015-16. In either half an event counts only if its whole window from t to t+1+h lies inside its own
block. Single odd and even years would share outcomes: a six-month window from September ends in the next year. Both
halves get a crisis or its aftermath. Pooled figures use 2005 to 2018 without the block rule.

*Tests, 476 in all.*

| Family | Tests |
|---|---|
| 1. e1 and e2, 79 cells, h = 63 and 126 | 316 |
| 2. Contrasts, e2, h = 126, months with both kinds: events that meet the condition minus events of the same base that do not. Rising line: D 14, E 4. Acceleration: D 2, E 2 | 22 |
| 3. Winner lift (section 8), 79 cells | 79 |
| 4. Exits: e1 over the holding time | 56 |
| 5. Durations: sectors, drift, persistence of cells (section 7), each on all development years | 3 |

Benjamini-Hochberg at 10% within each of families 1 to 4 on the search half; these 473 as one family are shown too.
Family 5 is read at 5% each. The other four horizons are drawn as a curve with intervals, get no p-value and carry no
claim.

*Verdict per test (families 1 to 4).* **Holds:** passes in the search half, and in the held-back half has the same sign
and a one-sided p of at most 0.10. **Hint:** passes in the search half, same sign in the held-back half. **Noise:** the
rest. For a falsifier or a claim that something adds, the sign must be positive. The page shows the search half, the
held-back half, 2005 to 2018 and 2011 to 2018 side by side.

*Guard against the method itself.* (a) 2,000 placebo runs (set by the lead before the freeze: with 200 the smallest p-value, 1 in 201, is too coarse for the correction over many tests; the calibration on made-up data showed the bootstrap too lenient, 10.2% of noise tests below 0.05 against the limit of 8%, so the placebo p-values of (b) apply): in every calendar year each stock's events are given to a
random stock of the same sector eligible in that year (an event on a day when it is not eligible is dropped), keeping
dates and clustering; the number of "holds" per run is reported beside the real number. (b) Made-up data with a
planted persistence must be found; pure noise must pass at the stated rate. If noise gives p below 0.05 in more than 8%
of the tests, p-values are taken from the placebo runs instead, and the text says so. (c) Look-ahead probe: changing all
prices after t must change no state, onset, measure or baseline membership on or before t.

*Payoff shape, for every entry cell at h = 126 and 252 and for every exit cell, on f^M and e1, with bootstrap
intervals:* hit rate (above zero), mean, median, mean of winning and of losing events, skewness, share of the total gain
that comes from the best 10% of events (not defined, and said so, if the total is not positive), and the mean without
the best 1% and the best 5% of events (rounded up to whole events). For these the event is the unit of the figure and
the month the unit of resampling. The same figures for the random member stand beside them: a skewed payoff is normal
for any stock.

## 6. When the relative line comes back: exits

Entries, fixed now: joint onset, G = 63, types R and H, L = 63 and 126. An exit is decided on the closes to u-1 and
filled at the close of u; the first decision is on the fill day's close. Line Z; unit q = s_Z(t) sqrt(21), fixed at entry.

| Exits | Rule |
|---|---|
| Average (4) | Z below its mean over 21, 50, 100, 200 sessions; armed once Z has been above it since the fill |
| Fall from the high (3) | Z is k q below its highest close since the fill, k = 1, 2, 3 |
| Time (4) | after 21, 63, 126, 252 sessions |
| Give-back (2) | once Z has gained 2q or more: exit when 1/3, or 1/2, of the largest gain is lost; before that, exit at 2q below the fill |
| Run over (1) | Z(t) - Z(t-L) is below zero, L of the entry |

Every trade ends after 252 sessions at the latest. An entry counts only if 252 sessions after its fill lie in the period
used, so that no exit rule gets the short trades only.

*Readings:* median and mean time to the exit; relative gain at the exit; e1 = that gain minus the mean of all stocks
eligible on t over exactly the same days; gain per 21 sessions held; the largest relative gain on the way; *share kept*
= sum of gains at the exit over the sum of the largest gains within 252 sessions; the relative return in the 63 sessions
after the exit (above zero: too early); and the paired difference to a time exit at the rule's own mean holding time in
the same half (rounded to sessions). The bootstrap block is 13 months. Break-even: gain per trade against 10 and 20 bp
a round trip.

*The owner's sentence* is filled in for each frame from blocks A and D and the exits: "After beating both for L
sessions, the stock beat the market by x% (interval) over the next 3 and 6 months, a random member by y%; if its
smoothed line still rose a month later, by z%; under exit k the line came back after a median of n months; w% of trades
won."

## 7. How long outperformance lasts

*Episode* = from the fill after an onset to the exit, for the 4 entries and the 10 exits that are not time exits,
followed up to 504 sessions. An episode still open at 504 sessions, at 31 Dec 2018 or at the end of its series is
censored. Tables from the Kaplan-Meier curve: median, quartiles, share lasting beyond 63, 126 and 252 sessions, with
month-block intervals (13 months), overall and per sector (sector on the onset day), with the number of episodes and of
onset months.
For comparison the same table for *every* stock at every month end (an episode started at random).

*The sectors themselves against the market.* Line K_g = running sum of ln(1 + mean return of the sector's eligible
members) - ln(1 + r_SPY); type R onsets, G = 63, L = 63 and 126, the same exits on K_g. Eleven sectors give few episodes: a
description with the count, no test.

*Three tests.* The duration used is D = the mean, over the exits "average 100" and "fall 2q", of min(time to exit, 252),
for joint R onsets, L = 63, whose 252 sessions lie before the end of the data.
1. **Do sectors differ, lastingly?** In each year take the sector means of D minus the year's mean. Statistic: the sum
   over sectors of n_g times the squared average of g's deviations, weighted by episodes. Null: within each year the
   sector names are shuffled as whole groups, 10,000 times, so clusters inside a sector and year stay together.
   "Sectors differ" = p of at most 0.05 **and** a positive rank correlation of the sector means between the search and
   the held-back half. Otherwise there are no per-sector parameters in `rs_onset`.
2. **Do durations drift?** Mean D of onsets in 2012 to 2017 minus 2005 to 2011, month-block interval and p. Beside it
   the median in rolling three-year windows, and whether the mean of the last three years forecast the next year's mean
   better than the mean of all years before (squared error, 2008 to 2017; ten points, a description).
3. **Do good cells stay good?** For each year Y = 2009 to 2017: rank correlation across the 79 entry cells between the
   mean e2 (h = 126) of events whose window ended by the end of Y-1 and the mean e2 of signals in Y. Statistic: the average of the nine.
   Null: the cells are correlated, so the test uses the 2,000 placebo runs, not a formula. **This decides how much
   adapting can help:** if past order does not carry over, choosing again adds only noise.

*How often would the parameters have to move?* (owner's addition of 24 Dec 2026; a reading, no test, no new cell.) The
map is recomputed at every cutoff from 31 Dec 2009 to 31 Dec 2018 at three frequencies: **yearly** (10 dates),
**quarterly** (37), **monthly** (109), the last session of the period each time; once on all data to the cutoff and
once on the last five years.
- *Embargo.* At a cutoff c only events whose whole outcome window has ended by c are used, whether or not they have
  already ended: signal at least h + 1 sessions before c for forward readings (127 for h = 126), and for exits and D at
  least 253. Using the episodes that happen to be over would keep the short ones. So the newest usable event is 6
  or 12 months old at any frequency: updating monthly brings in single months sooner, not fresher ones.
- *What is followed:* (a) for each smoothing window w, the mean contrast over the three smoothers (block D, L = 63), and
  the best w; (b) for each frame L, the mean e2 of the four types in block A, and the best L; (c) for k = 1, 2, 3, e1
  per 21 sessions held of the exit "fall from the high", mean of the 4 entries, and the best k; (d) the median of D; (e) for each R threshold 0.5, 1, 1.5, 2, the mean e2 of the
  joint R onsets at L = 63 and 126 (block T, with 1 from block A), and the best threshold. In (a), (b) and (e) h = 126.
  These are the settings a strategy would adapt; the quiet time G is not among them.
- *What is shown*, per frequency: how often the best value changes and how often it changes back at the next date; the
  mean absolute change of each estimate from one date to the next, divided by the estimate's own standard error at the
  earlier date (**movement ratio**, month-block bootstrap, 1,000 draws); beside it the same ratio with the standard error of
  the change itself, because neighbouring dates share most of their data; and the movement from the first to the last
  date in the same units. The ratios on made-up data with no drift stand beside them.
- *How it is read, fixed now.* A frequency has a case if its movement ratio is above 1, or if the changes of successive
  dates add up in one direction by more than on the made-up data (95th percentile). If a ratio is below 1 and the best
  value often changes back, updating at that frequency follows noise, and the page says so in these words.

## 8. Winner anatomy (owner's addition of 24 Dec 2026)

**Backward view.** Windows: the 14 calendar years 2005 to 2018, from the last session D0 of the year before to the last
session D1. Universe: stocks eligible on D0 with a close on D1. **Winner = the best 5% (rounded up) by return minus
SPY over the window.** About 14 to 24 a year, about 260 in all.
For each winner: peak Tp = day of the highest M in D0..D1; start Ts = day of the lowest M from D0-126 to Tp; gain =
M(Tp) - M(Ts); half-way Th = the first day after Ts with M at least M(Ts) + gain/2. Reported:
- the median and quartile path of M and S from 252 sessions before Ts to 252 after it (cut at 31 Dec 2018), in units
  of the stock's own noise, beside the same path for the other eligible stocks, with their own Ts found in the same
  way;
- per onset cell (blocks A to D and T), the first event from Ts to Tp: sessions after Ts, sessions before Th, and the share
  of the run still ahead at the fill, (M(Tp) - M(fill)) / gain; per AVG, EMA, SLP window, RAW and QUAD, the same for the
  first day on which the condition is true, and the share of the days from Ts to Tp on which it is true: does a smoothed
  line really rise all the way, at which window, and was that special to the winners;
- **recall** = share of winners with an event from Ts to Th; the same share for the other stocks beside it.

Ts, Th and Tp are known only afterwards, and every big winner outperformed at some point. This part describes; it is
not evidence that the pattern can be used.

**Forward view, always printed beside it.** At each month end t from January 2005 to December 2017: Y = the stock is
among the best 5% (rounded up) of the stocks eligible on t by f^M over 252 sessions from the fill; F = the cell had an
event in the 21 sessions to t (blocks E to H: the state on t). **Precision** = share of F stocks with Y; the
unconditional share is 5% by construction; **recall** = share of Y stocks with F; **lift** = precision divided by the
unconditional share. Family 3 tests precision minus the unconditional share: monthly values, months with F, blocks of 13
months, the two halves as above. The same inside the momentum fifths is shown.

**Cost of this section:** no new rule cell, one definition (5%, calendar years), 79 tests, all counted above.

**The winners of the last 12 months are not looked at here.** They lie in the locked years. Named now for `rs_onset`,
as the reading `locked_winners_held` of its single locked read: for the winners (same 5% definition) of each calendar
year 2019 to 2025 and of the 252 sessions to 11 Dec 2026, how many the frozen rule held, from what date, and what share
of their run (Ts to Tp) it captured, against plain 12-1 momentum with the same number of names. Descriptive, not a
falsifier.

## 9. The map as a function, and the adaptive strategy it serves

`build_map(data, cutoff)` returns every table from data up to the cutoff only. An event enters a reading only if its
window has ended by the cutoff; durations are censored there. The map of this page is `build_map(data, 2018-12-31)`. Tests: (i)
changing or deleting everything after the cutoff changes nothing; (ii) for three cutoffs the result from the full panel
equals the result from a panel loaded to that cutoff. One exception, stated: sector labels before a company's first
filing span are later knowledge at cutoffs before 2010.

**Fixed now for `rs_onset`, to be written out in its own pre-registration:**
- *The adaptive form.* The smoothing window, frame, R threshold and exit are chosen again from `build_map` at each update date, by a
  written procedure, with the embargo of section 7. **Update frequency is a registered dimension: yearly, quarterly,
  monthly,** each a row with its own turnover and cost at 5 and 10 bp. An update changes the rule for new entries; an open
  position keeps the exit it was bought with, so that updating does not itself cause trades.
- *Headline: the average of the three frequencies* (one third of the money each). Reason: the locked years cannot
  tell three nearly equal books apart, so picking one would be a guess, and the average is the desk's habit for a grid.
  The drift reading above is reported next to it and may say which frequency to run live; it does not change the
  headline. *Registered comparison:* the fixed form from this map, with the falsifier "the adaptive headline is not better
  than the fixed form after cost" (paired interval).
- *Estimation window:* the last five years if test 2 of section 7 finds drift (p at most 0.05), otherwise all data to
  the date. One of the two, not both.
- *Further rows:* onset alone (does the rising line add anything), with acceleration, and per-sector parameters only if
  test 1 of section 7 passes.
- *What the procedure must guard against.* Few events early: a cell needs at least 100 events in at least 36 months,
  otherwise the pooled estimate stands. Choosing noise: each cell's estimate is pulled towards the average of its block
  by its own uncertainty, weight = v / (v + se^2), v = the variance between cells beyond their errors, zero if there is
  none. Lucky cells: a cell is scored by the mean of itself and its neighbours in frame, window or threshold. Restless switching:
  the choice changes only if the new one leads by more than one standard error of the difference. The first choice
  needs five years of data. The same guards hold at every frequency.
- *Different from `learned_weights`.* Those tests refitted the weights of five price measures into a ranking of all
  members each year. The first could not leave the equal-weight mix (rank correlation 0.985); the second, pulled
  towards zero weights, reversed published signs and found no ranking power. Here no sign is learned: strength is always
  bought. Only a frame, a window, a threshold and an exit move, on a short list, pulled towards the pooled rule and not
  towards nothing, and "no change" is the default. The risk is the same, and test 3 of section 7 measures it first.

## 10. How the map is read

- *Onset adds:* a block A cell "holds" on e2. If only e1 holds, it is momentum by another name. Block C: is quiet-before
  worth more with G = 126 than with 21; block G: do young spells do better than old ones.
- *Threshold:* does e2 rise or fall steadily from 0.5 to 2.0 at both frames; a single good value between two poor ones is
  noise.
- *Still increasing adds:* a rising-line contrast "holds". A window is called reliable only if at least two of the three
  smoothers and a neighbouring window have the same sign. Acceleration is read apart, on its 4 contrasts.
- *Sector adds:* A against B at L = 126, difference with interval, no verdict.
- *Low hit rate, big winners:* the mean of e1 without the best 5% of events stays above zero, or the text says that
  the result hangs on them, with their number.
- The strategy takes plateaus (neighbouring frames and types that agree), never the best cell. If both falsifiers are
  met, the page says that relative-strength onset adds nothing measurable to momentum in these stocks, and the lead
  decides whether step 2 is worth its one locked read.
- All 135 cells and 476 tests count in the deflated Sharpe of `rs_onset`, whatever they show.

**Power.** Assumed, not measured: a 63-session relative return spreads by about 14 points per stock, 15 events a month,
some common movement. The monthly mean then spreads by about 4 points; the search half has about 84 usable months,
some 25 independent ones. Detectable at 80% power: about 2 points in three months before the correction for many tests,
about 3 after it. I expect the true effect to be nearer 1 point. So "noise" will often mean "cannot be decided", and the
text must say so. The held-back half has about 63 usable months at 63 sessions and 36 at 252: exits and winner lift
are weakly tested there. Eleven sectors over 13 years can show only large differences in duration.

## 11. Replication sets for `rs_onset`, not opened here

| Set | What it can test | What has been read |
|---|---|---|
| `ext/french` 49 industries, daily, 1927 to 1999 | market leg only (industry against market), and how long industries outperform; complete history | `slope_rank` (ranking); monthly by `path_shape`, `same_month_stocks`, `season_sectors`; no onset or duration rule |
| `ext/osap` value-weighted deciles IntMom (months 12 to 7) against Mom6m, to 2025 | the claim "recent is weaker" on all US stocks with the dead ones; not the rule itself | no pre-registration names either signal; one review pass read 176 signals together for 2005 to 2021 |
| `ext/intl_stocks`, five countries, 2008 to 2026 | the market leg; the files hold **no sector field** | read by several other rules; survivors only, so it can falsify and not confirm |

I found no unused set that holds single stocks with sectors and dead names. The first row is reported as a replication
but does **not** count for criterion 6 (lead's ruling of 24 Dec 2026: other rules of the desk have read the set).
`rs_onset` is capped at Tier B; its judge is the forward paper test.

## 12. Data granularity

*Decided on* daily closes to t and membership on t. *Filled* at the close of t+1, by a close order placed by 15:50 New
York time; decided and filled in different sessions, so no intraday price is needed. The store holds daily closes for the
whole period. Coarser than ideal: exits are seen on closes only, so a fall within a day is not (small, either way);
equal-weight sector returns assume daily resetting, which lifts them slightly by price bounce (makes S a little too low,
against the rule); membership counts from the effective day, not the announcement.

**Data warnings.** Delisted set: doubtful origin, no delisting returns, splits missing before 28 March 2014, survivors
only before 16 Jan 2018. Sector labels: a third-party build of SEC data. Only statistics may be published, no price
series. Costs are not charged in the map, apart from the break-even lines. The Nasdaq-100 is left out: its membership
starts in 2007, when 52 of 82 members have a price, and most of its names are in the S&P 500.

**Trials.** 135 cells, 476 tests, one run. A rerun after a bug is marked in the register.

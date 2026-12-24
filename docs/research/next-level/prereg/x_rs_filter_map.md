---
id: x_rs_filter_map
title: "Exploratory map 2: what separates the later winners from the rest, by single filters, intraday patterns and learned models"
team: "lead (design by a test agent), on the owner's orders of 24 Dec 2026; parent x_rs_onset_map (amendment A13)"
published_evidence:
  - "Lee, Swaminathan 2000, Price momentum and trading volume, JF 55 (abstract read, econpapers.repec.org): high past turnover, lower later returns; volume predicts size and persistence of momentum"
  - "Gervais, Kaniel, Mingelgrin 2001, The high-volume return premium, JF 56 (search summary read): unusually high volume over a day or week, higher return over the next month"
  - "Da, Gurun, Warachka 2014, Frog in the pan, RFS (secondary summaries only; alphaarchitect.com refused access): momentum after many small moves lasts, after few large ones it does not. AGAINST: the desk's own note idea_b15 cites a 2006 to 2025 test with the opposite sign"
  - "Bali, Cakici, Whitelaw 2011, Maxing out (search summary read; nber.org refused access): a high maximum daily return forecasts low returns; it accounts for the low return of high own volatility"
  - "Chan, Jegadeesh, Lakonishok 1996, Momentum strategies, JF 51 (abstract read, ideas.repec.org): past return and past earnings surprise each predict drift. AGAINST: the desk's earn_reaction, no drift from 2019"
  - "Novy-Marx 2015, Fundamentally, momentum is fundamental momentum, NBER 20984 (abstract read, ideas.repec.org): earnings momentum explains price momentum. Novy-Marx 2012 (abstract read for the parent): months 12 to 7 carry momentum"
  - "Jegadeesh, Livnat 2006, Revenue surprises and stock returns (search summary read): drift after large revenue surprises"
  - "George, Hwang 2004, The 52-week high, JF 59 (search summary read): nearness to the 52-week high explains much of momentum. AGAINST: sector_rel_high_leaders and ath_trend of the desk"
  - "Moskowitz, Grinblatt 1999, JF 54 (abstract read for the parent): industry momentum accounts for much of stock momentum"
  - "Cooper, Gutierrez, Hameed 2004, Market states and momentum (secondary summaries read): momentum pays after rising markets, not after falling ones"
  - "Hong, Lim, Stein 2000, Bad news travels slowly (abstract read, ideas.repec.org): beyond the very smallest stocks momentum falls steeply with size"
  - "Lakonishok, Lee 2001, Are insider trades informative?, RFS 14 (abstract read, ideas.repec.org): only purchases inform, and mainly in small firms"
  - "Chen, Hong, Stein 2002, Breadth of ownership (abstract of NBER 8151 read, ideas.repec.org): stocks losing holders trail those gaining holders by 6.4% over 12 months"
  - "Lou, Polk, Skouras 2019, A tug of war, JFE (search summary of the abstract read): momentum profits are earned overnight"
  - "Bogousslavsky 2021, JFE 141, and Heston, Korajczyk, Sadka 2010, JF 65 (abstracts read, repec.org): the end of the day differs from the rest; half-hour return and volume patterns repeat for weeks"
  - "Gu, Kelly, Xiu 2020, Empirical asset pricing via machine learning, RFS 33 (search summary read; figures from the desk's note learned_models.md): trees and networks lead through interactions; momentum, liquidity, volatility matter most. AGAINST in the same note: on the long side, value weighted, the network's top tenth has a Sharpe of 0.81 against 0.79 for a three-signal linear model"
  - "Avramov, Cheng, Metzker 2023, Machine learning vs. economic restrictions (search summary read): AGAINST. The gains sit in stocks that are hard to arbitrage"
role: alpha
universe: "S&P 500 members as of each signal day; the filters use those that meet a base event of x_rs_onset_map, the learned models all eligible members at month ends"
dataset: "data/store daily stocks and meta/sp500_membership.csv; ext/us_stocks_delisted (join, R1, R2 as in x_rs_onset_map); SPY from ext/etf_daily; ext/sec_fundamentals; ext/sec_insider_trading; ext/sec_13f; ext/alpaca_minutes from 2016"
dev_start: 2005-01-03
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication: []
benchmark: SPY
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "none: an event study and a forecasting study, no book is built"
max_tier: C
falsified_if:
  - "no filter separates: none of the daily filters has the verdict 'holds', in the direction of its reason, on e2 or on winner precision"
  - "the hints of the first map were chance: neither of the two tests of block 0 has a positive sign and a p-value of at most 0.05"
  - "no learnable pattern beyond momentum: none of the 16 comparisons of a model with the momentum-only baseline (family 5) has the verdict 'holds'"
---
# x_rs_filter_map: which onsets become winners

**Status.** Exploratory, no tier (C is the lowest the bench accepts). No
return was computed for this plan; the counts below come from states, dates and fields only.

**Question.** The first map found the pattern in 74% of the later winners, but 5.0% of the stocks that show it become
winners against 5.1% of all. So: **which information known on the signal day separates the later winners from the rest?** First
among the stocks that show the pattern (filters), then among all members, with models that may find quite different signals.

**Change of the line's periods, made before this line read any price after 2018.** The first plan ended development on 31 Dec
2018 and locked 2019 on. From now on development runs to 31 Dec 2021, and 3 Jan 2022 to 11 Dec 2026 is locked and stays
unopened. Reason: 2019 to 2021 are unread by this line (for this plan its states were counted there, no outcome), the minute
archive starts in 2016, and five locked years remain. Other rules of the desk have read all these years: not blind. The reading
`locked_winners_held` named in the first plan moves with it: winners of the calendar years 2022 to 2025 and of the 252 sessions
to 11 Dec 2026.

**Prior.** 0.15 that a daily filter "holds" in the direction of its reason; 0.25 that at least one hint of block 0 is
confirmed; 0.05 that a filter lifts the winner precision by half without raising the share of losers; 0.10 that a model beats
the momentum-only baseline with a "holds"; 0.05 that the sequence model finds something the listed features lack.

**Order of the run.** `--stage confirm` (block 0), then `--stage run` (sections 3 to 6), then `--stage learn` (section 7). Each stage
refuses to start without the stored result of the one before. No plan text changes in between.

## 1. What is taken over from the first map

Universe, eligibility, sector labels, relative lines M and S, noise s, state R (threshold 1), onset, fill at the next close,
f^M, e1 (against all members eligible that day), e2 (against the same 12-1 momentum fifth): exactly as in sections 1 to 3
and 5 of `x_rs_onset_map.md`, same code.

**Base events, fixed.** (i) joint R onset, L = 63, G = 63. (ii) joint R onset, L = 126, G = 63. (iii) month end, joint state R
true at L = 126. L in a filter is the L of its base.

| Year | Eligible | (i) | (ii) | (iii) | | Year | Eligible | (i) | (ii) | (iii) |
|---|---|---|---|---|---|---|---|---|---|---|
| 2005 | 274 | 225 | 123 | 339 | | 2014 | 407 | 360 | 206 | 426 |
| 2006 | 286 | 239 | 143 | 300 | | 2015 | 419 | 354 | 232 | 642 |
| 2007 | 298 | 235 | 152 | 377 | | 2016 | 439 | 373 | 229 | 488 |
| 2008 | 312 | 292 | 169 | 405 | | 2017 | 458 | 381 | 231 | 539 |
| 2009 | 328 | 202 | 118 | 196 | | 2018 | 472 | 408 | 230 | 614 |
| 2010 | 341 | 259 | 177 | 311 | | 2019 | 485 | 445 | 252 | 566 |
| 2011 | 349 | 327 | 171 | 410 | | 2020 | 490 | 399 | 205 | 316 |
| 2012 | 374 | 310 | 201 | 388 | | 2021 | 490 | 343 | 209 | 340 |
| 2013 | 399 | 326 | 202 | 463 | | All | | 5,478 | 3,250 | 7,120 |

(December 2021 is not in the counts of (iii): the counting run did not take the last day of its data as a month end.)

## 2. Block 0: the two hints, on 2019 to 2021 only, before anything else

Signals from 2 Jan 2019 whose 126-session window ends by 31 Dec 2021, definitions of the first map unchanged:
1. contrast `D_63_SLP_10`: 21 sessions after a 3-month onset, 10-day slope of both lines above zero against the other onsets, e2;
2. `F_126`: month-end joint state R at L = 126, e2.

Two tests, two-sided, each at 5%, no correction, p-values from 2,000 placebo runs as in the first map (events given to random
stocks of the sector), sign from zero. *Confirmed:* positive and p at most 0.05. *Contradicted:* negative and p at most 0.05.
*Open:* the rest. The stage computes these two numbers with their intervals and nothing else from those years, writes
`block0.json` and stops.

**Power, stated now.** About 30 signal months. From the intervals of the first map I expect standard errors near 1.5 and 1.0
points. The effects seen there (1.6; and 0.5 for the whole period, 1.3 from 2011) would then be confirmed in about 2 of 10
and 1 to 3 of 10 cases. "Open" is the likely outcome and is no evidence against a hint.

## 3. The daily filters (17 filters x 3 bases = 51 cells)

Every filter is a yes/no split of the base events, from data known at the close of t. *Median split:* "yes" lies on the
stated side of the median of the same measure over events of the **same base** with signals in the 756 sessions before t
(t excluded, at least 100 events, else the event is left out of that filter; ties count as "no"). DV = traded dollar volume of a
day, as in `learned_weights_v2`. Filings count from the first session after their acceptance day in New York.

| Filter | "Yes" = the side the reason favours | Split | Coverage of base events |
|---|---|---|---|
| VOLUME | mean DV of the 21 sessions to t over the mean of the 252 to t is high | median | 100%, 2005 on |
| UPVOL | share of the DV of the last 63 sessions that fell on days with a positive return is high | median | 100% |
| SMOOTH | the 5 largest daily moves of line M in the last L sessions, as a share of its L-day gain, are small | median | 100% |
| POSDAYS | share of the last L days on which M rose is high | median | 100% |
| OWNVOL | residual standard deviation of the stock on SPY, 252 days, is low | median | 100% |
| MAXDAY | largest daily return of the last 21 sessions is low | median | 100% |
| EARN | a results filing (8-K item 2.02) with its reaction day in the last 21 sessions | yes/no | 97 to 100% have filings; 28 to 55% "yes" |
| EARNSIZE | reaction z of the latest results day in the last 63 sessions at least 1; z = (return - beta x SPY) / residual deviation, both from sessions -127 to -2, as in `earn_reaction` | fixed at 1; events without a results day in 63 sessions left out | 91 to 98% |
| HIGH52 | close over the highest close of 252 sessions is high | median | 100% |
| ALLHIGH | a new highest close in the data (from 2000, at least 1,260 closes) in the last 21 sessions | yes/no | 96% |
| SECTOR | slope of the sector's own line over SPY, 63 sessions, above zero (mean of the sector's eligible members, the stock left out) | sign | 100% |
| MARKET | SPY above its mean of 200 sessions | sign | 100%, but one value a day |
| SMALL | median DV of 63 sessions below the median of all members eligible on t | that day's median | 100% |
| OLDMOM | return from t-252 to t-126 minus SPY's is high | median | 100% |
| SALES | sales growth on the year of the latest quarter filed is above that of the quarter before | sign | from 2011: 85 to 100% |
| INSIDER | an officer or director bought in the open market (code P, USD 10,000 to 1bn, price above 0), filed in the last 182 days | yes/no | from July 2006; 14 to 45% "yes" |
| BREADTH | change in the number of 13F managers against the quarter before, above the median change of that day's eligible members | that day's median | from 2014: 99 to 100% |

*Details.* The coverage figures are yearly ranges over the three bases, counted with calendar days (31 days for 21 sessions, 92 for
63). SALES: `fundamentals_wide`, rows of kind quarter, revenue above 0, the value last filed by t for each period end; year-ago
quarter = period end 353 to 377 days earlier; latest period at most 200 days old. Fourth quarters often exist only as full years, so
the latest quarter can be the third. BREADTH: `sec_13f` features, latest report period whose end lies at least 46 days before t, last
row known by t; the same for the period before. EARN: the share with a results day in 63 sessions is 91 to 98%, so the 63-day form
splits nothing and 21 days is used. All-time highs use total-return levels.

*Left out, with the reason.* Market value: filed share counts start in 2009 and miss companies with several share classes, so
dollar volume stands in. The 28 named managers of the 13F set: picked today, hindsight. Insider sales: no evidence. Analyst
revisions, short interest, option data: not in the store. The published frog-in-the-pan measure itself: SMOOTH and POSDAYS
carry its two halves on the relative line. A rising 10-day line as a filter: it is block 0.

## 4. Readings per filter

For events with "yes" minus events with "no", within the same base:
- **e2** at h = 126 and 252 sessions;
- **winner precision:** share of events among the best 5% (rounded up) of all members eligible on t by f^M over 252 sessions.
  Beside it the share among the **worst** 5%: volatile stocks fill both ends. A filter "separates winners" only if its precision
  test holds **and** the best share minus the worst share is also higher for "yes" in both halves; otherwise it only picks volatility;
- shown without a test: e1, f^M, lift and recall, and the payoff shape of both sides (hit rate, mean, median, skewness, share of
  the gain from the best 10%, mean without the best 5%) with intervals, also for 2011 to 2021 alone.

Monthly unit as in the first map: per calendar month mean of "yes" minus mean of "no", averaged over months with both. MARKET
hardly varies inside a month: there it is the mean of the monthly means of "yes" minus that of "no".

**Pairs.** Only filters that "hold" on their own in the direction of their reason, within one base, at most 10 pairs, those with
the smallest sum of search-half p-values first. "Yes" = both true, "no" = all other base events; the same three tests.
Because the parts were picked on the same data, a pair can be at most a "hint".

## 5. Statistics

*Halves, two-year blocks as before.* **Search:** 2005-06, 2009-10, 2013-14, 2017-18. **Held-back:** 2007-08, 2011-12, 2015-16,
2019-21. The last block has three years: 2021 alone cannot hold a 252-session window, and this way every year this line has not
read sits in the held-back half. An event counts only if its window ends inside its own block. Base events: search 2,400 /
1,430 / 3,188, held-back 3,078 / 1,820 / 3,932. SALES, INSIDER and BREADTH start later and have fewer months; a series under 12
months in a half cannot pass.

| Family | Cells | Tests |
|---|---|---|
| 0. Block 0, 5% each | counted in the first map | 2 |
| 1. e2 contrasts, h = 126 and 252 | 51 | 102 |
| 2. Winner precision, the same cells | - | 51 |
| 3. Intraday, e2 at 126 and precision (section 6) | 15 | 30 |
| 4. Pairs, 3 tests each | at most 10 | at most 30 |
| 5. Learned models against momentum only (section 7) | 10 | 16 |
| 6. Models without one feature family (section 7) | 20 | 20 |
| **Sum** | **at most 106** | **at most 251** |

The line then stands at 241 cells and 727 tests at most; all count in the deflated Sharpe of any later strategy. The learned block
fits 42 model settings (22 of the grid, 20 without a family), counted as well.

*p-values of families 1, 2 and 4:* from 2,000 placebo runs, two-sided around the runs' mean. In a run the filter answer is taken from
another stock and the base events and returns stay: in each calendar year every stock with a base event gets a partner among the
other stocks with an event of that base (random permutation), and each event takes the answer of the partner's event nearest in
time. SECTOR: whole sectors are permuted within the year. MARKET: the daily state series is shifted in a circle by a random 252
sessions or more. Family 3 in the same way. Families 5 and 6: section 7. *Intervals:* month-block bootstrap as before, shown with the
note that they were too narrow on made-up data.

*Verdicts, families 1, 2 and 4.* Benjamini-Hochberg at 10% within each family on the search half. **Holds:** passes, and in the held-back
half the same sign and a one-sided p of at most 0.10. **Hint:** passes, same sign. **Noise:** the rest. **The sign is that of the estimate
itself, from zero**, not from the placebo mean (this corrects the first map's code). A filter that holds *against* its reason is
reported as such and enters neither pairs nor a rule.

*Checks before real data are read.* Made-up panels, now with a common factor that moves recent winners together: noise must give p
below 0.05 in at most 8% of the tests, and a planted filter must be found. If noise exceeds 8%, the run does not start and the lead
rules. Look-ahead probe: changing prices, volumes, filings and bars after t changes no event, answer, threshold, feature or baseline
up to t. `build(data, cutoff)` equals the build from data loaded to that cutoff.

**Power.** From the first map's intervals: a contrast in e2 over 126 sessions has a standard error of about 0.7 to 1.2 points on
the full period and about 1.4 times that in one half. A filter is likely to pass only from about 4 points in six months. Precision: a rise
from 5% to about 9% is needed.

## 6. Intraday block, signals July 2016 to December 2021

Minute bars of `ext/alpaca_minutes` (raw one-minute bars of the whole tape, split-adjusted by the loader), regular session. Coverage:
signals from July 2016 (the lead's ruling: the earliest month the bars support). Then at least 60 of the last 63 sessions, and 80 of
the last 84, have bars for 2,127 of 2,134 (i), 1,240 of 1,242 (ii) and 2,589 of 2,594 (iii) base events. July 2016 to June 2017 adds 334 /
230 / 448 of them. All splits are medians as in section 3, over earlier events that have bars, from 60 events on instead of 100; the
events of April to June 2016 (96 / 59 / 130 with bars) serve only for these medians.

| Filter | "Yes" | Reason |
|---|---|---|
| NIGHT | share of line M's L-day gain earned from close to open, against SPY, is high | momentum is earned overnight |
| LAST30 | mean return from 15:30 to the official close minus SPY's, 21 sessions, is high | large buyers finish late in the day (judgement) |
| TRENDDAY | sum of squared open-to-close returns over the sum of squared 5-minute returns, 63 sessions, is high (moves run in one direction instead of back and forth) | steady demand (judgement) |
| OPENVOL | first half hour's share of the day's volume, 21 sessions, over the same of the 63 sessions before, is high | news and private investors trade early (judgement) |
| CLOSEVOL | last half hour's share, measured in the same way, is high | institutions trade late (judgement) |

Half days are left out of LAST30, OPENVOL and CLOSEVOL. The closing auction alone is not measured: on the tape its print shares the
16:00 bar with trades after the close.

*No halves here:* the search half would be 2017 and 2018 alone, about 18 usable months at 126 sessions and 12 at 252. The 30 tests run on the whole block with
Benjamini-Hochberg at 10%; the best verdict is **"to confirm"**, and such a filter enters neither pairs nor a rule.
**Power:** 60 usable months at 126 sessions and 53 at 252, some 10 and 5 independent ones. Standard errors near 1.2 to 2.0 points: only
gaps of about 3 to 5.5 points in six months can show. Finding nothing says little.

*Execution reading* (no test, 6 numbers with intervals): for the base events with bars, the price at the close of t+1 against
(a) the first regular trade of t+1 and (b) the volume-weighted price of 09:30 to 09:59 of t+1, each minus SPY over the same span, in
basis points. Above zero: waiting for the close costs. Real spreads at the open are not in the data.

*Data reading: the owner's standing rule "retest on better data", first use.* Daily closes from the archive (last regular bar; splits
from its event list, cash dividends from its corporate actions) replace every series of the doubtful delisted set from July 2017 (54
columns, which carry 143 / 76 / 136 base events; all 54 are in the archive) and add the members with no price here: 12 intervals end
after 1 July 2017 (BCR, BHGE, CSRA, GGP, LVLT, MNK, MON, RAI, SNI, SPLS, TWX, WFM), all in the archive. With 380 closes needed from
January 2016 they count from about July 2017 and the last leaves in August 2018, so few events are expected. Reported: events added
and lost, e1 and e2 of the three bases, and every contrast that holds, before and after. Spin-offs without a known size are listed and
the series cut there.

## 7. Learned models: discovery and explanation, not a trading rule

**Sample.** Every eligible member at every month end from January 2005, about 80,000 rows, not only base events. Nothing in this
section is limited to the owner's pattern.

**Two targets.** (a) *Winner:* among the best 5% by f^M over 252 sessions (section 4). (b) *Return:* e2 over 126 sessions, trained on its
rank within the month.

**Features: 51, fixed here, none added after the first fit.** Each is ranked within the month to -1..1; the two market features are
standardised on their own past. Missing = 0, plus four yes/no inputs for a missing earnings day, sales, insider or 13F value.

| Family | Features | Number |
|---|---|---|
| A. Momentum, reversal | return minus SPY over 5, 21, 63, 126, 252 sessions; 12-1; t-252 to t-126 | 7 |
| B. Relative lines, level | z of M and of S over 21, 63, 126, 252; age of the joint state R at 63 and 126; sessions since the last 3-month onset (at most 252) | 11 |
| C. Relative lines, rise | slope of M and of S over 10, 21, 63, 126 in noise units; RAW and QUAD | 10 |
| D. Path | SMOOTH and POSDAYS over 63 and 126, for every stock (SMOOTH here: 5 largest moves over the sum of absolute moves, so that it exists without a gain) | 4 |
| E. Volatility | OWNVOL; 21-day over 252-day volatility; MAXDAY; beta | 4 |
| F. Volume, size | VOLUME; UPVOL; median DV | 3 |
| G. Highs | HIGH52; sessions since the highest close in the data (at most 252) | 2 |
| H. Earnings | sessions since the last results day (at most 63); EARNSIZE's z | 2 |
| I. Sector, market | sector line: 63-day slope and z over 126; SPY over its 200-day mean; SPY's 63-day volatility | 4 |
| J. Filings | sales growth; its change; number of insider buys in 182 days; change in 13F managers | 4 |

Minute-bar features are left out: they start in 2016, too late for training.

**Five models, in this order, each for both targets (10 cells).**

| Model | Form | Settings tried | Seeds |
|---|---|---|---|
| 0. Baseline | logistic (a), linear (b), on 12-1 momentum only | 1 | - |
| 1. Linear | ridge-penalised logistic and linear, all features | squared-weight penalty 0.01, 0.1 or 1 beside the mean loss per row | - |
| 2. Trees | histogram gradient boosting, learning rate 0.05, at least 200 rows a leaf | 4 or 16 leaves; 100 or 300 rounds | - |
| 3. Small net | two layers of 32 and 16, ReLU, dropout 0.2, Adam 0.001, batches of 1,024, 30 passes | weight decay 0.0001 or 0.01 | mean of 5 |
| 4. Sequence net | input 252 days x 3 (daily steps of M and of S over their noise; log of DV over its 252-day median, cut at 5 in size); three 1-D convolutions of 16 channels, width 5, step 2, ReLU; mean over time; one layer of 16; Adam 0.001, batches of 1,024, 20 passes, weight decay 0.001. Sees no listed feature | 1 | mean of 3 |

Loss: log loss for (a), squared error for (b). Settings are judged by the precision of the top 5% (a) and the mean monthly rank correlation (b)
on the inner validation years.

**Walk-forward.** Test years 2011 to 2020 for (a) and 2011 to June 2021 for (b): the last signals whose windows end in 2021. For a test
year the training rows are all month ends from January 2005 whose outcome window **ended before the first session of that year**, so
training stops 12 (a) or 6 (b) months earlier. Settings: chosen on the last two years of the training rows, with a fit on the rows
whose windows ended before those two years; then refitted on all training rows. Test-year scores of the settings not chosen are
not looked at. No feature uses a value from the future; ranks are within the month.

**Readings on the test years.** Per month: rank correlation of the score with the outcome (f^M over 252, or e2 over 126); the top 5% of
scores: precision, lift, share in the worst 5%, e2 over 126 and 252. Month-block intervals, and all of it minus the baseline (paired).
Also for test years from 2016 alone, because before that a learner sees mostly survivors and may learn to buy deep falls.

*Family 5, 16 tests:* models 1 to 4 minus the baseline: (a) precision of the top 5%, (a) rank correlation, (b) e2 over 126 of the top 5%,
(b) rank correlation. The unit is the **test year**: exact sign-flip test on the 10 (a) or 11 (b) yearly differences, one-sided.
Benjamini-Hochberg at 10%. **Holds:** passes and the mean difference is above zero in both 2011-15 and from 2016. Windows of neighbouring
years overlap, so these p-values are somewhat too small; the shuffled runs show by how much.
*Floor:* the same fits on shuffled targets (each year every stock gets the outcomes of a random partner): 50 runs for models 1 and 2, 10
for model 3 and 5 for model 4 with one seed, settings as chosen on the real data.

**Explanation, the product of this block.**
- *Family 6, 20 tests:* model 2 is fitted again without each of the ten families, for both targets, settings as chosen for the full model.
  Fixed now, whatever model is best. A family **matters** only if leaving it out lowers the precision of the top 5% (a) or the e2 of the top
  5% (b): same sign-flip test, Benjamini-Hochberg at 10%, and a month-block interval above zero.
- Shown, no test: importance on the test years by shuffling a family among the stocks of a month (20 times), for models 1 to 3; its rank
  correlation between test years (stable or not); the average score along the ten most important features (partial dependence) with
  the range over years.
- *Sequence net:* rank correlation of its score with the outcome after taking out the scores of models 1 to 3 by month. If its interval lies
  above zero, the shape is shown: average input paths of its top 5% and bottom 5%, beside the average path of all.

**What is different from the failed tests.** `learned_weights` could not leave the equal-weight mix (rank correlation 0.985).
`learned_weights_v2`, free to choose, reversed three of five published signs and ranked nothing from 2019 (-0.005). `path_shape` read
the monthly path of one year and beat momentum neither at home (+0.005, -0.032 to 0.042) nor abroad. All three forecast the average
ranking over one or three months from a few price measures with linear models. Here the target is the tail and six to twelve months,
which is the owner's question; there are other kinds of information (volume, earnings, filings, sector); trees and nets can use
combinations; and the result is an explanation, not a book. Not different: the same large stocks, the missing dead names before 2016,
about ten test years. That is why the prior is 0.10. The test years are also not unseen for the design: the first map read them to 2018.

**Power.** The top 5% holds about 21 stocks a month. From the first map's precision intervals I expect a standard error near 1 point, so a
precision of about 8% against 5% (lift 1.6) could be seen, not less.

**If family 5 has no "holds":** the verdict is "no learnable pattern beyond momentum in this data". What could change it: smaller companies and
more names, with the dead ones; not a larger net.

**Software and time.** The desk's environment (Python 3.12) has numpy, scipy, pandas and statsmodels, and since 24 Dec 2026, with the owner's yes,
`scikit-learn` 1.10.0 (model 2) and `torch` 2.16.0 (models 3 and 4). All five models run.
Estimates by calculation, to be measured on made-up data (Apple M1 Max, two processes, under 4 GB): block 0 five minutes; sections 3 to 5
one to two hours; section 6 one hour, most of it reading bars; section 7 one to two hours for models 0 to 3 with the fits without a family,
two to five hours for model 4, two to four hours for the shuffled runs. CPU with fixed seeds, so that it can be repeated.

## 8. What the map must end with

1. Block 0: confirmed, contradicted or open.
2. Does any filter or pair lift e2 or the winner precision with a "holds"? Named with its number, or a plain no.
3. Does any model find more than momentum, and which feature families carry it, or a plain no.
4. If 2 is yes, the rebuilt rule for a later pre-registration: base event plus the filters that hold in the direction of their reason,
   long only, a wide exit (the first map: a fall of 2 to 3 units from the high, or giving back half). Update frequencies and the fixed
   form as ruled for `rs_onset`. If only 3 is yes, the families that matter become the filters of a new, separately frozen rule; a model score
   itself is not a rule. No such rule is run here.
5. If all are no: with this information the concept adds nothing measurable on large US stocks, and a new attempt needs smaller companies
   with their dead names.

If falsifiers 1 and 3 are met and block 0 is not confirmed, the advice to the owner is against a locked read.

## 9. Data to come

The lead is having a point-in-time universe of US small and mid caps with their dead names built from 2016 (index-fund holdings plus
daily bars), and the German mid caps. Sections 2 to 7 are therefore written as functions of a panel (prices, members, sectors, volume, a
market series) in which filings, earnings dates and minute bars may be missing. On a new universe they run **unchanged**, as own registered
rows, under the owner's standing rule on better data. A universe from 2016 is too short for the walk-forward of section 7 by itself; how
it is used (tested with models trained here, or pooled) is fixed in writing before it is read.

## 10. Data granularity and warnings

*Decided on* daily closes and volumes, filings by acceptance time, and in section 6 minute bars to 16:00 of t. *Filled* at the close of
t+1 by a close order placed by 15:50 New York time. The store holds this for all years used; minute bars only from 2016. Nothing depends
on an intraday path except the readings of section 6.

- Members missing before 2016 (39% in 2005): as in the first map, probably flattering, most for the winners' share.
- Volume of the delisted set and of the store comes from two vendors; every volume measure compares a stock with itself except SMALL and
  the median DV.
- **Three real moves are taken back out of rule R2** (lead's ruling of 24 Dec 2026, before the freeze). R2 took them for unrecorded splits of
  delisted-set series and rescaled the price, which hid them: MRO on 9 March 2020 (raw close 6.83 to 3.63 in the set and 3.59 in
  Alpaca's minute bars; its daily bar says 4.08; 110 million shares), WPX on the same day (6.50 to 3.52), CHK on 13 March 2020 (0.1531 to 0.3000 on 259 million shares). Alpaca's raw bars show the same moves
  and its corporate actions no split. This map undoes the rescaling after the imported R2 (`config/research/rs_filter.yaml`, `r2`); the counts of section 1 do not
  change. The first map is not affected: its data end in 2018. Earlier tests that applied R2 to 2020 may have treated these days as
  splits; the lead records that as an open point. General guard: every R2 rescaling from 1 January 2016 on is listed beside Alpaca's raw closes of
  the two days, and any other case that Alpaca shows as a real move is exempted before the freeze. The run stops if one is left.
- Sales, insider and 13F data are third-party builds of SEC filings, not checked against originals. The insider set may be partial
  after June 2026 (not used here). 13F covers large managers and long US shares only.
- Statistics only may be published; no price, volume or bar series of a single stock, no scores by stock.

**Trials.** One run of each stage. At most 106 new cells, 251 tests, 42 model settings. A rerun after a bug is marked in the register.

## 11. Notes for whoever builds it

**Where.** Code `scripts/nl/tests_x_rs_filter_map/`, constants `config/research/rs_filter.yaml`, results
`docs/research/next-level/results/x_rs_filter_map/`, everything with single stocks (scores, events, placebo runs)
`data/store/nl_results/x_rs_filter_map/`. Create the results folder only together with its knowledge-base entry:
`tests/test_knowledge_base.py` fails on a result folder without one.

**Import from `scripts/nl/tests_x_rs_onset_map/`, do not copy.** `core.Features` (lines, states, `onset`, `joint`, `age`, `condition`, `fifth`),
`core.cells` (block 0: `D_63_SLP_10`, `D_63_base`, `F_126`), `outcomes.Outcomes` and `Line`, `stats` (month means, bootstrap,
Benjamini-Hochberg, verdicts, payoff), `data.fetch` and `from_panel`, `build.placebo_events` (block 0), `run_map.probe` as the pattern for
the look-ahead probe, `fake.panel` for made-up data (add the winners' factor and a planted filter). Its `config/research/rs_onset.yaml` stops at
2018 and has the old halves: `build.Periods` and `last_year` read it, so pass the new periods in and leave that file and the first map's
results untouched. Its `run_map.by_placebo` takes signs from the placebo mean: write a new one with signs from zero.

**Where each input lives.**

| Input | Source |
|---|---|
| DV, close as traded | `tests_learned_weights_v2.data.fetch`, extra `dollar_volume` (already corrected for later splits) |
| Company number per stock and day | `tests_reversal_lowturn.data.cik_table` with `ticker_spans`, filled forward between month ends, the first value before it |
| Results days | `tests_reversal_lowturn.data.events_table(end)`: columns `cik`, `available` = reaction day |
| Reaction z | rule in `prereg/earn_reaction.md`, "Signal" |
| Sales | `ext/sec_fundamentals/raw/ZipLime__company-fundamentals/data/fundamentals_wide/**`: `cik, period_end, period_kind, accepted_at, revenue` |
| Insider buys | `ext/sec_insider_trading/clean/open_market_trades.parquet`: `issuer_cik, knowledge_date, transaction_code, is_officer, is_director, price, transaction_value`; drop rows with a later revision only from that revision's date on |
| 13F | `ext/sec_13f/clean/features.parquet`: `issuer_cik, knowledge_date, period_of_report, n_managers`; 26% of rows have no company number (not matched) |
| Minute bars | `quantdesk.minute_store.read_bars(label, source="alpaca")`; per-day first and last bar and volume in `ext/alpaca_minutes/checks/daily.parquet`; label = the stock's membership label or store file name found in the archive |
| Dividends, splits for the data reading | `ext/alpaca_minutes/corporate_actions.parquet`, `events.parquet` |

**Lessons of the first build.** Real data only through `bench.guard.dev_panel` after the freeze; made-up data before. One process with
the full study needs up to 3.6 GB, so free it and hand the placebo workers a slim copy (`run_map.slim`, 0.9 GB each). 2,000 placebo runs of
473 tests took 28 minutes on two processes. Set `OMP_NUM_THREADS` and `VECLIB_MAXIMUM_THREADS` to 1. Read minute bars once per stock and store
the few daily values needed (first and last price, 15:30 price, squared 5-minute returns, first and last half hour volume, 09:30 to 09:59 average
price) in the private folder. One registry row per cell (`bench.registry.record_many`); model settings and fits without a family are rows too.

**Tests to write before the freeze run.** Filter values against slow direct versions; thresholds use only earlier events; look-ahead probe
over all inputs; cutoff equality; placebo partners keep the share of "yes"; noise and planted filter; embargo (no training window reaches the
test year); a planted combination that trees find and the baseline does not; shuffled targets give nothing; the whole run on made-up data.

**The lead's rulings of 24 Dec 2026, after the owner's go.** Both packages are installed and all five models run. The held-back block 2019 to 2021 has
three years. The best intraday verdict is "to confirm". The intraday block starts in July 2016.

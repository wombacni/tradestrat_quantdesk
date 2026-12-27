---
id: crypto_models
title: "Crypto, part two: learned models and a search for signals nobody named, on coins from four hours to one week, fitted again every month"
team: "lead (rulings by the lead, design by a design agent), on the owner's orders of 25 Dec 2026; line: crypto; shared base: crypto_map"
published_evidence:
  - "No paper was opened for this plan. Entries come from notes of the desk, which say how each source was read, or are own results"
  - "A replication of the picture network on 662 coins, dead ones included (project page, not reviewed, note 12): FOR. Sharpe ratio 1.09 before and 0.71 after 50 bp a side, 20-day holding, 2021 to mid-2026; most of it from selling short"
  - "Anastasopoulos and others 2025 (text, note 12): FOR signed volume as an input. Daily order flow predicted coin returns in 2020 to 2022"
  - "Cakici and others 2024 (abstract, note 12): AGAINST complexity. Gains sit in small coins and complex models add little"
  - "Wang, Pang 2026 (abstract, note 12): AGAINST. A published learned trend factor for coins fell from a Sharpe ratio of 2.08 to 0.01 once its errors were fixed"
  - "Shen, Xiu 2025 (text, note 12): FOR ridge. With many weak signals ridge beats no forecast, lasso does not"
  - "Own results: x_rs_short_models (US small caps: ridge ahead of trees and three networks, no top tenth paid), x_rs_filter_map, path_shape, learned_weights_v2, chart_patterns"
role: alpha
universe: "as crypto_map: spot coins above the floor, point in time, dead ones included; features of a coin's perpetual where it has one"
dataset: "ext/crypto_archive [crypto_archive@4284c263]; USDT in USD from ext/crypto (Kraken daily)"
dev_start: 2020-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "a ridge regression on the same table of features (M0), which is a candidate itself this time; for every book the other coins of the same size classes; for the discovery part zero, after a false-discovery control, on years the search did not use"
factors: []
headline: walk_forward
grid: {}
costs: {bps: 10, borrow_bps: 0, financing_spread: 0.025}
cash: zero
sizing: "coins enter in the best fifth by forecast and leave when they fall out of the best two fifths; equal weights, long only, no leverage, no short side"
ppy: 365
max_tier: C
falsified_if:
  - "there is something to learn: not shown if no model, ridge included, has a neutral spread above zero inside the false-discovery set"
  - "a learned model adds something to ridge: not shown if none of M1, M2, M3 beats M0 inside the set; a difference counts only if the same model's own neutral spread is inside the set and the difference is above zero before costs (ruling N9)"
  - "the ranking pays: not shown if no model's long-only book beats its size classes after 10 bp and the half-spread inside the set"
  - "raw bars with true signed volume hold more than the table: not shown if M2 minus M0 does not pass at any horizon; a pass counts only under the two conditions of ruling N9"
  - "fitting again every month helps: not shown if neither monthly minus yearly nor quarterly minus yearly passes"
  - "the engine finds signals of its own: not shown if no feature of the library and no cluster of the network passes in 2023 and 2024"
---
# crypto_models: do learned models rank coins, and can they find signals nobody named?

**Status.** Written on 25 December 2026, with the lead's rulings up to the freeze (last section); hash and time of the freeze stand in `frozen.csv`. No outcome was computed on real prices. Exploratory line, no tier. Data, eligibility, size classes, fills, costs, order
forms, ends, funding and readings (e1, eb, e2) are **sections 1 to 4 of `crypto_map`, by import**. This text says only what is added.

**Question.** (1) Does a model that sees everything at once rank coins over the next 4 hours, 24 hours or 7 days, better than a ridge regression, and
is anything left after costs? (2) Which signals does a machine find in a wide library, and in the raw bars, that hold up in years it did not search?
(3) Does fitting again every month help?

**Order and purity.** Runs after `crypto_map`, whatever that finds. **All three plans are frozen before the first run of the first,** so nothing here
can follow from the map's result. Taken from the map: the tables, cost figures and made-up panels. Not taken: which cells did well. The report may
name them.

**Closest entries.** `x_rs_short_models` (no model beat ridge, no top tenth paid; ridge, the best, was "the yardstick, not a candidate"),
`chart_patterns`, `path_shape`. **New:** coins, true signed volume, positioning, 1,096 test days instead of 150 test weeks, ridge as a candidate,
tests on mean returns, a search with its own unseen years.

**Prior.** Something to learn (any neutral spread): 0.45. A learned model beats ridge: 0.12. A book pays at 10 bp: 0.12. One model does both and adds
something to plain rules: 0.07. Monthly beats yearly: 0.12 (it did not on stocks; coins change faster). A discovered feature holds in 2023 and 2024:
0.35, and pays: 0.06. A cluster holds: 0.10.

**Not blind.** The map will have read these years. Of the literature above two studies cover 2021 to 2026.

## 1. Sample and target

*Decisions:* every 4 hours from 00:00 UTC, every eligible spot coin; January 2020 to December 2024, about 1 million rows if 100 coins clear the floor
(a guess; counted first). *Horizons:* H = **4 hours, 24 hours, 7 days**. Fill: open of the hourly bar that starts one hour after the decision, for all
three. (The models decide on hourly bars, so one full hour passes. The map's long level waits a day; that fill is shown beside for 7 days.) The
24-hour and 7-day books decide at 00:00 UTC; for 7 days in seven daily slices. *Target of the fits:* return from fill to fill + H minus the mean of
the size class, over the coin's own volatility for that time (30 days), cut at plus and minus 3. The cut costs power on rare large winners and cannot
fake a pass: **every test is on uncut mean returns.**

## 2. The table of features, all known at the decision

| Group | Features | Count |
|---|---|---|
| Returns | own return over 1 h, 4 h, 24 h, 3 d, 7 d, 14 d, 28 d, 56 d; return minus beta times the market over 24 h, 7 d, 28 d | 11 |
| Volatility | of 24 h, 7 d, 30 d; 24 h over 30 d; highest daily return of 28 d | 5 |
| Trading | dollar volume of 1 h and of 24 h over their usual; log of the median daily dollar volume; trades of 24 h over usual; dollars per trade over usual; illiquidity | 6 |
| Balance | imbalance of 1 h, 4 h, 24 h, 7 d, 28 d; that of 24 h minus that of 7 d; imbalance rank minus return rank for 24 h and 7 d; imbalance in the first 5 minutes of each quarter-hour over 24 h | 9 |
| Place | place of the close between low and high of 24 h, 7 d, 28 d; distance to the highest close of 90 d; distance to the nearest volume node above and below | 6 |
| Positioning | funding of 24 h and 7 d; change of open interest over 24 h and 7 d; all-account ratio; top-trader ratio; taker ratio of the perpetual minus imbalance of spot, 24 h; perpetual over spot price | 8 |
| Market, same for all coins | market return of 24 h, 7 d, 28 d; Bitcoin above its 50-day mean; breadth; 3-day funding of the market | 6 |
| Coin and clock | size class (3 marks); log of the days since its first bar; beta; hour block; weekend | 7 |

58 columns, plus three marks for missing groups: 61 inputs. Coin columns become ranks of the moment from -1 to 1. A missing value is 0 with a mark for its group (no perpetual, no positioning data,
too short a history). Bitcoin's columns made of volume count as missing in its zero-fee months.

*States from the perpetual.* The spot coin is traded, and its own market gives the signal. These states come from the coin's perpetual, all known at the
time (the exception of the map, section 4): the eight columns of the group Positioning; the 3-day funding of the market; the channels funding and change
of open interest of M2; in the library measures 16 to 20 (funding, open interest, all-account ratio, perpetual minus spot imbalance, perpetual over spot).

*Scaling.* Market columns are scaled by their own past year. Ridge cannot use them in a comparison between coins; trees and networks can.

## 3. Models

| Model | Form | Chosen inside the training window |
|---|---|---|
| **M0** ridge | the 58 columns, one fit per horizon | penalty 0.001, 0.01, 0.1, 1, 10 |
| **M1** trees | gradient boosting, rate 0.05, at most 400 rounds, one fit per horizon | 8 or 31 leaves; at least 500 or 2,000 rows a leaf; rounds |
| **M2** network on raw bars | two trunks of residual 1D convolutions (`SeriesNet` of `chart_patterns`, width 96, 6 blocks): the last 168 hourly and the last 120 daily bars. Channels: log return, high, low and close against the last close in units of own volatility, dollar volume over usual, **share bought by takers**, trades over usual, funding, change of open interest. Joined with the 58 columns into 128 numbers, three outputs, one for each horizon. About 1 million weights | passes, at most 12; rate 0.0003 or 0.001 |
| **M3** mix | the mean of the ranks of M0, M1 and M2, equal parts, never fitted | nothing |

*Beside, outside the family:* MF, a fully connected network on the 61 inputs (4 layers of 1,024, 3.2 million weights), fitted once a year. It is in no
test and not in M3.

Loss: squared error. Networks: the mean of 5 seeds. An epoch sees every fifth decision, the next the following ones. No other larger network, no attention
between coins, no ready-made time-series model: tried or read about this week, with reasons in note 12.

## 4. Walk-forward

- *Window:* grows from January 2020. Test months **January 2022 to December 2024**: one falling year, one recovery, one rise.
- *Headline: fitted again every month* on everything known by then. Ridge and trees in full. M2 in full every January; in the other months it goes on
  from its weights: one pass over the new rows and three times as many old ones, at 0.3 of the rate. The choices of section 3 are made each January.
- *Beside:* quarterly (in full, M2 with 2 seeds) and yearly.
- *Gap:* the last outcome a fit may see ends at least 24 hours before its first test decision.
- *Choices* on the last fifth of the training days behind the same gap, then a fit on all of it (as `x_rs_short_models`).
- *Leak tests:* every value after a moment is changed (bars, funding, open interest, eligibility, classes); no feature and no forecast up to it may
  move, for all models and schedules. A fit without the gap must fail the test.

## 5. The model tests (35)

*Neutral spread:* the forecast's rank after a regression of the moment on the ranks of own volatility, its square, and beta; mean eb of the top minus
the bottom fifth, before costs. This is a test of means, so the trap of calm coins with a higher median does not open; the regression keeps the model
from living on beta. *Book:* the rule in the front matter, mean e1 and mean eb after 10 bp and the half-spread on what is really traded;
**the larger of the two p-values counts**, in tests 2, 3 and 4.

| Test | Models | Horizons | Count |
|---|---|---|---|
| 1. neutral spread above zero | M0, M1, M2, M3 | 4 h, 24 h, 7 d | 12 |
| 2. book after costs above zero | M0, M1, M2, M3 | 3 | 12 |
| 3. book after costs better than M0's, paired | M1, M2, M3 | 3 | 9 |
| 4. fitted monthly minus yearly, and quarterly minus yearly: book after costs per day held, mean of the four models and of 24 h and 7 d; the same seeds of M2 on both sides; unit month | all | | 2 |

One-sided. Unit: week for 4 h and 24 h (blocks of 4), month for 7 d (blocks of 3). p: the larger of the block bootstrap (10,000 draws) and Newey-West
(lags: 4 weeks, 3 months; degrees of freedom: the number of blocks less one). Equal forecasts are put in a random order. Benjamini-Hochberg at 10% over the 35. If the noise check of section 7 shows a bias, a margin is set by the rule stated there, before the freeze.

A model **passes at a horizon** with tests 1 and 2 (and 3, if it is not ridge) and with the map's points 2, 3 and 5: without its best year, in two of
three size classes and against coins of the same volatility class (asked of tests 1 and 2), and alpha t of at least 2 beyond holding, trend, reversal and momentum.

## 6. The discovery part: signals nobody named

*Search years:* January 2020 to December 2022. *Judging years:* January 2023 to December 2024. No outcome that ends after 2022 enters the search.

**A. Library.** 20 measures over 4 windows (4 h, 24 h, 7 d, 28 d) = **80 features**, two horizons (24 h, 7 d) = 160 looks:

| | Measure over the window | | Measure over the window |
|---|---|---|---|
| 1 | return | 11 | imbalance beyond what the return explains (regression of the moment) |
| 2 | return minus beta times market | 12 | price response: slope of hourly return on hourly signed volume |
| 3 | place of the close between low and high | 13 | imbalance in falling bars only (absorption) |
| 4 | volatility over that of 60 days | 14 | share of the volume traded in the top fifth of the price range |
| 5 | share of rising bars | 15 | illiquidity |
| 6 | largest bar's part of the move | 16 | mean funding |
| 7 | dollar volume over usual | 17 | change of open interest |
| 8 | trades over usual | 18 | change of the all-account ratio |
| 9 | dollars per trade over usual | 19 | perpetual imbalance minus spot imbalance |
| 10 | imbalance | 20 | perpetual price over spot price |

Bars: 5 minutes for the 4-hour window, 1 hour for the others. *Search:* eb of the top minus the bottom fifth of the feature, neutral to volatility and
beta, two-sided; Benjamini-Hochberg at 10% over the 160; if more than 20 remain, the 20 smallest p. *Judging:* the same reading in the expected
direction in 2023 and 2024.

**B. Clusters.** The 128 inner numbers of M2 as fitted in January 2023 (seed 1, trained to 2022, each number in units of its spread), 12 clusters (k-means on 40,000 windows to 2022). Each window
of 2023 and 2024 goes to its nearest cluster. Test: mean eb of a cluster's coins over 24 h and 7 d, two-sided: **24 tests**.

*Family:* Benjamini-Hochberg at 10% over the at most 20 + 24 = **44** tests in the judging years. A confirmed feature whose ranks correlate above 0.7
with the signal of a cell of the map is reported as "known"; the rest as "found by the search". What is confirmed is priced as a book like everything
else, and that book must meet what a model's book must meet: the larger p of e1 and eb below 0.05 (its family is that of the finds, not the 35), the same sign without its best
year, in two of three size classes and against coins of the same volatility class, more than its classes, alpha t of at least 2. A cluster's book holds its coins, long only; a cluster whose coins fall
is a warning. For the owner: an average chart of every cluster, its most typical coins and days, and what followed.

**Named tests in this plan: 35 + at most 44 = 79, after a screen of 160.**

## 7. Noise check and power, before the run

Panels of `crypto_map` (150 coins, all its traps, nothing linked to later returns):
- *Real width, cheap learners:* 40 panels with M0 and M1, monthly fits, and the whole library search. At most
  15% of panels with any pass on books or in the judging years.
- *Networks:* 10 panels with M2 and M3 at full size, one seed, fitted monthly like the headline. The check fails if M2's neutral
  spread has p below 0.05 in 3 or more of the 10 at one of the three holding times; the lead is then told and nothing is adjusted. *Arithmetic:* if p is
  right, 2 or more of 10 come by chance at one holding time in 8.6% of checks and at one of three in 24%, which is no gate; 3 or more in 1.2% and
  3.4% (three holding times counted as independent).
- *No answer is no pass:* a panel that leaves one of the tests it was made for without enough events or without a p-value fails the check.
- *Share of small p-values,* a limit for each group, since the many looks of the search would hide the few tests of the models. Tests of one panel share
  coins and days, so a few of them count as one in the arithmetic (12 trial panels: 1.8 for ridge and trees, 2.2 for the search; for the other two assumed):

  | Group | p-values | Limit below 0.05 | So many count as one | A clean check breaks it by chance in |
  |---|---|---|---|---|
  | ridge and trees | 17 x 40 = 680 | 8% | 2 | 0.7% |
  | the search, its judged finds with it | 160 x 40 = 6,400 | 8% | 2.5 | below 0.1% |
  | networks (M2, M3, monthly minus yearly) | 19 x 10 = 190 | **10%** | 3 | 3.7% (at 8%: 9.5%) |
  | clusters, all of all panels | 24 x 10 = 240 | **10%** | 3 | 1.8% (at 8%: 10.5%) |

  The two limits of 10% follow from this binomial arithmetic: 8% would break by chance in more than one clean check in twenty. The number of a cluster
  means nothing from one panel to the next, so clusters are never averaged by number.
- *Leaning readings, ridge and trees included:* the mean of each confirmatory reading over its panels. One limit for all 36 looks together (17 of ridge
  and trees, 19 of networks): its t must stay under what a clean set exceeds in 5% of cases, 3.2 on 40 panels and 4.1 on 10. All looks are
  one-sided. **A test on books leans only if e1 and eb both do,** as a pass needs both. Described beside: ridge's 7-day book leans on e1 alone,
  because e1 rewards beta in a rising market and ridge learns beta (15 trial panels: +13 bp in seven days after costs, t 2.4; by construction, on three of
  them, +24 bp before costs on e1 and +3.5 on eb).
- *Margins* come from the 40 cheap panels without an effect alone: where a reading of ridge, trees or the refits is above the limit, its margin is the mean plus
  two standard errors of the milder of its two readings, rounded up. No panels are added and networks get no margin: 10 more panels would change what
  "3 of 10" means. If a network reading leans, the check has failed and the lead is told. Margins are written once, into the config and here,
  before the freeze. They are results of the check and not part of its code; the run refuses if they differ from those the check derived. The shares above
  are counted without margins, which is the stricter way.
- *Order, enforced by the code:* `--stage calibrate --only cheap_none`, which ends with the margins; `--only networks`; then `--stage calibrate` for the planted
  panels and the verdict. Finished panels are used again. The dear panels do not start if a limit is broken on the cheap ones. A check smaller than this one says
  "too small to judge" and neither passes nor fails.
- *Planted effects:* the best fifth by a simple rule gains 0.1 or 0.3% a day (5 panels each, ridge and trees only); an effect of 0.5% a day only where
  two features meet (heavy buying *and* falling price, centred so that neither alone has one, which ridge cannot see), and a shape in the raw bars that
  no column holds (0.5% a day for the fifth of the coins whose last 24 hourly returns change sign most often), 3 panels each, networks included.

*Power by arithmetic* (assumptions of the map: 1.8% a day between best fifth and class): 1,096 test days find a gain of **0.14 points a day alone,
0.20 inside the family of 35**, before costs. At 7 days that is 1.0 and 1.4 points a week. A paired difference to ridge needs about two thirds of
that. Costs at 10 bp plus spread on a daily book that turns over a third of itself are about 0.1 points a day. **So only a strong effect passes; "not
shown" will not mean "absent".** The judging years of the discovery part have 731 days: 0.24 points a day inside their family.

## 8. Description, no verdicts

Rank correlations, only in the form neutral to volatility and beta; results on perpetuals at 5 bp and at 25 bp; books without the holding band; the short side; by size class, year,
market state; what the model leans on (correlation of its forecast with volatility, beta, past returns, imbalance); permutation importance by group of
features; trades a year, turnover and the longest flat spell; how often the choices changed; the waiting order for every book that passes.

## 9. What follows, fixed now

- **A model passes at a horizon:** it competes with what passed in the other two plans under the one order of `crypto_map`, section 9. Among models
  the simplest first: M0, M1, M2, M3; at equal place the longer horizon.
- **A discovered feature is confirmed and pays:** the same, as a rule of its own, before any model.
- **A cluster is confirmed and pays:** the same, straight after M2, the network it is made of.
- **Nothing passes:** no second set of features, sizes or targets on these years. "Not shown with these data and tools."
- The refit table decides how often models are fitted from then on, whatever else happens: monthly stays the headline of later work only if test 4
  passes; else yearly.

## 10. Limits

- Three test years, one cycle; the judging years of the search are two of them, both rising.
- The first network learns from two years, 2020 and 2021, when nearly everything rose.
- 100 coins are few bets: one factor moves them.
- The monthly schedule of the network is a short update, not a full fit.
- The library is written by people who know the literature. "Found by the machine" is true of the clusters, only partly of the library.
- Networks on this machine's graphics chip repeat only up to rounding.

- **The network sees shapes in raw bars badly at realistic sizes.** The planted shape of 0.5% a day was not found by M2 (one panel; its spread was no
  larger than on noise). It learns the same shape when the target is clean, and nothing at a correlation of 0.05. So "the network found nothing" will say
  little about shapes in raw bars. `crypto_engine` is where shapes are asked about.
- Results that include the coins flagged for suspicious volume are not built: they would need every fit a second time. After the lead's change to the
  filter it flags 0.17% (spot) and 0.05% (perpetual) of the small coins' days (figures of the lead).

**Size and time** (measured on a made-up market of the real size, 150 coins, 1.04 million rows, on 26 December with other jobs on the machine;
`--time` repeats it). M2 has 1.18 million weights, learns 1,800 rows a second and forecasts 4,200.

| Part | Hours if M2 uses 2 to 4 passes | if it uses all 12 |
|---|---|---|
| **run** (everything, five seeds, all three schedules) | **5 to 6** | **12** |
| noise check: 40 panels of ridge, trees and search, two at a time | 5 | 5 |
| noise check: 10 panels of networks, monthly | 12 to 15 | 24 |
| noise check: 16 planted panels, 6 of them with networks | 8 to 10 | 16 |
| **noise check, all** | **25 to 30** | **45** |

Measured again on 26 December beside the noise check of the map (M2 learns 1,260 rows a second instead of 1,800), 2 to 4 passes: cheap panels 6 hours,
networks 16 to 21, planted 11 to 14, **33 to 41 in all**; the run 7 to 9. The table holds for a quieter machine.

On noise M2 chose 1 to 3 passes. If the run is measured above 24 hours, the quarterly fits of M2 go first, then seeds 4 and 5; both by amendment before
the run. Finished fits are kept, so both can be split over nights. Memory below 8 GB a process. **Bars:** 5 minutes only for the balance columns and the 4-hour library
windows; the network reads hourly and daily bars, which exist for every coin. No one-minute data: the drawn tables of trades by size and depth (tier C,
only coins that clear the floor at some time) are not among the inputs.

**Trials.** One run of the line `crypto`: 4 models, 3 schedules, 3 horizons, 160 looks, 79 named tests. Register purpose `dev`.

**Code.** `scripts/nl/tests_crypto_models/`, `config/research/crypto_models.yaml`, on `scripts/nl/crypto_base/`. Reused with changes:
`tests_x_rs_short_models/walk.py` (periods, gap, choices, updates) and `models.py` (ridge, trees), `tests_chart_patterns/models.py` (`SeriesNet`,
`train`), its shelf of finished fits and its clusters. The run refuses without a frozen plan, the version code, the result file of `crypto_map` and a
passed noise check.

## Rulings before the freeze

26 December 2026, by the lead, after the code was built and tried on made-up markets only. No real return had been computed.

| | First draft | Now | Why |
|---|---|---|---|
| N1 | books read on e1 | the larger p of e1 and eb | models learn beta, which earns e1 in a rising market: on 12 noise panels 6.8% of the book p-values were below 0.05, 1.5% with both |
| N2 | no fully connected network | MF beside, once a year, outside the family | asked for by the lead |
| N3, N15 | quarterly with 2 seeds against yearly with 5; limit for networks only | same seeds; the limit and the margin rule hold for ridge and trees too | on noise quarterly minus yearly was above zero (t 2.9 over 12 panels): later fits trade less and lean more on beta |
| N4, N6, N8, N9 | open | lags, ties, marks, seed of the clusters as written above | one meaning each |
| N5 | t of at most 2.5 for each reading | one limit for all looks together | 42 looks would have failed by chance about two times in three |
| N7 | effect where two features meet | centred | without that, ridge sees a part of it |
| N10 | rank correlations raw and neutral | neutral only | raw ones reward a taste for calm coins |
| N11 | networks checked with yearly fits | monthly | monthly is the headline |
| N12 | networks on all 20 planted panels | on two effects, three panels each | time |
| N13 | the map's point 3 | with its new condition on the volatility class | the map changed |
| N14 | perpetual data unmarked | states listed in section 2 | the map's rule on one instrument |
| N16 | results with flagged coins | not built | section 10 |
| N17 | Newey-West with the freedom of all units | one a block | 8.9% of the 7-day looks on noise had p below 0.05 |

After the independent review of the same day, again from made-up markets only (section 7 has the numbers):

| | Before | Now | Why |
|---|---|---|---|
| N5 | leaning gate read books on e1 | a book leans only if e1 and eb both do; all looks one-sided | a pass needs both; ridge's lean on e1 is beta and would have stopped the check |
| N18 | 8% of all p-values together | a limit for each group; 10% for networks and clusters | model tests with a quarter of their p-values below 0.05 passed, hidden among 6,400 looks |
| N19 | 10 panels added, a margin voids the check | margins from the cheap panels, outside the check's code; none added | a margin would have cost all hours again; "3 of 10" stays defined |
| N20 | clusters averaged by number | share of small p-values over all clusters and panels | their numbering is arbitrary |
| N21 | a find's book: classes and alpha | the conditions of a model's book; clusters get a book too | one standard for all |

**What had been seen.** The changes N1, N3, N15 and N17 rest on 12 panels of ridge and trees. The full check uses 40 other seeds. One panel of networks, fitted
yearly, had p = 0.002 for M2's 24-hour spread. Its seed is one of the ten of the full check, which decides. All these panels were
made before the shared maker built twins that move closely together (row 22 of the map's rulings); the full check has them.

**The base after its review** (commit c1618bd, 26 December). Taken over by import: index perpetuals, state money and staked forms of a coin are no coins and
count in no market column, breadth or comparison; perpetuals the archive holds twice count once; the version code covers the list of drawn coins. New
listings with 5-minute bars change nothing here, since only eligible coins have rows. No placebo is used in this plan, so the drawn deals of the map do
not enter: p is the larger of bootstrap and Newey-West. A round trip is one position in one coin from entry to exit, as in the map.

### Last rulings before the freeze

26 December 2026, by the lead. S1 to S4 of `crypto_map` (last section) hold here by import:
- **S1.** A coin without a half-spread is never eligible. No code checks it; the count of such coin-days on the tables of this version is zero, and the run refuses
  other tables.
- **S2.** Depth within 0.2% of the price is used nowhere in this plan or its code. Nothing changes.
- **S3.** The table of hourly half-spreads was rebuilt once; the correction enters the code after the three runs.
- **S4, not blind.** An agent of the strategy search screened other coin ideas on the development years (108 looks: hours, weekends, ten large coins against
  Bitcoin, trend, volatility sizing, funding as income). No feature, model, horizon or limit of this plan was changed because of it.

**S5, noise check** (code and settings `7eb950ff3371`, made-up markets only).

| Part | Panels | Result |
|---|---|---|
| ridge, trees and search, no effect | 40 of 40 (26 Dec) | within every limit: 3.2% of the model p-values and 4.6% of the search p-values below 0.05 (limit 8%); a find on books in 1 of 40 panels, no confirmed feature |
| margins | from these 40 | **none** (`margins: {}` in the config, as the check derived) |
| networks, no effect | 10 of 10 (26 Dec) | within every limit: M2's spread has p below 0.05 in 0, 0 and 1 of 10 panels at 4 h, 24 h, 7 d (3 fail); 4.7% of the network p-values and 2.9% of the cluster p-values below 0.05 (limit 10%); largest leaning t 1.6 (limit 4.1), of ridge and trees 0.8 (limit 3.2) |
| planted effects | 16 of 16 (27 Dec) | strength 0.1% a day: not found (0 to 20% of 5 panels in the set); 0.3%: found by ridge and trees. Two features that meet, 0.5% a day: found by trees and the mix at 4 and 24 h, not by M2. Shape in raw bars, 0.5% a day: found by none |
| verdict | 66 of 66 | **passed**, 27 December 2026, 02:14 |

*Reading of 27 December.* The check ran in three starts (cheap panels, networks, planted effects) under one code state; the shares above cover all 66 panels, none is missing.
Known already: ridge's 7-day book leans on e1 (+14 bp after costs, t 3.2) and not on eb (-6 bp); a pass needs both. The same taste for beta shows in the mix: its 7-day forecast correlates with beta by
0.35 (t 3.6 over 10 panels), its book makes +8 bp on e1 (t 1.0) and -2 on eb. That is the lean ruling N1 is about, described and in no gate; the readings that decide do not lean.

**What the gates do not catch: "better than ridge" at 4 hours can be found without any learning.** On the 10 noise panels M2 minus M0 had p below 0.05 in 6 and was inside the set of 35 in 2. Before costs the
two books were equal there (0.1 to 0.4 bp); after costs M2 was 2 to 3 bp ahead because it trades less. It was also "found" in 2 of 3 panels of each planted effect, neither of which its spread
found. No model can pass by this, since a pass also asks for tests 1 and 2, and M2's 4-hour book lost money in every panel. But test 3 is what the second and the fourth falsifier name. **The report
therefore shows the difference before costs and the spread of the same model beside every find of test 3,** and says "trades less" where only the costs differ. The test, its p and the set stay as they are.

**Ruling N9 (lead, 27 December 2026, before the freeze, from the made-up markets only).** Because test 3 can be found on pure noise by trading less, a find of test 3 counts for the second
and the fourth falsifier only if (a) the same model's own neutral spread (test 1) at that horizon is inside the false-discovery set and (b) the difference to M0 before costs is above zero.
This only makes both statements harder to show; the test, its p, the set and every pass rule of a model are unchanged. No real outcome was known when this was written.

*Smallest effect found with 80% probability* in basis points over the holding time, from the intervals of the made-up markets (alone; as the first of 35). The run prints its own first figure.

| Test | 4 hours | 24 hours | 7 days |
|---|---|---|---|
| spread | 1.5 to 1.7; 2.2 to 2.5 | 9; 13 to 14 | 48 to 55; 70 to 80 |
| book after costs (e1) | 0.8 to 1.7; 1.2 to 2.5 | 5 to 7; 7 to 10 | 26 to 45; 38 to 65 |
| its start on noise, which an effect has to make up first (e1) | -2 to -9 | -3 to -7 | -15 to +14 |
| better than ridge | 0.8 to 2.0; 1.2 to 2.8 | 4 to 7; 6 to 10 | 22 to 50; 32 to 73 |
| monthly or quarterly minus yearly, a day held | | 2; 3 | |

| Planted, share of panels in the set | 4 hours | 24 hours | 7 days |
|---|---|---|---|
| strength 0.3% a day: spread of M0, M1 | 80%, 100% | 100%, 100% | 100%, 100% |
| its books | 20%, 0% | 80%, 100% | 80%, 100% |
| M1 better than ridge | 20% | 20% | 20% |
| two features meet, 0.5%: spread of M1, M2, M3 | 100%, 0%, 100% | 100%, 0%, 100% | none |
| its books | none | 100%, 0%, 33% | none |
| better than ridge | 100%, 67%, 100% | 100%, 67%, 100% | none |
| shape, 0.5%: spread of M1, M2, M3 | none | none | none |

*Tests without power.* A test counts as such if the check did not find it in most panels at the larger planted size (0.3% a day; 0.5% for what only learned models can see). A line for the wording of
the report only (judgement, fixed before the run). These **16 of 35** are reported as **"no power"**, never as "nothing there", unless they pass:
- the books at 4 hours, all four models (4): costs take more than the planted effects give;
- everything else about M2 (8): its spread found neither planted effect, and its lead over ridge came with none. **So "raw bars hold more than the table" can be shown by this run, hardly refuted;**
- M1 and M3 better than ridge at 7 days (2);
- monthly and quarterly minus yearly (2): no effect that changes with time was planted, so nothing is known about them beyond the table.

Weak though not on the list: M3 at 7 days and its 24-hour book, never tried with a simple effect. *The search and the clusters:* no planted effect was sent through them. Their power is the arithmetic of section 7
alone (0.24 points a day). No feature reached the judging years in any of the 40 panels, so the second half of the search is untried on noise; 31 of the 240 cluster tests had too few events.

*Counts on real coins* (`--stage coverage`, 26 December, no outcome): 1,105,406 rows, 10,949 decisions, 432 coins; 26, 150, 105, 78 and 145 coins a decision in 2020 to 2024, small ones 0.2, 91, 49, 27 and 89.
84% of the rows have a perpetual. The data check found no problem. The networks' first window, 2020 and 2021, therefore rests mostly on 2021. *Memory:* this count reached 16.7 GB and the noise check
12.4, not the "below 8 GB" of section 10: nothing large runs beside the run.

## Amendment 1, 27 December 2026: token swaps in the tables

**What was found.** A check of the first run of `crypto_map` found five coins whose price changed its unit under an unchanged symbol. The exchange stopped them for about four
days, and trading came back in new tokens. Section 1 of `crypto_map` starts a new coin after a hole above **five** days, so the change of units stood in the tables as a price move:

| Coin (spot) | Last trade, first trade after (UTC, end of the hour) | Price after over before | Eligible on the last day before |
|---|---|---|---|
| COCOS | 19 Jan 2021 02:00, 23 Jan 03:00 | 1,000 | no |
| BTCST | 15 Mar 2021 07:00, 19 Mar 08:00 | 0.1 | yes, small |
| DREP | 29 Mar 2021 04:00, 2 Apr 05:00 | 100 | yes, small |
| SUN | 14 Jun 2021 04:00, 18 Jun 05:00 | 0.001 | yes, small |
| QUICK | 17 Jul 2023 03:00, 21 Jul 09:00 | 0.001 | no |

The list comes from a scan of all 870 series for a first price more than three times away from the last one before it, on hourly and 5-minute bars to 31 December 2024. It found
these five and no perpetual. The ratios are round to within 0.01%. Public pages state the ratio for BTCST, DREP, SUN and QUICK; for COCOS the evidence is the ratio alone. In 346 pairs of a spot
series with its perpetual no further change of units shows. A change smaller than threefold after a halt would not be listed; the halts of twelve hours or more were read by eye and show none.

**What changes.** The tables alone. `scripts/data/crypto_swaps.py` (list: `config/token_swaps.yaml`) treats each swap as section 1 treats a longer hole: the coin ends at its last trade before the
halt, a new coin starts at the first trade after it, and its 30 days of history start again. No return, signal or outcome spans the swap. The holder gets the last traded
close less three times the cost, as at every end. For all five coins the rows equal, bit for bit, what the builder itself cuts from the raw files with a limit of 3.5 days. All other rows are
unchanged. Spot series: 475 before, 480 after. Eligible coins a day by year, size classes, listings and quiet markets are the same; no coin above the floor lacks a spread.

**Data version.** `crypto_archive@fe92662f` before, **`crypto_archive@4284c263`** now. The old tables are kept.

**What does not change.** No rule, test, threshold, cost, order or prior; no code of the three tests and no setting but the data version. The code states of the noise checks hold
(`070393d3ac8d`, `7eb950ff3371`, `584e49afff84`). *The checks could not have shown this fault:* the made-up markets have no halt with a change of units.

**What was known when this was written.** The result of the first run of `crypto_map`, on the old tables. This test had not been run: no fit and no outcome on real coins existed. Nothing in this
plan was changed because of the map's result.

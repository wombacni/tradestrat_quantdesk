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
dataset: "ext/crypto_archive [crypto_archive@PENDING: the version code is written here and into the config by amendment before the run]; USDT in USD from ext/crypto (Kraken daily)"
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
  - "a learned model adds something to ridge: not shown if none of M1, M2, M3 beats M0 inside the set"
  - "the ranking pays: not shown if no model's long-only book beats its size classes after 10 bp and the half-spread inside the set"
  - "raw bars with true signed volume hold more than the table: not shown if M2 minus M0 does not pass at any horizon"
  - "fitting again every month helps: not shown if neither monthly minus yearly nor quarterly minus yearly passes"
  - "the engine finds signals of its own: not shown if no feature of the library and no cluster of the network passes in 2023 and 2024"
---
# crypto_models: do learned models rank coins, and can they find signals nobody named?

**Status.** Draft of 25 December 2026, not frozen. No price was read. Exploratory line, no tier. Data, eligibility, size classes, fills, costs, order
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

58 columns. Coin columns become ranks of the moment from -1 to 1. A missing value is 0 with a mark for its group (no perpetual, no positioning data,
too short a history). Market columns are scaled by their own past year. Ridge cannot use them in a comparison between coins; trees and networks can.

## 3. Models

| Model | Form | Chosen inside the training window |
|---|---|---|
| **M0** ridge | the 58 columns, one fit per horizon | penalty 0.001, 0.01, 0.1, 1, 10 |
| **M1** trees | gradient boosting, rate 0.05, at most 400 rounds, one fit per horizon | 8 or 31 leaves; at least 500 or 2,000 rows a leaf; rounds |
| **M2** network on raw bars | two trunks of residual 1D convolutions (`SeriesNet` of `chart_patterns`, width 96, 6 blocks): the last 168 hourly and the last 120 daily bars. Channels: log return, high, low and close against the last close in units of own volatility, dollar volume over usual, **share bought by takers**, trades over usual, funding, change of open interest. Joined with the 58 columns into 128 numbers, three outputs, one for each horizon. About 1 million weights | passes, at most 12; rate 0.0003 or 0.001 |
| **M3** mix | the mean of the ranks of M0, M1 and M2, equal parts, never fitted | nothing |

Loss: squared error. Networks: the mean of 5 seeds. An epoch sees every fifth decision, the next the following ones. No larger network, no attention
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
from living on beta. *Book:* the rule in the front matter, mean e1 after 10 bp and the half-spread on what is really traded.

| Test | Models | Horizons | Count |
|---|---|---|---|
| 1. neutral spread above zero | M0, M1, M2, M3 | 4 h, 24 h, 7 d | 12 |
| 2. book after costs above zero | M0, M1, M2, M3 | 3 | 12 |
| 3. book after costs better than M0's, paired | M1, M2, M3 | 3 | 9 |
| 4. fitted monthly minus yearly, and quarterly minus yearly: book after costs, mean of the four models and of 24 h and 7 d | all | | 2 |

One-sided. Unit: week for 4 h and 24 h (blocks of 4), month for 7 d (blocks of 3). p: the larger of the block bootstrap (10,000 draws) and Newey-West.
Benjamini-Hochberg at 10% over the 35. If the noise check of section 7 shows a bias, a margin is set by the rule stated there, before the freeze.

A model **passes at a horizon** with tests 1 and 2 (and 3, if it is not ridge) and with the map's points 2, 3 and 5: without its best year, in two of
three size classes, and alpha t of at least 2 beyond holding, trend, reversal and momentum.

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

**B. Clusters.** The 128 inner numbers of M2 as fitted in January 2023 (trained to 2022), 12 clusters (k-means on 40,000 windows to 2022). Each window
of 2023 and 2024 goes to its nearest cluster. Test: mean eb of a cluster's coins over 24 h and 7 d, two-sided: **24 tests**.

*Family:* Benjamini-Hochberg at 10% over the at most 20 + 24 = **44** tests in the judging years. A confirmed feature whose ranks correlate above 0.7
with the signal of a cell of the map is reported as "known"; the rest as "found by the search". What is confirmed is priced as a book like everything
else. For the owner: an average chart of every cluster, its most typical coins and days, and what followed.

**Named tests in this plan: 35 + at most 44 = 79, after a screen of 160.**

## 7. Noise check and power, before the run

Panels of `crypto_map` (150 coins, all its traps, nothing linked to later returns):
- *Real width, cheap learners:* 40 panels with M0 and M1, monthly fits, and the whole library search. At most 8% of p-values below 0.05 and at most
  15% of panels with any pass on books or in the judging years.
- *Networks:* 10 panels with M2 and M3 at full size, one seed, yearly fits. The mean of each confirmatory reading over the panels must have a t of at
  most 2.5. If it has more, 10 panels are added and a margin is set: mean plus two standard errors, over all panels, rounded up. That is the only
  permitted change, made once.
- *Planted effects,* 5 panels each: the best fifth by a simple rule gains 0.1 or 0.3% a day; an effect only where two features meet (heavy buying
  *and* falling price), which ridge cannot see; a shape in the raw bars that no column holds.

*Power by arithmetic* (assumptions of the map: 1.8% a day between best fifth and class): 1,096 test days find a gain of **0.14 points a day alone,
0.20 inside the family of 35**, before costs. At 7 days that is 1.0 and 1.4 points a week. A paired difference to ridge needs about two thirds of
that. Costs at 10 bp plus spread on a daily book that turns over a third of itself are about 0.1 points a day. **So only a strong effect passes; "not
shown" will not mean "absent".** The judging years of the discovery part have 731 days: 0.24 points a day inside their family.

## 8. Description, no verdicts

Rank correlations, raw and neutral; results on perpetuals at 5 bp and at 25 bp; books without the holding band; the short side; by size class, year,
market state; what the model leans on (correlation of its forecast with volatility, beta, past returns, imbalance); permutation importance by group of
features; trades a year, turnover and the longest flat spell; how often the choices changed; the waiting order for every book that passes.

## 9. What follows, fixed now

- **A model passes at a horizon:** it competes with what passed in the other two plans under the one order of `crypto_map`, section 9. Among models
  the simplest first: M0, M1, M2, M3; at equal place the longer horizon.
- **A discovered feature is confirmed and pays:** the same, as a rule of its own, before any model.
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

**Size and time** (projected from the speeds measured on 25 December, about 1,000 windows a second assumed for the two trunks; `--time` measures it
first).

| Part | Hours |
|---|---|
| features and windows | 1.5 |
| M0 and M1, monthly, three horizons | 3 |
| M2, three January fits x 5 seeds, monthly updates | 7 |
| quarterly, 2 seeds | 4 |
| library, clusters, readings, books | 1.5 |
| **run** | **17** |
| noise check (before it) | 13 |

If the measured time is above 24 hours, the quarterly fits of M2 go first, then seeds 4 and 5; both by amendment before the run. Finished fits are
kept, so the run can be split over nights. Memory below 12 GB, windows are cut on the fly. Disk: 6 GB. **Bars:** 5 minutes only for the balance
columns and the 4-hour library windows; the network reads hourly and daily bars, which exist for every coin. No one-minute data: the drawn tables of
trades by size and depth (tier C, only coins that clear the floor at some time) are not among the inputs.

**Trials.** One run of the line `crypto`: 4 models, 3 schedules, 3 horizons, 160 looks, 79 named tests. Register purpose `dev`.

**Code (to be written).** `scripts/nl/tests_crypto_models/`, `config/research/crypto_models.yaml`, on `scripts/nl/crypto_base/`. Reused with changes:
`tests_x_rs_short_models/walk.py` (periods, gap, choices, updates) and `models.py` (ridge, trees), `tests_chart_patterns/models.py` (`SeriesNet`,
`train`), its shelf of finished fits and its clusters. The run refuses without a frozen plan, the version code, the result file of `crypto_map` and a
passed noise check.

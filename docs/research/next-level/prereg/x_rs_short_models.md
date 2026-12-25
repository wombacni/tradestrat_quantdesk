---
id: x_rs_short_models
title: "Three learned models on the features of the fourth relative-strength map: does a model rank US small and mid caps over the next one or two weeks better than a ridge regression and than one-number rules"
team: "lead (rulings by the lead, design and code by a test agent), on the owner's orders of 24 Dec 2026; parent x_rs_short_map (amendment A13)"
published_evidence:
  - "No paper was opened for this plan; the entries are from memory or from notes of the desk and are marked so. None was verified here"
  - "Gu, Kelly, Xiu 2020, Empirical asset pricing via machine learning, RFS 33 (from the desk's note in x_rs_filter_map): FOR. Trees and networks lead linear models over one month, through interactions; momentum, liquidity and volatility matter most"
  - "Avramov, Cheng, Metzker 2023, Machine learning vs. economic restrictions (search summary read for the parents): AGAINST a tradable gain. The gains sit in stocks that are costly to trade"
  - "AGAINST, own results: x_rs_filter_map (large caps, 6 and 12 months: none of 16 comparisons with a momentum-only baseline held; the models had learned own volatility), path_shape (a network on the past year's path: rank correlation +0.004, t 0.3), learned_weights_v2 (rank correlation -0.005 from 2019)"
role: alpha
universe: "as x_rs_short_map: members of the S&P MidCap 400 and SmallCap 600 lists public on the day, one share class per company, last price at least 5 USD and median dollar volume of 63 sessions at least 2 million USD on data to the day before, a dated sector label"
dataset: "ext/us_panel [us_panel@0d9b2563, built from alpaca_daily@57e2efb8 and daily@705ab3f5]; 1-minute bars ext/alpaca_minutes, cut into half-hours by x_rs_short_map [alpaca_minutes@9d5da84d]; sector and company number from ext/us_smid_universe; earnings dates from ext/sec_fundamentals [sec_fundamentals@f1dd57c7]"
dev_start: 2017-01-03
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication: []
benchmark: "a ridge regression on the same features (M0); two one-number rules (sell the last month's winners; the stock's lead over its sector in 21 sessions); for the top tenth, the other eligible stocks of the same liquidity third"
factors: []
headline: grid_average
grid: {}
costs: {bps: 8, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "top tenth by forecast, equal weights, replaced every five sessions (H = 5); no leverage, no short side"
max_tier: C
falsified_if:
  - "there is something to learn: falsified if no learned model passes 'rank correlation above zero'"
  - "a learned model adds something to a ridge regression: falsified if no learned model passes 'better than ridge'"
  - "what a model learned is more than volatility: falsified for a model if the rank correlation of its forecast, made neutral to own volatility, has no 95% interval above zero"
  - "the ranking pays: falsified if no learned model passes 'top tenth after costs above zero'"
  - "half-hour bars add something to the table of features: falsified if M3+ minus M2 has no interval above 0.005 (the margin of M3+, section 7a) in the weekly rank correlation of the neutral forecasts"
  - "refitting more often than once a year adds something: falsified if neither quarterly nor monthly minus yearly, averaged over the four learned models, has an interval above zero in the weekly rank correlation of the neutral forecasts"
---
# x_rs_short_models: three learned models on small and mid caps, one and two weeks

**Status.** Exploratory line, no tier (C is the lowest the bench accepts). Written before the parent map has run, and before any model
saw a real price. Everything measured so far comes from made-up panels.

**Question.** The parent asks one question at a time: does this block, at this window, over this horizon, go with later returns? A model may
combine all of them and find interactions nobody listed. Does it rank stocks over the next one or two weeks, does it do so better than a
plain ridge regression, and is anything left after costs? The owner asked for three models side by side, a network that may be large, and
settings estimated again as data arrives.

**Order.** This test starts only after the parent has its result. Nothing in this plan depends on what that result is: features, models, tests and
consequences are fixed here. The parent's result may be named in the report.

**Closest entries.** `x_rs_filter_map` (five models on S&P 500 members, 6 and 12 months: nothing beyond volatility and momentum),
`path_shape`, `learned_weights`, `learned_weights_v2`, `short_term_mix`. New: smaller companies with their dead names, half-hour bars, a
horizon of one week with about 150 separate test weeks, a ridge baseline on the *same* features, networks of up to 4 million weights.

**Prior.** At least one learned model passes "rank correlation above zero": 0.20. At least one passes "better than ridge": 0.10. At least
one passes "after costs": 0.07. One model passes all three and its book beats its liquidity thirds: 0.03. M3+ beats M2: 0.07. Refitting more
often helps: 0.07.

**Not blind.** The parent will have read these companies and years at 5, 10 and 21 sessions when this runs, and an earlier map read them
at 63 to 252. No model has seen them.

## 1. Sample and target

*Universe, eligibility, dates, delisting:* the parent's, by its own code. Development only: signals from 3 January 2017, outcomes end by 31
December 2021. The locked years stay unopened; the parent's loaders refuse them before a file is opened.

*Rows:* every fifth session (the parent's event days), every eligible stock: about 240,000.

*Target:* the return from the close of t+1 to the close of t+1+H (the parent's `forward`, delisting included) minus the mean of the
eligible stocks, as a rank within the day from -1 to 1. (Taking off the mean changes no rank.) **H = 5 is the headline,** H = 10 beside, with
yearly fits only.

## 2. Features, all known at the close of t

- *Lines:* own return, X/S, S/M over 5, 10, 21, 42 sessions (12).
- *Blocks:* the ten block values of the parent over 10 and 21 sessions (20).
- *Others:* own volatility (63 sessions), liquidity (log of the median dollar volume of 63 sessions to t), distance of the close to the
  highest close of 252 sessions (at least 200 closes).
- *Sector:* one column per sector; for the trees a category.
- Values become ranks within the day, -1 to 1; yes/no blocks are -1 and 1. A missing value is 0, with a flag for the groups that can be
  missing (no minute bars, not ahead of the sector, too small a sector, too short a history).
- *Sequence, for M3 only:* for each of the last 10 sessions the 13 half-hour returns against the sector and the 13 shares of the
  day's volume (130 half-hours), the return of the night before, and a flag whether the session is covered; and the last 63 daily returns against
  the sector. Returns are divided by the stock's own volatility and cut at 6, so M3 sees the shape and not the size.

If the parent rules that minute blocks are not measurable in the lowest liquidity third, they are missing there, in the sequence too.

## 3. Models

Loss everywhere: mean squared error on the rank. Every network is the average of 5 seeds.

| Model | Form | Chosen inside the training window |
|---|---|---|
| **M0** baseline | ridge regression on the tabular features | penalty 0.001, 0.01, 0.1, 1, 10 |
| **M1** | gradient-boosted trees, learning rate 0.05 | 8 or 31 leaves; at least 200 or 1,000 rows a leaf; rounds up to 400 |
| **M2** | fully connected network, dropout, weight decay 0.05 | 4 layers of 512 (0.8 million weights) or 5 layers of 1,024 (4.3 million); passes up to 30 |
| **M3** | small transformer: 10 tokens (sessions) and 9 tokens (weeks of daily returns), 4 layers of 192 (1.8 million weights) | passes up to 8 |
| **M3+** | M2 with M3's output (its rank within the day) as one more input | as M2 |

*M3+ without a leak.* A forecast of M3 on rows it was trained on looks far better than it is, and M2 would learn to trust it. So on training
rows M3's output is cross-fitted: the training days are cut into five blocks, and each block is forecast by an M3 (one seed) that saw neither the
block nor the sessions whose outcomes overlap it. For the test period, and for rows added during a year, the output is
that of an M3 that has not been trained on them.

## 4. Walk-forward

- *Expanding window.* First test year 2019, trained on 2017 and 2018. Test period: event days from January 2019 whose outcome ends by 31
  December 2021, about 155 weeks.
- *Refits:* **yearly (headline)**, quarterly and monthly beside (H = 5). The choices of section 3 are
  made each January and hold for the year. *Quarterly:* every model is fitted from scratch on all rows allowed by then. *Monthly:* ridge and
  trees are fitted again on all rows, and the networks go on from the weights they have (a warm start): one pass over the
  new rows and three times as many drawn from the old ones, at 0.3 of the learning rate.
- *Gap.* The last outcome a fit may see ends at least H + 2 sessions before the first test session: t + 1 + H + (H + 2) is at most that session.
- *Choices.* The last fifth of the training days, with the same gap before it, chooses penalty, tree form, rounds, network size and number of
  passes by the lowest loss (one seed). Then the model is fitted on the whole window with these choices.
- *Proof that nothing leaks.* Tests change every price, volume, membership and minute bar after a day and require that no feature and no
  forecast up to that day moves (beyond rounding), for all five models and all three schedules; and that a fit without the gap fails the same test.

## 5. Readings

1. *Rank correlation* between forecast and later return per event day: mean, t (Newey-West, 4 lags), 95% interval from a bootstrap over blocks of
   three months (10,000 draws).
2. *Top tenth by forecast*, chosen among all eligible stocks: mean e1 (return minus that of the others of its liquidity third) before and after
   costs. Costs a side are the parent's: 8 bp at the close, 16 bp in the lowest liquidity third, charged on what is really traded from one
   week's top tenth to the next.
3. *Against others:* each model minus M0, and minus the two one-number rules (the negative of the own return over 21 sessions; X/S over 21 sessions), as
   paired weekly differences.
4. *What it uses:* rank correlation of the forecast with own volatility and with the two rules; all readings inside volatility fifths; all
   readings again with the forecast made neutral to volatility (section 6). The rank correlation of the forecast neutral to volatility *and* to the past month's return
   is described beside.
5. *Both ends:* the share of the top tenth that ends in the best and in the worst tenth of the day (chance: 10% each).
6. *By liquidity third and by year.*

## 6. The tests that count (12)

For each of M1, M2, M3 and M3+, yearly fits, H = 5, one-sided:

1. **rank correlation above zero:** the mean weekly rank correlation of the *neutral* forecast and the later return is above zero;
2. **top tenth after costs above zero:** the mean weekly e1 of the top tenth of the forecast as made, after costs, is above zero;
3. **better than ridge:** the mean weekly rank correlation of the neutral forecast minus that of M0's neutral forecast is above zero.

*Neutral* means: the forecast's rank within the day, after a regression of that day on the rank of own volatility and its square. *Reason, measured on made-up panels before any real run:* volatile stocks have a lower
*median* return even where all *means* are equal, because returns are skewed. A forecast that only prefers calm stocks then has a rank
correlation above zero and earns nothing: on 27 made-up panels of 850 stocks without any effect it had p below 0.05 in 26 (mean +0.013),
while its top tenth earned +0.01% a week before costs. Neutral forecasts, on 21 of these panels, had p below 0.05 in 1 (ridge) and 2 (trees), "better than
ridge" in 2 (trees). The top tenth, on the 27, had it after costs in none and before costs in 2 (ridge) and 2 (trees).
The rank correlation of the forecast as made is shown beside, without a verdict. Test 2 rests on mean returns,
which the skew does not move, and uses the forecast as made.

*The past month's return stays in.* It is what the parent's claim is about, and the bias does not come from it. Whether a model is only last month's
return is answered by test 3, since ridge has that number, and by the comparison with the two one-number rules.

*p-value:* the larger of the Newey-West p and the bootstrap p; 1 on the wrong side.

*Margins.* In tests 1 and 3 "above zero" holds for M1 and M2. **M3 must exceed 0.003 and M3+ 0.005,** against zero and against ridge (section 7a): the
margin is taken off the weekly series before t, bootstrap and p. The figures without the margin are shown beside. Test 2 has no margin. The checks of the
verdict below stay against zero.

*Family control:* Benjamini-Hochberg at 10% over the 12. *Verdict,* as the parent: **passes** if inside the false-discovery set, with the same sign
without its best calendar year, in at least two of the three liquidity thirds, and against stocks of the same volatility fifth. **Open** otherwise.

Everything else is shown with an interval and carries no verdict, except where a falsifier names it.

## 7. Noise check and power, before the real run

On the parent's made-up panels, yearly fits, H = 5, in three parts:

- *40 panels without any effect as wide as the real one (850 stocks),* ridge and trees only, because small panels hide a small bias. For each
  confirmatory reading (and the top tenth before costs) the share of panels with p below 0.05 must not exceed 15%.
- *20 panels without any effect, 200 stocks,* all models with networks of full size and one final seed. A test of the family may pass in at most 15% of them (3 of 20). The
  mean rank correlation of each learned model's neutral forecast minus its margin (section 7a), must be within noise: a t of at most 2.5 across the panels.
- *12 panels with an effect, 200 stocks:* a drift for the stocks that led their sector (0.3% and 0.8% a week, 4 panels each) and one for steady leaders
  only (0.8%, 4 panels). With the largest drift every learned model must have a rank correlation, *as made,* with p below 0.05 in at least three of four panels. The question
  here is only whether the model learns.

If any part fails, the real run does not start and the lead rules. The share of panels in which each test passes, by effect, is the power
statement and goes into the result. It probably understates the power of the real run, which has about five times as many stocks a day and five seeds.

## 7a. Noise check of 25 December and what was changed

*Amendment of 25 December 2026, on the lead's ruling, before any real outcome was computed and before the plan was frozen.*

The gate as first written asked for a t of at most 2.5 without a margin. The part with 850 stocks passed. **The network part failed as written for
M3+: mean neutral rank correlation +0.0051, t 2.84.** More panels without any effect followed (200 stocks, full-size networks):

| Panels without any effect | M3, mean (t) | M3+, mean (t) |
|---|---|---|
| Gate, 20 panels | +0.0017 (1.47) | +0.0051 (2.84) |
| Batch 2, 20 new panels | +0.0031 (2.72) | +0.0033 (2.43) |
| Batch 3, 15 new panels | -0.0015 (-1.01) | -0.0019 (-0.83) |
| All 55 | +0.0013 (1.76) | +0.0026 (2.36) |

Batch 3 was added after batch 2 had been seen. The pooled figures include the batch that raised the question.

*Leak: none found.* The folds of the cross-fitting are purged with the gap, no scaler is fitted, and early stopping reads training rows only. Tests change all data
after a day, at six refit dates and in all three schedules: no forecast of M3 or M3+ up to that day moves. One refit with full-size networks on the graphics chip gave a
difference of exactly 0. One flaw came to light: the dropout draws of the *monthly* update hung on what had run before it. It is fixed (each update
has its own seed) and does not touch the yearly fits, on which the tests and the noise check rest.

*Residual artefact.* Scored against futures drawn afresh, which no fit can know, the volatility-neutral forecasts still have +0.0002 (M3+) and +0.0007 (M3): the rest of the
skew that own volatility, being an estimate, does not take out. This is far less than the means above.

*What was changed.* Chance is the likeliest reading, but a bias of about 0.003 cannot be excluded, so the two sequence models get no benefit of the doubt. Their
margin is the pooled mean plus two standard errors (mean over t), rounded up:

- M3: 0.0013 + 2 x (0.0013 / 1.76) = 0.0028, margin **0.003**.
- M3+: 0.0026 + 2 x (0.0026 / 2.36) = 0.0048, margin **0.005**.

The margins apply in tests 1 and 3 and in the noise gate. The margin of M3+ also applies in the falsifier on half-hour bars: M3+ adds something to M2 only if
the 95% interval of the difference of their neutral rank correlations lies above 0.005. The falsifier on volatility and the verdict's checks by year, liquidity third
and volatility fifth stay at zero. M1, M2, test 2, the other limits and the family of 12 are unchanged. The gate is run again with the margins
before the real run.

## 8. The book

The top tenth of each model as a long-only book through the bench engine, set to its new picks every five sessions, lag 1, the parent's cost table, double costs
beside. It is compared with the equal weight of its stocks' own liquidity thirds (weighted as the book) and with the equal weight of all
eligible stocks, both after costs. *Beats its liquidity universe* means: the yearly difference to the first, after costs, has a 95% interval above
zero.

## 9. What follows, fixed now

- **A model passes all three tests for H = 5 and its book beats its liquidity universe:** the lead proposes to the owner **one** pre-registered rule built from that
  model, with one read of the locked years 2022 to 2026. If several qualify, the simplest is proposed, in the order M1, M2, M3, M3+.
- **Otherwise:** the line of learned models on this universe is closed. No second set of sizes, features or targets.
- *How often to estimate again* is answered by the refit table, whatever the tests say: yearly stays unless the falsifier on refits is refuted.

## 10. Limits

- Three test years, one of them 2020, and the first model learns from two years only.
- The rank target rewards being right about many stocks a little, not about few stocks a lot. A pattern of rare large winners would show in the top
  tenth, not in the rank correlation.
- Costs of the lowest third are an assumption of the parent, not a measurement.
- Fits of 2021 share training rows with fits of 2019 and 2020: the three test years are not three independent experiments.
- The choosing block also chooses for M3+, whose cross-fitted input on earlier rows came from networks that saw that block. This can make the
  choice a little too hopeful; no test period is touched.
- The monthly schedule answers "a short update", not "a full fit every month".
- Networks run on the graphics chip: the same seed gives the same result on this machine up to rounding, not on another one.

**Size and time** (Apple M1 Max, made-up panel of 1,000 stocks, other jobs running beside it). One January fit on 98,777 rows took 13.5 minutes:
ridge under a second, trees 2.7 minutes, M2 45 seconds, M3 6.4 minutes, M3+ 3.7 minutes (nearly all of it the cross-fitting); a monthly
update 21 seconds. Projected from these figures: yearly 1 hour, H = 10 another hour, quarterly 1.5 hours, monthly 20 minutes, together
**about 4 hours**, and about 6 if M3 always uses all its 8 passes. The noise check comes before it and takes another 3 to 7 hours (40 wide panels, one to
four minutes each, then 32 panels;
4 minutes each on a quiet machine, up to 13 beside other jobs). `run_models.py --time` repeats the measurement.

**Trials.** One run. 5 models, 3 schedules, 2 horizons; 12 tests. Counts as one trial of the line `high_return` with its 12 tests and 20 shown
forecasts named in the register (purpose `dev`).

**Code.** `scripts/nl/tests_x_rs_short_models/`, `config/research/rs_short_models.yaml`. The run refuses without a frozen plan, without the
parent's `result.json` and without a passed noise check.

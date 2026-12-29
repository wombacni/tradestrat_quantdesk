---
id: ml_coin_week_rank_forward
title: "Coins ranked a week ahead, long and short with fixed, fully paid stakes: the unchanged rule on days that have not happened yet"
team: "research center, department models, round models-r03, on the head's order of 29 Dec 2026 (parent: ml_coin_week_rank_v2; amendment A13)"
published_evidence:
  - "Desk, ml_coin_week_rank_v2 (parent): FOR. 21.9% a year after costs in 2025 and 2026, largest loss 11.1%, p 0.017, read once; 17 of the 22 points from newly listed contracts, 9.5% without its three best coins"
  - "Desk, coin_neutral: AGAINST. Eight signals that make up much of this ranking made -0.27 in 2025 and 2026"
  - "Pang, Wang 2026, arXiv 2611.01951: AGAINST. A learned weekly ranking of coins falls to nothing once timing and coverage are right"
role: alpha
universe: "coins eligible on Binance spot by the rules of crypto_models that have a live USD-margined perpetual, dead ones included"
dataset: "ext/crypto_archive: Binance spot and USD-margined perpetuals (hourly and 5-minute bars, funding, positioning), days from 1 January 2027 on"
dev_start: 2022-01-01
dev_end: 2026-11-30
locked_start: 2027-01-01
locked_end: 2028-12-31
replication: []
benchmark: "zero after costs: equal money long and short; beside it Bitcoin, the coin trend and SPY"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "as the parent: 42 parts, each one 84th of the equity long and one 84th short; one net position a coin, fully paid by its own stake; nothing borrowed, nothing shared"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "AGAINST, and the plan ends, if the rule makes zero or less after costs on the judged days to 31 December 2027 or to 31 December 2028"
  - "not confirmed unless t is at least 2.373 at the first look or 1.678 at the last"
---
# ml_coin_week_rank_forward: only days to come can judge

**Status.** Written on 29 December 2026, before any day it judges; whether and at which commit it is frozen stands in `frozen.csv`. Second reading of `ml_coin_week_rank_v2` under amendment A13. **The one change is the days.** Rule, form, costs and words are the parent's.

**Plainly.** The ranking of coins made 21.9% a year in two years it had never seen. Was that luck? The rule now runs on unchanged, and is judged twice: after 2027 and after 2028.

## 1. What is known

- 2025 and 2026, read once: 21.9% a year, largest loss 11.1%, Sharpe ratio 1.63. Fair expectation by the skeptic, after the many forms tried before: **7 to 8% a year**, a Sharpe ratio near 0.5 to 0.6.
- Most of it came from newly listed contracts, in a falling market. Three coins made more than half.
- The number of coins falls. Fewest coins at a decision, by quarter from January 2025: 102, 87, 74, 54, 47, 43, 29, 35. The median fell from 90 in November 2025 to 40 in November 2026. Below 25 the rule does not trade; one more such fall and the plan ends without a word (section 5).
- **December 2026 is judged nowhere.** Its prices lie in the store, its days belong to no read, and the January fit learns from them.

## 2. The rule

`ml_coin_week_rank_v2`, section 2, form `stakes`, to the letter. Models: the fit of January of each year, made by the frozen functions on everything known 24 hours before 1 January, 00:00 UTC. All decisions of a year use its January's models. A second fit of a network can come out differently (another machine, another version of a program), so **the first complete set of a year counts;** its sum stands in `trials.csv`. The sets are kept as files (`week_rank_states/states.py`) and serve the depot and the looks alike.
No other form, no filter, no choice of coins is judged or proposed here.

## 3. Who is the judge

**The frozen programs, run over the archive at a look, with the kept models of each year.** Not the depot's daily series. The words were defined on these programs, their engine was rebuilt by a second person, and they do not depend on whether a service ran on a given night.

**The depot stands beside it.** At each look the two are compared from the day on which every living part of both was decided by the same models:

| | The depot shows the rule | Else |
|---|---|---|
| Daily correlation at least 0.98, return within 2 points a year, and at least 95% of the coins of each side equal, decision by decision, with the picks the depot stored on the day | said in one line | the cause is looked for, day by day, and named: data that came late, funding, a part not entered, a fault |

**A difference by itself does not move the word of the judge.** It says whether the depot's figures may be quoted as those of the rule. Two causes are faults of the judge: a mistake in the frozen programs, and **a value it read that was not published yet when the decision was due** (a file corrected or added later). Then both figures are shown and the worse word counts, as in the parent.
Against a fault that both share, closes and funding of 20 contracts, drawn by a fixed number, are compared at each look with a source other than the archive's files.

**What the depot is.** Simulated, 10,000 dollars at the start, on the owner's word. It buys in one go on 30 December 2026 what the rule would then hold, with the models of 2026: fitted a second time, equal to the read's in every forecast. It fills every order. At this size about half of the orders lie below the exchange's smallest. **So the looks judge the rule, counted in shares of the money, and not what a real account of 10,000 dollars would have got.**

## 4. Days and looks

**Decisions from 1 January 2027, 00:00 UTC. Judged days from 8 January 2027,** when the 42 parts are full; the read began in the same way. Parts decided before 1 January belong to the depot. They are in no judged book, and the last of them ends on 7 January, 21:00.
One book runs from 1 January 2027, empty at its start, to the end of the look. Last decision 31 December, 20:00; last mark 1 January, 00:00; open parts are marked, not closed; the funding stamp of that instant counts zero. Parts of 2027 live on into January 2028. The last look computes 2027 anew; days that differ are named, the word of the first look stays.

| | Judged days | t for CONFIRMED | One-sided p |
|---|---|---|---|
| First look | 8 January to 31 December 2027 (358 days) | 2.373 | 0.0088 |
| Last look | 8 January 2027 to 31 December 2028 (724 days), the first year included | 1.678 | 0.0467 |

The two limits together let a worthless rule pass in 5 of 100 cases. The first is stricter because half of the days say less. (The skeptic's own reckoning: 5.0%, and 3.5 to 5.5% with the 10 lags.)
A look is made between 10 January and 31 March after its period; later only with the reason named, on the same days. Until then nobody joins the judge's forecasts to outcomes from 1 January 2027 on; a January fit learns from them and shows none.

**Between the looks nothing counts.** The depot shows its value every day. A figure seen there is no result; nothing in rule, models, words, limits or dates is changed, ended or prolonged because of it. If the owner closes or changes the depot, this plan goes on without it.

## 5. The words

On the new days alone, in this order:

1. **AGAINST:** zero or less after 5 bp and half-spread. The plan ends, also at the first look. It says that the rule did not earn, not that it is worthless.
2. **CONFIRMED:** t at or above the limit of the look (Newey-West, 10 lags). At the first look the plan ends with it.
3. **WORTH WATCHING:** above zero at 5 and at 10 bp, a Sharpe ratio of at least 0.63 (half of the parent's check), and above zero without its three best coins. No proof.
4. **NOT SHOWN:** everything else.

After WORTH WATCHING or NOT SHOWN at the first look the plan goes on to the last. After the last look it ends with that look's word.

**How it is reckoned.** The parent's table "What the reader may not decide" holds wherever this page says nothing else. Return: mean daily net return times 365. Sharpe ratio: mean over standard deviation (n - 1) times the root of 365, no interest taken off. Without the three best coins: net contributions summed by asset over all judged days of the look, the three largest sums taken off. The second run with held jumps is made, and the worse word counts. The rest book is shown; if it makes less than half of the return, the parent's sentence opens the page.

**One clause of the parent is gone:** above zero without 10 and 11 October 2025. Those days lie outside. "Without the two best days" in its place would never have changed a word in 20,000 drawn cases, so it is not asked.

**Beside the words, no gate:** old and new days together, from 8 January 2025 (December 2026 left out). The old days were seen, so this figure cannot confirm anything. Also: each year, both sides, the largest loss, the number of coins, the part from contracts listed within a year, the depot.

**What gives no word, and no figure of return:** fewer than 25 coins at more than a tenth of the decisions of the judged days of a look (amended 29 December 2026, before any judged day: the frozen function takes nothing below 25, because it asks for five coins in each fifth; the parents' plans and the first text here said 20). This is said as NOT DECIDABLE. At the first look the plan goes on, at the last it ends. The count of coins says nothing of outcomes and may be looked at any time.

## 6. What the looks can decide

Drawn from the days and coins of the fully paid form in 2022 to 2024 and 2025 to 2026, blocks of four weeks, 20,000 draws, mean set to the true Sharpe ratio (`r03_looks.py`). Cases in 100:

| True Sharpe ratio | 0 | 0.5 | 1.0 | 1.6 |
|---|---|---|---|---|
| First look: CONFIRMED | 1 | 3 | 10 | 26 |
| First look: AGAINST | 53 | 32 | 15 | 4 |
| First look: goes on (WORTH WATCHING or NOT SHOWN) | 46 | 65 | 75 | 70 |
| **In the end: CONFIRMED** | **4** | **16** | **41** | **76** |
| In the end: WORTH WATCHING | 8 | 16 | 20 | 12 |
| In the end: AGAINST | 66 | 39 | 18 | 5 |
| In the end: NOT SHOWN | 23 | 28 | 22 | 8 |

- **At the fair expectation (near 0.5) the likeliest end is AGAINST, in 39 of 100 cases, 32 of them after the first year; a yes comes in one of six.** Two years can tell whether the rule is as good as the read said. They can hardly prove a modest one.
- That AGAINST ends the plan after one year costs CONFIRMED less than one case in 100 at every true ratio.

## 7. How a look is made

1. The look is entered in `locked_reads.csv`, on the head's written order, by somebody who built neither the rule nor the depot.
2. The archive is brought up to date; missing files are listed. **A raw file that the store holds is not loaded again,** also if the exchange has replaced it since (by 29 December 2026 it had replaced 858 positioning files of 2025). How many were replaced is stated.
3. `week_rank_v2` cuts the tables with its stops: rebuild of late 2024 without a differing cell; against the tables of the read at most 0.01% of the cells and 2% of the coins; the parent's counts of quality; holes and jumps by rule. **Above a limit: no figure,** report to the head. A fault of ours is mended and named and the look begins anew; otherwise it is NOT DECIDABLE. No limit is moved, no coin or day taken out by hand.
4. Forecasts come from the kept models, whose sums must be those of `trials.csv`.
5. The word is printed with the figures.

**The program of the look is not written yet.** It has to be written, and committed before 31 December 2027, before any judged day is opened by it. Its proof: on the days and forecasts of the read, with the read's settings, it must give the read's own daily series to the last digit.
**It changes these settings and no other:** the dates; the days left out (none); the limits of t of section 4, by `bench.stats.mean_t` with 10 lags, not rounded, in place of p 0.05; a folder of its own; forecasts from the kept models.

**Which code.** Looks and January fits run in a checkout at the frozen commits, with the package versions of its lock file; other work will change shared files. Newer are only `frozen.csv`, `locked_reads.csv`, `trials.csv` and the program of the look, outside the frozen folders. The models and the tables, forecasts and series of the read are kept in a second place to the end of the plan, their sums in `trials.csv`.

**When something is missing**

| Case | What happens |
|---|---|
| The archive ends for good: prices, funding or positioning are no longer published; its last day is the last that all three cover | the last look is taken on the days to there with the limit of 1.678, if they are at least 358; else NOT DECIDABLE |
| A file of single coins or days is missing | listed by name; the head decides before any figure whether the look goes on without them |
| A January fit is made late | it still sees only what was known 24 hours before 1 January; the judge uses it from 1 January, the depot from the day it has it. That is no fault of the judge: the days it learned from were known |
| A January fit is not made at all | made before the look from the same days, first complete set |
| A set of models is found faulty after its sum was entered | it still counts; a mended one is shown beside it, the worse word counts |
| A set is lost | made again from the same days, and named |
| The exchange changes the form of a file | only the reading is mended and the change is named |
| The lists of what is no coin | as they stand at the freeze; a new product that they miss is named and stays in |

Settings: `config/research/ml_coin_week_rank_forward.yaml`; rule: `config/research/ml_coin_week_rank_v2.yaml`; models: `scripts/research/center/models/week_rank_states/`. **Not tested here:** real fills, smallest orders, forced closing at the exchange's mark, delistings with short notice, failure of the exchange, taxes.

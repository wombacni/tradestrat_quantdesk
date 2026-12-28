---
id: ml_coin_week_rank
title: "Coins ranked a week ahead by three learners: long the best fifth, short the worst fifth, on Binance perpetuals"
team: "research center, department models, round models-r02 (approved by the head as a test in two steps on 28 Dec 2026)"
published_evidence:
  - "Desk, crypto_models (opened): FOR. The week-ahead mix ranked coins in 2022 to 2024, best less worst fifth on coins with a perpetual 88 bp a week (yearly fits) and 107 (monthly fits), before trading costs"
  - "Desk, coin_neutral (opened): AGAINST. Eight signals on the same exchange 1.69 in development, -0.27 in 2025 and 2026; half scored by trees -0.82"
  - "Pang, Wang 2026, arXiv 2611.01951 (text read by the lead through the fetch tool): AGAINST. A learned weekly ranking of coins falls from a Sharpe ratio of 2.08 to 0.01 once timing and coverage are right, 1.21 without one bad coin, 0.80 after 30/40 bp; to June 2022"
role: alpha
universe: "coins eligible on Binance spot in crypto_models that have a live USD-margined perpetual, dead ones included"
dataset: "stored forecasts of crypto_models (spot and perpetual inputs); ext/crypto_archive: Binance USD-margined perpetuals (hourly bars, funding, half-spreads)"
dev_start: 2022-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-12-24
replication: []
benchmark: "zero after costs: equal money long and short; beside it Bitcoin, the coin trend and SPY"
factors: []
headline: walk_forward
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "42 equal parts (six decision hours, seven days), each with one 42nd of the equity long and one 42nd short, equal amounts in the coins of a fifth"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "step 1: STOP, no read, if hurdle 1, 2, 5, 6 or 9 of section 7 is not met, or two or more of 3, 4, 7 and 8"
  - "step 2, if ordered: AGAINST if the net Sharpe ratio is zero or below"
  - "step 2: NOT SHOWN unless the one-sided p is at most 0.05 with and without 10 and 11 October 2025, the safe form is above zero, and the rest book keeps at least half of the main form's return"
---
# ml_coin_week_rank: does the week-ahead ranking of coins pay, long and short?

**Status.** Written on 28 December 2026, after the skeptic's attack, the checker's readings and the head's change of the gate, before any return of this book was computed; for its freeze see `frozen.csv`. Step 1 is the book on 2022 to 2024 from forecasts that already exist. Step 2 is one read of 2025 and 2026; only the head orders it, and nothing is built for those years before.

**Plainly.** Three learners ranked coins by their next week. The best fifth beat the worst fifth, but nobody has held both sides. Does that make money after fees, spreads and funding, and is it more than the book that has already failed?

**To stand at the top of the result page.** (a) The edge before costs on these years is known; step 1 is a test of whether it can be earned and what it is, not of whether it exists. (b) The week was chosen among three horizons after their figures were seen. (c) A pass of step 1 says nothing about whether the edge lasts (lesson 31).

## 1. What is new, and what was seen

Nearest: `crypto_models` (same forecasts, long only, spot), `coin_neutral` (same exchange, eight signals, long and short), `coin_premia`. New: both sides at the week-ahead horizon, on perpetuals. No new learner, input or window.
**Seen:** all spreads of `crypto_models` by model, horizon, schedule and year on spot; the week-ahead spread on perpetuals over the three years together; turnover, spreads and funding of the sides (`r02_arithmetic.py`); the rank correlation with the eight signals, 0.47 to 0.52. **Never seen:** any return of a book, and the spread on perpetuals by year.

## 2. The rule, as steps in this order

Tables: `nl_results/crypto_base/dev`, hourly, a row is the bar that ENDS at its time. h is a decision hour in {00, 04, 08, 12, 16, 20} UTC, every day from 1 January 2022. Everything of a decision uses rows up to h.

0. **Two holes in the archive, filled first.** 48 perpetuals have no bars for 72 hours from 26 February 2022, 01:00, and 49 none for 48 hours from 1 April 2022, 01:00, while the same coins traded on spot in every hour. In exactly these two spans, for exactly these contracts, open, high, low and close are those of the coin's spot bar
   times the ratio of perpetual to spot close in the last common hour before the span; the half-spread is the last one known; the hours count as traded. Funding stamps are in the archive's own files. Nothing else is filled. The code check of section 3 and the sister's figures over her own span use the unfilled tables.

1. **Forecasts.** From `forecasts.npz`, schedule `yearly` (fitted in January on everything known by then, used until December), horizon 168 hours, ridge M0, trees M1, network M2 (mean of five seeds). A coin takes part if it has a row there at this decision and all three values. That is the eligibility of `crypto_map` on spot, known at h.
2. **Mix.** Each forecast is ranked among the coins of step 1 (-1 to 1, equal values share the mean rank); the score is the mean of the three ranks.
3. **Neutral.** The score is ranked again (equal scores in the seeded random order of `evaluate.ordered`, called once on one table: all decisions of the six hours from 1 January 2022 to 31 December 2024, all 468 columns of the forecast file; single hours take their rows from it), and regressed over the coins of step 1 on a constant, the rank of own volatility, its square and the rank of beta; what is left is the final score. Volatility: standard deviation of hourly spot returns of 30 days. Beta: 60 days of 4-hour returns
   against the mean eligible coin, a quarter of the way to 1, between 0 and 3. Both as in `crypto_models`, by import (`make_grid`, `usual_takes`, `neutral`).
4. **Perpetual.** Of the coins of step 1 those stay whose perpetual traded in the 24 hours to h (`features.Perp`; if two contracts of a coin are live, the first in the table) and has a half-spread. Perpetuals quoted for 1,000 or a million coins need no change: only returns are used. The scores are not neutralised again.
5. **Fifths.** By final score over the coins of step 4: best and worst fifth (`readings.outer`). With fewer than 20 coins this part stays empty for its seven days.
6. **Size.** Equity E is marked at the close of the bar that ends at h. The part buys E / 42 spread equally over the best fifth and sells E / 42 short equally over the worst. 42 = six hours times seven days.
7. **Fill.** At the open of the hourly bar that begins at h + 1: a full hour after the data. This is the fill of `crypto_models`, so book and published spread are the same contrast; `coin_neutral` fills at the last trade before the same moment. If that bar has no trade, the coin is not entered and its money stays idle; the other positions do not change.
8. **Holding.** The number of units is fixed at the fill. Nothing is resized for seven days. The part is closed at the fill of the same hour seven days later. If that bar has no trade, at the open of the next bar with a trade.
9. **Netting.** Positions of all 42 parts in a coin are one position. Traded value at a fill is the absolute change of units times the fill price.
10. **Costs.** 5 bp plus the half-spread of the perpetual at the last row before the fill, on traded value; 20 bp where no half-spread is known.
11. **Funding.** At each stamp after the fill up to and including the exit hour: units held times the close of that bar times the rate; longs pay a positive rate, shorts receive it.
12. **A coin that stops trading while held** and does not trade again within these tables: closed at its last close, charged three times fee and half-spread. No notice of a delisting is used. A coin that pauses is marked at its last price.
13. **Marks.** Equity every hour at closes, last close carried. A day's return runs from 00:00 to 00:00 UTC. The book fills up during the first seven days; it is judged from **8 January 2022 to 31 December 2024 (1,089 days)**. Idle money earns nothing. Positions open at the end are marked, not closed.

**Main form:** steps 1 to 13, yearly fits, all six hours in one netted book with one equity, all coins with a perpetual, 5 bp. All six hours are held because the hour is a setting and the published figure belongs to 00:00 alone.

**A single hour alone** has seven parts of E / 7 each side, else the same.

**Safe form** (hurdle 2): the main form as an exchange would hold it, one net position a coin, each on its own margin.
- *Cap:* if after the fill the net short in a coin (all parts then alive, so without the one that leaves at this fill; longs taken off; at the closes of h) would lie above 4% of E, it sells only what is left to 4%, and the part's long side is reduced by the same money, evenly. The cap limits what a new part sells, not the net short itself: when a long part leaves or the price rises, the short lies above it (up to 5.2% of equity at standing prices, skeptic). A short of 4% that triples costs 8% of equity; that is an example, not a ceiling. The largest short is printed.
- *Mean entry price* of the net position: an increase averages in the fill price; a decrease leaves it; a change of side starts at the fill price.
- *Forced closing:* the margin is 40% of the position's value at its mean entry price. If the high of an hour after the fill lies 36% or more above the entry price of a net short, or the low 36% or more below that of a net long, the position is closed as if at 40% against the entry price: the whole margin is lost, no further fee. The hour of the fill counts. No funding is paid at the end of that hour. All living parts lose the coin, and so does a part decided before the closing and not yet filled; parts decided later may take it again.
- *Free cash* (only where cap and forced closing are both on): if the margins after a fill would pass 90% of E at h, the new part is scaled down on both sides until they do not. Days on which this happens are counted. The largest and mean share of equity bound in margins are shown.

**Words with one meaning.** *Return a year:* mean daily net return times 365, not compounded; every "half of" uses it. *Largest loss:* on compounded daily equity. *Mean coin:* equal mean over the coins of step 4 at 00:00 of the perpetual's return less funding, 00:00 to 00:00. *Own beta of a book:* slope of its daily returns before costs on the mean coin.
*60 largest:* of the coins of step 4 those with the highest median daily dollar volume of the perpetual over the 30 days to h. *Common coins:* the sister's own 60 (`crypto_signals.signals`) that also stand in step 4, about 55 a day.

**Small readings, settled with the checker's list before the freeze.** Ranks in single precision, as the imported code has them. One decision has no forecasts (24 March 2023, 12:00): its part stays empty. Units = money at h divided by the fill price. "Not known" half-spread: 5 + 20 bp. An ended coin is closed once, for the net position, in the first hour after its last trade.
The 60 largest: spans of 24 hours that end at h, a span without trades counts as zero; they keep the main form's score, as B does. E: her score goes through step 3 over the common coins. C and D: `z`, `weights`, `banded` and `book` of the sister on her fills, daily = rate 1, half way = rate 0.5. Her trees in C, D and E are fitted on the filled tables.
The 95% interval draws blocks of random length with a mean of 28 days (`bench.stats`); Newey-West as in `bench.stats`. All else, sentence by sentence: `notes/models-r02_checker_readings.md` and `models-r02_quant_build.md` of the department; where the two differ, this plan has the answer.

## 3. The gap: 2.1 by arithmetic against 0.55 to 0.71

The arithmetic (12.6 bp a day of edge, 2.4 of cost, volatility 17.6% from the interval of the published spread) gives a Sharpe ratio of 2.1. The trees of `coin_neutral` made 0.55 (daily) and 0.71 (half way) net, July 2021 to 2024. What may lie between, and the figure that shows it:

| Possible reason | What shows it | My guess |
|---|---|---|
| **The arithmetic flatters:** the spread is net of beta and the book is not; volatility comes from monthly means of overlapping weeks, not from days | the book's return before costs against the published spread; daily volatility against 17.6% | large: volatility 20 to 25% |
| **Universe:** 74 to 136 coins against the 60 largest; small coins carried most of the spot spread | the same forecasts on the 60 largest | large |
| **Construction:** equal amounts in fifths, seven days, against score over volatility, money and beta zero, renewed daily | our forecasts in their construction, theirs in ours | medium, either way |
| **Years:** theirs include July to December 2021 | theirs on 2022 to 2024 alone | small |
| **Forecasts:** more inputs, more coins to learn from, three learners | what is left; and the rank correlation of both with the next seven days on the same coins | medium |
| **A leak in ours** | the leak test below, before the freeze | unlikely, but so far shown for one month of ridge and trees only |

**The ladder**, all at 00:00, net at 5 bp, 8 January 2022 to 29 December 2024: **A** our forecasts, all perpetuals, our form. **B** the same on the common coins. **C** our forecasts (mix of step 2, ranked by the sister's `z`), common coins, her construction (`weights`, daily and half way). **D** her trees, common coins, her construction (daily and half way).
**E** her trees, common coins, our form. The result page prints A to E and the size of every step, A to B, B to C, C to D, and names the largest. Beside them D0: her trees on her own 60 and her own span.

**Leak test, before the freeze, no return.** `crypto_models` was checked with ridge and trees of one month at 00:00 only. Therefore: every price, volume, spread, funding rate and positioning value of bars that end after 8 January 2024, 00:00 is replaced by noise and the inputs are built again. Then
(a) the yearly fits of January 2024 of ridge and trees (168 hours), made again on the noisy tables, give the stored forecasts of the 43 decisions from 1 January to 8 January, 00:00, all six hours, exactly; (b) the stored networks of January 2024, five seeds, give theirs from the noisy inputs, largest difference 0.0001;
(c) network seed 1 is fitted again once on the clean and once on the noisy tables: both agree equally well with the stored forecasts of these days (rank correlations within 0.02 of each other); (d) the last outcome each of the three January fits may see is known at least 24 hours before its first decision. **If any fails, nothing is frozen.**
*Run on 28 December 2026, passed:* (a) largest difference 0 on 6,369 forecasts; (b) 0.00000009; (c) the fits on noisy and on clean tables are the same, both 0.835 against the stored one; (d) 26 hours in each of the three years.
*What it carries:* (a) and (b) are sharp. (c) shows that the fitting code uses nothing after the cut; that the stored network is its product rests on 0.835 against 0.69 for a start moved by rounding. The week 1 to 8 January is guarded by (d) alone. All nine stored yearly fits equal the forecast file the book reads (skeptic).

**Hurdle 9, "no error found", yes only if all hold:**
1. *Code:* the published spreads (88.03 and 106.69 bp a week) come out within 1.0 bp, and D0 gives 0.55 and 0.71 within 0.02. *Published spread:* as `describe.py`, column `spread_on_perpetuals`: decisions of 00:00, unfilled tables, neutral over the coins of step 1, fifths among those with an outcome on the perpetual, its return from fill to fill seven days later less funding, less beta times the mean, its own random order of ties.
   *Her trees:* the trees alone, as in the register's rows for 0.55 and 0.71 (`crypto_learn.py`), one panel at 00:00; not the half and half of `crypto_tree.tree_book`.
2. *Money:* at 00:00, unfilled tables, each part's gain before trading costs for each dollar long equals the published outcome of the same coins (best less worst, before beta), the mean of the signed gaps within **0.5 bp a day**, for each dollar the part was meant to buy; the mean size and the largest gap are printed. Leftovers (fills without a trade, late exits, ended coins) are counted. The part of the published spread that is beta is printed.
3. *Forecasts:* if C is more than 0.5 above D (mean of daily and half way), the rank correlation of our mix (step 2) with the next seven days, net of beta as in section 6, on the common coins at 00:00 is above that of her trees, one-sided p at most 0.10, whole weeks drawn in blocks of four. The figure is shown in any case.
4. *Fills:* every fill, in and out, 24 hours later (seven days are still held), the main form keeps at least 60% of its return before trading costs. This tests the fills, not a leak: a forecast that had seen the week would keep 86%.

If this hurdle fails, the result is **suspect**, however good (section 8). Four times yes means that no error was found; what explains the gap is the ladder's largest step, in words.

## 4. What is beyond the book that failed

- **The eight signals** by the formulas and least numbers of days of `crypto_signals.signals`, for every coin of step 4 at each of the six hours; her filter (60 largest, 10 million dollars, 60 days) is opened.
- **The rest book:** steps 1, 2 and 4, then step 3 once more **over the coins of step 4**, with the ranks of all **eight signals as eight separate regressors** beside volatility, its square and beta; a missing signal counts as the middle. Everything after is the same. Taking out only their mean would leave a tilt to momentum of 0.20, as eight it is 0.01 (skeptic, measured on ranks).
  *What it cannot do:* trees and network may use the same inputs in a bent way, and that stays in. "Beyond" means beyond a linear mix of the eight. Its names overlap with the main form's by 57%, so part of its return is the same money.
- **The known part:** the mean rank of the eight alone, made neutral in step 3 over the coins of step 4, traded in our form.
- **Regression:** weekly sums (Monday 00:00 to Monday 00:00 UTC) of the main form's net return on those of the `neutral` and the `trend` book of `coin_neutral` and of the mean coin, with a constant; Newey-West, four lags. The two sister books are rebuilt by their own plan (`prereg/coin_neutral.md`, `crypto_books.py`) on the filled tables to 2024, their positions marked every hour, so that all run on the same clock. Whole weeks only (155, from 10 January 2022). The constant times 365/7 is compared with the main form's return a year.

## 5. Forms that are run: the full list

| # | Form | Role |
|---|---|---|
| 1, 2 | Published spreads again, yearly and monthly; and by year | code check; description |
| 3 | **Main form** | hurdles 1, 3, 6, 8 |
| 4, 5 | Main at 10 bp; at 10 bp with twice the half-spread | hurdle 1; description |
| 6, 7, 8 | **Safe form**; cap alone; forced closing alone | hurdle 2; what each costs |
| 9 | Monthly fits | described, never chosen |
| 10 to 15 | Each of the six hours alone (seven parts) | hurdle 7; 00:00 is A |
| 16 | 60 largest, six hours | hurdle 4 |
| 17, 18 | Rest book; known part | hurdle 5; description |
| 19 to 26 | B, C (two), D (two), D0 (two), E | hurdle 9 |
| 27 | Filled 24 hours later | hurdle 9 |
| 28 | Trees alone (M1), main form | description |

Beside them, from the main form's own positions, no further form: long and short side; three size classes; years; months; share of the best ten days and three coins; the return on 60 largest inside it; funding and costs; exposure to the mean coin; the main form without 26 February to 8 March and 1 to 11 April 2022 (the holes and the week after). One stress: the largest short of each day triples within an hour (loss = twice its weight; the day's largest and the mean are shown).
**What the worst fifth is** (no returns): share of its coins that fell 30% or more in the 7 and in the 28 days before the decision, against all coins; if it is above half, the head is told.

**Not run, by name:** the 4-hour and 24-hour horizons and any mix of horizons; quarterly fits; tenths, thirds or rank weights; volatility weights in our form; other caps, margins or holding times; a trading band or partial steps; ridge or network alone; leaving out coins or periods by hand; the ranking without whichever signals failed later. Each form of the list is a row in `trials.csv` and in the register.

## 6. Figures given for every form

Return a year, beside it always the largest loss on daily equity (also in the first table of the result, and also where it passes), volatility, Sharpe ratio (daily, root of 365), before costs, cost and funding a year, traded a day, 2022, 2023, 2024, Newey-West t (10 lags). For the main form also a 95% interval of the Sharpe ratio (blocks of four weeks, 10,000 draws). Beside: Bitcoin, the `trend` book of `coin_neutral` and SPY (its trading days, root of 252) over the same days. "Before costs" is before fee and half-spread and after funding.
**Ranking by year:** mean over all decisions of the six hours of the rank correlation, over the coins of step 4, of the final score with the perpetual's return from fill to fill seven days later, less funding, less beta times the mean of these coins; decisions from 1 January 2022, years by the time of the decision.

## 7. The nine hurdles for step 2, and the gate

**Must be met, all of them: 1, 2, 5, 6 and 9. Of 3, 4, 7 and 8 at most one may be missed;** a miss is named in the first lines of the result and carried into the read as a warning.
*Set by the head of research on 28 December 2026, before any return of the book existed.* The first gate asked for all nine, with 1.6 and 1.2 in hurdle 1 and 20% a year in hurdle 2. Reason for the change: coins of 2025 and 2026 are read by many rules already, so a read costs little and a false stop much; strictness belongs where a false result would pass, in 5, 6, 9 and the read itself.
The largest loss in hurdle 2 went from 30% to 50% the same evening, on the owner's word that 30% is too strict; the number 50 is the head's.

| | Hurdle (net, 2022 to 2024, main form unless named) | Why this number |
|---|---|---|
| 1 | Sharpe ratio at least **1.3** at 5 bp and **0.9** at 10 bp | Locked years of the desk's programme kept 73% (median). With 1.3 the read confirms in 38 of 100 cases, with 1.6 in 50. 5 bp more cost about 0.33 |
| 2 | Safe form: at least **15% a year**, largest loss at most **50%** | the owner wants a high return and accepts a large swing for it |
| 3 | 2024 alone: Sharpe ratio at least **0.8** | the published spread was lowest in the last year |
| 4 | 60 largest perpetuals: at least **0.8** | otherwise it lives in coins where squeezes and thin books decide |
| 5 | Beyond the failed book and the trend: regression constant with t at least **2.0** and at least **half** of the main form's return; the rest book has at least **half** of the main form's return and a Sharpe ratio of at least **0.8** | what is left has to carry the result |
| 6 | Return above zero without the ten best days; at least **half** left without the three best coins | lesson 27; Pang and Wang's one coin |
| 7 | Each of the six hours alone at least **0.8** | lesson 32 |
| 8 | Rank correlation above zero in each year, and in 2024 at least **half** of the mean of 2022 and 2023 | lesson 33 |
| 9 | No error found (section 3) | otherwise a high figure is suspect |

*At least half* of a return of zero or less counts as missed. *Three best coins:* the coins (a coin's contracts together) whose positions, long and short, added most to the net return over all years are left out of the sum, nothing is put in their place. *Ten best days:* the ten highest daily net returns are left out.

**How often a true edge clears the gate** (random numbers; 20% volatility; the skeptic's assumed links between the books; forced closing taken to cost 10 points a year; 6 and 9 taken as met; `r02_joint.py`):

| True Sharpe ratio on these years | 0 | 1.0 | 1.6 | 2.1 | 2.5 |
|---|---|---|---|---|---|
| **Clears the gate** | 0.1 to 0.3% | 9 to 16% | **40 to 48%** | **70 to 75%** | 84 to 86% |
| The read confirms, if 73% lasts (first condition of section 9 alone) | 5% | 27% | 50% | 69% | 82% |

The first gate would have let 0, 5 to 8, 25 to 29, 48 to 51 and 62 to 64% through. A main form that is good only through the failed book, its rest worth nothing, clears the new gate in at most 3 of 100 cases. The limit of 50% on the loss hardly ever decides in this simulation, whose weeks are milder than those of coins.
**A stop does not say that the ranking is worthless, only that it does not earn a read.** The mean of the book is nearly known (12.6 less 2.4 bp a day); step 1 asks above all for its volatility, the cost of forced closing, and the overlap with the book that failed. Hurdle 2 needs a main form of roughly 27% a year.
*If forced closing decides,* the result says how much of it comes from old entry prices: the closings, and the money lost in them, that would not have happened from the price of the coin's last new part.

## 8. Verdicts of step 1, in this order

1. **SUSPECT:** hurdle 9 missed, whatever the others say. Stop; the cause is looked for; the other misses are listed.
2. **STOP:** the gate of section 7 is not met. The entry says which hurdle, in money. No second version on these years; the read stays closed.
3. **GO:** the gate is met, with a warning if one of 3, 4, 7 and 8 is missed. The head decides on the read.

No hurdle and no gate is moved after the first figure. A fault in the code is mended, the run repeated with the reason in its rows, rows and files of both runs kept. Every real run leaves a row before it computes anything.

## 9. Step 2, if ordered

One read, decisions from 1 January 2025 to the end, judged from 8 January 2025 to 24 December 2026, open positions marked as in step 1, by an `rc-checker` with no part in step 1. Same rule, same settings; yearly fits of January 2025 and January 2026 by the frozen code of `crypto_models` (`7eb950ff3371`: choices on the last fifth of the days, gap of 24 hours, five seeds), on all data known by then.
- **CONFIRMED**, all of: one-sided Newey-West p (10 lags) of the main form at most 0.05, which needs a Sharpe ratio of about 1.17; the same without 10 and 11 October 2025; the safe form above zero; the rest book with at least half of the main form's return.
- **AGAINST:** main form zero or below. **NOT SHOWN:** everything else.
- Always shown: the safe form in money; both sides; rank correlation by quarter; share of step 1's Sharpe ratio kept.
- *Not blind:* the same coins and days were read for eight signals, trend, regional demand and carry. Known: the mean coin fell, shorts paid, the neutral book failed. Tier B at most.
- *Power* of the first condition alone: 716 days meet it at a true Sharpe ratio of 1.77 in 80 of 100 cases, at 1.2 in 51, at 0.8 in 30; all four together less often.

Its size (inputs, disk, hours) is stated in the round page, not built.

## 10. Limits

One exchange. Two spans of 2022 rest on spot prices. Orders small enough to fill at the open plus half-spread. No order book, no exchange failure, no forced closing of winning shorts by the exchange (as on 10 October 2025), no margin raised by the exchange. In the safe form an entry price can be weeks old, since a renewed position keeps it, as on an exchange. Step 12 knows from the tables that a coin will not trade again; this moves the day of a cost, nothing else. Inputs partly come from perpetual positioning, which hardly exists before late 2021. The three learners were chosen as a mix before their results; the week was not.

Settings: `config/research/ml_coin_week_rank.yaml`, part of this plan. Code: `scripts/research/center/models/week_rank/`. Before the freeze it runs on made-up markets only.

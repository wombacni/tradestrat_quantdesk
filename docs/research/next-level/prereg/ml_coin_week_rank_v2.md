---
id: ml_coin_week_rank_v2
title: "Coins ranked a week ahead, long and short with fixed, fully paid stakes: one read of 2025 and 2026"
team: "research center, department models, round models-r02 (second version on the owner's word of 28 Dec 2026, amendment A13)"
published_evidence:
  - "Desk, ml_coin_week_rank (parent): FOR and AGAINST. 40.3% a year, largest loss 23.8% in 2022 to 2024 at 1.85 times the money; four of nine hurdles missed, half to two thirds of it the eight signals of coin_neutral"
  - "Desk, coin_neutral: AGAINST. Those eight signals -0.27 in 2025 and 2026; half scored by trees -0.82"
  - "Pang, Wang 2026, arXiv 2611.01951: AGAINST. A learned weekly ranking of coins falls to nothing once timing and coverage are right"
role: alpha
universe: "coins eligible on Binance spot by the rules of crypto_models that have a live USD-margined perpetual, dead ones included"
dataset: "ext/crypto_archive: Binance spot and USD-margined perpetuals (hourly and 5-minute bars, funding, positioning); forecasts of crypto_models"
dev_start: 2022-01-01
dev_end: 2024-12-31
locked_start: 2025-01-01
locked_end: 2026-11-30
replication: []
benchmark: "zero after costs: equal money long and short; beside it Bitcoin, the coin trend and SPY"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: zero
sizing: "42 parts; each puts one 84th of the equity into longs and one 84th into shorts; one net position a coin, backed by its own stake at 100% of its value at entry; nothing borrowed, nothing shared"
lag: 1
ppy: 365
max_tier: B
falsified_if:
  - "check on 2022 to 2024: no read without the head's word if the form of this test makes less than 15% a year; none at all if the engine has a fault"
  - "read: AGAINST if the fixed-stakes form makes zero or less after costs"
  - "read: not CONFIRMED unless its one-sided p is at most 0.05 and it stays above zero without 10 and 11 October 2025"
---
# ml_coin_week_rank_v2: the same ranking, held as the owner would hold it

**Status.** Written on 29 December 2026, eighth draft, after four looks of the skeptic, a second person's readings and the head's decisions on the form and on the words of the read, before any figure of this version. For its freeze see `frozen.csv`. Nothing of 2025 or 2026 has been opened or built for these forecasts.

**Plainly.** The same coins are bought and sold short as in the first version. But every position is paid in full with money of its own: nothing borrowed, nothing shared, no more in the market than is in the account. Does that make money in the two years for which these forecasts were never tried?

**Why there is a second version.** The first plan said for this outcome: "STOP, no read", **"the read stays closed"** and "No second version on these years". The owner decided otherwise on 28 December 2026, after seeing the result: *"Ich möchte die Strategie trotzdem weiter untersuchen das ist zu knapp an der Hürde."* Amendment A13 allows a second version when he asks for it.
**This overrides all three sentences of the first plan openly.** The first verdict (SUSPECT; 2, 3, 5 and 9 missed; STOP by the second person's figures) stands. "Too close" fits hurdle 2 (14.6 of 15% asked). Hurdle 5 was missed by far (the rest book kept 32% of the return, 50 were asked), and version 2 cannot change that.
The conditions of A13: own id, parent named, one change, all trials of the line counted (the result states a deflated Sharpe ratio over all of them, and their number), "not blind", tier B at most.

**The one change** (owner, the same evening): *"geh davon aus dass man einfach einen festen Einsatz eingeht den man nicht mit anderen Einsätzen teilt"*. Fixed stakes, fully paid, in place of positions of twice the money.

**To stand at the top of the result page.** (a) Version 2 mends how positions are held. **It does not mend why the first version was stopped:** of its 40 points a year 13 to 20 were new, and the rest book lost 17% in 2024. (b) The eight signals that make up half to two thirds of the ranking are known to have failed in 2025 and 2026. (c) **The claim is only that this form made money after costs in 2025 and 2026, not that the learning did.** If the rest book makes less than half of the return, the first lines say that the gain is the known signals and not the learning. (d) Odds put down beforehand: CONFIRMED 11, WORTH WATCHING 10, NOT SHOWN 32, AGAINST 47 of 100 (section 6).

## 1. What was seen before

- *2022 to 2024:* everything of the first version, 28 forms and 25 described checks. The check of section 4 is therefore no evidence.
- *2025 and 2026:* the same coins and days for eight signals (`neutral` -0.27, before costs 0.45), her trees (-0.82), trend (0.81), American demand (1.07), carry. Known: the mean coin fell, shorts paid. **Never seen:** these forecasts, or any book on them, in these years.

## 2. The rule

**Of the first plan steps 0 to 5 (which coins), 7 (fill), 8 (seven days) and 9 (netting) are unchanged:** forecasts (yearly fits), mix, neutral score, perpetual, best and worst fifth, six decision hours a day, fill a full hour later, units fixed for seven days, **one net position a coin over all 42 parts, only its change is traded.** Changed is what stands behind a position. The numbers 6 to 12 below replace the first plan's 6 and 10 to 13:

6. **Size.** Equity E is marked at the close of the bar that ends at h. The part puts E / 84 into the coins of the best fifth and sells E / 84 of the worst, equal amounts a coin. The parent put E / 42 on each side. So the stakes at entry are at most as large as the account, not twice as large.
7. **The stake.** Every position is backed by its own money at 100% of its value at entry: a long costs its price, a short lays down as much as it sells. An increase adds a stake at its own fill price, so the mean entry price moves. A decrease pays back stake, gain or loss and booked funding in proportion. A change of side closes the old position and starts a new one at the fill price.
   A stake belongs to its coin alone: no other position can draw on it, and it draws on no other. Nothing is borrowed, nothing topped up.
8. **Free money** = equity less all stakes with their open gains, losses and funding. New stakes and all costs are paid from it. At a fill, in this order: the limit of step 11 is tested at the open; then the part that is due and the new part are booked as **one net change a coin**. The new part comes in whole if free money after all changes and costs is not below zero, else with the share, the same on both sides, that halving between 0 and 1 finds in 40 steps, else not at all. Days with a share below 1 are counted.
   *Two exceptions:* a leaving part can lay bare a position on the other side that needs a stake, and what is paid back can be worth less than its costs. If free money does not cover that even without the new part, it goes below zero. Every such case is counted and printed with its size; **if there are more than five, or one of more than 1% of the equity, the page says that "nothing borrowed" was not kept.**
9. **Costs** as in the parent: 5 bp and the half-spread of the last row before the fill on what is really traded; 5 + 20 bp where no half-spread is known.
10. **Funding** at every stamp after the fill, booked to the stake: received funding adds to it, paid funding eats it. A stamp that asks for more than the position is worth takes what it is worth (counted).
11. **A stake can be lost, and no more than that.** The exchange closes a position when its stake with gain, loss and funding falls to the maintenance margin, m = 5% of its value at the present price. For a short that is a price of **(2 + f) / (1 + m) = 1.905 times the mean entry price** (f: booked funding as a share of the stake, below zero if paid on balance). For a long it is -f / (1 - m) times the entry price: practically never.
    Tested first at the open of every hour, before anything is paid back, then with the hour's high for shorts and its low for longs, from the hour of the fill on, before the funding of that hour. **What the position is worth in that hour (stake, open gain or loss, booked funding) becomes zero, no fee,** wherever the price goes afterwards. So nothing is lost twice and no stake loses more than itself. All living parts lose the coin, and so does a part decided before the closing and not yet filled; parts decided later may take it again (as in the parent's safe form).
12. **A coin that stops trading for good** is closed at its last close, charged three times fee and half-spread. **Marks** every hour at closes; a day runs from 00:00 to 00:00 UTC. Open positions are marked at the end. Idle money earns nothing.

*Why 5%.* **Source: a third party's table,** the public copy of Binance's margin tiers kept by an open-source project. Binance's own pages were not readable for a program and were not read. The table shows, for small positions, 0.4 to 2% in large and middle coins, up to 3% in small ones in 2022 to 2024 and 5% in one contract in October 2025; many small ones have 5% at the end of 2026, a few more (`notes/models-r02_margin_rules.md`).
5% for every coin is at or above every rate seen to 2025 and is the plan's choice, no rule of the exchange; for 2026 the table shows 8, 10 and 16.7% on a few contracts. At 3% the point would be 1.94; at 10% it is 1.82 (stress line), at 16.7% 1.71.

*An old entry price* (a position that is renewed for weeks keeps its mean) cost the parent's safe form most of its closings, at a limit of 36%. At about 90% it should matter little; the closings owed to it are counted as there.

## 3. Forms

| Form | | Where |
|---|---|---|
| **Stakes** | steps 0 to 12: **the form of this test** | check and read |
| Stress | m = 10% | check and read, described |
| Cap | a new part sells no short that would bring the net short in a coin above 4% of E; the long side is cut by the same money | check and read, described |
| **The dearer way** | every part keeps its own stakes and entry prices, nothing is netted, every stake pays fee and half-spread in and out. Nobody would hold it like that on an exchange, which keeps one position a coin | check and read, described; **no condition hangs on it** |
| At 10 bp | the form of this test with a fee of 10 bp a side | read: part of WORTH WATCHING |
| Rest book | the eight signals taken out one by one, as in the first plan, held with stakes | read, described, named in the first lines |
| Known part, 60 largest | as in the first plan, held with stakes | read, described |
| **Leverage, own margin** | twice the size (E / 42 a side for each part), every position backed at 50% of its value at entry; a short is closed at (1.5 + f) / 1.05 = **1.43 times** the mean entry price, a long at (0.5 - f) / 0.95 = 0.53 times (f here as a share of the value at entry); its stake is lost; all else as in steps 6 to 12 | read, described |
| **Leverage, shared margin** | the main form of the first version unchanged, at twice the size, **without any forced closing** and labelled so. Beside it one line: whether the account, with every short at the hour's high and every long at its low at once, ever fell to 5% of its positions | read, described |

*Leverage* is shown because the owner wants to know what it would add (29 December). Neither form is a gate, and none is chosen after the figures. In plain words: twice the size doubles gain, swing and loss alike; the gain for each unit of risk stays what it was, before lost stakes.

*Arithmetic, no form:* the return on the money at stake (mean daily gain over mean stakes).
*Not run:* other shares of the equity, other holding times, cross or shared margin, a stop, any choice among the forms. **Monthly fits are left out of the read:** a further version without a claim, seen beside the read, only invites choosing afterwards; it looked better in development.

## 4. The check on 2022 to 2024

**Seen data. It decides two things only:** that the engine has no fault, and whether the form of this test makes 15% a year or more.

*Expected, written down before (second reckoning, after the head's correction):* the first version made 48.5% before costs and paid 8.3. Half the size: 24.3 less 4.2 is 20.1. Lost stakes: 0.4 to 0.8% of the weeks of all coins pass 1.905 times the price, which costs a book like this some 2 to 3 points a year (skeptic). **So about 17 to 18% a year, at a swing of about 15%, a largest loss of about 12% and a Sharpe ratio of about 1.2.** The dearer way trades 0.29 of the equity a day instead of 0.17 and should end about 3 points lower.
Below 15% nothing goes on by itself: the figure and the return at stake go to the head, and he decides. **That is no gate:** only a fault in the engine stops the read for certain.
**A second person** (the reader of section 5) rebuilds steps 6 to 12 with own code from this text and makes the check again. The read starts only if both agree: daily correlation of the stakes form at least 0.999, return within half a point a year, the same positions lost. Steps 0 to 5 were rebuilt by a second person for the first version (daily correlation 1.00000), so they are taken over.

*No fault* means: made-up markets and hand cases pass; stakes, open gains, funding, costs and free money add up to the equity to 1e-9 in every hour; free money is never below zero but for the exception of step 8; no position loses more than its stake; and **with no closing, no limit on free money and E / 42 a side the engine gives the first version's daily returns to 1e-9.**

## 5. The read

**One read, by an `rc-checker` who had no part in step 1 or in this plan, on the head's written order.** Decisions from 1 January 2025, 00:00, to 30 November 2026, 20:00; judged from 8 January 2025 to 30 November 2026 (692 days), last mark 1 December, 00:00.
**Why not to 24 December:** the archive's list of file names ends with the funding of November 2026 (the exchange publishes it by month), while prices go on to 24 December. Without funding the last weeks would be wrong. Known from file names alone, no file was opened. December 2026 stays unread.

- *Forecasts:* yearly fits of January 2025 and January 2026 by the frozen code of `crypto_models` (`7eb950ff3371`): choices on the last fifth of the days, gap of 24 hours, five seeds; everything known by then. The fit of January 2026 may learn from 2025.
- *Two programs.* The first builds inputs, fits and forecasts and joins no outcome to them. **The first complete set of forecasts counts:** its hash and time go into `trials.csv` before the second program reads it. A fit that breaks off is made again; the row of the new start gives the reason. (A network cannot be fitted twice with the same result: 0.835 in the leak test.) Equal scores are put in random order in one call on one table: all decisions of the read that the new forecast file has (hours in which the exchange stood still are missing), all its columns.
- *Tables:* the same functions that cut the tables to 2024, on the raw files of 2025 and 2026. **Before they open such a file** they rebuild October to December 2024 from raw files, and every column must equal the stored tables; and they pass a made-up spot file with stamps in microseconds, which the exchange uses from 2025 on.
  **After the read is entered and before any figure:** closes and funding of the new perpetual tables are compared with `nl_results/coin_neutral/panel`, cut by other code for the same days: at least 99.9% of the coin-days equal to 0.01%, every other one listed with its cause.
- *Jumps:* a price more than threefold away after a pause of at least one hour without a trade starts a new coin on that hour, on spot and on perpetuals; without a pause it is a move of the market and is booked. **The rule alone decides, no jump is judged by hand;** all are listed. If a position is held through a jump that the rule calls a new unit, every figure is given once more with that jump booked; if the two disagree on the verdict, the worse one counts.
- *What is no coin:* the list of `config/research/crypto_base.yaml` as it stands since 26 December 2026; it already names the products of 2025 and 2026. It is not changed for the read.
- *Holes:* an hour in which at least 20 perpetuals have no bar, although each of them traded before and trades again later and its coin trades on spot in that hour, is filled for these contracts as in step 0 of the first plan and listed. Nothing else is filled. (The check keeps the two spans of the first plan.)

**What the reader may not decide.** Settled before the freeze, from a second person's list (`notes/models-r02_checker_readings_v2.md`):

| Point | Settled |
|---|---|
| Who writes the programs | The builder, before the freeze, proved on made-up files of 2025. The reader runs them and changes nothing |
| A fault found after figures were printed | The first figures stay. Both are shown, and **the worse verdict counts** |
| The comparison of the tables | Made after they are cut and **before the fits**. Closes: relative 0.01%, coin-days with a trade in both; funding of a day: absolute 0.01%. Days that only one side has are listed apart. **Below 99.9%: STOP** |
| What that comparison does not see: spot, opens, highs and lows, costs, positioning, funding missing on both sides, faults of the reading code that both share | Counts on the new tables, before the fits, by half-year, for the kept coins; limits in the settings, set by the skeptic at two to six times the worst half-year of 2022 to 2024: bars whose high and low do not hold open and close 0.1%; opens more than 2% from the last close 0.5%; days on which perpetual and spot move more than 3 points apart 0.5%; perpetual hours without a half-spread 3%, without open interest 5%; perpetual days without funding 4%. **Above one of them: STOP.** What both miss, a fault that is the same on spot and perpetual, stays possible |
| **A STOP** | No fit, no figure, report to the head. Two ways are open. (a) The fault is in our tables or our code: it is mended, the text of this plan stays, the code is frozen again, and everything begins anew; what the old code left is set aside by the program. (b) Otherwise the read ends without a figure. **No limit is moved, no coin and no day is taken out by hand** |
| The text of this plan | Not a letter changes once the read is entered: the entry hangs on its hash |
| A run that breaks off | A word that stands in `trials.csv` counts as a verdict, also without a result file. The first program goes on where it stopped; its row says why it was started again |
| Inputs of the last 17 days of 2024, made in the old and in the new way | Expected: none differs. Any other number is reported to the head before the books |
| The jump rule | Last close before the pause against the first open after it, hourly bars; more than 3 times or less than a third; a pause is at least one whole hourly bar without a trade |
| Order of the two rules | Holes are filled first; then the jump rule runs on the filled tables. A filled hole is no pause |
| What the first program may show | Counts, rows, times and hashes. **No choosing loss of a fit and nothing else that speaks of outcomes:** the fit of January 2026 is chosen on days of 2025 |
| End of the tables | Cut at 1 December 2026, 00:00; "never trades again" is judged there. The funding stamp of that instant lies in the December file and counts as zero |
| Raw files that are planned and missing on the disk | The first program stops once and lists them. It goes on without them only on the head's written word, and the list stands on the result page |
| Inputs of the forecasts | Built on the tables **without** filled holes, as those of the first version were. The jump rule and the book read the filled ones |
| Order of the coins in the forecast file | The 468 of the old file, then the new ones; it has no effect but on the drawing of equal scores |
| A day that differs in the comparison | Its cause is one word: close, funding, only ours, only theirs. No further search before the stop or the fits |
| Who enters the read | The reader himself, once, in `locked_reads.csv`, naming the head's order by its date and its place in the journal |
| A position held through such a jump | Main run: the old coin ends at its last close (step 12). Second run: all such jumps booked at once, the position goes on in the same column and its stake is tested at the new price; forecasts unchanged. The worse verdict counts |
| The rest book | One regression with all eight ranks as eight separate regressors (first plan, section 4), not one after the other. Signals from daily panels cut at each of the six hours from the same new tables as the book |
| Which code | Today's tree, named by the frozen commit. The leak test of the first version showed that it gives the stored fits of `7eb950ff3371` exactly. One date lock (`crypto_base.readings.LOCKED_FROM`) is moved, in memory only, and named in the result |
| History | The stored tables to 2024 stay as they are; hours from 1 January 2025 are added behind them, with 2024 as run-up for windows. Both fits see one set of columns |
| Fits | On the graphics chip as before, seeds 1 to 5; an outcome counts only if known 24 hours before the first decision of the year |
| "Return", "zero or less", "half" | Mean daily net return times 365 |
| p | One-sided, from the t of `bench.stats.mean_t` with 10 lags. "Without 10 and 11 October 2025": the two days are left out of the daily series |
| Stakes lost | Net positions closed, over all net positions opened; money = their worth at the last mark before |
| Share of the first version left | Sharpe ratio of the stakes form in the read over that of the stakes form in the check; the first version's main form beside it |

*Booking, for whoever programs it:* the worth of a position at price x is stake + units x (x - mean entry) + booked funding. An increase leaves the booked funding, a decrease takes its share of everything with it, a change of side pays out the whole worth first. A closing takes the coin from all living parts and from a part decided before that hour. "The same positions lost" means the same coin, hour and side. A stamp in an hour without a trade uses the last close.
In the dearer way only the one stake is lost, and free money is common.

**Verdicts.** One claim: **the form of this test makes money after costs in 2025 and 2026.** Read in this order:

1. **AGAINST:** zero or below at 5 bp.
2. **CONFIRMED:** one-sided p at most 0.05 (Newey-West, 10 lags), and still above zero without 10 and 11 October 2025.
3. **WORTH WATCHING:** not confirmed, but above zero at 5 and at 10 bp, a Sharpe ratio of at least half of what the same form had in the check of 2022 to 2024 (unrounded, the builder's run), and above zero without its three best coins (first plan, section 7). **It is no proof, and the page says so.** It leads to one thing only: the head puts the unchanged rule before the owner as a simulated book on days to come.
4. **NOT SHOWN:** everything else.

"The worse verdict" goes by this order: AGAINST, NOT SHOWN, WORTH WATCHING, CONFIRMED. Beside either of the two good words stand both figures: without the two days and without the three best coins.

**Shown, no gate:** return and largest loss of every form side by side; rest book, known part, 60 largest, stress, cap, the dearer way, both forms with leverage; both sides; stakes lost; rank correlation by quarter; 2025 and 2026 apart; share of the first version's Sharpe ratio left.
**If the rest book makes less than half of the return, the first lines of the page say that the gain is the known signals and not the learning.**

*Why these words.* The conditions of the first plan (p with and without two days, the safe form, the rest book with half of the return) together would have confirmed in at most 14 of 100 cases if 2022 to 2024 had come again unchanged. A test that can hardly say yes is not worth a read. The head replaced them on 29 December 2026, before any figure of this version. **That makes a yes easier, and the claim smaller:** it no longer says that the ranking is more than the failed signals.
The p is asked of the form that would be held; half the size leaves a Sharpe ratio as it is.

**After the read:** head and department start no third version on these years, whatever comes out; the first plan promised the same, and the owner may decide otherwise, openly. If CONFIRMED: tier B at most, and the rule goes on unchanged in the desk's own simulated account if the head and the owner want it. In every other case the line of learned coin rankings is closed for research; with WORTH WATCHING the unchanged rule may still be put before the owner as a simulated book.

## 6. What the read can decide, and the odds

Drawn from the first version's days and coins, halved and less 2.6 points a year for lost stakes (18.1% a year, Sharpe ratio 1.24), in blocks of four weeks, 20,000 draws (`r02_v2_words.py`; no figure of this version). "Without two days" is taken as without the two best.

| Of what 2022 to 2024 had, there is | CONFIRMED | WORTH WATCHING | NOT SHOWN | AGAINST |
|---|---|---|---|---|
| nothing left | 4% | 8% | 35% | 53% |
| half left | 24% | 18% | 40% | 19% |
| 73% left (the desk's usual) | 40% | 18% | 33% | 9% |
| all left | **60%** | 14% | 23% | 3% |

- **Even with nothing left, CONFIRMED or WORTH WATCHING still comes out in 12 of 100 cases. So WORTH WATCHING is no evidence by itself;** it earns a simulated book and nothing more.
- **By the skeptic's judgement the likeliest single outcome is AGAINST (47 of 100).**
- With half left, NOT SHOWN is the likeliest answer: it would not refute the ranking.
- **More is known than usual.** Half to two thirds of the ranking are signals that made 0.45 before costs and -0.27 after them in these two years, and the rest had faded to nothing by 2024.
- **Odds: CONFIRMED 11, WORTH WATCHING 10, NOT SHOWN 32, AGAINST 47 of 100.** The same drawing under the skeptic's judgement of the true Sharpe ratio (around 0.1, spread 0.5). A judgement, no measurement. Earlier figures (7, then 4 for CONFIRMED) belonged to earlier conditions.

*What speaks for the read:* the owner asked for it; no other plan waits for these forecasts on these years; they are the only years on which this ranking was never tried; and the answer closes the line either way.

## 7. Limits

One exchange. Small orders at the open plus half-spread. Mark price taken as the last trade of the hour's high and low (stricter than the exchange's mark). No closing of winners by the exchange, which matters for shorts on 10 October 2025: hence the verdict without these two days. A stake in a perpetual is still a claim on the exchange. Taxes are not counted. The maintenance rate is a strict choice after a third party's table.

Settings: `config/research/ml_coin_week_rank_v2.yaml` and, for everything not named there, `ml_coin_week_rank.yaml`. Code: `scripts/research/center/models/week_rank_v2/`, with steps 0 to 5 by import from `week_rank/`, which stays as frozen.

# momentum-r08: bad results sold short in the opening auction itself

Stage: `testing` finished, handed in for `result_review` on 31 December 2026, 15:55 UTC. **The look is spent; the order is stopped.**

## What I change after the last feedback

- Round 7 ended on paper because no size stood behind a pair. This round begins with the desk's own figure and asks what of it a fixed order can keep.
- The expected effect is worked out **for the contrast that would be tested** (fault of round 2): the official opening auction, not the first bar and not 9:31.
- What the record already says about the opening is quoted before anything is planned.

## What the memory says

Searched: opening auction, sold short at the open, limit-on-open, Rule 201, earnings morning short, results drift within the day.

- **The opening price has been looked at already.** The row `cut: down heavy, earnings` in `scripts/research/search/pressure/trials.csv` (27 December 2026) carries, beside the 54.7 bp from 9:31, the same cases from the **open of the first minute bar: 45.2 bp** over like shares before costs. So the first minute went about 10 bp **against** a seller in the opening. For Nasdaq shares that bar opens on or beside the auction price; for the NYSE often not. "Never asked" holds for the official auction, not for the open.
- The same row: from 9:36 19.5, from 10:01 6.7. Mean of the days 47.5 with t 3.4, so its error is about 14 bp a day of five years.

## Method of the bill, fixed before it was computed (31 December 2026)

- **Scatter:** the cases' own auction-to-auction moves of 2017 to 2021 less like shares (same day, list and third of volatility, at least five, no case). **Every day gets one random sign before anything is added up**, drawn without a seed and not kept; printed are only spreads and shares of large moves of either sign. No mean, no median, no sign.
- **Closed years:** no price after the opening is read. Their scatter is that of the open years, stretched by the shares' own swing over the 60 days before.
- **Chance:** one-sided 5%, true effect stated net of cost. **Cost:** larger of 7 bp and 1 + 50 x root(place in percent of the usual day's dollars), as in `ef_gap_auction`; twice beside it.
- **Expected for the auction:** 45 bp before cost (first bar, known), so half of it is 22.

## Sources read

One scout ([note](../notes/momentum-r08_sources.md)). Read again by the lead: the rule's text at Cornell, the Nasdaq page in its own PDF, the abstract of Dubach.

- **Rule 201 does not bind on the day itself.** It needs a trade 10% under the last close in regular hours; a fall before the bell does not start it. It then holds for the rest of that day and the next (17 CFR 242.201(b)).
- **It does bind when the share fell 10% the day before.** There is no exception for auctions. Nasdaq: a short sale takes part in the opening only if the auction price is above the best bid ([FAQ](https://www.nasdaqtrader.com/content/marketregulation/regsho/regshoFAQs.pdf), 2011). One user's opening order was cancelled at Alpaca for this reason (forum, 2022). The wording for the NYSE main board was not found. So: no order in these cases, 12 in five years.
- **The size has no source.** Nobody was found who shows open to close after bad results since 2015, or compares the auction with a minute later.
- **Against.** Dubach (arXiv 2611.39750, November 2026, not reviewed): 29,907 results in the S&P 1500, December 2016 to September 2026: on average over good and bad news what has moved by the official opening neither goes on nor turns back (slope 0.94 to 1.06, read by the scout). Bad news with heavy trading is not shown apart there.
- Borrowing on such mornings: nothing found for the S&P 400 and 600.

## The count

[Table](../notes/momentum-r08_count.txt). The old cases are met: 1,806 on 752 days with the old reading, on record 368 a year on 751 days (that is about 1,793).
**The form an order can use** looks at bars ended by 9:27 and at results filed by then.

| Falls with results | 2017 to 2021 | 2022 to 2026 (counted only) |
|---|---|---|
| Cases, separate days | 1,713 on 741 | 2,999 on 859 |
| By year | 344, 359, 423, 267, 320 | 371, 545, 613, 720, 750 (to 11 December) |
| NYSE, Nasdaq, unknown | 975, 738, 0 | 1,633, 1,292, 74 |
| S&P 500 and Nasdaq-100, 400, 600 | 992, 349, 372 | 1,630, 668, 701 |
| Fell under Rule 201 the day before | 12 | 20 |
| Most in a day; days with more than ten | 9; 0 | 20; 43 |
| Both official prints; opening print of a usual size | 1,713; 1,712 | Nasdaq-100 only: 638 on 400 days |

- **The number doubles after 2021,** because more is traded before the bell. "Over 2% of a usual day" is no longer as rare as when the signal was found.
- **215 of the 975 NYSE cases opened at 9:32 or later.** There the "sale at 9:31" of `P05` came before the auction, not after it.
- Mirror (rises with results): 1,908 on 762 days; 2,661 on 815 days.

## The judge in the closed years

| Price that could be used | Cases, days | Fault against the official opening, 2017 to 2021 |
|---|---|---|
| Exchange's own auction (Databento, Nasdaq-100) | 638 on 400 | none |
| First bar or bought opening, Nasdaq | 1,292 on 587 | 13 or 10 bp mean size; on falls without results 3 bp too high, which flatters a short sale |
| The same, NYSE | 1,633 on 688 | 55 or 47 bp mean size, 58 and 56 in 100 cases over 20 bp; on falls without results no lean (-0.7 and -0.6, errors 2 and 3) |

A market order has no limit that a false price could pass, so the fault adds scatter (100 bp against 516 of a case, next to nothing) and not a gain, **as long as it does not lean**. Whether it leans on these cases is not known; the look would measure it. The official auctions from 2022 on would end the doubt: a wish, needs the owner and his key.

## The bill and the money

[Table](../notes/momentum-r08_bill.txt).

- **Order:** market on open by 9:28, market on close. No spread, commission 0, our own push and fees 7 bp there and back at 2,500 dollars a place (floor of `ef_gap_auction`), 8 at 5,000, 9 at 10,000.
- **Short side:** no night, so no loan fee and no lost interest. 80 in 100 cases are in larger shares from 10 dollars, a stand-in for easy borrowing; the rest may not be to be had.
- **Simple alternatives:** cash; all shares with results that morning (about 5,500 a year); SPY made 18.2% a year from 2017 to 2021.
- **Scatter:** a case 516 bp, 7 in 100 move over 10% either way, the largest 33%.

| Account of 25,000, fully paid | Cases a year | Money at work | 10 / 25 / 50 bp before cost | At twice the cost | Largest day either way |
|---|---|---|---|---|---|
| 2017 to 2021, ten places | 346 | 14% | 1.0 / 6.1 / 14.8% a year | -1.6 / 3.6 / 12.3 | 4.8% |
| 2017 to 2021, five places | 332 | 26% | 1.5 / 11.4 / 28.0 | -3.7 / 6.3 / 22.8 | 9.6% |
| 2022 to 2026, ten places | 573 | 23% | 1.6 / 10.2 / 24.5 | -2.5 / 6.1 / 20.4 | not read |

## The chances and the gate

Chance in 100, one-sided 5%, of seeing a true effect **after cost**. "Days": every day counts once. "Cases": every case the same money, error by day.

| True net effect, bp | Open years: days / cases | Closed years: days / cases |
|---|---|---|
| 55 | 98 / 99 | 97 / 100 |
| 38 = 45 seen from the first bar less 7 | 82 / 87 | 80 / 95 |
| **27 = the gate's half** | **57** / 63 | **54** / 76 |
| 15 = half of the 45, less 7 | 26 / 29 | 25 / 37 |

**By its letter ("on separate days") the gate is missed: 57 and 54 against 60.** Counted by cases it would be passed, 63 and 76. The order can be read both ways, I saw the figures first, so the reading is the head's and not mine.
Harder than the gate: half of what the opening really showed is 15 after cost, and that no sample here finds more than 37 times in 100.

## Ideas and decisions

1. [`mo_results_auction_short`](../../../ideas/mo_results_auction_short.yaml): the order. **Advice: by the letter of the gate it stops. If the head reads the gate by cases, the one look below, and only as the way to the judge.**
2. [`mo_results_auction_long`](../../../ideas/mo_results_auction_long.yaml): the mirror. **Advice: no.** The same rise with heavy trading, bought at 9:31, had 8 bp before cost (t 0.5).

## Plan of ONE look, 2017 to 2021 (first form; replaced by the second at the end of this page)

**What it can do.** Much of the answer is known: 45 bp from the first bar. New are the official auction, its distance from the stand-ins, and the two comparisons. It can stop the idea or leave it standing. It can never confirm it.

- **Case:** the count's form at 9:27, down, with results, no Rule 201 from the day before. No new threshold.
- **Order:** sold at the official opening auction, however late; bought back in the official closing auction. Cost: the larger of 7 bp and 1 + 50 x root(place in percent of a usual day), place 2,500 dollars; twice beside it.
- **Measure:** gain a case less like shares over the same auctions (same day, list, third of volatility; eligible, no signal either way, no results that morning; at least five, else the whole list). Two means: cases equal, days equal; errors by day. **Every bar on the lead and on the comparisons holds only if it holds both ways** (head, gate 1); so does every bar of a later judge.
- **Inside it, the comparisons that hurt:** all shares of the lists with results that morning, sold in the same auction; the same cases sold at 9:31 with half the spread paid.
- **Shown, chosen from never:** years, lists, exchanges, openings from 9:32, without 2020, stand-in for easy borrowing, stand-in prices less official ones, account of ten places with largest loss, SPY, the mirror.

| Condition, all needed | Bar | Why this one |
|---|---|---|
| Lead after cost | at least 29 bp, cases equal **and** days equal | smallest effect that the closed years show 60 times in 100, days equal |
| Without the ten best days | above zero, both ways | faults of `ef_results_fall_short` |
| Over all shares with results that morning, before cost | at least 22 bp more, both ways | half of the 45; else the fall and the volume add too little |
| Against the same shares at 9:31, both after cost | not over 10 bp worse, both ways | else the auction is the wrong door |
| Account, ten places, after cost | at least 5% a year, largest loss under 30% | below that not worth a place |
| Stand-in prices less official, NYSE cases | within 10 bp on average, both ways | else the NYSE has no judge |

**Words, fixed now.** All met: "Not stopped. The size was chosen on these same years; only 2022 to 2026 can judge it." Lead missed: "Stopped: what is left in the auction is too small for the judge." A comparison missed: "Stopped: the simpler sale does as well." Only the last one missed: "Not stopped, but without the official auctions from 2022 on there is no judge." In no case: "works", "confirmed", a cut by list, year or exchange as a rule of its own.

## The recomputation

`rc-checker` ([note](../notes/momentum-r08_checker.md)) counted from the definitions alone: the same cases one by one, the same errors (14.8 by days, 13.5 against 13.6 by cases). It found and I mended: two falls and six rises that rested on results filed after 9:27 (1,715 became 1,713), share classes not matched to the bought data, prices of the closed years kept without need. Its note shows the figures before that.

## Weak points of this work

- The signal was the best of about 55 looks and its cut by results came after the first figure.
- `r08_prices.py` prints a signed gap between first bar and auction for falls **without** results. It is entry against entry, on cases already tested, but it is a sign.
- The scatter comes from the cases themselves, with a random sign a day. The closed years' scatter is a stretch by 1.12, not a reading.
- About 7% of results are in no calendar and no filing in time (skeptic of `ef_gap_auction`); they are missing here.
- Whether these shares could be borrowed is not known for any morning.

## Word of the head, gate 1 (31 December 2026, 16:30, before any return)

**The one look on 2017 to 2021 is open, once the skeptic has attacked the plan and the lead has answered him.**

- **The gate.** "On separate days" can mean that each day counts once or that the error is taken by day. By the first it is missed (57 and 54), by the second it is met (63 and 76). I had both figures before me when I chose, so the choice is worth little as evidence, and I pay for it: **every bar holds only if it holds both ways, days equal and cases equal, in this look and in any judge after it.** The plan has that already for the lead; it goes for the comparisons too.
- **Why open it.** It costs no closed year, and it can only stop. The first bar's 45 bp leave 38 after cost against a bar of 29, so there is something to lose.
- **What it is not:** the way to 2022 to 2026 is not promised. That is a second decision, with a frozen plan and an `rc-checker` who had no part.
- **For the skeptic:** is the bar of 29 fair for a rule chosen on these years, or does it only look strict? Can a private account sell these shares short at 9:28? Do the comparison shares stand on the same news? What does the form do on days with more cases than places?

## The plan in force: second form, after the skeptic, before any figure (31 December 2026, 15:25 UTC)

[The attack](../notes/momentum-r08_skeptic_plan.md): "may run after these repairs". All six are taken over. Where this form and the first differ, this one counts.

**Passing is likely beforehand and is no new evidence.** 45 bp from the first bar are known as a mean over cases; 1,581 of the 1,713 cases are the old ones. The skeptic puts the chance of passing the first bar at about 59 in 100 whatever the truth is. The result is therefore written as "45 became x, because of ...", step by step. **The look can stop the idea, never support it.**

**Selection, all known by 9:27.**
- Eligible: member of the day (S&P 500 with Nasdaq-100, 400, 600; larger list wins), last close from 5 dollars, usual day (median of 20) from 5 million dollars, swing of 60 days known, panel's `suspect` of the day before clear. Out on the ex-day of a split, spin-off, special dividend or a dividend over 0.1% of the price, from the list of actions, not from the day's close. The condition "has a bar in the session" falls.
- Case: last price before 9:27 at least 0.75 swings under the last close; over 2% of a usual day's dollars traded; results filed or announced by then; no fall of 10% on the day before (Rule 201).
- Control: the same with 2% **or less** traded.

**Trade.** Sold at the official opening (largest `O` print, else `Q`), however late; bought back at the official close (largest `6`, else `M`). No opening print: no trade, counted. No closing print: the next official print, counted. No filter on any outcome.
**Cost:** the larger of 7 bp and 1 + 50 x root(place in percent of a usual day), place 2,500 dollars; twice beside it.
**Like shares:** eligible, no signal either way (price and volume together), no results that morning, same day, list and third of swing (ranked over eligible shares), each over its own two auctions; those without both prints drop out.
**Two ways of counting:** *cases equal*, error by day; *days equal*, each day's mean once. **Every bar holds only if it holds both ways** (head), here and in any judge.

| Bar | Must hold, both ways | What a pass is worth |
|---|---|---|
| 1 Lead after cost | at least 29 bp | little: mostly known. 29 is the smallest effect the closed years show 60 times in 100, days equal, at once; both ways it is 57 |
| 2 Heavy trading adds something | lead of the cases over the control above zero, control weighted to the cases' mix of list and depth (0.75 to 1.5, 1.5 to 3, over 3 swings, the last split at 10% down), in each way of counting with that way's own weights | new. "Volume adds" may be said only above 1.645 errors |
| 3 Can the NYSE be judged? | lean of the stand-ins (bought opening, raw daily close) in the direction that flatters a short sale, **plus 1.645 errors**, at most 10 bp on NYSE cases | new. Decides nothing about the idea, only about a judge |

**Shown, no condition:** the ten best days left out (the same ten both ways, by the day's lead after cost), account, twice the cost, years, lists, exchanges, openings from 9:32, falls above and below 10%, without 2020, stand-in for easy borrowing, all shares with results sold, the mirror. The first form had the ten days, the account and 9:31 as conditions: the first two follow from bar 1 (skeptic), and 9:31 turns on a cost nobody has (15 bp there and back on record, a median half spread of 27 on results mornings in our quotes); both costs are shown, falls beyond 10% apart, where Rule 201 bars a sale at the bid.

**Account:** 25,000 dollars, fully paid, a place = the account divided by the larger of ten and the day's number of cases, so nothing is chosen on full days. Return a year, largest loss, worst day, worst case, each year.

**The steps from 45 to x, one change at a time:** (0) old cases, first bar to last bar, must give 45.2 and from 9:31 54.7 within 3 bp, else the program is wrong and the look stops (first written as 1 bp; changed before any figure, because the rebuild holds 13 cases more than the record, which alone move the mean by about 1 bp at random); (1) official close; (2) official opening; (3) cases known by 9:27; (4) the like shares of this plan.

**Words, fixed now.**

| What happens | What is said |
|---|---|
| Bar 1 missed, either way | "Stopped: the bar was missed", with figure and error, both ways |
| Bar 2 missed, either way | "Stopped: the same fall without heavy trading does as well; the signal is not what earns it" |
| Both missed | both sentences |
| Bars 1 and 2 met | "Not stopped. Passing was likely beforehand and is no new evidence. The size was chosen on these same years" |
| Bar 2 not above 1.645 errors, either way | beside the above: "It is not shown that heavy trading adds anything" |
| Bar 3 missed | beside the above: "The NYSE cannot be judged from 2022 on without its official auctions" |
| Bar 3 met | beside the above: "No large lean of the stand-ins was seen in 2017 to 2021" |

Never: "works", "confirmed", a cut by list, year, depth or exchange as a rule of its own.

**What a judge would be worth, said before the run (skeptic):** seen both ways, 2022 to 2026 would find a true 15 bp after cost in 19 of 100 cases, 29 in 57, 38 in 81. The head has not promised it.

**Not answered by anything here:** whether the shares could be borrowed. The doubt is largest beyond 10%, where the old effect was (80 bp against 8).

**After the skeptic read the program** (still before any figure; [note](../notes/momentum-r08_skeptic_plan.md), "The program"). Selection and main bar were right, five faults mended:
1. The control counted by days was not weighted to the cases' depth, which would have given us about 11 bp for nothing. Now each way has its own weights, tested.
2. The deepest cell is split at 10% down; the old pattern alone would have given about 13 bp for nothing. The error of bar 2 grows to about 20.
3. One company matched to another (`WTW`) would have decided bar 3. The bought opening counts only where the bought close of the day before is within 2% of ours.
4. The sentence on heavy trading is now printed by the program.
5. A start mark is written before the first figure, so a crash also spends the look. The department does not commit; the fingerprints of the programs stand in the result file and in the journal instead.

The upper end of bar 3 is to be taken off every NYSE case of a later judge. Bar 2 at zero passes by luck about four times in ten.

## The run of 31 December 2026: stopped at step 0, no figure of the auction seen

| Known figures, before cost | Record of 27 December | Rebuilt, 1,806 cases | The same without 11 cases |
|---|---|---|---|
| From the first bar, cases equal | 45.2 | **49.2** | 44.3 |
| From 9:31, cases equal | 54.7 | **59.3** | 54.6 |
| From 9:31, days equal | 47.5 | 50.9 | 47.5 |

The rebuild was 4.0 and 4.6 bp away from the record; 3 were allowed. The program stopped by its own rule. The start mark stands, nothing after step 0 was computed, the tolerance was not touched.

**The cause is a fault of the old program, not of ours.**
- The old programs, run again unchanged in the scratch folder, print the old row to the last digit and pick **the same 1,806 cases** as ours, one by one.
- Their statistics then drop 11 of them without a word. `pressure/lib.py` ranks shares by swing only if the close **of the same day** is at least 5 dollars; a share that falls under 5 during the day gets no like shares and falls out.
- That is knowledge of the evening. It took out large falls, so the record was too **low** for a short sale, by about 5 bp. Without the 11 our function meets the record on both figures, with 1,795 cases on 751 days, 368 a year, as recorded.
- The same line works in every rule of the area `pressure` that uses its thirds, long and short, near 5 dollars. No verdict there was looked at again.

**New to us through step 0:** days equal, the old cases made 38.8 from the first bar (skeptic's guess: 38). After about 7 of cost that is 31 to 32 against the bar of 29; cases equal about 42. The first bar is as open by days as he said.

**What the lead asks.** The rule said "the program is wrong, the look stops". The first half has turned out false, the second is still what was agreed. So the head decides:
1. *Release the run*, with one change: step 0 is measured with the 11 cases left out (it then stands at 44.3 and 54.6, met). Bars, words, selection and everything else stay as they are; all 1,701 cases of the plan stay in, the ones that end under 5 dollars too. **My advice.**
2. *Close here:* the look was spent at step 0.

## Word of the head after step 0 (31 December 2026, 16:45, no figure of the auction seen by anybody)

**The run is released, once.** I read line 95 of `scripts/research/search/pressure/lib.py`: `w["price"] >= 5` is the close of the same day. The step was there to show that our program is right; it is right, the record is not. Nothing of the answer was seen, so nothing is being chosen.
- The only change: step 0 is measured without the 11 cases. Bars, words and selection stay, and the 1,701 cases stay whole, those that end under 5 dollars too. If step 0 misses again, the round ends.
- The second form of the plan is taken as it stands, with the ten best days, the account and 9:31 shown instead of asked. That is the skeptic's advice, came before any figure and makes bar 2 harder.
- Plan, programs and test are committed before the run.

**When the closed years would come into question, fixed now.** The skeptic asks whether I would open five years for a chance of 57 in 100. Not as things stand:
1. bars 1 and 2 hold both ways; and
2. the official auctions from 2022 on are in the store for the NYSE cases too (the owner's key, after his return), so that no stand-in is needed.
Without both, 2022 to 2026 stay closed for this rule. If both are there I decide anew, with the odds he counted (15 bp: 19, 29: 57, 38: 81 in 100) before me.

## Result of the one look (31 December 2026, 2017 to 2021)

**Stopped: the bar was missed. It is not shown that heavy trading adds anything. The NYSE cannot be judged from 2022 on without its official auctions.**

After cost the order made 32 bp a case and 26 a day more than like shares, errors 14 and 15, on the years the rule was chosen on. The bar of 29 had to hold both ways and was missed by days. The 95% ranges run from 6 to 59 and from -3 to 56, so this stops the order; it does not show that nothing is there. [Full output](../notes/momentum-r08_look.txt).

| Bar, both ways | Cases equal (error) | Days equal (error) | |
|---|---|---|---|
| 1 Lead after cost, at least 29 | 32.4 (13.5), t 2.4 | **26.5** (14.8), t 1.8 | **missed** |
| 2 Over equally deep falls with light trading, above zero | 33.5 (26.3), t 1.3 | 28.2 (30.5), t 0.9 | met, under 1.645 errors |
| 3 Lean of the stand-ins on the NYSE plus 1.645 errors, at most 10 | 7.2 (2.9): 12.0 | 6.5 (3.3): 11.9 | **missed** |

**From 45 to x, before cost**

| Step | Cases equal | Days equal |
|---|---|---|
| Record, rebuilt without the 11 cases (45.2 on record) | 44.3 | 35.7 |
| The 11 cases put back | 49.2 | 38.8 |
| Official closing auction | 48.2 | 37.4 |
| **Official opening auction** | **37.7** | **27.7** |
| Cases known by 9:27, none under Rule 201 | 39.8 | 33.7 |
| Like shares of the plan | 39.6 | 33.7 |

**The opening auction was the worst of the three prices to sell at.** It stood 9 bp under the first bar (middle case zero; 28 in the 215 late NYSE openings, where the first bar is another moment) and 23 to 26 bp under 9:31. That does not make 9:31 a door: with a half spread of 7.5 bp it leaves 19 more than the auction, with 26.7 the same, and 476 of the 1,701 cases were down 10% or more, where a sale at the bid is barred.

**In money**, 25,000 dollars, ten places, fully paid, 14% of the money at work on average, no hedge:

| | A year | Largest loss | Worst day | 2017 to 2021, % |
|---|---|---|---|---|
| After cost | 11.9% (error 5 points) | -28.6% | -3.5% | 24.0, 8.1, -19.8, 42.9, 13.2 |
| At twice the cost | 9.1% | -30.9% | -3.6% | 21.0, 5.4, -22.3, 40.2, 10.6 |
| SPY, held | 18.2% | -34% | -11.2% | |

2020 made 62% of the profit. The loss began at the end of October 2018 and was made good two years later. Fees for borrowing are not in it, nor the cases that nobody lends. Worst case: 25% of a place.

**Seen, not chosen.** Lead after cost, all 16 cuts. Each was seen after the fact; none is a rule.

| Cut | Cases equal | Days equal | | Cut | Cases equal | Days equal |
|---|---|---|---|---|---|---|
| 2019 | -46 | -79 | | 2020 | 125 | 146 |
| 2018 | 12 | -8 | | 2017 | 66 | 49 |
| without 2020 | 16 | 1 | | 2021 | 46 | 57 |
| S&P 600 | -7 | -27 | | S&P 500, Nasdaq-100 | 50 | 62 |
| S&P 400 | 23 | -3 | | stand-in for easy borrowing | 48 | 50 |
| the rest of it | -28 | -33 | | opened at 9:32 or later | 53 | 67 |
| Nasdaq | 22 | 22 | | NYSE | 40 | 31 |
| down less than 10% | 19 | 14 | | down 10% or more | 68 | 29 |

- **The largest list looks best** (t 4.3 and 5.2, above zero every year). Its shares swing less, which makes half of that t. With the lists shuffled a lead as large comes 5 times in 100, and this is one of 16 rows. The old record had the same order of lists, so it is the known effect again and no second witness.
- Without the ten best days 21.6 and 9.4. The mirror (good results, bought): -3.8 and -10.0. All shares with results, sold, before cost: 6.1 and 5.7.

### The skeptic on the result

[Note](../notes/momentum-r08_look_skeptic.md): **the stop stands, no fault made it, none he found flatters the rest.** Taken over: no "too small", no "no edge", no "passed by cases"; no "heavy trading adds nothing" (it is not shown either way); no "sell at 9:31 instead", no "buy the opening". He had called the loss bar of the first form one that cannot fail; at twice the cost it would have failed.

### The recomputation

`rc-checker` ([note](../notes/momentum-r08_look_checker.md)), own code from the plan, blind: 32.1 and 26.2 on bar 1, 34.0 and 28.7 on bar 2, 11.2 and 11.3 on bar 3; the same bars, the same words; account 11.8% a year, largest loss -28.6%. With our readings every case agrees to the last digit. Faults, none worth 1 bp, **not mended** because the look is spent:
- Results are matched by today's ticker, so renamed companies lose them and a reused ticker takes another's. One case and one control lost, about 0.3 bp. To be mended before any later use of these programs.
- Amended filings count as results when they stand in the calendar: 7 controls, no case.
- The reader of the bought openings loads prices to 2026 and drops them afterwards. Nothing was computed from them; it should cut while reading.
- Open in the plan: whether thirds of swing are ranked inside the list (ours) or over all.

## What the next round should do

1. **Nothing more with these cases on 2017 to 2021.** The signal, its exits, the first minutes and the auctions are all seen.
2. The closed years stay closed: bar 1 is missed, so the head's first condition is not met, whatever auctions are bought or pulled.
3. If the official NYSE auctions from 2022 on ever come into the store for another reason, the largest list is a **question** for a new idea with its own plan, marked as chosen from 16 rows. By the skeptic's count half its size would be seen there in 74 (cases) and 62 (days) of 100. He used counts only.
4. Kept for others: the opening auction after bad results is pushed low for a minute; an order that must sell loses there. The line in `pressure/lib.py` that looks at the day's close.

## Feedback of the head (31 December 2026, result review)

**Verdict: stopped by the bar, not decidable beyond that.** I read the output, the skeptic before the summary, and the blind recomputation (32.1 and 26.2 against 32.4 and 26.5).

- **The stop is narrow and it stands.** 2.5 bp under the bar in one of two ways of counting is a sixth of an error. I had asked for both ways because my gate was open to two readings; a bar that gives way when it is close is none.
- **What speaks against the rule itself:** 62% of the money comes from 2020, 2019 lost a fifth, two years under water, 11.9% a year with a largest loss of 28.6% while SPY made 18.2%. For the owner that is no better than the index, before borrowing.
- **What was learned:** the opening auction is the worst of three prices to sell a falling share at (23 to 26 bp under 9:31). My thought that the auction would save the spread was right and did not help: what it saves it loses in the price.
- **The large companies** (50 by cases, 62 by days, all five years above zero) are one of 16 rows seen afterwards. They are no result. They are a fair question for years nobody has read, if the official NYSE auctions from 2022 on come into the store. That needs the owner; it stands in `WORKPLAN.md` as his decision, with the odds: half the size would be seen in 62 to 74 of 100 cases.
- **Good:** stopping at step 0 and finding the fault in the old search; the sentence "passing is no new evidence", written before the run.
- **Where next:** nothing more on 2017 to 2021 with these cases.

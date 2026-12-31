# momentum-r08: bad results sold short in the opening auction itself

Stage: `scouting` finished, handed in for `ideas_review` on 31 December 2026 (opened 14:55 UTC). Lead: `rc-lead`. **Up to gate 1 no return from the auction on is computed for any case.** 2022 and later: closed for returns.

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

## Plan of ONE look, 2017 to 2021 (only if the head opens it; not run, not yet attacked by the skeptic)

**What it can do.** Much of the answer is known: 45 bp from the first bar. New are the official auction, its distance from the stand-ins, and the two comparisons. It can stop the idea or leave it standing. It can never confirm it.

- **Case:** the count's form at 9:27, down, with results, no Rule 201 from the day before. No new threshold.
- **Order:** sold at the official opening auction, however late; bought back in the official closing auction. Cost: the larger of 7 bp and 1 + 50 x root(place in percent of a usual day), place 2,500 dollars; twice beside it.
- **Measure:** gain a case less like shares over the same auctions (same day, list, third of volatility; eligible, no signal either way, no results that morning; at least five, else the whole list). Two means: cases equal, days equal; errors by day.
- **Inside it, the comparisons that hurt:** all shares of the lists with results that morning, sold in the same auction; the same cases sold at 9:31 with half the spread paid.
- **Shown, chosen from never:** years, lists, exchanges, openings from 9:32, without 2020, stand-in for easy borrowing, stand-in prices less official ones, account of ten places with largest loss, SPY, the mirror.

| Condition, all needed | Bar | Why this one |
|---|---|---|
| Lead after cost, by cases and by days | each at least 29 bp | smallest effect that the closed years show 60 times in 100, days equal |
| Without the ten best days | above zero | faults of `ef_results_fall_short` |
| Over all shares with results that morning, before cost | at least 22 bp more | half of the 45; else the fall and the volume add too little |
| Against the same shares at 9:31, both after cost | not over 10 bp worse | else the auction is the wrong door |
| Account, ten places, after cost | at least 5% a year, largest loss under 30% | below that not worth a place |
| Stand-in prices less official, NYSE cases | within 10 bp on average | else the NYSE has no judge |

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

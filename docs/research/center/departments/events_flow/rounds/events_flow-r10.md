# events_flow-r10: coins that are carried to the exchange, on the weeks nobody has read

Stage: plan of one look. Opened 1 January 2027. Lead: `rc-lead`. **Everything down to "Results" was written before any return of a new week was computed.** 2025 and 2026 stay closed.

## What I change after the last feedback

- **Programs are tried on invented data at the strength of the line itself** (round 9: the learner was tried only where it was easy). Here the chances below start at a true ratio of 0 and 0.5.
- **Every reading stands on the page before the figure.** Last time the two roundings of "the highest fifth" were found by a checker afterwards, and they are the difference between t 1.65 and 0.89. Now both are lines.
- No skeptic or checker moves anything forward in time: for a day out of step, inputs are moved backwards only.

## The question

Does the frozen rule `ef_deposit_rank` earn on the weeks of 2021 to 2024 that nobody has read for it? Each coin on Ethereum with a liquid perpetual gets a reading: dollars sent to exchanges on day d by outside holders, over its usual trade, as a rank, freed of the day's return, the day's trade, the seven days before and the swing. Sold: the fifth with the highest reading. Bought: the lowest fifth. Half the money each, in at 01:00 UTC of d+1, out seven days later, 6.6 bp a trade, funding as paid.

**Who pays:** many holders who bring their coins to the exchange to sell, before they have sold. **Nearest:** the look itself ([sheets](../../models/notes/models-r10_sheets.md), card 2). On 24 drawn blocks it made 1.21% a week, t 1.65 where 1.71 was needed; with the other rounding 0.71% and t 0.89 ([checker](../../models/notes/models-r10_check_events.md)). Searches today for "deposits exchange", "wallet labels" and "drawn weeks" found nothing else.

## The lines (the charter's, word for word)

> t of the weekly lead above 1.645 on the new weeks; above the comparison that hurts (the same coins ranked by last week's return alone); above zero at double cost; above zero in the weeks from September 2022 on, when the labels no longer know the future; and above zero with the other rounding of the fifth. One missed: dead, closed for good.

| | Line | How it is read |
|---|---|---|
| 1 | t above 1.645 | mean of the weekly leads over its plain error (`r10_common.judge`, no lags). The program's own point for 172 weeks would be 1.654; **the charter's 1.645 decides** |
| 2 | above the comparison | mean of rule less comparison above zero, same days, same coins, same cost |
| 3 | double cost | mean week at 13.2 bp a trade above zero |
| 4 | from September 2022 | mean week of all days d from 1 September 2022 on above zero, cost once |
| 5 | other rounding | mean week above zero when the fifth is rounded to the nearest whole number instead of down, cost once |

The verdict comes from the new weeks alone. The 24 old ones stand beside it and are never added. If all five hold: a frozen plan for 2025 and 2026 is proposed, nothing else is claimed.

## The weeks

- **Two files make one reading:** day d and the day before. The program asks who filled an address on d or the day before, and what the address did in the block up to d (`deposits` in `r05_flows.py`, first judged day of a block). Older days are not asked for. The two days after d served only the column `back`, which the rule does not use.
- **172 weeks, 43 in each year, 100 of them from September 2022 on** ([list](../notes/events_flow-r10_weeks.csv)), not the 184 of the charter: that is how many fit. Every d lies at least seven days from each of the 48 old days, so no holding week shares an hour with an old one. In each gap between two old blocks stand as many days, seven days apart, as fit; where the chain starts is drawn by lot (seed 20270101), then the order of the load.
- New weeks may touch each other at the hour of the change, never overlap. One row a week. **The error is the plain one.**
- Latest day d: 23 December 2024, out on 31 December 2024 at 01:00.

## What is done when something is missing

| Case | Done |
|---|---|
| Fewer than 25 coins with a full reading (five a side), or no coin at all (the two holes of 2022 in the price tables) | the week counts as **zero** and stays in the error, as in the program |
| A coin without a trade in the entry hour; a contract that ends in the week | as in the program: left out, its side's money spread over the others; out at the last traded price |
| A file that is missing, does not begin by 00:10 or ends before 23:50 UTC, or holds none of our coins | the week is **left out** and counted here |
| The load stops early | the look takes the weeks with both files, if there are **at least 100**. They are a fair draw, the order was drawn by lot before. There is one look: the rest is not read for this rule afterwards |
| Fewer than 100 | no look; the load goes on after the January training |

Nobody starts the look while the load runs. Whether it goes on depends on no figure: `r10_load.py` reads no price.

## What the look can see

20,000 invented histories for each row, weeks with the scatter (3.59% a week) and the kinship of rule, comparison and other rounding that the old blocks had; the comparison is given nothing but its cost ([figures](../notes/events_flow-r10_chances.txt)). Chance in 100:

| True ratio a year | 1 t | 2 comparison | 3 double cost | 4 from Sept 2022 | 5 rounding | **all five** | all five, 100 weeks |
|---|---|---|---|---|---|---|---|
| 0 | 3 | 61 | 31 | 48 | 49 | **3** | 3 |
| 0.5 | 20 | 80 | 66 | 75 | 79 | **19** | 13 |
| 1.0 | 57 | 92 | 92 | 92 | 96 | **55** | 35 |
| 1.5 | 90 | 98 | 99 | 99 | 100 | **89** | 68 |

- With bell-shaped weeks instead: 5, 22, 55, 84. The first line does nearly all the work; the other four take away one to two points.
- A ratio of 1.0 is a mean week of 0.50% at this scatter. The old blocks showed 1.21%.
- A no does not say "nothing there": a true 0.5 fails four times in five. The charter closes it all the same.
- The scatter comes from blocks that average two days. One day a week swings somewhat more; then the same ratio needs a larger week, and the chances by ratio stay as they are.

**First odds, the head's, before the load: 1 in 8.**

## The program

`r10_look.py` is a wrapper around `models/r10_coins.py` (commit `05be4d4f`) and `r05_flows.py`; neither is changed. Fifths, regression, entry, exit, cost, T-bill and funding are called there. Written anew: the draw and the load, the two-file block (it repeats the lines of `r05_flows.build` that lay price and trade of day d beside the deposits), the other rounding (the program's own function gets another number a side), the five lines. It refuses to run unless program, rule, list and this page are committed, and it refuses a second look.

Tests (`test_r10_look.py`, 10 cases, all pass):
- The old 24 blocks come back to the digit: t 1.652521210177348, lead over the comparison 1.5748%, double cost 1.4725, 1,066 positions. With the other rounding 1,108 positions, 0.71% and t 0.89, as the checker had.
- Two files give the saved reading of three old days, every sender and dollar.
- A made-up week of 28 coins equals the hand calculation for rule, comparison, double cost and both roundings; a price before the entry and a funding payment at the hour of entry change nothing.
- No file and no hour after 2024; no shared hour; the load follows the lot, whatever the files hold, and ends at the first refusal; a week without enough coins counts as zero; each line can fail alone.

## Readings of mine

- "The weeks outside the blocks" are not calendar weeks but chains of seven days in each gap. With a day drawn freely in each calendar week, neighbours would overlap.
- The old look averaged two readings a block, the second with three files. New weeks have the first kind only.
- "From September 2022 on" goes by the day d.

## Weak points known beforehand

- **The wallet list was written from August 2022 on** and carries no dates. For 72 of the 172 weeks it knows names given later. Line 4 guards only the sign, not the size. Even after that a list of today may name wallets that were labelled later than d.
- The old figure hung on a few coins that multiplied (the 21 extra shorts of the other rounding lost 23% each). One such coin in a book of ten makes a week.
- Ethereum shows only part of the sellers of coins that live on several chains.
- Cost is one figure for all coins and years; what it cost to short a small perpetual in 2021 may have been more.

## Beside the verdict, deciding nothing

Lead by year and before September 2022, the comparison alone, both roundings, money a year on the account, largest loss, without the best year, weeks with a position.

## Results

*(after the run)*

# crypto-r10

Started 31 December 2026. Lead: `rc-lead`. Stage: plan of the one look, before any result. Question of the head: does a small, fully paid buy order resting 15% below the price on many coin perpetuals, filled only in a crash and sold four hours later, earn money per event after real costs, and is the fill real?

## What I change after the last feedback

- **The direction names the design; I choose nothing about depth, time or hour.** What the order left open is settled below, each time to the harsher side, and marked *lead*.
- **The answer comes before the verdict** (round 9): the first line of the output is the mean per event with its range, then the words fixed here.
- **The desk's table is not taken as complete.** Its five-minute part leaves out 29 contracts that cleared 5 million dollars in some 24 hours (BTCST, both ends of old BNX, newcomers of December 2024); it keeps only names whose 30-day middle cleared a floor on some day. They are added from the raw files; their dollars equal the hourly table's.

## Sources read

The forum's pages 1, 2, r2_1, r2_2, r2_5 and the decision. No scout: the direction is a design, not a search. Searched again: bid, crash, limit order, fall and rebound, flash, forced sellers. Nearest: `co39`, `cr_fall_goes_on`, `cr_forced_map`, `ef_close_limit`, `ca_night_bids` (rejected: three events).

## Ideas and decisions

One card, `cr_low_bid`; ordered by the head with this look.

## Plan of the look (31 December 2026, before any price after a fill was read)

Settings [`cr_low_bid.yaml`](../../../../../../config/research/cr_low_bid.yaml), program `scripts/research/center/crypto/r10_look.py`, tests `test_r10_look.py` beside it. Times are UTC.

**The order.** At each full hour H the reference is the close of the five-minute bar that ended at H minus five minutes; that bar must have traded. The bid is 0.85 times the reference and stands untouched from H to H plus 60 minutes. May be drawn: every USDT perpetual of the archive that is a coin, ended ones included, with at least 5 million dollars in the 24 hours up to the reference bar.

**A fill** is the first five-minute bar of the hour with a low at least 0.5% under the bid and at least 100,000 dollars traded. It does not count when, from the reference bar to the fill bar, the exchange stood still (two bars in a row without a Bitcoin trade) or the contract itself had a bar without a trade. Price paid: the bid, also where the market opened below it.

**The sale:** the first trade four hours or more after the end of the fill bar (opening price of that bar). **Cost** 0.15% in and out; 1% more if over 50 contracts of the whole market were filled in that hour (whole market, not our 25: harsher).

**What an event is.** All fills of the whole market, drawn or not, are lined up by the hour of their bid. A new event begins when more than 24 hours lie since the hour of the last fill. So a chain of days is one event.

**The lot.** 25 places of 1,000 dollars. At each full hour the free places are drawn by lot, without putting back, among the contracts that may be drawn and are not held; a held contract gets no second bid. A place is free at the first full hour *after* its sale. The lot sees nothing that comes later. The draw is made 2,000 times over the whole half.

**The figure.** In each draw every event it met gives one number, the mean net result of its fills. The figure is the mean of these numbers over all draws. A lone fall is met by one draw in five or so and counts that often; a crash is met by all. So the answer hangs on no single draw. **It is not the money:** a player is paid by the fill. Events with over 50 fills have 27 and 31% of the figure's weight but 79 and 86% of a lot's fills, lone falls 31 and 35% of the weight and 4 and 5% of the fills. So the mean per fill of the same lots stands in the line below the figure, and a different sign is said there. The lines go by the event, as ordered. *Range:* the events drawn again 5,000 times, 5 to 95%.

**Dead lines, on each half by itself** (*lead:* the strictest reading): (1) mean per event under 1%; (2) mean at or under zero without the five events that gave most; (3) Bitcoin, bought at the same minutes and sold with the coin, did as well or better. The minute within the bar is unknown: Bitcoin is bought at the mean of high, low and close of the bar, same cost without the extra 1%, same draws.

**19 May 2021.** 250 of the 1,725 fills lie between 11:00 and 14:00 that day. Bitcoin traded in every bar, so the flag is silent, but the press reports faults of Binance's futures from about 12:40 to 15:00. The figure is shown also without the bids of 12:00 to 15:00; these hours go into the step on single trades.

**Limits said beforehand.** Line 3 compares raw returns; small coins swing more than Bitcoin, so passing it does not show that the thrown-away coin was the one to buy. The two parts, bid to close and close to sale, are before cost and do not add up. 2021 to 2024 were read by many coin tests of this desk and their crashes are known to all: a pass is a check, not a test on unseen years.

**A contract that ends** before it can be sold is a total loss in the figure (*lead*); its last price stands beside. **A halt:** sold at the first trade after it, however late, the place stays taken.

**A move, a hole, a change of unit.** No bid without a traded reference five minutes before, no fill with a missing bar in between: a hole cannot make a fall. A coin with a new unit is another contract in the table. What is left, a fall of 40% and more by the close of the fill bar, is named by the count: there is none in 2021 to 2024.

**Beside it, decides nothing:** by year; cost twice; without the extra 1%; Bitcoin at the low of the bar; funding paid and received; how much came between bid and close of the fill bar and how much after it (if all lies in the first part, the whole gain hangs on the truth of the fill); every event of the market with equal weight; the two splits. *Out of step with spot:* low of the fill bar at least 3% under the lowest spot price of that bar and the one before, after the usual ratio (the lower of the ratio two bars before and its six-hour middle). *Crowd:* contracts that had traded at their bid by the end of the fill bar: 1 to 3, 4 to 50, more.

**Money:** 25,000 dollars lying ready, 25 fixed stakes, nothing put back: a year in dollars and per cent, by year, nine of ten draws; largest loss at five-minute closes; worst event; worst hour with 25 and more fills with half the account in it and with all of it (the lot does fill all 25 places in one event); another 40% down (-20 and -40% of the account); a coin to zero (-4%). Bills beside it: what the money earns if the exchange pays nothing, three-month bills, mean of the half; not added.

**Order of the years.** Fills of 2021 and 2022 first; the program cuts off every bar from 1 January 2023 on. Only if all three lines hold, 2023 and 2024 with the same program. 2025 and 2026 are not in the tables. Each half runs once, from the released commit by name, the second only from the same commit on the same files.

### Counted beforehand (no price after a fill; [`count1`](../notes/crypto-r10_count1.txt), [`count2`](../notes/crypto-r10_count2.txt))

| | 2021 and 2022 | 2023 and 2024 |
|---|---|---|
| Contracts that may be drawn, a middle hour | 124 | 210 |
| Fills, whole market (2021, 2022; 2023, 2024) | 1,725 (1,331, 394) | 2,456 (710, 1,746) |
| Events; met by one lot | 76; 40 (29, 11) | 118; 38 (20, 18) |
| Fills of one lot in the half | 304 | 253 |
| Largest hour | 125, 4 Dec 2021, 05:00 | 266, 9 Dec 2024, 21:00 |
| No fill: mere touch; thin bar; standstill | 125; 1; 0 | 181; 0; 0 |
| Sold late; contract ended | 0; 6 (LUNA 3, ANC 3, one event) | 0; 0 |
| Five minutes of the sale traded under 100,000 dollars | 7% | 31% |

### What the look can see, and its words

Both authors guessed a swing of 8% an event. The events then weigh as much as 55 and 66 equal ones: error 1.1 and 1.0 points. **By luck alone, with nothing in it, line 1 is passed in 18 and 16 of 100 cases, both halves in 3.** A true 2% passes line 1 in both halves in 69 of 100, a true 1.5% in 47.

**With line 2 it is less** (skeptic, made-up values on the real weights): a true 2% passes lines 1 and 2 in both halves in 51 of 100, in 38 when a few events pay most; line 3 comes on top. So failing line 2 is no proof of luck.

- Dead by line 1 and the upper end under 1%: "resting bids do not pay 1% an event". Upper end above 1%: "not shown; up to x% is not excluded", never "refuted". Dead by 2: "hangs on five events (a true gain of 2% often fails here too)". Dead by 3: "Bitcoin did as well: the market came back, not the coin that was thrown away".
- First half passed: "worth the second half", nothing more, with 2022 alone in the same sentence; 2021 has 72% of the weight. If 2022 is under 1%: "carried by 2021". Both passed: "worth the single trades" (point 5 of the order), not Passed and not proven: a five-minute bar does not show that the order was served.

### How the known facts lean: against it

`co39`: after falls, bought at the close and held for two days, 7 and -14 bp, no rebound. `crypto_map` B3L: hurried falls with a drop of open interest gave 0.1 bp in four hours (error 8). `cr_fall_goes_on`: deep falls tended to go on. `ef_close_limit`: 99 of 100 fills came from the fall before. For it: the bid gets the price inside the bar, which none of them had. **The authors' odds are 1 in 5 and 1 in 6; mine 1 in 7.**

## The skeptic on plan and program

[Note](../notes/crypto-r10_skeptic_plan.md), 31 December 2026: stands with limits, no look-ahead found, no result read. Two things to mend, both mended before the freeze: the second half was not tied to the commit and files of the first; the stress figure took half the account where the lot fills all of it. His nine points to say stand in the plan above or in the output. No fill, no dead line and no setting of the order changed.

## Results

Not run. (This page is part of the released commit and stays as it is until the last half has run; what comes out goes to `notes/crypto-r10_look1.txt` first.)

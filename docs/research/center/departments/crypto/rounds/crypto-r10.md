# crypto-r10

Started 31 December 2026. Lead: `rc-lead`. Stage: finished; 2025 and 2026 read once, AGAINST, closed; the plan below is as frozen in ad835cc5. Question of the head: does a small, fully paid buy order resting 15% below the price on many coin perpetuals, filled only in a crash and sold four hours later, earn money per event after real costs, and is the fill real?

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

Run once each on 31 December 2026 from commit ad835cc5: [`look1`](../notes/crypto-r10_look1.txt), [`look2`](../notes/crypto-r10_look2.txt). Everything taken apart later: [`after`](../notes/crypto-r10_after.txt). In brackets 5 to 95%.

**On five-minute bars, if the orders were served, the bid made 4.3% an event in 2021 and 2022 and 3.3% in 2023 and 2024, after cost. All three lines held in both halves. The first half is carried by 2021. By the frozen words: worth the single trades, not Passed, not proven.**

| | 2021 and 2022 | 2023 and 2024 | Line |
|---|---|---|---|
| **Mean per event, after cost** | **4.30%** (2.62 to 5.81) | **3.25%** (1.74 to 4.66) | 1% |
| Without the five best events | 3.11% | 2.09% | over 0 |
| Bitcoin at the same minutes | 0.45% | 0.43% | less than the figure |
| By year | 2021 6.04%, **2022 -0.22%** (-3.2 to 2.9) | 2023 3.19%, 2024 3.37% | |
| Mean per fill of a lot (the money) | 5.30% | 6.93% | |
| Cost twice | 3.90% | 2.79% | |
| 25,000 dollars lying ready, a year | 8,058 dollars (2021 65%, 2022 -1%) | 8,758 dollars (18%, 53%) | |
| Bills, the same money | 1.0% a year | 5.0% | |
| Largest loss at five-minute closes, from the peak | 27.6% | 5.5% | |
| **The same in per cent of the 25,000** (checker) | **43%** | 7% | |

### The head's five questions, answered after the look (shown beside, no line changes)

**1. A handful of crashes is the money.** 11 and 12 events with an hour of over 50 fills hold 79 and 86% of a lot's fills and 76 and 96% of the dollars.

| Event | A lot's fills | Mean a fill | Dollars | | Event | A lot's fills | Mean a fill | Dollars |
|---|---|---|---|---|---|---|---|---|
| 15 Feb 2021 | 16 | 10.3% | 1,641 | | 10 Jun 2023 | 22 | 0.9% | 200 |
| 22 Feb 2021 | 35 | 11.3% | 3,943 | | 17 Aug 2023 | 20 | 7.6% | 1,499 |
| 16 Apr 2021 | 25 | 8.3% | 2,067 | | 9 Nov 2023 | 18 | 6.1% | 1,079 |
| 23 Apr 2021 | 12 | 6.6% | 807 | | 11 Dec 2023 | 11 | 8.6% | 956 |
| 19 May 2021 | 29 | 4.3% | 1,255 | | 3 Jan 2024 | 24 | 8.0% | 1,907 |
| 21 May 2021 | 12 | -0.3% | -31 | | 28 Feb 2024 | 12 | 10.1% | 1,249 |
| 7 Sep 2021 | 25 | 0.7% | 173 | | 4 Mar 2024 | 24 | 10.2% | 2,411 |
| 27 Oct 2021 | 12 | 7.4% | 876 | | 12 Apr 2024 | 40 | 8.2% | 3,264 |
| 4 Dec 2021 | 24 | 6.5% | 1,543 | | 7 Jun 2024 | 15 | 7.0% | 1,042 |
| 9 May 2022 | 30 | **-5.2%** | -1,552 | | 18 Jun 2024 | 6 | 8.6% | 501 |
| 8 Nov 2022 | 22 | 6.8% | 1,459 | | 5 Aug 2024 | 7 | 1.3% | 83 |
| | | | | | 9 Dec 2024 | 21 | 12.5% | 2,617 |

Dollars a year without the best, two, three: 6,085, 5,051, 4,230; and 7,127, 5,819, 4,615. Only crowd events drawn again: 4,464 to 11,664 and 6,093 to 11,443 dollars a year. Two of 23 lost, one of them much.

**2. It is mostly the market coming back.** Beside each fill stand all contracts that could be drawn in that hour and were not at their bid, bought at the close of the same bar and sold at the same time, before cost.

| From the close of the fill bar | 2021 and 2022 | 2023 and 2024 |
|---|---|---|
| Filled: per event; per fill | 3.73%; 5.83% | 2.08%; 6.32% |
| Not filled | 2.22%; 3.55% | 2.00%; 4.35% |
| Difference | 1.50% (0.3 to 2.6); 2.28% (1.1 to 3.3) | **0.08%** (-0.9 to 1.1); 1.98% (1.0 to 2.9) |

The filled coins had fallen nearly twice as far; measured by the fall they did not come back more (skeptic: -0.2 and -1.4 points). So the claim is not "the buyer of the thrown-away coin is paid", but "after a crash within an hour the whole coin market came back within four hours, most in what fell most". Bitcoin came back least.

**3. The resting order is hardly needed.** Same lots, same sale, but bought at the open of the *next* bar, all costs charged:

| | 2021 and 2022 | 2023 and 2024 |
|---|---|---|
| Per event | 3.48% (1.9 to 4.9) | 1.62% (0.2 to 3.0) |
| Per fill; dollars a year | 5.44%; 8,279 | 5.33%; 6,733 |
| 1 to 3 contracts at their bid: per event; per fill | 0.96%; -2.17% | -0.88%; -1.07% |
| 4 to 50 | 5.88%; 6.50% | 1.60%; 0.33% |
| Over 50 | 6.65%; 6.98% | 5.40%; 6.56% |
| By year, per event | 4.87%, -0.13% | 1.63%, 1.67% |
| Without the five best events | 2.37% | 0.35% |

The bid lies 0.0 and 1.7% a fill under the next open. **So the money does not hang on the truth of the fill, but on buying within minutes and on the rush at the sale and purchase.** This form was thought of after the figures and is counted; it is no second rule and has no lines. Its weak point is another one: buying by market order in the crash, where 1.15% cost is a guess.

*Why `co39` and `crypto_map` B3L saw no rebound* (read, not computed): `co39` traded Bitcoin and Ether after a day 1.5 times as wild as usual and held 48 hours; here too Bitcoin made only 0.45%. B3L compared two kinds of falls, with and without forced closings, after an hour four times as wild as usual: "0.1 bp" is the difference between them and says nothing about a rebound of both. Depth (15% within an hour), small coins and four hours are what is different. That deep falls go on over days (`cr_fall_goes_on`) does not contradict four hours.

**4. Lone falls earn nothing:** 1.36 and -0.31% an event. No filter is made of it; a resting bid cannot know the crowd.

**5. The largest loss** is 19 May 2021, 13:05: all 25 places filled, mostly at 11:30 (SHIB, SXP, RUNE, KSM, RVN, ONE, SC, DENT, FTM, HOT, whichever the lot held), on average 36% under their bids. The account stood 42% of its starting money below its peak. Sold at the set time the hour of 11:00 lost 5.4%. **LUNA** was bought again and again in May 2022, 4.2 times a lot: -6.4% of the account on average, worst lot -17%; the plan's "-4% for a coin to zero" was too kind.

## The skeptic

[Note](../notes/crypto-r10_skeptic_result.md): **stands with limits.** He could not break the sign: 30 fills traced by hand, sale prices, survivors, events joined within seven days (3.5 and 4.0%) or by month (3.4 and 4.3%, lower ends 0.9 and 2.4). What he took away: the explanation (point 2), the picture of the loss (42%, not 28%), the number of cases (7 and 7 events make 80% of the dollars). Binance's own notice names faults on 22 February 2021, 14:20 to 15:30, minutes after most fills of the best event; without those bids and those of 19 May 2021, 12:00 to 15:00: 4.14% an event, 6,370 dollars a year.

## The recomputation

[Note](../notes/crypto-r10_checker.md), own code from the raw files, blind: **agrees.** All 4,181 fills equal one by one; 4.26 and 3.29% an event, 5.30 and 6.95% a fill, 8,056 and 8,770 dollars. *One fault found in my program, in a side figure:* renamed and restarted coins found no spot price or the wrong one. Right for 2021 and 2022: out of step with spot 4.22%, in step 4.06% (printed: 5.12 and 4.26%); 2023 and 2024 hardly move (6.56 and 3.96%). So **the trader's split says nothing in the first half.** The program stays as frozen; the checker's figures count. 2023 and 2024 swap places when the event over new year is kept whole (3.50 and 3.06%).

## The single trades

Request [`cr_low_bid_trades`](../../../data_requests/cr_low_bid_trades.yaml) with its lines (a), (b), (c), fixed in 8531b550 before a trade file was opened; draw [`crypto-r10_draw.csv`](../notes/crypto-r10_draw.csv); program `r10_trades.py`, committed as feab28e2 before it read one.

**Before the run** the skeptic was asked one thing: what would make a fill count as served that would not have been ([note](../notes/crypto-r10_skeptic_trades.md))? The counting holds. He found a fault of mine in the weights: an event kept its full weight even if nothing in it was served. Mended before the run, to the harsher side. *It also sat in the table from which "1 of 3" in line (b) was taken:* counted rightly, with every loser served, winners must be served in about 36 and 40 of 100 to keep 1% an event. Line (b) stays as fixed; line (c) carries the harsher demand.

**Bids that arrive too late to rest** ([count](../notes/crypto-r10_arrival.txt)): in 14 and 1 of all fills the first price of the hour lay under the bid already. A plain limit order is filled at once then, at a better price than the one booked; without these fills 4.42 and 3.25% an event.

**Result, run once ([output](../notes/crypto-r10_trades.txt)): alive by all three lines. Trades went through the price in every crowd and lone fill that could be judged. What trades cannot show: an order that was refused or came late, and a coin that found no buyer when we wanted to sell in the rush.**

| | Crowd hours | Lone hours |
|---|---|---|
| Fills judged (left out, trades and bars differ) | 195 (5 of 200) | 21 (1 of 22) |
| (a) at least 10,000 dollars sold below our price, within the fill bar | **195 of 195** | 21 of 21 |
| With 100,000 dollars asked instead | 85% (79 to 89) | 95% |
| (b) winners; losers | 160 of 160; 35 of 35 | 12 of 12; 9 of 9 |
| Dollars sold below our price, middle; lowest tenth | 812,000; 117,000 | 5.1 million; 441,000 |
| From the first trade below to served, middle; 9 of 10 under | 0.2 s; 6 s | 0 s; 1 s |
| Price already below on arrival | 3 | 0 |
| Sale from trades against the opening price: mean; worst | +0.01%; -0.44% | -0.21%; -2.99% |
| Purchase without a resting order, 5 seconds after the bar: mean; worst | +0.12%; +2.56% | +0.17%; +1.61% |

(c) The look redone with these shares and sales: 4.30 and 3.25% an event, 8,053 and 8,764 dollars a year: unchanged.

*How much this is worth.* Line (a) could hardly fail: the bars are made from these trades, and a fill already asked for a low 0.5% under the bid and 100,000 dollars in the bar. New are the last three rows. The sale costs nothing beyond the planned cost, and who has no resting order pays 0.12% more in the middle of the crash, far less than the 1% set aside. Our own 1,000 dollars are small against what was sold below the price in every case.

*Days with faults.* 22 February 2021, 14:00: 9 of 9. 19 May 2021, 12:00 and 14:00: 12 of 13. **13:00 that day cannot be judged:** the published trades have a hole from 13:15:33 to 13:40:10 while the bars go on, with lows up to 11.6% under any published trade (checker). My output says "0 hours with a standstill" for that day because this hour had been left out before counting; that line misleads. No lot of the look was filled in that hour, because all places were taken since 11:30. But it is the hour of the largest loss, and nobody knows whether one could have sold.

*Recomputed* with own code ([note](../notes/crypto-r10_checker_trades.md)): agrees in every figure; `buyer_is_maker` is read the right way round; four of the five crowd fills left out are trades that slipped into the neighbouring bar, one (BIGTIME) is unexplained. Not checked: line (c), and the cut files against the archive.

## The read of 2025 and 2026

Ordered below, run once by a reader without a part in the round: **AGAINST, both forms, with and without 10 and 11 October 2025.** -1.73% an event, -1,346 dollars a year on 25,000, largest loss 50.8% of the starting money; none of the six lines held. [Result page](../../../../next-level/results/cr_low_bid_later/RESULT.md). My odds had been 1 in 7 before the first look; the two good halves and the single trades had raised them wrongly.

*A fault of my plan that the read brought out, without effect on the word:* events are chained by 24 hours. With 663 contracts there is a small fall nearly every day, so events run on for weeks and nearly the whole period joins into two units. The ranges and the count of "episodes" are empty then. An event must be fixed by the crash (an hour with many fills), not by the absence of any fill.

## What the next round should do

1. Not this rule and not its neighbours: no other depth, time, crowd filter, stop or number of places on 2021 to 2026, and not the opposite trade.
2. Kept for others: single trades around 256 fills with a definition of a served order that a second program confirmed; a reader of raw coin bars that takes any period and stays shut without freeze and row; the other coins of the same hour as yardstick, which said more than Bitcoin.

## For the head to enter

**CHANGELOG.** "- **Low standing buy orders for a coin crash (31 Dec 2026):** 25 small buy orders 15% under the price, filled only when a coin falls that far within an hour, sold four hours later, would have made about 8,000 dollars a year on 25,000 from 2021 to 2024, nearly all of it in a handful of crashes. The rule held in both halves of these years, was recomputed by a second person and checked on single trades. On 2025 and 2026, which nobody had read, it lost 1,346 dollars a year, and for some hours half of the money was gone. Closed; it has its own strategy page. `docs/research/next-level/results/cr_low_bid_later/RESULT.md`."

**Lesson (new as far as I see; near to the one that a backtest's height says nothing about later).** "**Checks on known years tell whether the past was computed rightly, not whether it goes on.** `cr_low_bid` held in two halves, before a skeptic, in a blind recomputation with 4,181 equal fills and on single trades, and lost money on the first years nobody had read (`cr_low_bid_later`). None of these checks is a further piece of evidence for the future: they take away errors and add no year. The odds given before the first look (1 in 7) were the better guide."

**Strategy record,** in this order, with `QUANTDESK_STORE` and `QUANTDESK_PRIVATE_REPO` set:
1. Put both drafts of `entries/` into `knowledge_base.yaml`.
2. Done: `python scripts/research/center/crypto/r10_record.py join` wrote the series of one account: in each of the three spans the middle one of the 2,000 lots by dollars, a rule the head fixed before anybody had seen such a curve. Sharpe ratio above bills 2.02 for the known years, -0.61 for the read; a year 8,365 and -1,395 dollars; largest loss by day 9.5 and 28.9% of the starting money (within the day 42 and 51%). It presents the read, it is no new look. Entry and advice stand in `config/research_records.yaml` and `config/audit_verdicts.yaml`.
3. The text below into `site/assets/strategy-notes.js`, before `ef_gap_auction`.
4. `python scripts/research_record.py cr_low_bid_later --check`, then without `--check`; `python -m quantdesk.lab record`.
5. Commit and push the private clone first; then `python scripts/knowledge_base.py check`, `render`, `pytest -q tests/test_findings.py tests/test_knowledge_base.py tests/test_passed.py`.

```js
  cr_low_bid_later: {
    summary: "Leaves 25 small buy orders 15% under the price of coin contracts, so that only a crash within an hour fills them, and sells four hours later.",
    steps: [
      "At each full hour 25 coin contracts are drawn by lot among those with at least 5 million dollars traded in the last 24 hours.",
      "On each a buy order of 1,000 dollars stands 15% under the price for one hour, fully paid.",
      "What is filled is sold four hours later, at whatever price there is.",
      "The money lies ready the whole time; most hours nothing happens.",
      "Full result: docs/research/next-level/results/cr_low_bid_later/RESULT.md.",
    ],
    why: "In a crash, holders with borrowed money are sold out at any price while the usual buyers step back, so the price might fall too far and come back within hours.",
    risks: "It worked from 2021 to 2024 and lost money in 2025 and 2026. In a crash all 25 orders fill at once: for some hours half of the starting money was gone. A coin that dies is bought again and again.",
  },
```

## Feedback of the head

**Verdict (31 December 2026): a clean no.** +32 and +35% a year on 2021 to 2024, -5.4% a year on 2025 and 2026, half of the money gone for some hours. Closed.
**Good:** answer before verdict; every open point settled to the harsher side; the loss named in per cent of the starting money after I had read over it; the lines for the later years written before the single trades were read; three programs that each refuse to run twice. The names of shares under old coin names were found before the read because the first step prints names. **Weak:** events chained by 24 hours were not tried on a list twice as long, so ranges and episodes came out empty; that could have been seen on made-up falls. The single trades cost an evening and could hardly fail; a check that cannot fail comes last, not before the unread years.
**Where next:** nothing with resting orders, rebounds or crashes on these years. **For all departments:** two good halves of known years, a skeptic and a recomputation add no evidence for the future. A good figure before the read is told to the owner as what it is.

## Order of the read of 2025 and 2026 (head of research, 31 December 2026)

Plan [`cr_low_bid_later`](../../../../next-level/prereg/cr_low_bid_later.md) and its reader were read and accepted, with the skeptic's harsher condition: CONFIRMED asks for six crowd events in at least four separate episodes. It was added before any price or count of these years was seen.
**I order the read:** period 2025-01-01 to 2026-11-30, once, by an `rc-checker` who had no part in crypto-r10. First step (`r10_later.py first`: names and dates only), then I fill and commit `config/research/cr_low_bid_cuts.yaml`, then `r10_later.py read`, once. Nobody else touches the tables of these years. The word is the one the program prints; the lower word counts where the plan says so.

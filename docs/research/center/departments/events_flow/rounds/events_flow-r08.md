# events_flow-r08: shares the exchange has stopped for five minutes

Stage: `scouting`, opened 31 December 2026, 19:01 UTC. Lead: `rc-lead`. **Up to gate 1 no return after a reopening is computed with its sign.** 2022 and later: closed for returns, counting allowed.

## What I change after the last feedback

- **The chain is measured link by link first** (round 7 had a hole at one link: who fills the order). Here the links are: is it a pause, is the reopening price ours, does the order get into that auction.
- **The counts are recomputed by a second person** before the hand-in (missing in round 7).
- **Days, not cases,** carry every chance; spring 2020 stands apart in every table.

## What the memory says

Searched: halt, LULD, limit up, trading pause, circuit breaker, reopening, flash crash, sudden fall, intraday reversal, stop orders. Nothing on pauses. Nearest: `IS12` (fall of half a day's swing within five minutes, bought: 1.3 bp after 30 minutes, -4.2 to the close), `IS06`, `ev03`.

## How a pause is found in the minute bars (written 31 December 2026, 19:15 UTC, before any count)

A pause lasts at least five minutes, so at least **four whole clock minutes** hold no trade on any exchange. Written after looking at 41 reopening auctions of Nasdaq's own feed (dates, times, opening price of the bar that holds them), before any count over the shares.

| Part | Rule |
|---|---|
| Shares, days | members of the day of S&P 500, 400, 600, Nasdaq-100; 2016 to 2021 (S&P 400 and 600 bars from February 2017); regular session; price before the hole from 5 dollars (from 3 shown) |
| Hole | 4 to 29 empty minutes between two bars; 30 and more: news halt, counted apart |
| Lively | the share traded in at least 9 of 10 minutes of that day outside holes of four and more, and in every minute but one of the ten before the hole (or since 9:30) |
| Move | lowest price of the last two minutes before the hole against the mean of the five minutes before (after 9:30 or a reopening: what there is): at least 70% of the band. Rises the same way. The larger of the two gives the side |
| Band | S&P 500 and Nasdaq-100 5%; S&P 400 and 600: 5% too, because the Russell 1000 list is not in the store (10% shown apart); doubled 9:30 to 9:45 and 15:35 to 16:00 up to 21 February 2020, afterwards doubled only 15:35 to 16:00 |
| Not counted | the four market-wide halts (9, 12, 16, 18 March 2020); pauses ending after 15:50 (closing auction) |
| False finds | a pause cannot leave one, two or three empty minutes. Holes of these lengths under the same conditions show how often chance alone does it; carried on to four and more |
| Known days | Nasdaq's reopening auctions 2018 to 2021 (156 names, not from the bars); GameStop on 28 January 2021 (19 pause times printed by the plan's operators) |
| Comparison | the same move of at least 70% of the band, no hole within ten minutes after |

**Three readings that were in the code from the start and not in the table above** (found by the checker, written here afterwards): the minutes of an earlier pause do not count as quiet minutes; the share needs bars in 60% of the session's minutes; where fall and rise are equal it counts as a rise. Without the first the count is 66 instead of 101, and GameStop's 19 printed pauses would give 6 holes instead of 18. The other two move 5 and 3 cases.

## Sources read

One scout ([note](../notes/events_flow-r08_sources.md)). `marketwatch.com` and `investopedia.com` do not admit our searches: for the closed list.

| Rule | Since |
|---|---|
| Band around the mean trade of five minutes: S&P 500, Russell 1000 and listed funds 5%, others 10%; from 0.75 to 3 dollars 20% | 2013 (memory), Cboe FAQ of 21 February 2020 read in full |
| Doubled 9:30 to 9:45 and 15:35 to 16:00 | until 23 February 2020; from the 24th only 15:35 to 16:00, and only for the first group and shares up to 3 dollars |
| Best offer at the lower band for 15 seconds: pause of five minutes, then auction at the home exchange | |
| Auction starts 5% beyond the band that was hit, wider with every extension of five minutes | 20 November 2017 |
| Would end after 15:50: no reopening, closing auction | |

- **Large shares after falls, 195 pauses at Nasdaq 2010 to 2014** (Hautsch and Horvath, in part): the price drops back when trading resumes and then drifts to about where the pause began. Swing doubled, spreads wider. Equal falls before the rule existed had settled within minutes. No rule to trade, no costs.
- **Small shares, 10,475 pauses after falls 2024 to 2026** (a trading firm, no code): the reopening is 2.9% lower still, 15 minutes later another 0.7%. The spread there and back is 1.9%.
- **"76 to 87% come back"** (SEC staff, search summary and slides) means back inside the band, both sides together; it is no return from the reopening price.
- **Not found:** any measured return for large shares after falls, by news or against equal falls without a pause.
- **The order:** a member of the broker's staff says orders sent during a halt are held until it ends (forum, 2025). Whether they take part in the auction is not said anywhere we may read.

## The count

[Table](../notes/events_flow-r08_count.txt), 2,239,419 share-days with bars, funds apart. Falls, price from 5 dollars, reopening before 15:50.

| Pauses after a fall | Pauses | On days | First of the share that day |
|---|---|---|---|
| 2016 to 2021 | 307 | 73 | 221 |
| **outside February to April 2020 (the gate: 300 on 100)** | **101** | **49** | **57** |
| of these S&P 500 and Nasdaq-100 / S&P 400 / S&P 600 | 33 / 21 / 47 | 23 / 11 / 19 | |
| by year 2016, 17, 18, 19, 20, 21 | 18, 3, 6, 5, 18, 51 | 8, 3, 5, 4, 14, 15 | |
| Rises, outside | 153 | 99 | |
| [2022 to 22 December 2026](../notes/events_flow-r08_later.txt), any price, counted only | 324 | 114 | 154 |
| 300 funds, outside | 3 | 2 | |

- **One quarter of a year holds two thirds,** and GameStop alone 38 of the 101 outside it (37 of them in 2021).
- **News:** 6 of 57 with results or another filing known by the pause, 6 more with one later that day, 45 with nothing or unknown. Too few to compare.
- **Alone or with others:** outside spring 2020 mostly the only share paused that day; inside it 136 of 164 on days with more than five.
- **Comparison:** the same fall without a pause: 3,009 on 890 days outside, 3,530 on 57 inside. There are enough of them; it is the pauses that lack.
- **Loosened as far as it goes** ([table](../notes/events_flow-r08_loose.txt): from one dollar, half the band, shares trading in 6 of 10 minutes, large reopening bar): 131 on 97 days.

**How sure is a find?**
- Pauses cannot leave holes of one to three minutes. Under the same conditions these come 45, 12 and 3 times, holes of four 82 times: carried on, about one in a hundred finds is chance.
- Nasdaq's own reopening auctions of members, 2018 to 2021: all 36 finds in these names stand there at the same minute. The other way 33 of 42 are found; of the nine, three are news halts of 40 minutes and more, three leave no hole in the bars, three have too small a move by our mean. So the finder misses about one pause in ten.
- GameStop, 28 January 2021: 18 of the 19 printed times, the 19th fell at 15:59.
- Among S&P 400 and 600 shares at the NYSE no second source confirms a find.

## The reopening price

It is in the bars: the first price of the reopening bar is Nasdaq's auction price in 483 of 487 cases (largest difference 65 bp). The raw answers of the auction set hold no reopening prints (code 5: none). A middle reopening bar holds 14 million dollars, an order of 5,000 is nothing in it.

**Found on the way:** the raw daily close (`ext/alpaca_daily`) is wrong on 8 share-days with a late pause, by up to 24% (12 and 16 March 2020 among them); official auction and last bar agree with each other there. Used here: the official close first.

## The bill

[Table](../notes/events_flow-r08_bill.txt). From the reopening to the closing auction; every day was multiplied by a random sign before anything was printed.

| Outside spring 2020, first pause of the share that day | |
|---|---|
| Middle size of the way to the close, either direction | 635 bp |
| Error of the mean by day | 198 bp (S&P 500 and Nasdaq-100 177) |
| Chance in 100 to see 25 / 50 / 100 / 200 bp after costs | 6 / 8 / 13 / 26 |
| The same with 2022 to 2026 opened as well (arithmetic) | 8 / 12 / 23 / 58 |
| Days needed for 60 in 100 at 50 bp | 2,781; there are 8 a year |
| Cost there and back, once / twice | 8 / 15 bp |
| 25,000 dollars, five places of 5,000: trades a year | 9 (26 with spring 2020) |
| Earned a year at 25 / 50 / 100 / 200 bp a case | 0.5 / 0.9 / 1.8 / 3.6% |
| Largest loss if nothing is earned, middle / bad path, spring 2020 in it | 31% / 64% |

## The recomputation

[Note of the checker](../notes/events_flow-r08_checker.md), own code. By the page's words he gets 66 falls on 43 days; with the readings named above he finds all 801 of my cases and explains the other 5 and 3. His doubt: "lively" uses the whole day, also after the pause. With the time before the pause alone he counts 439 falls on 326 days, past the gate. I do not take that as a passed gate:

- Under that reading holes of 1, 2, 3, 4, 5 minutes come 471, 209, 135, 142 and 62 times. Carried on from two and three, chance alone gives about 87 and 56. **About 60 stand out**, no more than my own count. 390 of the 439 lie before 9:45 in thinly traded shares.
- A trader is told of the pause by the exchange. Hindsight in the finder decides what we count, not what he knows.
- It can still tilt the sample to shares that stayed busy; real pauses of thin shares are missing from it.

## Ideas and decisions

1. [`ef_halt_reopen`](../../../ideas/ef_halt_reopen.yaml), the idea as ordered. **Advice: reject, not decidable.** Both stops of the gate are met: 101 pauses on 49 days instead of 300 on 100, chance 8 instead of 60.
2. [`ef_halt_small`](../../../ideas/ef_halt_small.yaml), all US shares, where there are thousands of pauses a year. **Advice: reject.** The only measurement says the fall goes on, and we would need bars of some 4,000 more names.

## Plan of one first look (asked for; not advised)

One form: buy 5,000 dollars in the reopening auction after a share's first fall pause of the day, sell in the closing auction, 2016 to 2021, costs once and twice. Headline: mean by day less the mean of unpaused falls of the same size third and list, entered six minutes after the fall, on the same day or, without one, in the same quarter. "Comes back": above 50 bp after costs, p under 0.05 by day, above zero without spring 2020 and without the five best days. "Goes on": under -50 bp with the same p. Anything else: "not decidable", **which it would be in about nine of ten cases even if 50 bp were true.** That is why I do not ask for it.

## Weak points of this round

- Three readings stood in the code and not on the page before the count.
- The Russell 1000 list is missing: S&P 400 and 600 shares were judged by the 5% band, so some finds are holes after moves that cannot have led to a pause of a 10% share. That makes the count too high, not too low.
- Bars for S&P 400 and 600 members of 2016 are only partly there.
- The figures of 2022 to 2026 include prices under 5 dollars; the chances with these years carry the error of 2016 to 2021 over.
- NYSE is said to publish a history of all halts. It was not opened; its terms are unread. It would settle the finder's doubts, not the number of cases.

## Feedback of the head

## Feedback of the head (31 December 2026, gate 1)

**Verdict: not decidable, closed at the count.** 101 pauses on 49 days where 300 on 100 were asked, 8 chances in 100 where 60 were asked. I read the count and the bill; the page agrees.

- **The size of the question was the doubt from the start,** and an evening of counting settled it: large shares are paused about eight days a year.
- **The checker's 439 falls** (a looser word for "lively") do not open the gate: the lead shows that most of them are holes in thin trading before 9:45. Taking a reading that happens to pass would be moving the gate.
- **Good:** the finder was held against Nasdaq's own reopening auctions before the count; unwritten readings are named as written later.
- **Found on the way:** 8 false raw closes in `alpaca_daily`, noted on the data sheet.
- **Where next:** the department rests.

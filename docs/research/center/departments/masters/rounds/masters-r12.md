# Round `masters-r12`: who had to buy and sell goods futures this week?

Opened 1 January 2027, evening. Stage `scouting`, a long round (handbook, section 4, point 8). **No return had been computed when sections 1 to 4 were written.**

## What I change after the last feedback

- Round 11 sorted by name and found faults late. Here the closed part is locked by the loader itself, with tests, before any price is read.
- Head, 1 January, with the owner's word: a rule is built from what was understood, link by link, not guessed once. The link that can break the idea comes first.
- Round 10: the order names several lines for the one test. The chance to pass all of them together is counted before the plan is frozen (lesson 50).

## 1. Who trades goods futures, and why anybody should be paid

A goods future fixes today the price of corn, oil or cocoa to be delivered later. For every buyer there is a seller, so somebody has to want the other side.

- **Producers and merchants** own the goods or will need them. They sell futures to be safe from a fall, or buy them to be safe from a rise. Their need changes slowly. But they trade far more than their crops change: they sell into rising prices and buy back into falling ones (Cheng, Xiong 2014, read in full).
- **Funds** mostly follow prices. They buy what has risen and sell what has fallen, and they do it soon, because their rules and their risk limits say so. They turn over 9% of their positions a week, the hedgers 5% (Kang, Rouwenhorst, Tang, read in full).
- **Index funds and the banks behind them** hold a fixed basket and do not care about the price. The old report counts the banks as hedgers, which is wrong.
- **The small** do not matter; nothing follows from their trades.

**What is printed.** On Friday at 15:30 New York time the regulator prints who held what on Tuesday evening. From one Tuesday to the next one can see how much the hedgers as a group have bought or sold, as a share of all open contracts: about 3% in an ordinary week. It is a sum. It does not say who wanted the trade.

**The story.** A price rises. Funds want in, now. A grain merchant did not plan to sell today; he does it if the price is a little better than fair. So the price goes a little too far, and when the hurry is over it slips back. That slip is the merchant's pay. Whoever buys with the merchants and sells with them, a few days late, would get the rest of the slip.

**Why it might still be there.** The patient side carries goods or contracts it did not plan to hold, ties up money, and can lose much before the price comes back. **Why it might be gone.** The report is free and on time, and there is far more patient money than there was. The nearest case is known: the dent that index funds left when they moved their contracts on fixed days was 0.3 to 0.4% from 2004 to 2011 and gone from 2012 to 2019 (Irwin, Sanders, Yan 2022).

## 2. What is known

Sixteen sources, five read in full by the scout; I read the sorting, the regressions and tables 2 to 4 of the main one myself. Details, sizes, objections and a table of every rule others have tried: [`masters-r12_sources.md`](../notes/masters-r12_sources.md).

- **For it.** One team, 26 goods, 1994 to 2014: the fifth the hedgers bought most beat the fifth they sold most by 0.21% in the days nobody had the report yet, by **0.30% from the Tuesday after the report on, for six days** (t 3.6), by 0.15% in the two weeks after (t 1.2, may be luck), then by nothing. A second author repeats it with the same method to 2017 or 2021 (slides read, article not).
- **When it was larger,** by the same team: among goods with much hedging (0.51% over days 5 to 20; nothing in the others), after the hedgers had lost money, after four weeks of trading one way, in thin markets.
- **Against it, read in full.** Good by good, positions do not foretell prices: ten farm goods to 2006 (Sanders, Irwin, Merrin), 24 goods to 2011 (Lehecka), index funds to 2012 (Hamilton, Wu). These ask each good alone, which sees less than a comparison across goods.
- **The hole everybody left.** The goods the hedgers bought most had just fallen 3.1% in two weeks and those they sold most had just risen 3.7%. Nobody put a plain "buy last week's losers" beside it. **That is our first question.**
- **No source counts costs, and none shows the years after 2014 by themselves.** The slow sister of the signal, the level of positions, lost money in goods from 2013 to 2018 (Fan and others 2020), as it did here.

## 3. The chain, and what should be seen at each link

| | Link | Should be seen | Could break it |
|---|---|---|---|
| 1 | Is there more in the change of positions than last week's price turned round? | At equal past price, goods the hedgers bought rise afterwards. In days that can be traded (from Monday's close) | The change says nothing once the past price is known |
| 2 | Funds follow prices | Positions move with the same week's and last week's price | (firm in all sources) |
| 3 | Hedgers take the other side unplanned | The fall before their buying is not followed by a further fall; they give the position back within a month | Hedgers simply know more: then the price would go on their way without coming from too far |
| 4 | The price comes back after the print | Gain lies in days 5 to 20, not only in days 1 to 4 | All of it is over by Monday |
| 5 | More where the patient one is under strain | Larger with much hedging, after losses, in thin goods, after wild weeks, with few days to delivery | Same size everywhere: then it is no pay for strain |
| 6 | It is left after cost and is neither trend nor carry | Gain above cost; not explained by last year's price or the slope of the curve | It is carry or trend in another coat: then stop |

## 4. What the data can carry (counted without a return)

Table: [`masters-r12_ground.txt`](../notes/masters-r12_ground.txt); list of goods and report codes: `config/research/ma_positions_ground.yaml`.

- **26 goods in 17 units** that are moved by the same things (crude, heating oil and petrol are one; so are the three soy goods). Positions and prices for 23 of them from October 1992 or soon after; copper and Kansas wheat from September 1995, milk from October 1997, coffee only from February 2007. Report codes changed in 1998 (grains), 1996 (hogs) and 2006 (petrol); they are joined.
- **Prices** are the last of the day, no official settlements. Days present: 95 to 99 in 100. Stuck prices are rare but for milk before 2000 (28 in 100) and oats and corn before 2008 (5 to 8).
- **Not the front contract everywhere.** Crude, corn, wheat, beans, cattle and hogs are held in one fixed month of the year, seven to nine months ahead in the middle. The source used the nearest contract. Pressure from hurried funds should be stronger there, so our prices may show less. The files hold only one contract nearer than that; for the oils and gas the energy office's prices of the first four contracts are in the store as well.
- **The day of the print.** The Friday after the count, in 91 weeks of 100; Monday in holiday weeks. Late by weeks in October 2013 and from December 2018 to February 2019, when the government was shut. Those days are estimates by rule, set late rather than early. A signal acts at the close of the first trading day **after** the print: Monday in a normal week.
- **Classes of traders.** The old report runs through all years. The finer one (producers, banks, money managers) starts in June 2006.
- **Read here before.** Prices of these goods by rules over months, 1980 to 2021 (`x_futures_eight_signals`, trend records). Positions: only their 52-week mean. **The weekly change was never read, in any year.**

## 5. The halves, drawn by lot

`scripts/research/center/masters/r12_halves.py`, result `config/research/ma_positions_halves.yaml`. Seed: the hash of the head's commit f365e34c. Drawn once.

- **Learning years,** one of each neighbouring pair: 1993, 1996, 1998, 1999, 2002, 2004, 2006, 2007, 2009, 2012, 2014.
- **Goods, drawn by unit in five groups of like kind. Learning:** the oils, platinum and palladium, copper, corn and oats, the soy goods, hogs, milk, cocoa, coffee, orange juice (16 goods, 10 units). **Withheld in all years:** natural gas, gold and silver, rice, the wheats, cattle, cotton, sugar (10 goods, 7 units).
- **First check,** later and once: everything of 1993 to 2014 outside the learning cells. **The one test:** all goods, 2015 to 2021.
- **The door** is `r12_door.py`. It cuts prices to the open cells while loading; the first day of each learning year has no return, because it would need a price of a closed year. Positions of the learning goods (no returns) may be read through all years to 2014, for the 52-week mean. Tests: `tests/test_ma_positions_ground.py`.
- **What the workshop can see.** Its share is about a quarter of the source's goods and years. An effect of the source's full size (t 3.6) would show there with t near 1.8. So single conditions inside the workshop can only be hints, and the first check must carry weight.

## 6. The workshop

*(after the head's commit of the halves)*

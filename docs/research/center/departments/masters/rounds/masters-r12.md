# Round `masters-r12`: who had to buy and sell goods futures this week?

Opened 1 January 2027, evening. Stage `result_review`, a long round (handbook, section 4, point 8). Sections 1 to 5 were written before any return. **Outcome: the first check missed its lines, the idea is closed (section 8). What the next idea about positions can build on stands in section 11.**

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
- **Read here before.** Prices of these goods by rules over months, 1980 to 2021 (`x_futures_eight_signals`, trend records). Positions: their 52-week mean there; and `P12` of the strategy search held five funds, gold and oil among them, from 2006 to 2021 while speculators had bought over four weeks: 1.7 points a year **behind** always holding them (t -1.4; gold -1.9, oil -5.6). I had missed this when I first wrote that the change was never read. It is one look at two of our goods, in the direction of the idea, and it reaches into the years left alone. The **weekly** change against others across goods was never read, in any year.

## 5. The halves, drawn by lot

`scripts/research/center/masters/r12_halves.py`, result `config/research/ma_positions_halves.yaml`. Seed: the hash of the head's commit f365e34c. Drawn once.

- **Learning years,** one of each neighbouring pair: 1993, 1996, 1998, 1999, 2002, 2004, 2006, 2007, 2009, 2012, 2014.
- **Goods, drawn by unit in five groups of like kind. Learning:** the oils, platinum and palladium, copper, corn and oats, the soy goods, hogs, milk, cocoa, coffee, orange juice (16 goods, 10 units). **Withheld in all years:** natural gas, gold and silver, rice, the wheats, cattle, cotton, sugar (10 goods, 7 units).
- **First check,** later and once: everything of 1993 to 2014 outside the learning cells. **The one test:** all goods, 2015 to 2021.
- **The door** is `r12_door.py`. It cuts prices to the open cells while loading; the first day of each learning year has no return, because it would need a price of a closed year. Positions of the learning goods (no returns) may be read through all years to 2014, for the 52-week mean. Tests: `tests/test_ma_positions_ground.py`.
- **What the workshop can see.** Its share is about a quarter of the source's goods and years. An effect of the source's full size (t 3.6) would show there with t near 1.8. So single conditions inside the workshop can only be hints, and the first check must carry weight.

## 6. The workshop

Halves committed by the head in 53248a7d, then opened. Bench `r12_lab.py`, first tried on invented goods (`r12_invented.py`): it finds nothing in luck, blames the price where the price turns and the positions where the hurry turns. Programs `r12_w1.py` to `r12_w8.py`; every look is a row in `trials.csv`, about 230 forms in all.

*(Sentences in this section were toned down after the outside reader, section 10. The t values of links 1 to 5 come from all eleven years, four of them with an assumed day of print; on the seven clean years they are lower, section 11.)*

**Link 1, the one that could break it: it is not last week's price turned round.** In the workshop last week's price move did not turn, it went **on** (ten days, slope t 2.3 to 2.7). In the closed years it did so hardly at all (section 8). The hedgers sell into it. Their change of position alone shows no gain here that could be traded (+0.17% in ten days, t 1.0, where the source's size would be about 0.36; nothing at all without the thin goods). A reading that fits: the good half (funds' hurry turns back) is eaten by the bad half (hedgers stand against a move that goes on). Hold the past price equal, and the hedgers' buying foretells a rise (t 2.1 to 2.4). It may be one reason why the literature quarrels: looked at alone, positions say little; the main paper found them stronger once the week's return was held equal. That is a guess.

**What follows from it: a price move has two parts.** The part the funds made by buying comes back. The part that came without them, or against them, goes on. In a table of thirds, next ten days against the mean of all goods:

| | hedgers sold (funds bought) | middle | hedgers bought (funds sold) |
|---|---|---|---|
| price fell | -0.30% | -0.31% | -0.11% |
| middle | +0.14% | -0.24% | +0.27% |
| **price rose** | +0.08% | +0.17% | **+0.61%** |

**Link 2** holds as everywhere: hedgers sell what rises (rank correlation -0.54 in the same week).
**Link 3, partly.** Hedgers go on buying one more week and give back a part from the third or fifth week on.
**Link 4.** The gain sits in days 1 to 5 and 6 to 10 after the first possible fill, some of it up to day 15.
**Link 5, mixed.** Stronger, as the source says, with much hedging (t 3.0 against 0.6), after four weeks one way (t 2.6) and where our files hold the near contract (t 2.5 against 0.6). **Against** the source: nothing after hedgers' losses. For the sum of both parts, hedging need makes no difference. No condition was added to the rule.
**Who carries it** (finer report, since 2006): producers on one side, funds on the other, banks nothing. As in the source.
**Link 6.** With the trend of 60 days and the slope of the curve held equal the sum keeps t 2.2 of 2.8. Daily correlation with a trend book 0.33, with a curve book 0.17. It is a cousin of trend, not trend.

**The rule that follows,** in one sentence: buy the goods whose price rose although the funds sold, sell those whose price fell although the funds bought.

**What speaks against it comes first.** In the seven clean learning years (2002 to 2014, see below) the rule made 9.7% a year after cost on one unit long and one short, and
- **simply holding the same goods made more:** 12.9%, with a better ratio (0.86 against 0.81);
- **all the money came from the long side** (12.3%), the short side lost 2.5% a year;
- **without the three best goods 0.6% is left,** and with the five thin goods in 4.0%;
- **its lead over last week's price alone is 1.7 points with an error of 5.2.** On this sentence the idea stands or falls;
- about 310 forms had been tried on these cells (my own 232, the quant's and the skeptic's with them).

| Workshop, 2002, 2004, 2006, 2007, 2009, 2012, 2014; 11 goods that are not thin | Gain before cost | Ratio | After all cost | Ratio | At twice the cost | Largest loss |
|---|---|---|---|---|---|---|
| **Price rose although funds sold** | 12.3% | 1.02 | **9.7%** | **0.81** | 7.2% | 15% |
| Last week's price alone | 10.7% | 0.75 | 8.1% | 0.57 | 5.4% | 22% |
| Hedgers' change alone | 3.3% | 0.24 | 0.5% | 0.03 | -2.4% | 37% |
| Trend of 20 days | 4.0% | 0.20 | 1.5% | 0.07 | -1.0% | 70% |
| Trend of 250 days | 7.0% | 0.31 | 5.7% | 0.26 | 4.5% | 52% |
| Slope of the curve | 5.7% | 0.28 | 4.0% | 0.20 | 2.3% | 42% |
| All goods held long | 13.3% | 0.89 | 12.9% | 0.86 | 12.5% | 26% |

Fully paid: 4.9% a year above bills.

**Is it trend in another coat?** Beside a plain trend of 20 days 11.7 points of its 12.3 are left before cost (error 4.7), beside last year's trend 11.1 (error 4.8), beside last week's price 7.7 (error 4.2). The positions make it another thing because they pick, among the goods that moved, those that moved without the funds: dealt out by lot they beat it in 1 of 200 draws. But half of the score is a one-week trend, and if the first check shows that only this half earns, the idea is closed as trend.

**Three repairs, and why the figures fell.** My first table read 15.4%, ratio 1.11 after cost. The quant built the rule a second time from the written words alone: the score often ties, and my sorting had happened to break the ties in the best of three ways (0.92, 0.98, 1.19). Tied goods now share the stake. The skeptic knew that before 2000 the report was printed only every two weeks; which weeks, nobody here can say, so the years before 2001 fall out (with an assumed print a week later all eleven years gave 10.0%, ratio 0.82). Costs are now ticks at the price of the day, change of contracts paid. The store's fault stands on the data sheet `futures_proxies.md`.

**Attack on it, by myself, still with the first program.** If the positions are dealt out by lot, but keep their tie to last week's price, the ratio is 0.53 in the middle, 0.88 at the best five in a hundred, and not one of 200 draws reaches 1.21. So the positions add something here. But: of 14 neighbours (other scaling, weights, windows, holding times, shares) **none is as good**; they lie between 0.56 and 1.00. The form I wrote down first happens to be the best, so about 0.8 is the honest workshop figure, and half of that is what I expect outside. Conditions joined and a learner (each year left out) add nothing. With the repaired program none of 200 draws by lot is as good either. The skeptic's own build, harder draws, and fills up to three days later kept the gain; without the three oils about half is left.

**The bill, in an account: a small one cannot hold it.** Fully paid, long and short each bind money, so the account earns half of the book. With 20 goods, five a side in three parts, one stake is 3.3% of the account: 3,300 dollars of 100,000. Twelve goods have a contract of a tenth or so of the usual size (crude, heating oil, petrol, gas, gold, silver, copper, corn, wheat, beans, meal, bean oil; by search summaries of brokers' lists), and even most of these are larger than that. Cattle, hogs, sugar, cocoa, coffee, cotton and Kansas wheat have none in my table. In whole contracts, counted on invented worlds with own rounded contract values and the dearer cost of small contracts:

| Account, dollars | 25,000 | 50,000 | 100,000 | 250,000 | 1,000,000 |
|---|---|---|---|---|---|
| Part of the gain left | 18% | 33% | **47%** | 64% | 87% |
| Part of the ratio left | 27% | 42% | 56% | 67% | 85% |
| Goods held, of about 15 | 1 | 4 | 6 | 9 | 13 |

(200 worlds. In a weaker world 14, 28, 43, 61 and 83% of the gain.) (On the 11 goods of the workshop 100,000 dollars kept 80%; that count was too kind, because fewer goods mean larger stakes.)

## 7. The first check: what it can answer

Plan: [`masters-r12_plan.md`](../notes/masters-r12_plan.md). Written before the check was opened. The question "do the positions add anything to last week's price?" turned out to be two. **Whether they hold anything at all** can be answered with seven years: at the size seen in the workshop 69 chances in 100, with 8 in 100 for a wrong yes. **Whether the rule is better than last week's price alone** cannot: 28 in 100 at the size of the workshop, 44 at 3 points a year. The words for every outcome stand in section 6 of the plan, written before.

## The head's word before the first check (1 January 2027, night; no price outside the workshop read)

1. **Opened for question A** (do the positions hold anything beyond last week's price?), on the seven counted years, once, by draft 3 of the plan. A true lead of 1.7 points is seen in 69 of 100 cases, a wrong yes comes in 8.
2. **Question B** (is the rule better than last week's price alone?) cannot be told here at a size one may believe. Whatever its sign, it is worded as section 6 says and is no reason for anything.
3. **No depot** follows from any outcome; the contracts are too large. 2015 to 2021 stays shut by the condition of section 5.
4. After the run: a blind recount from the plan alone, then the outside reader.

## 8. Result of the first check: all four lines missed, the idea is closed

One run, 1 January 2027, commit f312b007, whole output in [`masters-r12_first_check.txt`](../notes/masters-r12_first_check.txt).

**Question A: it is not shown that the positions hold anything beyond last week's price.** The rule is better than 83 of 100 draws by lot; 90 were asked. (At the workshop's size the check would have missed a true effect in 31 of 100 cases, so this is "not shown", not "shown to be nothing".) **Question B cannot be told:** the lead over last week's price alone is 3.3 points a year with an error of 4.4. No depot could have come from the rule in any case: an account of 100,000 dollars would keep less than half of its gain. **And simply owning the goods did better for the same money:** 2.5% a year after cost against 1.2% for the rule fully paid (it binds money for both sides), though with a far larger loss on the way, 63% against 19%.

| 2001, 2003, 2005, 2008, 2010, 2011, 2013; 20 goods; one unit a side | Before cost | After all cost | Ratio | At twice the cost | Largest loss |
|---|---|---|---|---|---|
| **The rule** | 4.8% | **2.3%** | **0.23** | -0.2% | 19% |
| Last week's price alone | 1.5% | -1.0% | -0.09 | -3.6% | 26% |
| Hedgers' change alone | 0.5% | -2.2% | -0.19 | -4.8% | 29% |
| Trend of 20 days | 0.7% | -1.8% | -0.11 | -4.3% | 60% |
| Trend of 250 days | 4.5% | 3.2% | 0.17 | 1.9% | 38% |
| Slope of the curve | 14.2% | 12.8% | 0.76 | 11.3% | 31% |
| All goods held long (one unit in all) | 2.8% | 2.5% | 0.17 | 2.1% | 63% |

The slope of the curve (carry) is the best row. It is no find: the best of several, two errors from zero, 4.0% in the workshop, -0.29 in 2013 to 2021 (`x_futures_eight_signals`), and closed by the owner.

| Line | Asked | Came out | |
|---|---|---|---|
| 1. Ratio after cost | 0.4 | 0.23 (error 0.38) | missed |
| 2a. Against draws by lot | 90 of 100 | 83 | missed |
| 2b. Left over beside four books | more than one error | 2.5, error 3.2 | missed |
| 3. At twice the cost | above zero | -0.2% | missed |

**Beside it, without a say.** Fully paid 1.2% a year. Long side 1.6%, short side 0.7%; without the three best goods -1.3%. Two of seven years (2008 and 2011) brought more than all of the gain. The goods withheld in all years, among themselves, 2001 to 2014: -0.6%, **behind** last week's price (6.0%), and better than only 17 of 100 draws. With the six thin goods in, the rule beats 97 of 100 draws and earns 1.8% after cost. That is a side figure, was fixed as one without a say, and opens nothing.

**What shrank.** From 12.3% before cost in the workshop (11 goods) to 4.8% (20 goods), 1.3 errors: fading is likely, not shown. Last week's price, which went on in the workshop (10.7%), made 1.5% here. Costs of 2.5 points took half of the little that was left.

**The source's own claim was not put to this test.** A new rule was. The source's form ran only beside it, as "hedgers' change alone", and its strongest form, among goods with much hedging, not at all (section 11 says what the workshop shows of it).

**What follows from the plan.** The idea is closed, without another look at these years in any form. 2015 to 2021 was not opened and stays unread for the next idea about positions.

## 9. The blind recount

By `rc-checker`, from the plan alone: [`masters-r12_recheck.md`](../notes/masters-r12_recheck.md), one week in May 2008 by hand, raw prices and positions against the source files without a difference.

| Line | Program of the round | Recount | |
|---|---|---|---|
| 1. Ratio after cost | 0.23 | 0.25 | missed in both |
| 2a. Draws by lot, before cost | 83 | 89 (two other seeds: 84, 84) | missed in both |
| 2b. Left over (error) | 2.5 (3.2) | 2.5 (3.1) | missed in both |
| 3. At twice the cost | -0.15% | **+0.08%** | **do not agree**: the figure is zero, its sign hangs on how the last 250 days are counted |

The daily gains of the two go together at 0.9995. **The verdict stands on both: one missed line closes the idea, and three are missed in both.** Said openly:
- The program had a small fault: two goods whose price did not move in a week were ranked by rounding noise instead of sharing the place, in 2 of 731 reports. It costs 0.045 points a year and changes no line. It is not mended, so that the committed run can be repeated.
- Line 2a hangs on luck more than it should: over readings and seeds 83 to 91 of 100. Counted **after** cost, one of the recount's three seeds gives 91.5 and would have met it. The plan did not say before or after; program and my order to the checker said before. Two hundred draws are too few for a line at 90.
- Part two, the 26 goods and the other figures without a say were not recounted.

## 10. The outside reader

Somebody without a part, one question: was this given a fair chance? [`masters-r12_outside_reader.md`](../notes/masters-r12_outside_reader.md).

**His answer: a fair chance for the rule, not for the source's own claim. Closing is right all the same.** Harder than it need have been: at the size I expected (a ratio of about 0.4) the check passes in only 44 of 100 cases; half of the goods are held in far contracts; with all 26 goods lines 2a and 2b would have been met, 1 and 3 still missed. What helped it: about 310 forms tried before, mild lines. What weighs most against it for him: the goods never used for learning, 14 years, 17 of 100 draws. He corrected six sentences of this page; they are changed above.

**What a believer would still try** (his list, his guesses): weekly position changes in currencies, bonds and share indices (new, 1 in 20; the only one worth a card, count first); moves on days of crop and energy reports against moves without news (new, 1 in 30); the source's claim with much hedging (the same idea, not allowed); the new report twice a week (the same idea; keep the files).

## 11. What the next idea about positions can build on

Learning goods in learning years only. "Clean" means the seven years from 2002 on; the older four rest on an assumed day of print. Looked at again after the check, without a say: [`masters-r12_links_again.txt`](../notes/masters-r12_links_again.txt). t near 2 is weak, and some 390 forms were looked at in all.

| Link | What the workshop shows | How firm |
|---|---|---|
| Hedgers stand against the move | They sell what rose this week and buy what fell, rank tie -0.54; they go on for one more week and give back a part from week 3 to 5 on | Firm, as in every source |
| Last week's move turns back | **No sign of it.** It went on: t 2.3 to 2.7 on eleven years, 1.3 to 1.8 on the clean ones. In the closed years almost nothing (1.5% a year before cost, error 4.3) | That it does not turn: fairly firm. That it goes on: weak |
| Positions say more than the price | At equal past price hedgers' buying is followed by a rise: t 2.1 to 2.4, clean years 1.8. In the closed years not shown (83 of 100 draws) | Open |
| Who carries it | Since 2006 producers on one side, funds on the other, banks nothing | Weak, as in the source |
| **Where it is stronger** | Much hedging: t 2.6 on clean years, nothing without (0.1). Four weeks one way: 2.1. Near contract: 2.3 against 0.3 | The pattern of the source, each alone weak |
| After hedgers' losses | The source: more than doubled. Here nothing | Not found |

**The source's claim in its own form, and the trap in it.** Goods the hedgers bought most less those they sold most, among goods with much hedging: +0.70% in ten days on the clean years (t 2.2), nothing of the kind with little hedging (-0.30%). That is the source's pattern and about its size. **But the goods with much hedging are the thin ones:** platinum, palladium, oats and orange juice make up 46 of 100 such rows, where a round trip cost 0.11% (platinum) and 0.8 to 0.9% (the other three) in the middle. Without the thin goods +0.11% is left (t 0.3). So the pay for patience seems to sit where it costs most to collect it. Nobody in the sources says so, because none of them counts costs.

**Rules for whoever comes next**
1. Use reports from 2001 on only, or know the day of print.
2. Set the signal beside last week's price from the first look on, in a book and not only in a regression.
3. Ask first in which goods it sits, and what those cost at the price of that day.
4. A ranking over 20 goods in three parts has stakes of 3% of the account: count the contracts before the curve.
5. Let scores that tie share the stake, round before ranking, and say before or after cost for every line.
6. The years 2001, 2003, 2005, 2008, 2010, 2011 and 2013 are read for this; **2015 to 2021 is unread** for weekly changes, but for five funds in `P12`.

## 12. What the next round should do

Nothing with this rule, in no form. If positions are taken up again: currencies, bonds and share indices, with their own ten sources, and a count of separate bets before any price.

## Feedback of the head

**Closed on 1 January 2027: first check missed, 2015 to 2021 kept unread.** The first round built by "depth before speed", in one long evening.

- **What the new way brought:** the claim turned round in the workshop, and we know at which link. The hole in the literature was found by reading, not by testing. Two sorts of fault came out before any check was opened: a lucky order of ties (ratio 1.19 instead of 0.92 to 0.98) and a report printed every two weeks where our store said weekly. The bill for the account came before the plan. And an outsider corrected the page in both directions.
- **The find worth keeping:** the pay for patience sits in the thin goods, where it costs most to collect, and no source says so because none counts costs. This is the second time (after the walls of `models-r11`) that a gain lies exactly where a cost keeps people out.
- **Weak:** 386 forms on seven clean years is a lot of looking for so little ground. The next workshop says beforehand how many looks it may take. And the plan did not say whether line 2a is meant before or after cost; each line says so from now on.
- **The slope of the curve** was the best row of the run (12.8%, 0.76). It is carry, closed by the owner, and it made 4.0% in the workshop: named, not followed.
- **First odds** 1 in 5, 1 in 12 and 1 in 15 stood before the first figure. They were not too low.
- **Where next:** `ca_position_changes` in no other form. Weekly changes in currencies, bonds and share indices would be a new idea with its own sources and a count of separate bets first; it waits.


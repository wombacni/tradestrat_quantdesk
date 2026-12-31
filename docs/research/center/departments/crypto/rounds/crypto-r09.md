# crypto-r09

Started 31 December 2026. Lead: `rc-lead`. Stage: handed in, 31 December 2026. Question of the head: what does the price of a coin perpetual do in the minutes around the funding payment when the rate is large, and is anything left for a private person after real costs in just those minutes?

## What I change after the last feedback

- **First day of each series from the files, not from the sheet** (the head's own lesson of round 8). The count reads the raw funding files of every contract.
- **Everything that decides is recomputed.** Round 8 handed in without a second program; here the counts go to a checker before the report.
- **No sign before the word.** Prices around large rates are read only as dollars traded and as scatter without a sign. The premium index also shows the price: its bars after a stamp are not opened.

## Sources read

[Scout's note](../notes/crypto-r09_literature.md). Rules of Binance come from search summaries (its own site is shut to programs).

## Count: definitions (written before counting)

- **Stamp:** a row of the raw `fundingRate` files of the archive, all USDT perpetuals, ended ones included. A copy under `...SETTLED` with the same hour as the plain symbol counts once. Time = `calc_time` rounded to the hour; the distance to the full hour is shown.
- **Size:** |rate| at least 0.1, 0.2, 0.3, 0.5, 1%. By sign, year, interval. Separate days and contracts; share of the ten contracts and ten days with most; how often the same contract was above the line at its stamp before.
- **Can be traded:** at least USD 1 million in the 24 hours before and at least USD 100,000 in the five minutes before the stamp (so that USD 1,000 is at most 1%). Known before the order, except the last five minutes, shown apart.
- **2025 and 2026:** funding rows only, no bar opened.

## Scatter without a sign: definitions (written before the run)

Five-minute bars of the store, tradable stamps of 2021 to 2024. Windows: 5 minutes before to 5 after the stamp; from 5 minutes after for 10, 30, 60 minutes; from 30 to 5 minutes before.
Each move is turned to the receiving side and then **multiplied by one random sign for the whole day** (number 20261231). Printed: scatter, the 1 in 100 and the worst case of the scrambled moves, and the error of a mean with whole days as units. The mean is never computed, and the payment is not added, because the scatter with it would betray how much of it the price gives back. The same for the calm stamps of the same coins and hours.
Chances: one-sided 5%, gain after costs of 5, 10, 20 bp a case, error as found. Money: fixed stakes, fully paid, USD 10,000.
Second run, thought of after the first had shown one moment with 104 contracts at once: at most five contracts a stamp, those with the largest rates (nobody holds a hundred). Written down as a further look; no mean was seen in either.

**Exact words for whoever recomputes:** the five minutes before a stamp are the store's bar that ends at it, the 24 hours before are the 288 bars that end with it; a move is close of the last bar over open of the first, less one, and needs trades in both. Windows by bars counted from the stamp: -5 to +5 = the bar before and the bar after; +5 to +15 = the 2nd and 3rd bar after; +5 to +35 = 2nd to 7th; +5 to +65 = 2nd to 13th; -30 to -5 = the 6th to the 2nd before. Error of a mean = root of the sum of squared day sums, over the number of cases.
**Calm stamp:** same contract, same hour of the day, |rate| at most 0.02%, 3 to 30 days earlier, the nearest; if none, 3 to 30 days later.

## What is set aside

**2024 is set aside; the first look may use 2021 to 2023 only.** Why 2024: nearest to today, has the four-hour stamps that rule now, and by itself passes the count of the gate (from -0.3%: 710 stamps, 218 days, 118 contracts).
*Order of things, said openly:* the head asked for this line before any scatter was looked at. His word reached me after both scatter runs, which show 2024 beside the other years, with scrambled signs and without a mean. The choice rests on the count, but it was not blind to the scatter.

**Recheck of the counts** ([checker](../notes/crypto-r09_checker.md)): own code, every figure of 2021 to 2024 equal, errors within 0.05 bp. Two rows of 2026 differ (CATUSDT has two rows in one hour). Found by him: the archive has no funding for the first listings of ICP, TLM and BNX (1,015 days), so "ended ones included" is not quite complete.

## Two measurements still without a price move: definitions (written before the data were read)

**How well is the rate known?** Rebuilt from the premium index by the minute: mean of open, high, low, close of each minute, weights 1, 2, ... n over the interval so far, plus the clamped interest. Taken 60, 15, 5, 1 and 0 minutes before the stamp, compared with the paid rate, once times hours/8 and once not (which one was used in which year is open in the sources; the version that fits the paid rate at 0 minutes counts, by interval and year).
Shown for stamps with a rebuilt rate of -0.3% or lower 5 minutes ahead: how many are paid at least -0.2%, how far paid and expected lie apart, how many large ones are missed. *No premium bar that ends after the stamp is read.*

**What does a trade cost in these minutes?** 60 drawn stamps from 0.3% (59 of them negative). Half spread as a share of the middle price, weighted by time, and dollars standing at the best price, in the minutes: -60 to -30 (reference), -6 to -5, -1 to 0, first 15 seconds, 15 to 60 seconds, 1 to 2, 5 to 6, 10 to 15, 30 to 60 after.
*To other years and coins:* the hourly table of the store has a half spread for every coin and hour. On the 60 stamps the reference is compared with that table; the factor of each minute against the reference is then put on the table's value of every tradable stamp. It assumes that the spread widens by the same factor in 2021 and today; that is not shown.
Cost of a round trip = 2 x 5 bp fee and the two half spreads at the minutes of the two orders; a move of the price between decision and fill is not in it.

## The bill by the minute: definitions (written before the run)

- **Cases:** expected rate 15 minutes ahead (rebuilt as above) at -0.3% or lower; at least USD 1 million in the 24 hours and USD 100,000 in the five minutes that end 15 minutes ahead. All of it is known when the order is sent. At most five contracts a stamp, the lowest expected rates first.
- **Form 1, collect:** bought at the first price from 5 minutes before the stamp, sold at the first price from 1 minute after it. **Form 2, after the rush:** bought at the first price from 1 minute after, sold at the first from 15 minutes after. Both are long: the subject is large NEGATIVE rates.
- Scatter as before: one random sign a day, no mean, payment left out. Chances one-sided at 5% for 5, 10, 20 bp after costs, on 2021 to 2023 and on 2024.
- **Money:** USD 10,000, five places of USD 2,000, fully paid. Largest loss: days drawn again 2,000 times from the scrambled moves of 2021 to 2024, a year of 365 days, with the net gain put on every case; middle and 1 in 10. *Scrambling makes falls and rises alike; a real squeeze that breaks is a fall, so the true loss is larger.*

## Plan of the first look (written before the cost and the scatter by the minute were known; runs only on the head's word)

- **Years 2021 to 2023.** 2024 stays unread for one confirming look with the same words. 2025 and 2026 closed.
- **Cases, orders, stakes:** exactly as in "The bill by the minute". Signal 15 minutes ahead, order 5 minutes before (form 1) or 1 minute after (form 2). Two forms, no third.
- **Result of a case:** price move of the long, form 1 plus the rate really paid, less two fees of 5 bp and the two half spreads measured for these minutes and carried to the coin and hour. At once and with the whole cost twice.
- **Comparisons that hurt:** (a) same coin, same hour, a stamp with a rate of at most 0.02%, 3 to 30 days away: the same minutes, price move alone; (b) the same coin and day, the same minutes two hours before the stamp, when nobody is paid (not for contracts paid every hour or two). (b) asks whether one only earns from being long in a squeezed coin.
- **Dropped if any of these holds,** each form by itself:
  1. mean gain after costs under 5 bp a case, or t by day under 2;
  2. below zero at double costs;
  3. the price move with the payment does not beat (b) by at least half of the gain before costs;
  4. 2022 or 2023 alone below zero;
  5. the ten best days or the five best contracts carry more than half of the gain;
  6. largest loss over 50% with five places of a fifth of the account.
- **Shown, decides nothing:** by size of the expected rate (0.3 to 0.5, 0.5 to 1, above 1%), at the cap or not, interval, dollars traded; share of the payment the price gives back.
- **The mirror** (sell short before the stamp, buy back after: pays the rate, earns the fall) can be read off form 1 with the sign turned. It is *not* a form of this look. If it looks good, it is a new, counted variant with a plan of its own.
- *Who:* `rc-skeptic` on this plan, `rc-quant` builds, `rc-checker` recomputes.

*Added after the first run of the spread, because the best price holds only about USD 300:* what an order of USD 2,000 pays beyond the best price. Source: `bookDepth` of the store (each minute, dollars within 1% of the price, 2023 and 2024, the coins drawn for tier C), at the tradable stamps from -0.3%; mean of both sides, so that nothing about a direction is seen. Taken as evenly spread over the 1%, an order of size S pays on average S / (dollars per bp) / 2 more. Near the price the book is often thinner than that, so this is a lower figure.

**Exact words for the recheck of these two:** a premium or price bar belongs to the minute it starts in; the premium known a minutes ahead uses the bars that end at or before then. At least 95 of 100 minutes of the interval must exist; weights count the bars that are there. "First price from minute m" = open of the minute bar that starts then, with a trade in it. The five minutes of the dollar filter are the bars starting 20 to 16 minutes before the stamp. The 24 hours are those of the count (USD 1 million up to the stamp; the only item not fully known 15 minutes ahead). Cases: 2021 to 31 December 2024, 20:00.

## Answers for gate 1 (31 December 2026)

**1. Mechanics.** The rate is a weighted mean of the premium over the interval, later minutes heavier, less a dead zone of 0.05%, and cut at a cap. Whoever holds when the system takes the position pays or receives; up to 15 seconds late (an older wording says one minute). So form 1 sells a full minute after. Cap by coin over time: open.
From 2 May 2025 a contract at its cap is switched to hourly payment. All rules of Binance are from search summaries.

**2. Count** ([table](../notes/crypto-r09_count.txt)): **the subject is large negative rates: shorts pay, holders collect.** Large positive ones belong to spring 2021 (from 0.3%: 46 tradable days in four years).

| Tradable stamps, 2021 to 2024 | from -0.2% | -0.3% | -0.5% | -1% |
|---|---|---|---|---|
| stamps; days; contracts | 3,752; 935; 256 | 2,531; 762; 239 | 1,558; 545; 202 | 525; 226; 91 |

Clustered: half of them follow a stamp of the same size in the same contract; ten contracts hold a quarter. Dollars traded double in the five minutes after (from -0.3%: 1.9 to 3.9 million in the middle). **Counted only: 5,681 stamps in 2025 and 7,373 in eleven months of 2026,** against 768 in 2024.

**3. The coming rate is known** ([table](../notes/crypto-r09_known.txt)). Expected at -0.3% or lower 15 minutes ahead: 95 of 100 are paid at that line, all but 3 in 1,000 at -0.2%. Middle error 3.9 bp, 5 minutes ahead 1.3. In 19 of 100 cases the cap cuts the payment well below what is expected (1.38% expected, 0.79% paid on average), so the expected figure must not be booked as income.

**4. Cost in these minutes** ([spread](../notes/crypto-r09_spread.txt), [depth](../notes/crypto-r09_depth.txt)). Half spread 1.9 bp, in the first 15 seconds 2.8, after a minute 2.0. A minute after the stamp the book is 11% thinner. Round trip: 10 fees, 4 to 5 spread, 0.6 for USD 2,000: **about 15 bp.**
*Carried how:* the store's hourly table times the factor of the minute times 0.53, because the table was twice too wide on the 60 stamps. The 0.53 was missing in my definition. It comes from May 2023 to March 2024 and is put on 2021 too, which is not shown; **without it about 19 bp.** The thinner side of the best price holds only about USD 300, so an order of 2,000 eats several levels.

**5. Bill** ([table](../notes/crypto-r09_bill.txt)): 2,328 cases, 734 days, 208 contracts.

| After costs, chance in 100 | 5 bp | 10 bp | 20 bp | Seen in 80 of 100 |
|---|---|---|---|---|
| Form 1, 2021 to 2023; 2024; all | 18; 16; 25 | 44; 37; 61 | 91; 84; 99 | 17; 19; 13 bp |
| Form 2, the same | 15; 17; 20 | 33; 40; 48 | 77; 87; 94 | 21; 18; 16 bp |

**The gate: count met (500 stamps, 200 days, 20 coins), power MISSED: 25 instead of 80 of 100 at 5 bp.**
What the sample can decide is a larger question. The payment is 0.8% on average. For 10 bp after costs the price may give back at most about 55 of 80 bp, two thirds. Whether it gives back all of it or two thirds is 25 bp apart, about four errors on the design years.
*The scatter is a little too wide:* it holds the unseen mean move, and leaves the payment out.

**6. Money** on USD 10,000, five places of 2,000. At 10 bp about 1,400 a year at the count of 2024, 15,000 at that of 2026 *if the edge were there and the coins as tradable*. Largest loss in a year, form 1: 8% in the middle case, 15% in one of ten; at the count of 2026 13 and 22%. With no edge at all 12 and 23, then 39 and 74.
These losses treat falls and rises alike. The worst cases after scrambling the signs were 8.6% (form 1) and 40% (form 2); whether they were falls or rises was not looked at.
**Awake:** 1.4 moments a day in 2024, about ten in 2026, at fixed hours around the clock. Only a program can do that.

**Recheck of 3 to 5** ([checker](../notes/crypto-r09_checker2.md)): own code, equal. He found two faults, mended: the list of cases used dollars that exist only for rates really paid from 0.1% (one case missing); the largest loss hung on one draw of signs and on the wrong number of cases.
**One fault stands:** the files were drawn by the rate *paid*. 42 of 2,437 stamps from -0.3% have no premium index here. Those the archive has must be loaded before a look (about 60 coin-days, a few MB, the head's word needed); 20 of the 42 lie in 2021, where files are missing.

**What changed after figures were seen:** only the calculation of the largest loss and the two mended faults. The plan of the look and its limits stand as written before cost and scatter were known. To be added to it, now with those figures known: the cost is 15 bp and the result is shown at 19 too; the 42 missing stamps are loaded first.

## Ideas and decisions

| Card | What | Lead's advice |
|---|---|---|
| [`cr_funding_minute`](../../../ideas/cr_funding_minute.yaml) | hold through the stamp, -5 to +1 minutes | **one look, although the power gate is missed:** the data lie here, the question of two thirds can be decided. My odds that it earns 10 bp: 1 in 12, because the two sources that looked saw the price give back all |
| [`cr_funding_after_rush`](../../../ideas/cr_funding_after_rush.yaml) | buy after the rush, +1 to +15 minutes | in the same run as the second form, not alone: 1 in 15, and nobody has measured it |

## Word of the head, gate 1 (31 December 2026, 19:35, before any signed move)

**The one look on 2021 to 2023 is open for both forms, after the skeptic.**

- **The gate is missed and I do not call it met.** I had asked for 80 chances in 100 at 5 bp; there are 25. 5 bp a case was the wrong measure for a payment of 80 bp: what decides is how much of it the price gives back, and all against two thirds lie four errors apart. The owner asked on the same evening that this question be followed up. No closed year is touched.
- **So the words are bound to what the look can see.** A miss means "the price gives back too much to pay the cost", with the share given back and its range; it does not mean "exactly zero is left". A pass means: 2024 next, same words, on my order.
- **The six drop rules stay as written.** Cost 15 bp in the headline, 19 beside it, twice beside it. The 42 missing stamps are loaded first (about 60 coin-days, approved here).
- **For the skeptic:** is the payment booked at the price of the stamp and only if the position stood long enough before it; does comparison (b) take out the drift of a squeezed coin; what do ten contracts of one squeeze do to the error; can "first price from minute m" be bought at all for USD 2,000 when 300 stand at the best price; what does the cap do to the case list.
- **The mirror** (short before, out after) may be read off and is not a find. Nobody proposes it on these years.
- The set-aside of 2024 was not blind to its scatter; it is blind to its moves. That is enough, and it stands on the page.

## Supplement loaded (31 December 2026, by the head's word)

35 files, `r09_draw2.py`: now drawn by what stood 15 minutes ahead. Of 65 stamps from -0.2% without a rebuilt rate 13 have one now. The other 52 cannot get one and are no cases by a rule known beforehand: 25 lie in stretches where the archive has no premium index (January to June 2021, among them seven of 19 May 2021), 27 are the first interval of a new contract, which has no full interval behind it (one of them has a hole).
The list is now 2,330 cases: **1,641 on 530 days and 159 contracts in 2021 to 2023**, 689 in 2024. Errors as before.

## Plan of the look, version 2 (31 December 2026, no signed move seen; to be attacked)

The plan further up holds. This says it exactly and makes it stricter where the head's questions ask for it. Settings: `config/research/cr_funding_minute.yaml`.

1. **Cases:** the 1,641 above. Expected rate 15 minutes ahead at -0.3% or lower; the whole interval has premium bars; USD 1 million in 24 hours, USD 100,000 in the bars that start 20 to 16 minutes before; at most five a stamp, lowest expected first. The expected rate is not cut at the cap, because the cap of each coin and day is not known to us: so the ranking may prefer a coin that is not paid more. It touches 45 of 100 stamps at most, those with company.
2. **Prices.** *Headline:* open of the minute bar that starts at -5 and +1 (form 1), +1 and +15 (form 2). *Beside it, and it must hold too:* the mean price of that whole minute (dollars over coins), because USD 2,000 cannot be had at the first price when about 300 stand there. No trade in the entry minute: no case. No trade in the exit minute: the next minute with one, up to an hour; if none comes, the last price before. Both counted.
3. **Payment.** Booked for every stamp of the contract with entry at least a minute before and exit at least a minute after it. Amount: paid rate times the price at the stamp over the entry price, since it is reckoned on the value at that second. Form 2 gets none.
4. **Cost of a case:** 10 bp fees, plus the half spread of the coin's hour in the store's table (bar that ended an hour before the stamp; missing = 10 bp) times 0.53 times the factors of the two minutes (0.98 at -5, 1.02 at +1, 0.94 at +15), plus 0.6 bp for depth. *Beside it:* without the 0.53. *Twice:* the whole headline cost doubled.
5. **Comparison (b), now two of them:** the same minutes two hours before and two hours after the stamp, contracts paid every four or eight hours. Two hours before alone would flatter us: a coin gets onto the list because its perpetual has just fallen below the index, so its last hours are chosen to be falls. The rule must beat **the better of the two**.
6. **Comparison (a):** calm stamps, shown.
7. **Error:** the largest of three: by day, by contract, by both at once. A squeeze lasts for days in one contract, which the day alone does not see.
8. **Drop rules,** each form by itself, any one is enough; 1, 3 stricter than before:
   1. mean gain after headline cost under 5 bp, or its t under 2 with the largest error; **or either of the two at the mean price of the minute;**
   2. below zero at twice the cost;
   3. price move with payment does not beat the better of the two (b) by half of the gain before costs;
   4. 2022 or 2023 alone below zero;
   5. ten best days or five best contracts carry more than half of the gain;
   6. largest loss over 50%, cases in the order of time, a fifth of the account each, the account not growing.
9. **The answer in words:** share of the payment that the price gives back = -(mean move) / (mean payment), with a range of 5 to 95% from days drawn again 5,000 times; once plain, once with the mean of the two (b) taken off the move. A miss means "the price gives back too much to pay the cost", no more.
10. **Shown, decides nothing:** by expected size, at the cap (paid at least 20 bp less than expected 15 minutes ahead) or not, interval, year, deepest price between entry and exit, worst ten cases.
11. **Lock:** the program opens no file dated 2024 or later and refuses to run before the head's freeze.
12. **Who:** the lead builds instead of `rc-quant`, to spare the limit; the checker recomputes blind.

## The skeptic on the plan, and version 3 (31 December 2026, no signed move seen)

[His note](../notes/crypto-r09_skeptic_plan.md): "stands with these limits", after five mends. All five are taken; where version 3 is silent, version 2 holds. The six drop rules are unchanged or stricter.

**1. What a pass and a miss mean (his strongest point; tried on the real cases with scrambled signs).** The six rules together pass a true gain of 10 bp in about 1 of 100 cases, 20 bp in 1 to 20, 30 bp in 23 to 76, no gain at all in at most 1 of 1,000. Rule 5 does most of it. So the chances in "Answers for gate 1" (44 and 91 of 100) are those of a t-test alone, not of this plan. The words are therefore bound:
- "The price gives back too much to pay the cost" only if the upper end of the 5 to 95% range of the net gain is **below 5 bp**.
- Net gain at or below zero with a higher upper end: "no gain seen; up to x bp not excluded".
- Net gain above zero and a rule failed: "dropped by rule N; a gain of x bp (range) was seen and is not shown to be real or steady".
- Beside rule 5 stands the share that an even gain of the same mean would show with these days.

**2. Error.** Taken about the mean. By day: root of the sum over UTC days of the squared sums of (result - mean), over n. By contract: the same with contracts. By both: root of (day variance + contract variance - variance by contract-and-day cell), zero if negative; the cell alone is not one of the three. The largest divides the mean. *Why it matters:* by day alone a squeeze gives a false alarm in 13 of 100, the largest of three in about 3.

**3. Comparison (b), rule 3.** Only cases paid every four or eight hours with a price in all windows used; both sides before costs; "gain before costs" is that of these same cases (form 1 with the payment, form 2 the move alone). Beside two hours before and two hours after stands a **third window:** two hours before, on the cases whose expected rate, rebuilt from bars that ended 135 minutes before the stamp, was already -0.3% or lower (1,335 of 1,549), against the gain of the same cases. There the rule had already chosen the coin and nothing was paid. The rule must beat every one of the three by half. The error of each difference is printed.
*Cannot be mended:* a rebound in the minutes right after the choice that is not caused by the payment cannot be told from the payment's effect.

**4. Payment.** Price at the stamp = close of the last minute bar with a trade that ended at or before the stamp (the exchange uses its mark price, which we do not have). With the mean price of the minute as entry the payment is divided by that entry.

**5. Exact words.** Rules 2 to 6 use the headline price and headline cost, rule 3 before costs. Rule 5: gain = sum of net results of all cases; days by the UTC day of the stamp; best = largest own net sum; a sum at or below zero counts as failed. Rule 6: the account starts at 1, each case adds 0.2 x net result, loss = (highest so far - now) / highest so far, after every case in the order of stamp, then rank. The share given back is for form 1 only, its range drawn once by days and once by contracts, the wider one quoted. Form 2 is answered by its net gain with that range.

**Said, not mended:** the first price cannot be had for USD 2,000, and after the stamp it is probably a sale at the bid (about 2 bp too kind); rule 2 asks for another 15 bp and covers it. Rules 2 to 5 are shown at the mean price of the minute too. The 0.53 cannot carry a pass, because rule 2 charges more than its absence. Coins expected at the line and paid above -0.2% are in the list only by chance, about five cases at most. 2021 lacks days of a crash; the result is also given without 2021.
**Corrected:** the ranking of at most five decides at 7 of 1,216 moments (35 cases), not at 45 of 100 stamps. The 24 hours of dollars end 15 minutes ahead (0 cases change). No minute file dated 2024 or later is opened, and rows from 2024 on are dropped on reading; an exit after the last minute of 2023 takes the last price before. A case without a trade in its entry minute is known only after the order: counted.

**Looks:** two forms; each at two prices, with and without the 0.53, at twice the cost; three windows (b) and the calm stamps; by year, size, cap, interval, without 2021. One verdict for each form.

## Version 4: the skeptic's second pass and the head's second word (31 December 2026, no signed move seen)

[His note](../notes/crypto-r09_skeptic_plan.md), last section: "stands with these limits, to be frozen after P1 to P6"; the arithmetic agreed with his own on made-up prices in the real file form. **The six drop rules are untouched.** Where version 4 is silent, versions 3, 2, 1 hold in this order.

- **The answer comes first** (head): the share of the payment that the price gives back, with its range, stands at the top of the output, before any verdict. *He knows that a look which throws out 20 bp in most cases can hardly pass.*
- **If the net gain is above zero and rule 5 fails, alone or together with rule 4, and nothing else,** 2024 is not opened by itself: the output says "the head decides". A pass of all six still means 2024 on his order only.
- **P1, form 2 has its own words:** "too little is left after the rush to pay the cost" instead of "gives back too much".
- **P2, the even gain beside rule 5:** (net - mean) times one random sign a day, plus the mean; middle of 2,000 draws. The flat figure planned before would have made any result look like a few lucky days.
- **P3, a missing file is no contract that ended.** The two files (ROSEUSDT 13 May 2022, HNTUSDT 28 August 2022) are loaded. Besides: no file for the day of entry, stamp or exit = no case, counted.
- **P4:** premium files of 2024 are skipped by their name.
- **P5:** the run names the released commit; plan, settings, program and tests must equal it byte for byte. It refuses if the note or the stored result exists.
- **P6:** a window two hours before or after with a payment of the same contract inside is dropped.
- **Dollars of the 24 hours** now end 15 minutes before the stamp in the program too, as the page says (the list is the same: 1,641 cases).
- **Printed:** checksums of `known.parquet`, `stamps.parquet`, `controls.csv`, `hs.npy`, `coins.csv`, `quote.npy`, `done.json`; "shown, decides nothing" before the groups; middle case and share above zero after the worst cases; rules 2 to 5 at the mean price of the minute; the number of cases beside each share.
- **Tests:** 32. New: rules 1, 4, 5, 6 failing on purpose, two contracts of their own at 00:00 the whole way, a day without a file, a window with a payment inside, the release. The rest of his list is for the blind recomputation.
- **The change was read** by a fresh checker ([note](../notes/crypto-r09_diff.md)): "freeze", no fault that moves a figure. After him three lines his planted faults had slipped past got tests of their own, two more checksums are printed, and "HEAD" is no name for the released commit.

## Result of the look (31 December 2026, run once, released commit 00d991b437)

Output [`crypto-r09_look.txt`](../notes/crypto-r09_look.txt). 1,641 cases, 530 days, 159 contracts, 2021 to 2023. Everything above this line stands as it was frozen.

**The price gives back 86% of the payment (5 to 95%: 79 to 94%); with the mean move of the same minutes two hours before and after taken off, 90% (79 to 101%).**
**Of USD 1,000 a case the shorts paid USD 8.00, the fall took 6.91, the trade cost 1.47: a loss of USD 0.38 (from -0.99 to +0.23).**

| bp a case | Form 1, hold through the stamp | Form 2, buy after the rush |
|---|---|---|
| price move; payment; cost | -69.1; +80.0; 14.7 | -8.5; none; 14.6 |
| **net (5 to 95%); t** | **-3.8 (-9.9 to 2.3); -1.0** | **-23.1 (-36.4 to -9.3); -2.8** |
| at the mean price of the minute; without the 0.53; twice the cost | -1.8; -7.4; -18.5 | -19.7; -26.6; -37.7 |
| net 2021; 2022; 2023; without 2021 | -8.5; 0.3; -5.3; -3.1 | -23.3; -27.9; -19.9; -23.0 |
| same minutes two hours before; after; before, already chosen | +15.6; -1.4; +12.4 | +12.2; -2.9; +4.8 |
| lead over them | -1.0; +16.0; +0.7 | -15.9; -0.8; -21.6 |
| largest loss, five places of a fifth | 19.5% | 76.9% |
| worst case | -14.9% (ANC, 12 May 2022) | -22.4% (ANC, 13 May 2022) |
| **on USD 10,000 a year** (547 cases of 2,000) | **about -400** | **about -2,500** |

| Rule | Form 1 | Form 2 |
|---|---|---|
| 1. net at least 5 bp and t 2, at both prices | missed | missed |
| 2. not below zero at twice the cost | missed | missed |
| 3. half the gain better than every window beside | missed | missed |
| 4. 2022 and 2023 not below zero | missed (2023) | missed |
| 5. not from ten days or five contracts | missed (no gain to share out) | missed |
| 6. largest loss at most 50% | met | missed |

**The words bound before the look.** Form 1: *dropped, the price gives back too much to pay the cost.* Form 2: *dropped, too little is left after the rush to pay the cost.* 2024 stays unread.

**The mirror, read off once** (short, no form of this look): over the stamp -10.9 bp before costs, -25.6 after, because the short pays the rate. After the rush +8.5 before, -6.1 after. Neither pays.

## The skeptic on the result

[His note](../notes/crypto-r09_skeptic_result.md): "stands with these limits, both rightly dropped." About 50 further readings on the same years, all made after the figures were known; none may become a rule.
- **86% is right as a sum and wrong as an explanation.** Case by case each further bp of payment goes with 1.07 bp of fall (0.98 to 1.18), a flat rise of some 16 bp comes on top. In the windows beside the same line is flat. So the remainder looks like a small rise of these coins and *not* like an unpaid part of the payment. "14% is left" must not be written.
- **The margin of the words is small.** At the mean price of the minute the upper end is 5.5 bp, over the line of 5; the headline price was fixed to decide. The drop does not hang on it.
- **The whole net loss sits in 92 cases** of contracts paid every two hours (53 of them FTT and SOL, 10 to 17 November 2022). Without them +0.1 bp: still nothing earned, and seen afterwards.
- **The windows beside are rough:** +15.6 with an error of 7.0, -1.4 with 4.4. They name no drift.
- **Form 2 is not one squeeze** (every year below zero), but a fall after the rush is not shown: -8.5 before costs, error 8.3.
- *Not to be concluded:* that eight-hour contracts (+3, error 4.1), patient orders (not tested), or 2024 and later would do better.

## The recomputation

[Checker](../notes/crypto-r09_checker3.md), blind, own code from the page alone: **agrees.** List, moves, payments and costs equal in every case, same rules missed, same words. Largest gap: third window, lead -0.1 instead of 0.7 bp.
- *My faults, small:* the rate rebuilt 135 minutes ahead knew no rule of 95 minutes in 100 (one case); three cases with a payment in the window "after" stayed in the third window, which the page leaves open; the calm stamps come from the first draw and miss 10 cases (shown only). None moves a rule.

## What the next round should do

1. **Nothing more on collecting single payments at Binance with orders that take the price.** The fall matches the payment; the rest is under the cost.
2. No search in these years for the better minute, the better contract or the better size: they have been looked through.
3. Reopen only with an estimate of fills for resting orders in these very minutes, or an account that trades for clearly under 11 bp a round trip, and then with a plan of its own on unread years.
4. Useful elsewhere: large rates are known 15 minutes ahead to 4 bp; around the stamp the spread is wide for 15 seconds only.

## Feedback of the head (31 December 2026, result review)

**Verdict: useful negative, closed.** I checked the page against `crypto-r09_look.txt`; the blind recomputation is equal case by case.

- **The answer:** the price gives back 86% of the payment (79 to 94), and what is left does not pay 15 bp of cost. By the skeptic's reading the rest is no unpaid part either: a larger payment goes with a fall just as much larger. The market reckons with the payment as with a dividend.
- **2024 stays unread for it.** No rule asked for it and nothing in the result calls for it.
- **Why this was worth an evening:** it was a new question with 1,641 cases, it was decided with one look, and it says something about the coins themselves. A payment everybody can see 15 minutes ahead is not a source of money.
- **Good:** the skeptic counted what a pass and a miss could mean before the look; two faults in our favour were found on made-up prices. **Weak:** my gate asked for the wrong size (5 bp), which cost the team a detour.
- **To carry on:** a large rate is known 15 minutes ahead to 4 bp, and the spread is wide for 15 seconds only: for the coin depots a reason not to trade in that quarter of a minute, no more.
- **Where next:** the department rests. No further minute, size, interval or contract on 2021 to 2023.

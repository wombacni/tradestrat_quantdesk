# cross_asset-r04: the skeptic on the result of the screen

30 December 2026. 2015 to 2018 only, inputs cut by the engine's own `load()`. Code `scripts/research/center/cross_asset/skeptic_result_r04.py` (same engine, same setting), one add-on in the scratch folder (`skeptic_result/more.py`; outputs `out1.txt`, `out2.txt`). One person's code; it uses the quant's engine, so it cannot find what the recomputation is for.
Marks: (c) computed, (r) read, (s) suspected. Points are points a year of the whole book.

**Looks counted.** The quant: one setting of (a) in seven forms (headline, no cost, double, hard, middle, filed only, without three), 100 books by lot, (b) and (c) in two each. Mine, checks and no proposals: signal a day older; filed lines at the hard fill; cuts by price, repair, size, swing.

## Faults, worst first

**1. The hard fill does not measure what the notes say. The sentence "the next day moves against a late buyer by 0.37 and a late seller by 0.33%" is wrong.**
`xbuy` and `xsell` are clipped at zero (`pref_sisters.py`, `prepare`): 0.37 is the mean of the rises only. The falls of the same bought lines, not credited, are 0.31; for the sold ones 0.33 against 0.27. The true move against a late trader is **0.105% a change, both legs together (error 0.04)**, not 0.70. On any listed line-day the same clip charges 0.33. (c)
So the extra 0.70 is mostly a charge for how much a line swings: 0.46 a change in the calmest third of days, 1.02 in the wildest; the true move there 0.06 and 0.22. (c)
*Changes:* the +0.15 is neither a sign of a quick gain nor an estimate of what a late buyer gets. It is a penalty. With the signal a day older the lead is **+1.20** (before costs +1.98). *Settle:* correct the sentence in the quant's note. The drop line stays as frozen; what it can say is in 2.

**2. The hard fill as a condition for 2019 to 2021 tests the swing of spring 2020 as much as the idea.**
Hard cost took 2.05 points in 2016, 0.62 in calm 2017. (c) In 2020 it will take more (s). A "no" from it would not show that sisters stop coming back; a "yes" needs luck. *Settle:* the head says before the read, in writing, what a failure by this line alone means. Changing the line now would be a change after the result.

**3. The hard half of drop line 1 passed by luck in the plain sense.**
+0.15, error 0.56, 39 of 100 draws at or under zero. Without its best month -0.02, without the best three -0.30; without the two best issuers +0.02, three -0.04; 55 of 106 issuers above zero, 28 of 48 months. (c) Whoever has a true zero there passes every second time. It is no support. *Not* caused by the readings, see "failed" 1.

**4. What a pass would be worth is small, and it is not the center's goal.**
Book 4.19% a year, 60/40 5.12, SPY 7.15; largest loss -13.7% against -9.7% for PFF (r). The lead is a better way to hold preferreds, never a lead on the market. With 63 stakes of 1,000 dollars: about 950 dollars a year at the headline, 100 at the hard fill, before some 300 orders for changes and 700 small ones. (c)

**5. (c) is the best of three and not shown.** +0.62% a case, error 0.39 by month of entry. Without the five best cases +0.15, without ten -0.10. By year 0.01, **2.05**, 0.12, 0.23: it is 2016. Of 1.45 before costs 0.92 come from the gap, 0.53 from these issuers against PFF. PFF at 0.02% a side would add 0.30 a case and bring the hard fill to about zero. (c) Better than cases of (b) drawn by lot in 97 of 100, with three forms looked at. Nothing to pursue on these years.

**6. Lines above 26 dollars pay nothing.** Sorted by the mean price of the issuer's sisters: over 26 dollars 27% of the time, +0.14 after costs, -0.02 hard; 25 to 26 +0.53; 20 to 25 +0.67; under 20 +0.20. (c) A description, no rule to be made of it.

## Attacks that failed

1. **Favourable readings.** None found. (c)

| Reading | Worth, headline; hard |
|---|---|
| Buying-in counted to January 2015 | that month hurts: without it +0.09; +0.08. Costs of buying in alike in both (0.05; 0.19 and 0.18) |
| Mean of monthly differences | -0.05; +0.01 against the yearly returns |
| No fills on the last day | one change on the last fill day; no change without a next row; nil |
| Issuers left out (36 of 3,076) | out of both, nil |
| Money of ended lines waits | -0.03 (r) |
| Small orders, all month ends | book 0.26, yardstick 0.25; hard 0.55 and 0.53: they cancel |

   The whole gap in costs lies inside the months, 0.79 against 0.02 (hard 2.09 and 0.03): the changes themselves. The plan's 0.75 was a mean of quiet days; changes come on wild ones.
2. **The lead is made in the first session, by the side of the spread.** No. Bought less sold after the fill: 1 session +0.13% (0.05), 5 +0.41, 21 +0.56 (0.12), 63 +0.64 (0.17). The first session is worth **0.26 of 2.29 points**. (c)
   *Side of the spread:* the close stands at 0.51 of the day's range for bought, 0.54 for sold lines, 0.53 on any day. Against the mean of both days' middles the fills flatter by 0.09% a change of 0.41 charged: **about 0.2 points**, at most 0.26. Not larger in thin lines (0.07, 0.15, 0.05 from thin to busy). Changes whose closes lay on the harmless side still gain 0.21 (0.15) in the first session, 0.58 in 21. The headline cost (0.41) covers the 0.09 four times. (c)
3. **A bet on falling issuers.** Half of the "1.81 of 2.28" is made by the sorting: the held line is the fallen one. Sorted by the sisters' mean, lines at or under 25 make 1.29 of 2.29 in 35% of the time, 0.87 of 1.50 after costs. The three best issuers there give 0.26 before costs. (c) Prices near 25 leave less room above, so the call as a ceiling fits (s); the store cannot prove it.
4. **Hidden risk.** Lead by month on yardstick, SPY and IEF: rest +1.56 (0.51), slopes 0.02, 0.00, -0.08 (0.03). In the yardstick's eight worst months still +0.11% a month. Swing of the lead 1.0% a year, its largest fall 1.2%. Both books fell in the same weeks, September to 24 December 2018; the lead lost 0.7% in that quarter. Risk is the yardstick's. **But 2015 to 2018 holds no credit crisis.** (c)
5. **Repair.** Harmless. Issuers with a repaired line give +0.52 after costs in 46% of the time, the others +0.99 in 54%; only filed lines +1.84, hard +0.28 (0.57). Repaired lines touch 116 of 509 changes. The repair uses the whole life of a line, also days after the signal, for some lines after 2018 (`r04_repair.py`, `pattern`): a reading ahead in form, but it does not make the lead. (c)
6. **Reading ahead.** Real prices and dividends cut at June 2016, March 2017, February 2018: 290, 465, 631 trades, none different from the full run. Three changes followed by hand from raw closes and filed dividends: gap on three sessions, fill and cost agree. The next day's middle enters the hard fill's cost only. (c)

## Point 7: what 2019 to 2021 would say

36 months drawn from the 48 pairs seen; all three conditions of the plan together. (c) Range: swing as seen, half as much again, or five times in February to May 2020.

| True lead | Shown at 5% | Hard fill above zero | All three |
|---|---|---|---|
| as seen (+1.50; hard +0.15) | 48 to 73% | 56 to 60% | **45 to 59%** |
| the same, hard cost dearer by 0.5 points, as in 2016 | 71% | 29% | **29%** |
| half (+0.75; hard -0.60) | 24 to 35% | 18 to 33% | **18 to 23%** |
| half, hard cost dearer by 0.5 | 37% | 5% | **5%** |
| zero at the headline | 8 to 9% | 2 to 13% | 2 to 7% |

"Without spring 2020" passes in 73 to 97% of the first and third row, 48 to 51% at zero, and decides little. The test at 5% lets a zero through in 8 to 9%: 36 months in blocks of three are few.
My own estimate: 25 to 30 in 100 that it passes (judgement).
**If it passes,** the owner has a preferred-share book that beats holding all sisters by about a point, with the loss of preferreds in a crisis, for 60,000 dollars and a thousand orders a year. **If it fails,** most likely by the hard fill, the idea is dropped without having been refuted.

**Verdict: stands with these limits.** The lead over the sisters in 2015 to 2018 is real in the data and cleanly computed; +1.2 to +1.5 at the headline cost. The hard fill supports nothing (faults 1 to 3), (c) is not shown, and these years could only drop the idea. The code gives no reason against the one read; its worth does (fault 4), and that is the head's decision.

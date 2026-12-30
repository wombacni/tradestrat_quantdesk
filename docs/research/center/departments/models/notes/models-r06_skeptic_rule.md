**Verdict: stands after named repairs (1 to 4 before the run; 5 to 8 are lines to add).** No look ahead of weight found. The cost factor is not strict, as the page claims, and the delay can flatter.

30 December 2026. **C** = computed by me from counts, dates or made-up numbers; **R** = read in code or paper; **J** = judged. No return, mean or ratio of a published portfolio was computed; nothing after 2021 was read. Programs: scratch `models6/skeptic` (`counts.py`, `c2.py`, `kfactor.py`, `gate.py`, `pump.py`).

## Faults, worst first

1. **K can be far too small, and exactly when the book looks best.** The formula is right only if swing comes from single shares. It does not: a long-short of 800 names has about 2.3% of own swing (C, own swing of a share 32% assumed), the parts have 8 to 10%. The rest is styles. When styles hedge each other the book's swing falls and the dollars short stay. `r06_gate1_plan.py` gives every style the same loudness and the same lean, so it cannot show this. My made-up books with one loud style (signals lean both ways) and one quiet style (signals share it), parts at 6 to 11%: **K over true dollars 0.5 to 2.6, true dollars left 0.26 to 0.54** (C). Direction: towards a yes, 0.2 to 0.4 of the ratio in the bad case.
   *Repair:* make the third answer work both ways: if the gate opens with K but the condition after costs fails with K raised to at least 0.55, the answer is also "hangs on the cancelling", not "open". Strike "so it is strict".
2. **The delay is taken from other portfolios, and an idle day is not a delay.** 81 of the 89 monthly signals of 2021 are equal weighted as published (27 of 31 in 2005, C); the day comes from value weights. Bounce sits in the smaller names, so too little is taken out: kind, about 0.05 to 0.1 of the ratio (J). The other way: most of the old book stays in the new one and would have earned that day, so taking the whole day out is strict for slow signals if the day is good for them, and **kind if it is bad** (losers rebounding on the first day of January, J). So "with the delay" can come out higher than the published timing, which no real delay should be credited with.
   *Repair:* each condition must hold with the published timing and with the delay (the lower figure counts); beside it the same with `daily_predictor` (weights as published, all sizes: too strict). If only that one fails, write "hangs on the delay" next to the answer.
   Leaving the yearly, half-yearly and quarterly signals alone is right: one day in 3 to 12 months (J). Every monthly signal has its daily figure on all 204 first days (C: 0 of 13,738 missing).
3. **Factor of two in the turnover table.** Chen and Velikov count both sides together: 15% long plus 15% short is 0.30 (R, their p. 16, table 2). The rule's formula wants 15%. Read wrongly, trading doubles: about 0.1 of the ratio, against the book.
   *Repair:* "share of a side renewed = their two-sided turnover divided by 2"; stop if the median over all signals is not between 5% and 20%.
4. **Months with fewer than 20 names still shape size and count.** (b) counts them and the 60-month swing contains them; 7 to 12 signals a year are touched, 3 to 8 would no longer count (C). One such month makes a signal's size tiny for five years. Direction unknown.
   *Repair:* a month under 20 names is missing everywhere: for the 36, for the swing, for K and for B.
5. **The three conditions are nearly one.** At costs of 0.4 the gate opens in 34 of 100 at a true ratio of 1.0; the cost condition alone gives 35 (C). The first condition is idle once costs take 0.3. And the second door adds 9 to 14 in 100 at true ratios of 0.8 to 1.0 (14 to 27 if costs take 0.5), before repair 1 widens it.
   *Repair:* write both chances on the page; mine: 10 open, 15 to 20 "hangs" (J).
6. **Fee of 1.2%: right for the average share, low for what is left short.** The average over all names above the smallest is about 1.0% (C from the classes in the r05 note), but shares that many signals short together are the dear ones; short tenths of price rules cost 1.5 to 2.3% (R, r05 note, S6). Kind, about 0.1 of the ratio at 2%.
   *Repair:* show 2% beside it, no gate.
7. **Restoring equal weights is not charged:** 4 to 5% of a side one way a month (C, monthly swing of a share 10 to 12%), a third on top of 15%. After cancelling about 0.08% a year, **0.03 of the ratio**: small.
   *Repair:* add K x 4 x 0.045 x half spread x sum of sizes a month.
8. **min(K, 0.35) for trades** inherits fault 1 below 0.35; the 65% saving comes from a search summary, for weights chosen to save trades. Effect under 0.05 of the ratio.
   *Repair:* 0.35 flat.

## Attacks that failed

- **Publication date, 36 of 60 months:** known in time (R, C: no year missing). The floor counted in the month itself: 52 signal-months of 30,636 drop and 48 enter against last month's count (C). Nothing.
- **The 26 with funds:** by the counts of 2005 alone 23 of the 26 already stand at 1.15 or more; BetaLiquidityPS, ResidualMomentum and VolumeTrend stand at 1.07 to 1.09 and would have stayed (C). It takes out most low-risk and thin-trading signals (11 of 84 in 2005, 26 of 206 in 2021). No return was used; direction unknown; the row with the 26 is the answer.
- **Choice of the 212:** made on the papers' own years, not on later returns (R). Later corrections of accounts and estimates: kind, size unknown, cannot be settled here (J).
- **T-bill rate on the short dollars:** right and counted once, **if** nobody also subtracts T-bills from the long less short. It weighs 0.5 or more of the ratio in 2006 and 2007 and almost nothing in 2009 to 2015 (J).
- **Half spreads:** 0.09% a side matches the 16 bp full spread of NYSE shares in 2014 (R). Fine.
- **Construction:** highest and lowest port are the long and short side (C, June 2013). Idle shares are 3 to 7% (C) and leave the ratio alone. Few signals in 2005 (73, not 80: the count program had not left out the 26) make those years swing more, no trick.

## Single months

The floor of 20 is not enough for one case: a share up 1,625% in a side of 20 moves the book by 0.45% at size 1 and 1.1% at size 2.5, more than a normal month; in a side of 270 by 0.03% (C). 533 live signal-months have 20 to 29 names, 1,145 have 30 to 49 (C). Fix now, as readings without a gate: floor of 50; largest share of one signal in any month; without March to May 2009; without March 2020; and the ratio for 2005-08, 2009-12, 2013-21.

## What two programmers would code differently, and my reading

1. "Ratio over T-bills": mean over swing of the long less short, times root 12; **no T-bill subtracted**; after costs with the swing of the net series.
2. The delay: month's return minus the first day's return, plain subtraction; first day = first date of the month in the daily file. Sizes, K and B from the published timing, once for both.
3. "Monthly" = portfolio period 1. `DivYieldST` has an empty period; the makers' code then uses 1 (R): monthly.
4. M = names of the `Size` sort (2,443 to 2,931, C), not the 90th percentile of the count program. n: square of the mean root of names on both sides (677 to 904), not the mean (751 to 1,021): K 7% higher.
5. K's "swing of the book, 60 months": **this year's** shares and sizes laid over the last 60 months, not the book's own history (there is none in 2005). Missing months count as zero in the book. Parts: swing after sizing and cap.
6. Share = 1 over the signals passing (a) to (c) that December; idle signals get zero return and **no** cost. `Governance`, `Activism1`, `Activism2` end in February 2007 and stand idle in 2008 and 2009: leave.
7. "The dollars short": sum of share x size over the live signals of the month; times K.
8. B: pairs of months both have, 24 at least, else link zero; links halved, then the inverse; the ratio's average over the signals counting that year; negatives to zero, then sum one.
9. C: sizes as in A, shares anew over its own signals. `Cat.Data` Accounting, Price or Trading.
10. T-bill rate: French's monthly figure, the same month.
11. Long line: against the market as planned **and** the equal weight of all names in the `Size` sort; otherwise it measures small against large.

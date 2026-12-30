# momentum-r04: the skeptic on the second plan and the program of the run (30 December 2026)

Second attack, before the one run of `r04_gate_run.py` (sha256 `bbfd462e...4850`). Returns after 15:40 were used only squared or with one random sign a day.
**[computed]** by me, **[read]** in plan or code, **[suspected]** not shown. My programs: scratch folder `momentum/skeptic`, `p2_dir.py`, `p2_id.py`, `p2_odds.py`, `p2_err.py`, `p2_table.py`. Odds: 20,000 draws, the run's own slope class on the real table.

**No pass condition has to change. I found no sign error, no look-ahead and no condition coded otherwise than written.**

## Worst first
**1. Write-up. The size slope mostly measures time.** [computed]
- 70% of what is left of the order after everything is taken out is the share's thinness times the calendar. 55% of the information lies in July to December 2021, 63% in 2021. Half of it comes from 6 of 32 shares.
- With thinness x time taken out as well the error goes from 2.2 to 4.9 bp, so 7 bp would be t 1.4. This sample cannot tell the funds' growth from anything else that grew.
- The page says so in words (second weak point), without odds. They are not small:

| Truth without any push by the funds, drift 7 bp unless said | Gate opens, of 100 |
|---|---|
| even drift, or 4 bp in 2020 and 10 in 2021 | 5 |
| thin half 3 bp more, only in 2021 | 12 |
| thin half 6 bp more, only in 2021 | 24 |
| drift 6, lag by thinness growing evenly over the two years, about 2 on average | 21 |
| drift 5, the same lag about 4 on average | 51 |

- *Say beside a pass:* "the push grew with the funds' size or with time; the test cannot separate the two". The slope was my proposal; this limit belongs to it.

**2. Write-up. A false cause the page does not name: thin shares follow the sector more in calm markets.** [computed]
- If the whole drift of 7 bp goes with thinness and is larger when SOXX swung less in the 20 days before, the gate opens in 34 of 100. The funds were large in the calm of 2021, and calm days also get the larger weight.
- Taking thinness x calm out costs little (error 2.2 to 2.8). It may stand as one more described line; it is no reason to change the rule now.
- Other shapes do no harm: lag with the root of thinness 5, thinness squared 2, move squared 2, wild markets 3, thinness of the day without the move 10.

**3. Write-up. The chance to see a real push is lower than the 75 on the page.** [computed]
- If the push follows the funds' rebuilt size and not the size carried by price, the gate opens in 51 of 100 at 7 bp, not 75, and the slope finds 4.7 instead of 7. The page says "on the good side" without the figure.
- *Say beside a closed gate:* about an even chance to miss an effect as large as the source's.

**4. No change. The slope's test passes by chance in 6.2 of 100 (quant: 6.5), not 5.** [computed]

| Truth | Gate with 1.65 | with 1.79 |
|---|---|---|
| nothing | 0.1 | 0.0 |
| sector drifts 7 bp | 5.1 | 3.9 |
| order pushes 7 bp | 75 | 73 |

- The gate as a whole moves by about one in 100. **A sentence is enough:** "for this slope 1.65 errors mean 6 in 100, not 5; 1.79 would be 5". If the t lands between 1.65 and 1.79, say so in the first line of the result.

**5. Write-up. Lines of the output that mislead if they stand alone.** [computed, except the last two: read]
- *Without the five best days:* under pure chance the mean is -2.3 bp, because only good days are removed. Compare with -2.3, not with 0.
- *Year 2020, size slope:* error 6.5 bp; it can show nothing. 2021: 3.2. Rises 2.3, falls 3.7.
- *2016 to August 2019:* error 1.3 bp, sharper than the test itself (2.1). Write down now: a main figure there as large as in 2020 and 2021 speaks for plain momentum, not for the funds.
- *After costs:* the t is that of the figure less a constant, not a second test.
- *Errors by week:* the column shows 148 days, the draws are about 75 weeks.
- *Members less software shares:* no hedge, and semiconductors swing more than software.

**6. Note. Before the start.**
- [read] The program has no commit yet, and the result prints the last commit of the folder. Commit program, test and settings first, or the printed commit does not hold them.
- [read] The sum over the case table is printed and compared by nobody; only the counts stop a run. No repair needed: make one blind run directly before and check `8adff1a70abd3a11` by eye. I get the same sum.

## The four choices of the quant
1. **Two lines for the slope without its parts:** right, one thing changed at a time. Log them as two rows.
2. **Flows of November and December 2021 not read:** right; the rule on 2022 comes first. Eleven event days, described line only.
3. **Numbers in the block `PLAN`:** fine, they are under the same sum. Name them on the page.
4. **Extra check for 2016 to 2019:** fine. It uses the day before, touches no member, 42 rows. Say that it was added after the plan.

## Attacks that failed
- **Direction** [computed], with a store of my own making: members 10 bp with the move give main +10 and matched +10, against it -10 and -10; a rise on every day gives +10 on rises and -10 on falls; QQQ 10 bp with the move gives main -12; matched shares 10 bp with the move give -10; a push that grows with the funds gives a positive slope, turned round a negative one. With money in SOXS alone the order is positive and the slope too.
- **Known at 15:40** [read]: reports from the day after filing, size by the price of the evening before, 20-day figures shifted by a day. Only the rebuilt sizes look ahead, in a described line that says so.
- **The slope as coded** [read, computed]: weights, projection, share effects within the subset and errors by day are right. The cut at the 99th percentile touches 41 cases in 17 shares; a push in proportion to the uncut order is found as 6.7 instead of 7.
- **Conditions** [read]: all four as in page and settings file; a missing figure closes the gate.
- **The lead's odds** [computed]: 10, 33 and 75 for 3.5, 5 and 7 bp, 5 for the drift, 6 with the thin half. The same.
- **The tests:** 22 pass.

## Verdict
**Release**, once the program is committed. Points 1 to 3 and the sentence of point 4 go onto the page before the run, so that nobody writes them after the figure is known.

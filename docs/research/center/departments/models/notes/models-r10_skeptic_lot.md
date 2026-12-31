# models-r10: the skeptic on the lot

31 December 2026. One reading of the result as a whole. C computed by me from recorded figures and the saved monthly leads (`nl_results/center/ml_door_lot/`), R read, S suspected. No new look, no new years. My leave-outs are checks of finished looks and have no row in `trials.csv` (this file only was mine to edit).

## The skeptic

**1. The second pass rests on a hedge that trades for nothing, and the word of the round rests on that pass.**
- R: `r10_minutes.py:395` holds SPY as a position (a long SPY pays the bill, a short one gets no interest) but charges it no trade. Sheets R2 ("trading cost comes off", line 9), R3 N ("the lead of R2", line 10), R6 ("index fund: 1.3", line 21). The rule of card 12 buys no SPY; SPY enters as the hedge of an N lead. Calling it a free yardstick is possible, but I do not read the sheet so.
- R (checker): with 1.3 bp a side lead 0.57%, t 1.40, no pass. C: any cost above about 0.4 bp a side removes the pass (margin 0.05 points a year, 63 cases a year on a tenth).
- C: without 2021 lead 0.41, t 1.05. R: 5 to 8 bp t 0.73, double cost 1.14. 41 of 316 cases have a shut US market too, which is not the card's idea (effect unknown, would be a new look).
- Changes: 2 passes becomes 1; "Open, leaning to yes" becomes "No sign". Settle: the head rules whether this is a program fault. If it is, mend it and count a further look (R12). The words stay as fixed.

**2. "Marked" misses that the desk had seen the industry pass's neighbour on these years.**
- R: `mo_narrow_or_wide` read French industries 1927 to 2021 (ranking without the last month): from 2000 4.9 points over the slice, t 1.85, hanging on 2020 (`momentum-r01.md:244`). The card was proposed out of that round. `momentum-r02.md` says the exact mean over all look-backs was not computed.
- S: so the pass is weaker than "unmarked". The mark's rule counts only the source's years (1963-95), and by that letter it is rightly unmarked. Do not move it; say it beside.

**3. The industry pass is real as computed, and thin as a finding. My attack on it mostly fails.**
- C: without 1999 t 1.90, without 2009 2.02, without 2020 1.73: still passes. Without 1999, 2009 and 2020 together (picked by hand) 3.7% a year, t 1.25.
- C: 1999-2009 9.3% a year (t 1.85), 2010-21 3.6 (1.13), 2011-21 2.6 (0.79). The last agrees with `short_term_mix` finding nothing; it is not a strategy for today.
- "Only large, wild shares": fails. R (checker): the same three-share pick across all 48 industries made 8.9% against SPY 7.4, the book 13.6. Published five best less all 48, no share code: +4.2, t 1.6 before cost.
- R: the industry code of 1999-2009 is today's and could not be checked for those years, where 71% of the lead lies (C).

**4. The near misses are as fragile as the home pass, so they may be listed and not counted.**
- R (checker): `ef_deposit_rank` has t 1.65 with the fifth rounded down and 0.89 with it rounded. That is not a hair.
- C: `mo_gap_dial` takes 81% of its lead from 2021 and has t 0.63 without it; `ca_korea_arrival` (marked) 1.16 without 2021.
- C: fairness to them: 8 of 12 leads are above zero, and 5 of the 9 cards not eaten by cost have t above 1.5. No test was fixed for this and the nine are chosen after seeing. It opens nothing.

**5. The weighted mean says nothing, and its error is far too small.**
- C: -0.17 lies inside the page's own band of 0.20. The error 0.14 assumes true ratios 0.35 apart; the twelve spread 1.42, so the plain mean's error from the scatter is 0.41. Median +0.26.
- C: without the three clear losers it is +0.33. Do not use that: they are rejected cards, and losing after cost is the answer for them. Pulling the mean down is honest.
- C: "mostly trading cost" is true of the formulas and the sold breakouts, not of the short ban: it loses about 35 points a year before trading cost, 72 after.

**6. One bet or two: that attack fails.**
- R (`models-r10_relation.txt`): the two passes correlate 0.07 over 60 months; 25 pairs average 0.04, largest 0.30. The near misses' shared 2021 does not show in the months. The coin cards and the two yearly or long ones are mostly unmeasured.
- C: at 0.04 the table hardly moves: nothing in the urn gives 0/1/2/3/4+ in 56/32/10/2/0; 20 good of 100 at 0.7 give 9/24/30/22/15.

**7. What bends the count, else.**
- Up: finding 1; finding 2 (S). Down: industry's SPY yardstick is free of the monthly reset and costs the lead 0.56 (R). The drawn twelve are a little weaker than the urn: a good card of 0.7 is seen in 63 of 100, not 70 (C), so few passes say even less.
- A further thing: by the page's table, 3 worthless cards in 10 mined on these years give exactly 2 passes in 18 of 100, against 24 with 30 good cards. "Leaning to yes" at 2 is very little.
- Do not quote the 63% a year of `ef_deposit_rank` (account: 7.6, R).

## The fair sentence on the door (beside the fixed word, not instead of it)

> Of twelve rejected cards drawn by lot, one cleared the line cleanly (a momentum lead, 71% of it from 1999-2009) and a second only with its hedge traded free.
> Luck alone gives one or none in 86 of 100 and two or more in 14.
> Nothing shows that the door is too narrow, and this lot cannot show that it is not: a tenth of good ideas would look the same.

**stands with these limits**: the figures recompute and nothing shows look-ahead; "two passes, leaning to yes" holds only with the SPY leg free, and no pass is a strategy.

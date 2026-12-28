# Skeptic, momentum-r01: the result of `mo_narrow_or_wide`

28 December 2026, data to 31 December 2021. **C** computed by me, **R** read, **S** suspected. All figures after costs once unless said; leads are 12 times the mean month, t Newey-West 12. Real three and slice were rebuilt with my own loops;
prices and choices come from the quant's loader, so the loader itself is checked only by points 6 and 9. My 19 looks are rows of `trials.csv`, member `skeptic`, all checks. **Every cut by years below was chosen after the yearly table had been seen:** descriptions, not tests.

## What is wrong or weaker than it reads, worst first

**1. "Earned more" is true; "more than its slice held larger" is not shown anywhere.** (C) The slice bought with borrowed money at T-bills plus 2.5% (PROTOCOL A1), so that it swings as much as the three (size with hindsight):

| | Real three | Slice | Slice, borrowed | Three ahead, mean points (t) | Index, borrowed to the same swing | Three ahead (t) |
|---|---|---|---|---|---|---|
| Stocks 2001 to 2021 | 15.1 | 11.3 | 13.2 (x1.41) | 1.6 (0.69) | 10.3 | 4.3 (0.99) |
| Industries 1927 to 2021 | 16.8 | 14.5 | 15.9 (x1.24) | 0.7 (0.61) | 10.8 | **5.3 (2.91)** |
| Countries 1987 to 2021 | 11.7 | 10.7 | 11.2 (x1.18) | 0.5 (0.34) | 7.8 (index wrong, point 3) | 3.7 (1.31) |

At the same beta instead of the same swing the three are ahead by 3.2 (1.32), 2.1 (1.84) and 1.0 (0.71). *Changes:* the interval of 0.9 to 5.3 points for industries is against the plain slice only. The one lead that survives an honest rival is industries against the market,
and 4.1 of its 7.2 points (t 5.12) belong to the slice, not to the choice of three. What speaks for the three: they reach that return without a loan. *Settle:* put these two columns into the first table.

**2. Industries, the only place that clears its interval, stop after 2009, except for 2020.** (C)

| Lead of the three, points a year | 1920s | 30s | 40s | 50s | 60s | 70s | 80s | 90s | 2000s | 2010s |
|---|---|---|---|---|---|---|---|---|---|---|
| over the slice | 16.6 | -1.6 | 3.9 | -0.2 | 2.9 | 6.0 | -1.8 | 5.2 | 8.3 | -0.1 |
| over the market | 22.4 | 2.9 | 10.5 | 2.8 | 11.2 | 11.9 | -0.2 | 6.2 | 14.3 | 0.3 |

From 2000, after publication: 4.9 over the slice (t 1.85), 8.0 over the market (t 2.05); without 2020 3.4 (t 1.37). 2010 to 2021: 2.0 (t 0.65) and 2.7 (t 0.73); 2020 alone gave 34.9 points over the slice, without it -1.0. Against slice or market borrowed to the same swing the three trail in 2010 to 2021 (-1.7 and -2.9).
It does not hang on the 1930s: from 1940 on 3.3 (t 2.83). *Changes:* "industries earn more" is a statement about 1927 to 2009. *Settle:* say it in the same sentence as t 2.75.

**3. The country index does not contain the US.** (C) The notes call it "by size, mostly the US" (so does `LIMIT` in the code and point 7 of my own first report, wrongly). JKP `developed` has 22 countries and gives the US a weight of 0.00 in the best mix of countries; correlation with the US 0.73, with "world without the US" 0.96.
The book may hold the US, its yardstick cannot. With the US in it, the world made 8.8%, the US alone 11.2%, equal weight of all 24 10.0%, against 11.7% for the three. Before costs the three lead the world by 4.3 (t 1.67) and the US by 2.0 (t 0.68).
*Changes:* "11.7 against 7.7%" is the wrong comparison. *Settle:* correct index and text, repeat the country rows.

**4. Countries are over.** (C) From 2000 the three lead the slice by 0.3 (t 0.30) and trail equal weight of all; from 2010 6.7% against 7.1% slice and 7.9% equal weight. Austria gives 1.0 of 1.9 points, and without 1990 the lead is 0.9. All in dollars, unhedged. *Settle:* "no sign since 2000".

**5. Stocks: the whole lead over SPY was made by 2005, on half a universe.** (C, yearly table)

| Compound % a year | Real three | Slice | SPY |
|---|---|---|---|
| June 2001 to 2005 | 31.7 | 15.9 | 1.7 |
| 2006 to 2021 | **10.8** | 10.0 | **10.8** |

In 2001 to 2005 only 247 to 285 of 500 members have a price. How much the missing half flatters can be measured in part: equal weight of the priced members against the fund RSP, which holds all 500 equally, June 2003 to 2015: 11.6 against 9.9%, mean difference 1.5 points (t 5.0; 2.0 to 2009); 2016 to 2021 0.3.
RSP's fee is a small part of it. For three extreme winners it can be more (S). Without 2003 the lead over the slice is 4.1 (t 1.39), without 2003 and 2021 3.5 (t 1.15). *Changes:* "15.1 against 8.7%" must not stand without this split. *Settle:* show both halves and the 1.5 points.

**6. The stock form was picked with its result in view.** (R) "6 months watched, 6 held, best three" was named in `best_stock` after 100 cells to December 2026 had been seen; it is the best cell of the best-three column for 2015 to 2026 (27.8%; others 20.4 to 23.3) and second of five for 2001 to 2014 (12.2%; others 4.2, 7.6, 9.7, 13.1).
So the stock score of 1.75 is the score of a chosen cell. Industries and countries use the published 12-2 rule, but best 1 to 3 industries against the market were known (t 2.8). The knowledge base has some 70 entries that mention momentum. *Settle:* write "chosen setting" beside the stock figures; no correction can be computed honestly from one cell.

**7. "More than luck" holds, but half of it is beta, and not for stocks alone.** (C)

| Score | Stocks | Industries | Countries | Joined | Without industries |
|---|---|---|---|---|---|
| as planned | 1.75 | 2.75 | 1.30 | 3.34 | 2.15 |
| less what beta to the slice gives | 0.90 | 1.68 | 0.66 | **1.87** | 1.10 |

The random threes have the slice's beta, the real three 1.23, 1.10 and 1.10; k widens the yardstick for swing and leaves that part of the lead in. The joined claim still passes 1.645, in my reading, not by the plan's rule. By that rule (2.13) **stocks alone and countries alone do not pass**. One start of stocks: 85th place, starts between 8.3 and
20.2% a year, two of six behind their own slice (8.3 against 12.4, 10.1 against 10.3). *Settle:* "the strongest differ from an average winner, about half of it by more market exposure; for stocks alone luck is not excluded".

**8. The three industries are small corners.** (C, 1927 to 2021) 40% of the picks are baskets with fewer than ten firms (slice 24%) and give 1.8 of 3.4 points of the lead; from 2000 43% of picks and 3.6 of 4.5 points. Before 1963 baskets under five firms are 45% of the picks and give 1.6 of 2.1. The middle pick is 0.6% of the market.
Turnover 7.7 times a year (bought plus sold; slice 4.6). The lead over the market is gone at 104 bp a side, the lead over the slice at 109 if both pay, at 50 if the slice is held through something cheap. 10 bp is notional; for a few small companies before 1975 costs of that size are plausible (S). *Settle:* give the break-even, call it a paper result.

**9. The seven days: honest, not quite complete, without effect.** (C)
- *Even-handed?* I listed every move above 25% in 2000 to 2021, up (372) and down (262), around membership, for all sources. I recognise no false rise that lasted and no further false fall of that size in a held name (before 2016 by judgement: one source). Discovery, 6 and 7 August 2014, has +97% and -51% by a split booked a day early; no signal or fill lies between.
  From 2016 I compared with `us_panel`: differences above 5 points are its faults or gaps in our days. Of the seven only COG touched the real three, VAR and TGNA the slice.
- *One missed:* TGNA 29 June 2015, -14.9% (Gannett split off; date from memory, S). Not held by the slice, but it depresses its rank for half a year.
- *Zero is not the return of the day.* For a split it is known: COG -2.6%, CERN +1.7 and +1.5%. With those 15.10% instead of 15.13%, t 1.78. For spin-offs zero is a guess; none touched the three.

**10. Text.** "The other 206 names together added nothing" is true of any skewed book and invites a wrong reading; the check with the best name off both sides (place unchanged) belongs in the same line. "About half of the lead ... (stocks 2.6 of 5.2, industries 1.3 of 3.1, countries 0.9 of 1.6)" is right.

## One trade by hand (C)

Cabot Oil, raw closes of the delisted set (prices taken out by the head, this repository is public): +77.9% from 31 January to 29 July 2011, first of all rankable names, with BIIB and CMG. Bought at the next close, 1 August. Two for one on 26 January 2012. Sold 1 February 2012, dividends included: **-13.4%**.
The engine has **-11.1%**, because the split day counts as zero instead of -2.6%. With BIIB +17.8% and CMG +13.1% the part gained 6.6% (true: 5.8%); slice 0.5%. The part changed all its names (2.0 traded at 5 bp a side = 0.10%) and was 30% of the book. Signal, fill, holding, cost and part are right.

## Attacks that failed

- *Own loops:* 15.13 / 11.26 / 8.69, 16.80 / 14.49 / 10.21, 11.71 / 10.67 / 7.72% and all six t values as in the tables. (C)
- *Text against tables, trials:* the main figures I compared agree; 55 rows, 24 superseded, as stated. (C)
- *Drift of the six parts:* equal sixths every month 15.2 against 11.3%, lead 5.3, t 1.90. (C)
- *Mending decides the verdict:* no; joined 3.20 before, 3.34 after. (R)
- *Places depend on each other:* monthly leads correlate 0.11, 0.05 and -0.08. (C)
- *Industries carry the joined score alone:* no, 2.15 without them by the plan's score; after beta they do (1.10).
- *Fill at the month end:* the ranking stops a month before; no look-ahead found in ranks, slice or membership. (R)
- *Stock costs:* the lead over SPY would need 217 bp a side to vanish. (C)

## Verdict

The best three did earn more in all three places on paper. How large depends on the rival: about 3 to 5 points over the slice in stocks and industries, 1 to 2 (t below 0.7) over the slice borrowed to the same swing. Could it be had? Industries and countries not in this form; stocks yes, but there it equals SPY since 2006.
Nothing here is a strategy that beats the market yet.

**Stands with these limits:** points 1 to 5 stand in the same paragraph as the headline, the country index is repeated, and "more than luck" is said of the three places joined, not of stocks.

## Addendum, 28 December 2026: point 5 rests on one unfavourable cut

After feedback of the head; the text above is unchanged, and the figures here are his, not recomputed by me. "2006 to 2021 equals SPY" is a single cut that I chose after seeing the yearly table, and the least favourable of the sixteen first years from 2002 to 2017.
From fourteen of them the real three lead SPY by 1.2 to 8.5 points a year to 2021; only from 2006 and 2008 are they level; from 2010 it is 20.5 against 14.9%. I had called such cuts descriptions and still let the verdict rest on one.
**Withdrawn:** "the whole lead over SPY was made by 2005" (point 5) and "there it equals SPY since 2006" (verdict). A late cut against a rule deserves the same distrust as one for it: show every first year, or none.
**Still standing in point 5:** the thin pool before 2016, the 1.5 points a year against RSP, and that the lead over SPY is not clear of chance (t 1.82 over all years). These first years overlap, so fourteen of sixteen are not fourteen confirmations.

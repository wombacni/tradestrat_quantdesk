# masters-r03, step 1: what getting in and out costs

Quant, 29 December 2026. Code: `scripts/research/center/masters/r03_cost.py` (run under the desk's runner). Costs only: no return of the rule was computed, no price after 2021 loaded, every price compared only with a price of the same day. "Cost" is in per cent of the stake; a round trip is in and out together.

## Answer

| round trip, 1,441 clusters | mean | median | 95% interval of the mean |
|---|---|---|---|
| **Main figure, stake 1,700 dollars** | **0.80%** | 0.55% | 0.68 to 0.88% |
| Upper figure (uncovered at half the daily estimate a side) | 1.03% | 0.78% | 0.98 to 1.10% |
| Covered cases alone (315) | 0.36% | 0.28% | 0.32 to 0.40% |
| Uncovered cases alone (1,126) | 0.92% | 0.64% | |
| Stake 170 | 0.80% | 0.56% | |
| Reference: mean of the last five traded minutes | 0.86% | 0.62% | |
| Without entries of March 2020 (131 cases out; 151 with exits there) | 0.78% (0.78%) | | |
| Step 5 read the cheaper way (one ratio a class) | 0.71% | 0.50% | |

The main figure is above the bar of 0.6%, and so is every figure over all cases. **78.3% of the sides are uncovered**, so the figure rests mostly on the assumption for them, not on a measurement. The interval shows only which companies happened to be drawn (500 draws of companies), not whether that assumption is right. Of the main figure 0.08 points are commission.

## Cases

1,441 clusters, 714 companies, the same list as in the count. 857 are bought one session earlier than in the count (filed after 15:50 or on a day without trading). 61 have their exit after 2021: entry side twice. Only one company ended within the 60 sessions; insiders of companies that vanished bought mostly long before (165 of 196 such cases more than 250 sessions).

## Coverage

2,821 sides: 413 with a closing print and minute bars, 199 with minute bars alone, none with a print alone, 2,209 with neither.

| | sides | neither |
|---|---|---|
| under 0.5 million dollars a day | 679 | 97% |
| 0.5 to 1 | 552 | 90% |
| 1 to 2 | 588 | 80% |
| 2 to 5 | 1,002 | 58% |
| S&P 600 or 400 on the day (all but 8 also in the Russell list) | 421 | 0% |
| Russell 2000 alone | 2,400 | 92% |
| company alive at end of 2021 | 2,429 | 77% |
| company gone by end of 2021 | 392 | 87% |

By year 70% (2016) to 79%. The missing ones are the smallest (median 0.9 against 2.7 million dollars a day) and somewhat more often the dead, also within each class of size (2 to 5 million: 66% against 57%).

**Labels.** (Lead, after the check: three more were found under a later name, BDGE as DCOM, NCBS as NIC, CTRA as AMR, 12 sides; effect 0.001 points.) 550 of 714 companies are in neither set. None is only written differently, except two found under a later label of the same company with the same raw close (BIOS under OPCH, SLD under RC; used). BAS and IPI have prints under their own label, but only from the weeks of 2017 before they left the S&P list, not on the days asked, and no minute bars. The ten commonest missing ones by hand (GABC, GCBC, NRIM, SONA, FCBP, CECE, OLBK, TSC, YORW, BOCH; 7 to 9 cases each): all Russell 2000 alone, really absent, mostly banks.

**A hidden choice:** the 191 Russell-only sides with bars belong to companies that were in an S&P list at some other time, later ones included. They are probably the better ones of their size, so the covered mean may be too low for the others.

## Closing auction in dollars (413 sides)

| dollars a day | sides | median | lowest tenth | lowest twentieth |
|---|---|---|---|---|
| under 0.5 million | 10 | 40,000 | 14,000 | 7,300 |
| 0.5 to 1 | 31 | 84,000 | 28,000 | 27,000 |
| 1 to 2 | 68 | 159,000 | 44,000 | 28,000 |
| 2 to 5 | 304 | 363,000 | 141,000 | 108,000 |
| all | 413 | 285,000 | 76,000 | 46,000 |

| stake | over 1% of the auction | over 5% | over 10% |
|---|---|---|---|
| 170 | 1.2% of sides | 0.5% | 0.2% |
| 1,700 | 27.4% | 3.6% | 1.2% |

The print's own size is used, never the volume of the minute bar.

## Cost of one side (stake 1,700, without commission)

| dollars a day | auction (step 3) | minutes (step 4) | uncovered (step 5) |
|---|---|---|---|
| under 0.5 million | 0.22% (8) | 0.25% (10) | 0.79% (661) |
| 0.5 to 1 | 0.24% (31) | 0.25% (23) | 0.34% (498) |
| 1 to 2 | 0.21% (65) | 0.18% (53) | 0.29% (470) |
| 2 to 5 | 0.11% (304) | 0.12% (118) | 0.18% (580) |

Mean, number of sides in brackets. Step 4 was used on 199 sides without a print and 5 with an auction under 17,000 dollars; once the whole day was needed. A third of the prints equal the reference exactly; there step 6 (half a cent) sets the cost.

Round trip by class: 1.62%, 0.75%, 0.64%, 0.38% (341, 283, 303, 514 cases). By year of entry, 2016 to 2021: 0.62, 0.59, 0.65, 0.71, 1.18, 0.68%.

**Where the main figure comes from**
- **The class under 0.5 million** gives 0.38 of the 0.80 points. It has 18 covered sides, fewer than the plan's 30, so half the daily estimate was charged. The other three classes together: 0.55%.
- **The dearest 1%** (15 cases) give 6.3% of the sum; without them 0.76%. All are uncovered, 14 of them in the smallest class, mostly banks from February to May 2020.
- **Distances over 10%: none.** Largest 1.4%; four over 1%. No print is more than 1% from the raw daily close.

## How far the stand-ins can be trusted

200 random sides of S&P 400 and 600 shares with 5 to 15 million dollars a day, price 5 dollars or more, 2018 to 2021 (200 drawn, all 200 covered). Quoted half-spread at the close on record for this size: median 6.2, 75th 11.0, 90th 19.4 bp (other shares, days to 2026).

| bp a side | mean | median | 75th | 90th |
|---|---|---|---|---|
| step 3, distance auction to last trade | 5.8 | 3.6 | 8.2 | 14.7 |
| the same after step 6 | 6.6 | 4.0 | 8.2 | 14.7 |
| step 3, mean of five minutes | 11.6 | 8.0 | 14.2 | 19.9 |
| step 4, change from minute to minute | 8.3 | 6.9 | 10.0 | 14.4 |
| half the daily estimate (Abdi and Ranaldo) | 31.7 | 20.5 | 48.2 | 73.9 |

- Step 4 agrees with the quotes. Step 3 lies 35 to 40% below them in the middle, so it is **not cautious**; the distance to the five-minute mean lies above them.
- **Half the daily estimate is about three times too high in the middle**, and it is zero for 41% of the sides. On the covered sides of our own cases it is 1.9 to 3.2 times the measured cost. So the class under 0.5 million is probably charged too much; by how much cannot be measured with 18 sides.
- The upper figure is no upper bound side by side: the estimate is zero on 32% of the uncovered sides, which then cost only half a cent, and on 29% of them the upper figure is below the main one.

## Readings chosen (before the run, the dearer one each time)

1. **Step 5, ratio.** "Of the uncovered to the covered" can mean one ratio a class or each side's own. Each side's own, never under one, was used (0.80%); one ratio a class gives 0.71%.
2. **Step 5, "half the daily estimate itself, whole".** Read as half of the estimate, with no ratio and no mean of others.
3. **Step 6** is applied to the covered sides before their mean goes into step 5, and to every side at the end.
4. A side with a large auction but no late trade would go to step 4 (did not happen). A print without minute bars would be uncovered (did not happen).
5. **"Without March 2020"**: cases with the entry there; the other way beside it.
6. **Class of dollars a day** is the one of the count (session of the signal), for both sides of a case.
7. **Daily estimate**: the function of `r03_count.py` (42 sessions up to the day before, negative set to zero).
8. The five traded minutes are the last five within the last half hour, plain mean of their closes.

## Faults and gaps

- **The plan leaves out the smallest commission of an order.** At a broker that takes at least 0.35 dollars an order (from memory for the tariff behind "0.35 cents a share", not looked up), a stake of 170 costs 0.33 points more a round trip, so about 1.14%; at 1,700 the difference is under 0.01. Not in the figures above.
- Steps 3 and 4 measure spread and small moves, not what the own order moves. At 1,700 dollars this matters most under 0.5 million a day, where the auction is known for 10 sides only.
- After the first run lines were added to the printout (dearest cases, share of the smallest class, estimate against measurement). The costs of all sides are identical in both runs. No fault was found that changed a figure.
- Checked by hand from the raw files: 20 random covered sides (12 auction, 8 minutes), all equal. Steps 4 to 7 give the known answers on made-up data.

Per-side costs for the checker: `/private/tmp/claude-501/s/348917095205/scratchpad/masters-r03/cost/sides.csv`; beside it `cases.csv`, `case_costs.csv` and the printout `run.txt`.

# momentum-r03: count for strong momentum below the S&P 500

Quant, 29 December 2026. **Counts and scatter only: no return of the rule, no mean, no lead, no sign was computed for output.** Monthly returns sit in a closed object (`Secret`) that refuses printing, mean and sum;
only `scatter` opens it, takes each calendar year's mean out first and raises if one is left. Test: a planted lead does not move the scatter, a known 10% comes out as 10.0 to 10.2%.
Code `scripts/research/center/momentum/r03_count.py` (matrices `r03_wide.py`), settings `config/research/mo_small_leaders_count.yaml`. Panel `meta.json` 38930961ddc7, code 1573955b852a: **the repaired one** (flag `unit`, 668 lines).
Look-ahead: the choice at three dates with all later days destroyed, 0 differences.

## Answer

1. **Not decidable.** Over 1999 to 2021 five names a part give an error of 6.6 points a year against the class and 8.1 against SPY; only a lead of 16 (20) points a year would be seen in 80 of 100 samples. To expect are 2.8 (size of these years) to 6.9 (size of 1980 to 1998), before a cost of 0.8 to 1.6.
2. **Chance in 100 to see it, after cost, 1999 to 2021:** over the class 24 at the old size, 11 at half of it, 9 at the size of these years, 6 at half. Over SPY 18, 9, 8, 6. With no lead at all it would be 5.
3. **No split helps.** A true lead of the size of these years passes stop and decision in 4 to 5 of 100 cases, no lead in 2 to 2.5. The stop rule turns away half of the true leads.
4. **More names do not rescue it:** the whole tenth has 44 chances at the old size, 12 at the size of these years.
5. Even the kindest reading of the scatter gives 42 and 12.

## 5. Size expected for this contrast, and chance

**From the published groups to five of a tenth.** Assumed at each step:
- Value fifth of a held name = its place by dollars traded, cut where French's fifths end (from his numbers of companies: 429, 924, 1531, 2453 in 1999; 353, 728, 1164, 1745 in 2021). Winners trade more than their size, so they look larger than they are.
- Lesmond, winners' top 30% less their size group, twice the half year, largest to smallest fifth: 1.0, 2.7, 4.4, 6.6, 3.9 points; weighted with the held names' fifths.
- Top 30% to top tenth: times 1.51; top 20% to top tenth: times 1.25 (lead in line with the rank in a normal distribution).
- **Five of the tenth earn what the tenth earns.** No source measures it; Arena finds the most volatile winners no better, and the 40 strongest names failed in SW14. If the lead rose in a straight line to the very top it would be 11.9 and 4.8 points, with 52 and 15 chances.
- French second fifth winners less group, 3.6 to 2009, 2.9 from 2010; other fifths in Lesmond's proportions.
- Cross-check: Arena's calm and middle small winners less the middle tenth, 1965 to 2002, about 4.2 points a year: the 6.9 is generous.
- SPY: the class is taken as level with SPY (an assumption, not looked up).

| Span | held names by fifth, largest to smallest | size of 1980-98 | size of these years | cost once / twice |
|---|---|---|---|---|
| 1999-2005 | 2 / 25 / 40 / 26 / 7% | 6.8 | 3.1 | 1.5 / 3.0 |
| 2006-2015 | 1 / 13 / 19 / 34 / 33% | 7.1 | 2.9 | 0.5 / 1.1 |
| 1999-2015 | 2 / 18 / 28 / 30 / 22% | 7.0 | 2.9 | 0.9 / 1.9 |
| 2016-2021 | 2 / 14 / 17 / 23 / 45% | 6.7 | 2.4 | 0.5 / 1.0 |
| 1999-2021 | 2 / 17 / 25 / 28 / 28% | 6.9 | 2.8 | 0.8 / 1.6 |

Chance in 100, one-sided 5%, normal; before cost > after cost once > twice:

| Over | Span | error | visible in 80 of 100 | size of 1980-98 | half | size of these years | half |
|---|---|---|---|---|---|---|---|
| class | 1999-2005 | 16.1 | 40 | 11 > 9 > 8 | 8 > 6 > 5 | 7 > 6 > 5 | 6 > 5 > 4 |
| | 2006-2015 | 7.6 | 19 | 24 > 22 > 20 | 12 > 11 > 9 | 10 > 9 > 8 | 7 > 6 > 5 |
| | 1999-2015 | 8.0 | 20 | 22 > 19 > 16 | 11 > 9 > 7 | 10 > 8 > 7 | 7 > 6 > 5 |
| | 2016-2021 | 10.7 | 27 | 15 > 14 > 13 | 9 > 8 > 8 | 8 > 7 > 7 | 6 > 6 > 5 |
| | **1999-2021** | **6.6** | **16** | 28 > **24** > 20 | 13 > 11 > 9 | 11 > **9** > 7 | 8 > 6 > 5 |
| SPY | 1999-2005 | 21.0 | 52 | 9 > 8 > 7 | 7 > 6 > 5 | 7 > 6 > 5 | 6 > 5 > 4 |
| | 2006-2015 | 8.6 | 21 | 21 > 19 > 17 | 11 > 10 > 9 | 9 > 8 > 8 | 7 > 6 > 5 |
| | 1999-2015 | 10.0 | 25 | 17 > 15 > 13 | 10 > 8 > 7 | 9 > 7 > 6 | 7 > 6 > 5 |
| | 2016-2021 | 12.9 | 32 | 13 > 12 > 11 | 8 > 8 > 7 | 7 > 7 > 6 | 6 > 6 > 5 |
| | **1999-2021** | **8.1** | **20** | 21 > **18** > 16 | 11 > 9 > 8 | 10 > **8** > 7 | 7 > 6 > 5 |

**In money it is worse.** The book swings 36% a year, SPY 17%, the class 23% (within the years). The larger swing alone costs a compounding holder about 5.3 points a year against SPY and 4.0 against the class. That is more than the size to expect: **a true average lead of 2.8 points before cost would leave him about 3 points a year behind SPY.**

## 6. Splits of 1999 to 2015, and the later years

Chance in 100, after cost: not stopped · decides · both. Against the class:

| Split | errors | size of 1980-98 | size of these years | half | no lead after cost | no lead before cost |
|---|---|---|---|---|---|---|
| 1999-2005 / 2006-2015 | 16.1 / 7.6 | 63 · 21 · 13.5 | 54 · 9 · 4.9 | 50 · 6 · 3.2 | 2.5 | 2.0 |
| 1999-2007 / 2008-2015 | 12.8 / 9.0 | 67 · 18 · 11.9 | 55 · 8 · 4.6 | 51 · 6 · 3.1 | 2.5 | 2.0 |
| odd / even half years | 13.1 / 9.2 | 68 · 16 · 11.0 | 56 · 8 · 4.3 | 52 · 6 · 2.9 | 2.5 | 1.9 |
| half years, order changed yearly | 9.0 / 13.3 | 75 · 12 · 8.8 | 59 · 7 · 4.0 | 52 · 5 · 2.9 | 2.5 | 2.0 |

Against SPY all "both" figures are lower (7.1 to 11.2, 3.7 to 4.5, 2.8 to 3.1). If a split is wanted: 1999-2005 / 2006-2015, the noisy years first. Odd against even half years is always January to June against July to December, a season; and names held six months reach from one part into the next. Independence of the parts is assumed.

| | error | seen in 50 / 80 of 100 | chance at the size of these years / half | above zero after cost |
|---|---|---|---|---|
| 2016-2021, class | 10.7 | 18 / 27 | 7 / 6 | 57 |
| 60 months from 2022, class | 11.8 | 19 / 29 | 7 / 6 | 57 |
| 2016-2021, SPY | 12.9 | 21 / 32 | 7 / 6 | 56 |
| 60 months from 2022, SPY | 14.2 | 23 / 35 | 7 / 6 | 55 |

2016 to 2021 lowers the error against the class from 8.0 to 6.4 or 6.6. The closed years could show 19 to 35 points a year and nothing smaller. **Do not spend them on this.**

## 3. Scatter, points a year: from single months / sums of 3 / of 6 months; then the error (months times 1.25)

| Less class | 1999-2005 | 2006-2015 | 1999-2015 | 2016-2021 | 1999-2021 |
|---|---|---|---|---|---|
| **5 names a part** | 34 / 21 / 25; 16.1 | 19 / 20 / 20; 7.6 | 26 / 21 / 22; 8.0 | 21 / 19 / 12; 10.7 | 25 / 20 / 20; **6.6** |
| 3 names | 37 / 21 / 24; 17.3 | 21 / 21 / 22; 8.4 | 29 / 21 / 23; 8.7 | 25 / 25 / 18; 12.6 | 28 / 22 / 22; 7.2 |
| 10 names | 32 / 22 / 27; 15.0 | 16 / 18 / 17; 6.5 | 24 / 20 / 22; 7.3 | 17 / 14 / 12; 8.8 | 22 / 18 / 20; 5.8 |
| 5, volatile third left in | 42 / 25 / 11; 19.7 | 28 / 33 / 36; 11.1 | 34 / 30 / 29; 10.4 | 35 / 38 / 28; 17.6 | 34 / 32 / 28; 9.0 |
| whole tenth | 23 / 15 / 15; 10.9 | 10 / 12 / 13; 3.9 | 17 / 13 / 14; 5.1 | 12 / 8 / 10; 6.0 | 16 / 12 / 13; 4.0 |

| Less SPY | 1999-2005 | 2006-2015 | 1999-2015 | 2016-2021 | 1999-2021 |
|---|---|---|---|---|---|
| **5 names a part** | 44 / 26 / 32; 21.0 | 22 / 22 / 24; 8.6 | 33 / 24 / 27; 10.0 | 25 / 24 / 12; 12.9 | 31 / 24 / 24; **8.1** |
| 3 names | 47 / 26 / 30; 22.1 | 23 / 22 / 25; 9.2 | 35 / 24 / 28; 10.6 | 28 / 27 / 15; 14.1 | 33 / 25 / 25; 8.7 |
| 10 names | 43 / 27 / 35; 20.1 | 19 / 19 / 20; 7.4 | 31 / 22 / 27; 9.4 | 22 / 18 / 15; 11.0 | 29 / 22 / 25; 7.5 |
| 5, volatile third left in | 51 / 31 / 14; 24.3 | 32 / 35 / 36; 12.6 | 41 / 33 / 29; 12.5 | 39 / 43 / 33; 20.0 | 41 / 36 / 30; 10.6 |
| whole tenth | 34 / 20 / 21; 16.1 | 14 / 14 / 15; 5.5 | 24 / 17 / 18; 7.4 | 18 / 17 / 18; 9.2 | 23 / 17 / 18; 5.9 |
| class | 14 / 11 / 8; 6.6 | 9 / 8 / 6; 3.5 | 11 / 9 / 7; 3.4 | 11 / 14 / 14; 5.6 | 11 / 11 / 9; 2.9 |

- **The multiplier is on the careful side here.** Sums over half a year spread less than single months say, and French's small winners less their group (1927 to 2021) give 0.95 to 1.09, not 1.25. Error from the 6-month sums, no multiplier: class 4.2, SPY 5.1. Chances then, 1999 to 2021, after cost, old size / half / these years / half: class 42 / 15 / 12 / 7, SPY 33 / 13 / 11 / 6. The verdict stays.
- **A few months make the scatter:** 5 of 276 carry 39% of all squares against the class, 47% against SPY; 20 carry 62 and 64%. The normal approximation is rough.
- Leaving out the volatile third lowers the error from 9.0 to 6.6. Five against ten names costs 0.8 points of error, against the whole tenth 2.6.

## 1. The class

| Year | Names | place by dollars traded: 5%, middle, 95% | in only through the divisor / out only through it | Nasdaq | calm names left, fewest |
|---|---|---|---|---|---|
| 1999 | 882 | 427, 1005, 1455 | 42 / 219 | 45% | 56 |
| 2000 | 1059 | 505, 1162, 1718 | 75 / 230 | 56% | 61 |
| 2001 | 974 | 428, 1039, 1517 | 35 / 167 | 46% | 62 |
| 2002 | 989 | 439, 1038, 1529 | 15 / 120 | 41% | 59 |
| 2003 | 1082 | 437, 1077, 1598 | 15 / 122 | 40% | 60 |
| 2004 | 1511 | 478, 1321, 2050 | 2 / 14 | 46% | 93 |
| 2005 | 1654 | 505, 1409, 2199 | 0 / 0 | 46% | 108 |
| 2006 | 1813 | 525, 1486, 2347 | | 48% | 117 |
| 2007 | 1936 | 537, 1531, 2457 | | 49% | 124 |
| 2008 | 1665 | 525, 1398, 2228 | | 47% | 91 |
| 2009 | 1336 | 483, 1227, 1910 | | 45% | 79 |
| 2010 | 1470 | 514, 1290, 2020 | | 44% | 93 |
| 2011 | 1534 | 515, 1324, 2088 | | 45% | 98 |
| 2012 | 1468 | 493, 1288, 2009 | | 43% | 95 |
| 2013 | 1607 | 520, 1361, 2145 | | 43% | 100 |
| 2014 | 1790 | 542, 1473, 2356 | | 45% | 117 |
| 2015 | 1856 | 550, 1482, 2404 | | 46% | 122 |
| 2016 | 1786 | 552, 1432, 2293 | | 45% | 116 |
| 2017 | 1845 | 548, 1462, 2353 | | 46% | 121 |
| 2018 | 1874 | 564, 1486, 2407 | | 48% | 120 |
| 2019 | 1771 | 569, 1449, 2322 | | 48% | 116 |
| 2020 | 1777 | 573, 1479, 2414 | | 51% | 113 |
| 2021 | 2127 | 616, 1697, 2853 | | 54% | 132 |

Ranks 430 to 1,600 up to 2003, 500 to 2,400 later. The part of the class with 2 million dollars a day grows because the limit is not adjusted for prices.

Names a month kept out by one filter alone, 1999-2005 / 2006-2015 / 2016-2021: 2 million dollars 2315 / 1178 / 892; S&P 500 member 236 / 243 / 246; below the members' median 66 / 38 / 36; price from 5 dollars 35 / 82 / 111; full half year 28 / 26 / 39; primary class 7 / 8 / 15; common and no unit 1 / 1 / 1; blank cheque 0 / 0 / 2; huge or spike 0 / 0 / 1; exchange, mark on the signal day 0.

## 2. The names held

1,410 slots in 282 months (1,380 from 1999), **809 different names**, but at once only 22 different ones in the middle month (fewest 16), not 30: the parts overlap. Chosen in a row 1.4 months on average (longest 5); in the book 6 months in the middle case. Dollars a day of a held name: 7.4 million in the middle, a tenth below 2.5.

| Span | slots, names | NYSE / Nasdaq / American, held | NYSE / Nasdaq, class |
|---|---|---|---|
| 1999-2005 | 420, 264 | 27 / 70 / 3% | 53 / 46% |
| 2006-2015 | 600, 348 | 38 / 58 / 4% | 53 / 46% |
| 2016-2021 | 360, 226 | 36 / 64 / 0% | 51 / 49% |

**Endings while held:** 68 slots, 67 by takeover (50 names), one for cause (2001); no bankruptcy, none left the exchange first. Takeovers by year of purchase from 1998: 4, 4, 6, 3, 1, 2, 2, 2, 2, 4, 6, 0, 3, 2, 2, 3, 1, 2, 6, 0, 2, 5, 4, 1. Of the class 1.3 to 5.7% of the slots end. One name was passed over at the fill. A jump while held: 10 slots; a spike: none; none on a day the book is valued.

## 4. Cost

| Span | Held names in ranks to 1,000 / to 2,500 / rest | half spread | points a year, once / twice | groups by the rank before the rise | cost by it, once |
|---|---|---|---|---|---|
| 1999-2005 | 40 / 60 / 0% | 0.37% | 1.48 / 2.96 | 7 / 60 / 33% | 2.80 |
| 2006-2015 | 28 / 71 / 1% | 0.13% | 0.54 / 1.07 | 8 / 63 / 28% | 1.09 |
| 1999-2015 | 33 / 66 / 0% | 0.23% | 0.93 / 1.85 | 8 / 62 / 30% | 1.79 |
| 2016-2021 | 28 / 68 / 4% | 0.12% | 0.48 / 0.97 | 9 / 57 / 34% | 0.98 |
| 1999-2021 | 32 / 67 / 1% | 0.20% | 0.81 / 1.62 | 8 / 61 / 31% | 1.58 |

**A winner is traded more, so its rank flatters its cost.** By its rank half a year earlier the cost doubles. The truth lies between; "twice" is a fair careful figure. No commission, no price impact.
Close-high-low estimate for the held names (order of size only, runs too high): 0.93 and 1.10% in 1999 and 2000, 0.51 to 0.67 in 2001 to 2005, 0.46 to 0.85 in 2006 to 2019, 0.93 in 2020, 0.81 in 2021. Same order over time as the table until 2005; it does not confirm the table's level.

## 7. What strains the design

- **1999 to 2003 is thin and wild:** 880 to 1,080 names, a tenth of about 90 to 110, scatter twice that of later years.
- **One industry:** SIC group 36 (electronics) is 37% of the 1999 purchases against 9% of the class, 22% in 2000. Chemicals and drugs (28) are 25 to 32% in 2011 to 2015 and 30% in 2020 against 8 to 14%; oil and gas 22 to 23% in 2004 and 2008. The effective number of bets is below 22. Codes are today's.
- **The Nasdaq divisor decides who is in** until 2003: 120 to 230 names a month out, 15 to 75 in. **Not checked: whether the bought volume is already adjusted.** If it is, the class to 2003 is too small.
- The class is equal weight at each part's start, untouched for six months, no cost charged. The six parts are set level each month.
- The last month ends on 31 December 2021 instead of the first close of 2022.

## State

Finished except: SAVE came after the final run. Open: the volume check above; one repeat of `r03_count_rerun.py` on the repaired panel. The first run used the plain close-high-low form over the watch window, which gives zero for rising prices; replaced by the two-day form over the months held. Added after the first run: the chances by number of names, the kindest reading, the straight-line size, the widest months, the jumps while held. The form, the filters and the sizes were not changed after a figure was seen. No row in `trials.csv`: no return was looked at.

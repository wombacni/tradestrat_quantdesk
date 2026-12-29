# The best three S&P 500 stocks once more, with the companies that vanished: the lead was that of the survivors

29 December 2026. Plan: [`best_stock_d1.md`](../../prereg/best_stock_d1.md), frozen before the run (4d9c89a79cb0); code released by the head (55fad10e3f65), run once. A rerun of a known rule on better data (protocol A16), no new test. Numbers: `result.json`. Nothing after 2021 was read.

## The answer

**Flattered.** From June 2001 to 2014 the rule earned **3.1% a year** when every member of the index has a price, not the 12.2% on record (13.0% with seven faulty days mended). The S&P 500 fund made 5.7%. 10,000 dollars became 15,000, not 52,000; in the fund 21,000.

**The rule loses the word Passed by condition P4.** From June 2001 to 2021 it made the same money as the fund, 8.8 against 8.7% a year, at a larger risk: Sharpe ratio 0.39 against 0.46, largest loss 75% against 55%. The fall began in July 2007 and was made good in December 2016.

**Not shown is that it is worse than the fund.** The gap in the Sharpe ratio is -0.07 with a range from -0.35 to 0.19. Over all years read, 1999 to 2021, it leads, 11.4 against 8.0% a year and 0.44 against 0.41, because of 1999 alone; without that year it trails.

| Mean of the six starting months, 5 bp a side | A year | 10,000 became | Sharpe ratio | Largest loss | SPY: a year | 10,000 | Sharpe ratio | Largest loss |
|---|---|---|---|---|---|---|---|---|
| **June 2001 to 2014**, all companies | **3.1%** | 15,045 | 0.20 | -75% | 5.7% | 21,095 | 0.30 | -55% |
| the same, old data mended | 13.0% | 52,382 | 0.50 | -71% | | | | |
| the same, old data as on record | 12.2% | 47,396 | 0.47 | -71% | | | | |
| **June 2001 to 2021**, all companies | **8.8%** | 56,954 | **0.39** | -75% | 8.7% | 55,568 | **0.46** | -55% |
| the same, old data mended | 15.3% | 187,379 | 0.58 | -71% | | | | |
| January 1999 to May 2001 | 35.6% | 20,838 | 0.75 | -43% | 2.0% | 10,486 | -0.04 | -27% |
| 1999 to 2015 | 7.7% | 35,404 | 0.33 | -75% | 4.9% | 22,536 | 0.24 | -55% |
| 2015 to 2021 | 21.0% | 37,856 | 0.80 | -37% | 14.9% | 26,342 | 0.83 | -34% |

In the form of the depot (six parts left alone) 3.3% a year to 2014, 9.0% to 2021, largest loss 74%. At double costs, or at the wider spreads of those years, 8.6% to 2021, a hair behind the fund.

## Why

| Less the old data, points a year | June 2001 to 2014 | June 2001 to 2021 |
|---|---|---|
| **All companies less old data mended (decides the word)** | **-9.9 (95% range -18.1 to -2.3)** | -6.5 (-12.2 to -1.0) |
| All companies less old data as on record | -9.1 (-17.4 to -1.4) | -5.9 |
| New prices, but only the companies the old data had, less old data mended | **0.0** (-0.4 to 0.4) | -0.1 |

**The whole gap comes from the missing companies,** none of it from the other price source. The old store holds the companies of today: at the end of 2021, 99% of the members it could rank in 2000 to 2014 were still listed, against about one in ten of those it lacked. Whoever ranks such a list picks from the survivors.
The missing ones did nearly as well as the others in the middle of the ranking and much worse at its top, where this rule buys: the 236 picks that only the full data holds earned -0.5% in their half year (SPY on the same days 2.6%), the 233 they replace 9.0%. 28 of them went bankrupt by 2021 and lost a quarter on average; those taken over while held brought nothing.

**Do not read the 10 points as the size of the bias.** They are what happened to three names at a time in these years. Five companies make more than half of the gap, and the plan had given a true gap of 4 points only 15 chances in 100 to earn the word. A rough estimate from many more names gives about 4 points a year for this rule.

## The conditions of Passed (A17)

| | New figures | |
|---|---|---|
| P1 rule with a reason, P3 later years strong enough | not touched | stay |
| P2 earned before and after | Sharpe ratio 0.39, later 0.84 as recorded | met |
| **P4 beat SPY in both** | June 2001 to 2021: alpha +1.3% a year, but **Sharpe ratio 0.392 against 0.464** | **missed** |
| P5 further years | January 1999 to May 2001: 0.75 against -0.04 | met, on 29 months; two shares made 70% of the gain of 1999 (+167%) |
| P6 no open error | recomputed with own code | met |

The miss is small and steady: at every cost, in the depot form, and without any single year. **What is left for the rule are the years from 2022** (Sharpe ratio 0.84 on record, old data, 99% of the members priced), and it was chosen among 100 settings with those years in view.

## Every first year, each to 2021

| From | 1999 | 2000 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Rule, % a year | 11.4 | 7.0 | 8.2 | 9.4 | 12.1 | 10.0 | 8.9 | 7.7 | 8.1 | 7.9 | 17.6 | 18.2 | 19.7 | 23.1 | 21.9 | 17.1 | 21.0 | 22.4 | 20.2 |
| SPY | 8.0 | 7.5 | 8.4 | 9.5 | 11.4 | 10.5 | 10.5 | 10.9 | 10.6 | 11.0 | 15.9 | 15.1 | 15.1 | 16.5 | 16.5 | 14.7 | 14.8 | 17.3 | 18.4 |
| Sharpe ratio, rule | 0.44 | 0.33 | 0.37 | 0.41 | 0.50 | 0.43 | 0.40 | 0.36 | 0.38 | 0.39 | 0.72 | 0.74 | 0.80 | 0.91 | 0.85 | 0.70 | 0.80 | 0.81 | 0.73 |
| SPY | 0.41 | 0.39 | 0.44 | 0.50 | 0.61 | 0.56 | 0.55 | 0.57 | 0.56 | 0.58 | 0.89 | 0.88 | 0.89 | 0.99 | 0.97 | 0.85 | 0.83 | 0.92 | 0.93 |
| **Without the year of the largest lead:** rule | 7.0 | 4.8 | 5.9 | 7.0 | 9.6 | 7.3 | 6.0 | 4.6 | 4.7 | 4.4 | 14.2 | 14.5 | 15.7 | 18.9 | 17.1 | 14.8 | 18.9 | 20.2 | 17.0 |
| SPY | 7.5 | 6.4 | 7.3 | 8.4 | 10.4 | 9.4 | 9.3 | 9.6 | 9.2 | 9.5 | 14.6 | 13.6 | 13.5 | 14.8 | 14.7 | 15.1 | 15.3 | 18.4 | 17.5 |

The return leads from 11 of 19 first years, all beginning in 1999, 2003 or after the crash of 2008; **the Sharpe ratio from one, 1999.** All spans end in 2021 and share their last years: they describe, they do not test. Quoting the years since 2009 by their return alone would be a late cut.
By calendar year ahead of SPY in 12 of 23. Single starting months, June 2001 to 2021: between 2.6 and 15.6% a year, largest losses from 67 to 86%. Without NVIDIA 7.4%.

## Checks

- **Before:** seven checks on the final code, all passed; the old path repeated the record on all 5,179 days.
- **Second person, own code from the plan's text** ([note](../../../center/departments/momentum/notes/momentum-r03_rerun_check.md)), figures written down before he opened ours: all 849 picks alike, daily correlation 1.0000, 3.07 for 3.06% and 8.84 for 8.83% a year, d -9.93, the same verdicts. Five picks and the three dearest losses held against the raw file: right.
- **Skeptic** ([note](../../../center/departments/momentum/notes/momentum-r03_skeptic_result.md)): stands with limits. No missed split, no spin-off read as a fall, no wrong date of membership found; the interval stays below zero by every unit of drawing, by names only just (-19.0 to -0.2).
- **Lead:** the share of survivors counted again on both sources with own lines (99.6 against 11%; the skeptic, matching line by line, 98.5 against 13%).

## Faults and limits

- The frozen code charges 5 bp on the sale of a share already paid out in a takeover. By the plan's words nothing is due. At most 0.09 point a year, in the old figures too.
- The path "only the companies the old data had" matched two names wrongly in two half years (BellSouth, Google's second class). It is description; the checker's own matching gives 12.9 instead of 13.0%.
- The plan leaves open which year "the best year" is. We leave out the year of the largest lead over SPY. With the rule's own best year instead one row turns, 2014.
- The plan said the seven mended days were worth about 1.0 point; in this form it is 0.83.
- Vanished companies have one price source here. The panel was checked against CRSP's averages; it missed one check set beforehand, daily correlation 0.994 instead of 0.995 with the fund RSP, because of the fund's closing price.
- One history, three names at a time. No year from 2022 was read, and no other form of the rule was tried.

## What it touches

`mo_narrow_or_wide` used the same old data: its lead of the best three "over nearly every span" is not to be quoted for stocks before 2016. Other records on S&P 500 members with years before 2016 stand on the same or partly mended data (list in the skeptic's note), among them `mom_div`, up to a fifth of `multi_premium`. By how much each is off is not known.
`reruns_wave1` found no flattery, but only for years from 2016 on, when nearly all members had prices.

**Trials:** one in the line of `best_stock` (A16); 126 register rows; 60 further looks of the skeptic at the finished series, none a proposal (`skeptic_looks.csv` in the store).

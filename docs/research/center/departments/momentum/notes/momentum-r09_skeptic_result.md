# The skeptic on the result of reruns_wave3

31 December 2026. "Computed": own code on the bought prices or on the saved daily paths. "Read": the file named. "Suspected": not shown. Statistics only, nothing after 2021. My own book code repeats every daily return of path C of both five-name books (5,768 and 3,737 days) to 3e-16. I did not open the checker's note.

## Findings, worst first

**1. The 19.1% of the five names on the S&P 500 hangs on the day of the month on which the rule buys.** *Computed.* Same rule, same prices, signal and purchase moved together by 0 to 19 sessions after the month's last one:

| Bought | A year, 1999 to 2021 | 10,000 became | Sharpe ratio | t of the lead over SPY |
|---|---|---|---|---|
| last session of the month (the record) | **19.1%** | 541,000 | 0.66 | **2.79** |
| best and worst of the 19 other days | 16.7% and 4.0% | | 0.60 and 0.23 | 2.22 and -0.88 |
| money spread evenly over all 20 days | **13.4%** | **177,000** | 0.52 | **1.36** |
| SPY | 7.9% | 57,000 | 0.40 | |

- The month's end is the best of 20 days in return, Sharpe ratio and t. Its lead over the mean of the days is 5.3 points a year (1.0 to 9.5).
- From 2005 the spread form makes 11.5% against 10.5% (Sharpe ratio 0.50 against 0.55), the record's day 15.1%.
- Neighbours fall off the same way: five months back instead of six 13.2%, seven months 9.0%, twelve months 4.0%. Four names 19.5%, six 17.5%, ten 15.6%, twenty 12.3%.
- The Nasdaq-100 book does not have this fault (24.3% at the month's end, 23.7% over the days), nor have the top tenths (8.5 and 8.2; 21.2 and 20.4).
- *Read:* the settings were picked among 8 signals, 4 sizes, 2 weightings, 5 overlays, 2 rhythms and 2 bands, more than a thousand combinations, the monthly ones all at the month's end, on years to 2021 (`config/research/momentum_rotation.yaml`). A setting picked on one day of the month is flattered on that day. Whether part of it is a real month-end effect is open: *suspected*, not shown.

*Changes:* 541,000 dollars may not stand alone. *Settle:* print the spread figure in the same paragraph. It is a check of the finished rule and no proposal to trade on 20 days.

**2. "No form stands out" is true by a hair, and the hair means nothing either way.** *Computed.* 2.791 against 2.8. One name fewer of the 409 held at any time, an index member with a faulty volume (point 9), gives 2.81. 10 bp a side gives 2.58, one day later 2.64, without its best year 2.65, from February 2000 2.61, over all days of the month 1.36.
As "best of ten" alone it would not be luck: if none of the ten had a true lead, the best would reach 2.79 in 2 to 3 of 100 draws (months, or blocks of twelve months, forms drawn together). But the rule is not one of ten, it is one of the many settings its design could reach, and that number is not in the 2.8. *Settle:* "missed by a hundredth; the t of 1.36 over all days of the month is the soberer figure".

**3. "Stands" is not "was not flattered", and for three books the reader will take it so.** *Computed; read* (front matter, `falsified_if`).
- The claim "missing companies flattered it" is refuted only if the whole interval of C less C cut lies above -1.0. That holds for **two of eight**: `sector_rel_high_leaders` (-0.5 to 2.2) and `slope_rank` (-0.3 to 2.8). For the other six it is open. The page must say so.
- `sector_rel_resid_mom` misses "weaker" by 0.06 points: d -0.94 (strict -0.96), Sharpe change -0.050, compound -1.04.
- `mom_div`: d -0.9 on the word span, but **-1.5 (-2.6 to -0.5), Sharpe -0.07, from February 2017 to 2021**; that would be "flattered" by the plan's own limits. From 2005 to 2021 -1.05 (-2.2 to 0.1), Sharpe -0.049, one thousandth short of "weaker".
- `sector_rel_high_leaders`: +0.9 on the word span, -1.4 (-2.5 to -0.2), Sharpe -0.08, from January 2017 to 2021. Again "flattered" there, and the plus before is within chance.

**4. Waves 1 and 2 had seen this loss and it was watered down by later years.** *Computed* from their saved paths, cut at 2021, against the same old path:

| C less B, same days to 2021 | wave 1 or 2 | here | published there, window to 2026 |
|---|---|---|---|
| `mom_div`, from February 2017 | **-1.2 (-2.0 to -0.4)** | -1.5 | -0.4, "unchanged" |
| `sector_rel_high_leaders`, from January 2017 | **-1.4 (-2.4 to -0.4)** | -1.4 | -1.0, "open" |
| `sector_rel_resid_mom`, from February 2017 | -0.7 (-1.7 to 0.3) | -0.8 | -0.6, "open" |
| five names, Nasdaq-100, from August 2016 | -0.4 | -0.2 | +0.5 |
| `ndx_leaders`, from February 2018 | +2.3 (-1.9 to 6.8) | +1.7 | +1.6 |
| five names, S&P 500, from August 2016 | -0.7 (-6.0 to 4.8) | +1.1 (-5.5 to 8.2) | 0.0 |

No conflict: two sources of the vanished companies agree (daily correlation of the C paths 0.994 to 0.9999). In 2017 to 2021 the loss comes wholly from missing companies (C cut less B 0.0 and -0.1). The old store lacked 13 in 100 members in 2018 and 8 in 2021 (round page). So the published windows to 2026 average the loss away (*inferred* from the printed figures; no later year was opened). "Unchanged" of wave 1 may not be quoted for 2017 to 2021. The one large gap, the S&P 500 five names, is one year: 2018, 9.6 points.

**5. On the S&P 500 "ahead of the fund" mostly means "equal weights beat the fund".** *Computed*, points a year:

| | Whole span |
|---|---|
| equal weights less SPY | **+2.7 (0.3 to 5.1)**; to 2009 +5.6, since 2010 **0.0** |
| top tenth less equal weights | -1.1 (-6.6 to 4.6) |
| `mom_div`; `sector_rel_resid_mom`; `slope_rank`, less equal weights | -0.5; -0.7; -0.6, all within chance |
| `sector_rel_high_leaders`; the board on S&P 500, less equal weights | -3.6 (-7.9 to 0.8); -2.6 (-9.5 to 4.3) |

So choosing strong shares added nothing measurable to holding all members, but for the five names. From 2005 on `mom_div`, `sector_rel_resid_mom` and `sector_rel_high_leaders` trail SPY in return and Sharpe ratio, `slope_rank` in return (9.8 against 10.5%). What lead they have over the whole span was made before 2005. In the Nasdaq-100 it is the other way: equal weights **lose** 2.8 a year to QQQ (-5.8 to 0.1), because the largest companies led. There a lead over QQQ is the harder test and a lead over equal weights says little: `ndx_leaders` t 2.75 against equal weights, 1.55 against QQQ; top tenth 0.95.
*The page may say:* "in the Nasdaq-100 all three forms earned more than QQQ, 3 to 7 points a year, none beyond chance". *It may not say:* "strong shares beat the S&P 500".

**6. Both "weaker" words come from years outside the published headline.** *Computed.* Five names S&P 500: 2002 to 2004 -6.9 (-32 to 17), the headline years 2005 to July 2016 -2.5 (-10.7 to 5.5), Sharpe -0.04, which reads "stands". Nasdaq-100: April 2007 to February 2010 -10.5 (-29 to 7), headline years **-0.6** (-7.6 to 6.4), also "stands". Section 5 of the plan asks for this in the same sentence. The yearly d swings from -35 to +19 points; five names make more than the whole gap in both books, five others give it back. The sample cannot size this drop.

**7. `ndx_leaders`: "other prices" is the wrong cause for C cut less B, +1.1.** *Computed.* Endings: no holding ended in the old path on the word span, so the -30% was never booked. Prices agree. The delisted set of the old path begins on 3 January 2011 and the rule needs two years of history: 13 companies could not be ranked before 2013, on the bought prices they could. These names (15 with a later start) make 1.15 of an arithmetic gap of 1.35. So this too is missing data, and C less C cut (+0.2) is not the whole of it. *Settle:* one sentence. With it: "higher" is within chance (-1.9 to 4.6), and in the headline years it is +0.5.

**8. `multi_premium`: a fifth is the cap, not the share.** *Computed* from its saved shares, 2009 to 2018: `mom_div` was 8% of the book, at most 11%. d on those days -0.7 (-1.8 to 0.5), times the real share **-0.05 points a year** (-0.13 to 0.03); a flat fifth would say -0.14. Both are small beside 6.6% a year; `config/passed.yaml` already says "about 8%, without it the figures are the same". Also stated there: "built to 2016 on a list that lacks vanished companies"; it was so to 2021 (point 4). *Settle:* give the 8%, call the fifth the upper bound, change the year. Nothing touches P1 to P6.

**9. Limits of the bought prices.** *Computed.* Twelve members have a traded value under 1 million dollars a day for long stretches (4,684 member days, 1998 to 2009), which cannot be right for index members; the one the five names held is Dynegy, whose price is plausible. The rotation books do not use volume. Rules with a size floor (`mom_div`, both sector rules) shut these lines out; *suspected* to be small, not measured.

## The five names: why so much more than the best three?

On the same prices, June 2001 to 2021 (SPY 8.7%), my versions:

| Step | A year | 1999 to 2021 |
|---|---|---|
| three names, half a year, equal weights (`best_stock` rule; the record says 8.8 and 11.4; *suspected* cause: it leaves takeover money idle, mine does not) | 10.0% | 11.7% |
| five names, newest month skipped, renewed monthly, equal weights | 12.5% | 14.5%, t 1.51 |
| the same by inverse volatility = the rule | 16.6% | 19.1%, t 2.79 |

Inverse volatility adds 3.1 points (0.1 to 6.2). The day of the month alone is worth more than any step. No error explains the gap.

**What carries it.** 69 in 100 of the whole lead lies in 1999 to 2004 (log lead 1.55 of 2.25). Without the best one, two, three years 16.7, 16.1, 14.4% (fund 7.5, 8.4, 8.2); without the best ten months of 275 11.0 against 8.0%. The best ten names of 409 never bought, the next in line instead: 12.6%, t 1.3; best twenty 10.8%. From 2010 and from every first year 2012 to 2017 its Sharpe ratio is below SPY's, its return above.
**Market or choice.** Beta 0.88, alpha 12.7% a year (t 3.2); from 2005 6.0% (t 1.9); from July 2010 7.6% (t 1.9). Against SPY, equal weights and top tenth together 10.6% (t 3.7). The lead is not market risk and not plain momentum. Five names drawn each month from the strongest twenty made 10.2% (5 to 95 in 100: 6.1 to 15.0); 1 of 200 draws reached 19.1%.

## Attacks that failed

- **Trades by hand.** Nine of the largest gains and losses from the raw file, price as traded, splits, dividends, member on the signal day: all right, among them a 4-for-1 split on the last day of December 1999 and gains of 63 to 94% in a month without a day that came back.
- **False jumps.** 15 held days beyond 25%, none came back the next day. Together 0.28 of a sum of 5.09.
- **Takeover targets.** They do take over half of the book in 19 months of 275 (up to 85%), 18 of them within nine months of the last price. They earned 0.05 of 5.09: idle money, not the source.
- **Endings.** 14 while held, 13 paid, one unknown; booked between -12.3 and +2.1%. The strict table changes nothing.
- **Cost.** 10 bp 18.2%, 15 bp 17.3%, 20 bp in all years 16.4%; 20 bp before 2003 only 18.6%.
- **One day later:** 17.6%; three days 15.3%; ten days 12.0%. A slow fade, no look-ahead (the same-day fill is worse, 18.1%).
- **Half of the members,** 40 random halves: median 13.7%, ahead of SPY in 97 of 100.
- **Words.** All ten d, Sharpe changes, words, t and whole-span figures repeat; intervals within 0.2 points; drawing years instead of months changes no word.
- **Order of steps.** Code and plan equal the released commit; 134 register rows, cap 170; no name in `result.json`. *Read.*

## The Nasdaq-100 five names, beside the word

*Computed.* On the word span ahead in return (14.7 against 12.0%), Sharpe ratio 0.585 against 0.598: difference -0.01 (-0.46 to 0.39). "Lost the lead" is the letter of the plan, not "worse than QQQ". Whole span 24.0 against 17.2%, 0.81 against 0.80; beta 1.0, alpha 7.4% (t 1.8). The Sharpe lead hangs on 2020 alone: without that year 0.72 against 0.75, to the end of 2019 0.70 against 0.71. Without its best five names 16.2%, below QQQ. Largest loss 60% (QQQ 53).

## What the owner will misread

- **541,000 dollars.** Say beside it: 177,000 when the purchases are spread over the month; five names; a loss of 58% on the way; settings chosen with the years to 2021 in view.
- **"Weaker".** Neither book was shown to be worse than before; the word comes three times in ten with nothing lost.
- **"Stands".** Of the six books that "stand" two are cleared of the missing companies (`sector_rel_high_leaders`, `slope_rank`), four are undecided.
- **His paper books** run on these two rules. The word does not say stop, and the 19.1 and 24.0% are no forecast.

## Looks

458 lines in `skeptic_looks.csv` in the store, among them 80 paths for the days of the month, 40 random halves and 400 random books (each group one line). All are checks of finished rules, none a proposal.

## Verdict

**stands with these limits:** every figure and every word is right by the frozen plan; points 1, 3, 4, 5, 7 and 8 must be in the text.

For the owner:
1. With the vanished companies included, the five strongest S&P 500 shares still turned 10,000 dollars into 541,000 from 1999 to 2021 (fund 57,000), but only when bought on the last day of the month; spread over all days it was 177,000, and a good part of the lead was made before 2005.
2. In the Nasdaq-100 the five strongest made 243,000 against 105,000 in the fund from 2007 to 2021, with swings to match: per unit of risk it was level.
3. The broad strength books on the S&P 500 did no better than simply holding all members in equal parts.

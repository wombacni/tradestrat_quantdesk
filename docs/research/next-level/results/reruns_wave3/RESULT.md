# Reruns on better data, wave 3: what the momentum records were worth with the companies that vanished

31 December 2026. Plan: [`reruns_wave3.md`](../../prereg/reruns_wave3.md), frozen before the run (6e2c9e7a); code released by the head (61688a71), run once. Reruns of known rules on better data (protocol A16), no new test. Numbers: `result.json`. Nothing after 2021 was read.

## The answer

**Both paper books earned less on the full data, and still more than their funds. How much less, the sample cannot say.** The drop is 3 to 4 points a year in the years before the summer of 2016, within chance for both.

| Bought prices, all companies, to 2021 | A year | 10,000 became | Largest loss | The fund |
|---|---|---|---|---|
| **Five strongest of the S&P 500**, from February 1999, bought on the month's last day | 19.1% | 541,000 | -58% | SPY 7.9%; 57,000; -55% |
| **the same, purchases spread evenly over all 20 days** | **13.4%** | **177,000** | -61% | |
| **Five strongest of the Nasdaq-100**, from March 2007 | 24.0% | 243,000 | -60% | QQQ 17.2%; 105,000; -53% |

- **The 541,000 may not be quoted alone.** The month's last day is the best of 20 possible days for this rule; the others bring 4.0 to 16.7% a year. The settings had been chosen on that day. The Nasdaq-100 book does not have this fault (23.7% over all days).
- **Two books lost their lead over the fund in the years judged:** the five of the Nasdaq-100 (Sharpe ratio 0.59 against 0.60 for QQQ, return still higher) and the broad `mom_div` (level with SPY in money).
- **Choosing strong shares in the S&P 500 did no better than holding all members in equal parts,** but for the five names. No form stands out by the plan's bar.

## Each strategy: old data, full data, fund

Years judged: those the old programs ran on and no earlier rerun had asked. 10,000 dollars, after costs.

| Strategy | Years | Old data: a year; became; largest loss | **Full data** | Fund, same days |
|---|---|---|---|---|
| Five names, S&P 500 (paper book) | Feb 2002 to Jul 2016 | 19.6%; 134,000; -67% | **16.1%; 86,000; -58%** | 6.7%; 25,000; -55% |
| Five names, Nasdaq-100 (paper book) | Apr 2007 to Jul 2016 | 19.1%; 51,000; -52% | **14.7%; 36,000; -60%** | 12.0%; 29,000; -53% |
| `mom_div`, 30 to 100 names | 2005 to Jan 2017 | 8.4%; 26,600; -54% | **7.5%; 24,000; -56%** | 7.5%; 24,000; -55% |
| `ndx_leaders`, ten of the Nasdaq-100 | Mar 2007 to Jan 2018 | 17.2%; 56,000; -53% | **18.7%; 65,000; -48%** | 14.3%; 43,000; -53% |
| the same on the S&P 500 | Feb 2002 to 2021 | 6.8%; 37,000; -66% | **7.0%; 38,000; -58%** | 9.6%; 62,000; -55% |
| `sector_rel_resid_mom` | Mar 2001 to Jan 2017 | 9.1%; 40,000; -53% | **8.1%; 34,000; -53%** | 5.9%; 25,000; -55% |
| `sector_rel_high_leaders` | Mar 2001 to Jan 2017 | 5.5%; 23,000; -43% | **6.5%; 27,000; -37%** | 5.9%; 25,000; -55% |
| `slope_rank`, weekly, with index filter | 2002 to 2018 | 8.7%; 41,000; -21% | **9.7%; 48,000; -23%** | 6.7%; 30,000; -55% |
| *Plain:* all members equally, S&P 500 | Feb 2002 to Jul 2016 | 10.7%; 44,000; -59% | **9.5%; 37,000; -61%** | 6.7%; 25,000; -55% |
| *Plain:* top tenth by 12 months, S&P 500 | the same | 8.8%; 34,000; -58% | **7.4%; 28,000; -59%** | the same |
| *Plain:* all members equally, Nasdaq-100 | Apr 2007 to Jul 2016 | 11.9%; 29,000; -58% | **9.9%; 24,000; -59%** | 12.0%; 29,000; -53% |
| *Plain:* top tenth by 12 months, Nasdaq-100 | the same | 17.4%; 44,000; -56% | **15.9%; 40,000; -56%** | the same |

## First question: was the record flattered?

d = points a year, full data less old, with its 95% range; s = change of the Sharpe ratio. "Seen" = chance in 100 to have given a worse word had 4 points been lost. **"Weaker" is a weak word: it comes in about 3 of 10 readings even where nothing was lost.** The strict table of endings gives the same word everywhere.

- **Five names, S&P 500: weaker.** d -3.3 (-11.7 to 4.8), s -0.09; in the published headline years from 2005 -2.5 (-10.7 to 5.6), which alone would read "stands"; seen 76.
- **Five names, Nasdaq-100: weaker, and the lead over QQQ per unit of risk is gone.** d -3.7 (-11.1 to 3.6), s -0.13; in the headline years from March 2010 only -0.6 (-7.5 to 6.6), also "stands"; seen 79. The loss lies in 2007 to 2010.
- **`mom_div`: stands, and its lead over SPY is gone.** d -0.9 (-2.5 to 0.7), s -0.04; seen 100.
- **`ndx_leaders`: stands, higher.** d +1.3 (-1.9 to 4.6), s +0.05; headline years from 2013 +0.5 (-2.4 to 3.4); seen 96.
- **The same on the S&P 500: stands.** d 0.0 (-2.3 to 2.3); seen 99. It trails SPY on old and full data.
- **`sector_rel_resid_mom`: stands, by a hair.** d -0.94 (-2.0 to 0.1), s -0.05; headline years from 2013 +0.2 (-0.8 to 1.2); seen 100.
- **`sector_rel_high_leaders`: stands.** d +0.9 (-0.6 to 2.5); headline years +0.3 (-0.8 to 1.4); seen 100.
- **`slope_rank`: stands.** d +1.0 (-0.6 to 2.6); seen 100.
- **The plain books:** equal weights **flattered** in both indices, -1.1 (-2.0 to -0.2) and -1.9 (-3.4 to -0.4); the top tenths **weaker**, -1.1 (-3.1 to 0.9) and -1.1 (-5.3 to 3.1).

**"Stands" is not "was not flattered".** By the plan the claim that missing companies flattered a record is refuted only if the whole range of the missing companies' own effect lies above -1.0. That holds for two books, `sector_rel_high_leaders` (-0.5 to 2.2) and `slope_rank` (-0.3 to 2.8). For the other six it stays open.

**The cause.** Where the word is "weaker", the missing companies take nearly all of it (-3.2 of -3.3 and -3.1 of -3.7 points); everything else (source, member lists, endings) 0.1 and 0.6. The +1.1 points of source at `ndx_leaders` are missing data too: 13 companies whose old prices begin in 2011 could not be ranked before 2013 (skeptic).

**After the years judged.** From 2017 to 2021 two books lost more, beyond chance: `mom_div` -1.5 (-2.6 to -0.5) and `sector_rel_high_leaders` -1.4 (-2.5 to -0.2). Waves 1 and 2 show the same when cut at 2021 (-1.2 and -1.4). Their "unchanged" and "open" are averages to 2026, when hardly any price was missing. They may not be quoted for the years to 2021.

## Second question: is anything left of "strong shares beat the index"?

Whole time on the bought prices. S&P 500 forms from February 1999 (the board from February 2000), Nasdaq-100 forms from March 2007, all to 2021.

| Form | A year; became | Largest loss | Fund: a year; became | Against the fund | Against all members equally | t of the lead |
|---|---|---|---|---|---|---|
| Five names, S&P 500 | 19.1%; 541,000 | -58% | 7.9%; 57,000 | ahead | ahead | **2.79** |
| `slope_rank` | 10.9%; 106,000 | -23% | the same | ahead | ahead | 1.00 |
| `sector_rel_resid_mom` | 9.9%; 87,000 | -53% | the same | ahead | behind | 1.42 |
| `mom_div` | 9.7%; 83,000 | -56% | the same | ahead | behind | 0.80 |
| Top tenth, S&P 500 | 8.5%; 65,000 | -59% | the same | ahead in one of two | behind | 0.23 |
| `sector_rel_high_leaders` | 7.6%; 54,000 | -37% | the same | ahead in one of two | behind | -0.14 |
| Board on the S&P 500 | 7.5%; 49,000 | -58% | 7.7%; 51,000 | behind | behind | -0.06 |
| Five names, Nasdaq-100 | 24.0%; 243,000 | -60% | 17.2%; 105,000 | ahead | ahead | 1.42 |
| `ndx_leaders` | 20.5%; 159,000 | -48% | the same | ahead | ahead | 1.55 |
| Top tenth, Nasdaq-100 | 21.0%; 169,000 | -56% | the same | ahead in one of two | ahead | 0.95 |
| *All members equally, S&P 500; Nasdaq-100* | 10.5%; 98,000 and 13.7%; 67,000 | -61%; -59% | | | | 1.53; -2.27 |

**No form stands out.** The bar was five conditions, among them t 2.8 for ten forms seen. The five names of the S&P 500 are the best of ten. They met the other four conditions and missed the t by a hundredth (2.79).
- **The hair means nothing either way.** The t rests on monthly log returns with twelve lags, as frozen; with simple returns it is 3.10. The plan had not said which. At 10 bp a side it is 2.58. **Over all days of the month it is 1.36, and that is the soberer figure.**
- **The gap to the best three** (`best_stock_d1`, the index's money on the same prices) is no error. Skipping the newest month, monthly renewal and five names bring 2.5 points a year, the weighting by calm 4, the month's last day more than either. Nine trades checked against the raw file were right; takeover targets, which at times filled half of the book, brought next to nothing.
- **69 in 100 of the lead dates from 1999 to 2004.** Without the ten best of 409 names it is 12.6% a year. From every first year 2012 to 2017 its Sharpe ratio is below SPY's.
- **On the S&P 500 "ahead of the fund" mostly means "equal weights beat the fund":** +2.7 points a year for holding all members, all of it before 2010. The broad strength books add nothing to that: -0.5 to -3.6, within chance.
- **In the Nasdaq-100 it is the other way:** equal weights lost to QQQ. All three strength forms earned 3 to 7 points a year more than QQQ, none beyond chance.
- "No form stands out" is not "nothing is left": the plan had said beforehand that a true lead of 4 points passes the bar in 5 to 15 of 100 cases for the narrow books.

## Checks

- **Old paths first:** they repeat the records to within 0.04 points a year (round page, section 8).
- **Second person, own code from the plan's text, blind** ([note](../../../center/departments/momentum/notes/momentum-r09_recheck.md)): both paper books, `mom_div`, both top tenths, both equal weights. Same words, d alike to 0.01, daily correlation 0.9999 or more; every gap traced (day of the cost, day count of the T-bill, a fault of his own).
- **Skeptic, result** ([note](../../../center/departments/momentum/notes/momentum-r09_skeptic_result.md)): stands with limits; the points above come from him. All words and t repeated for all books. The lead repeated the 20 days with own lines: 13.4%, 177,000, t 1.36.
- **Skeptic, plan** ([note](../../../center/departments/momentum/notes/momentum-r09_skeptic_plan.md)): six points repaired before the freeze.

## Limits

- Not blind: every setting was chosen on parts of these years. The five-name rules come from a design of more than a thousand combinations; "best of ten" does not count them.
- For the five names the sample is too small: single years swing d from -35 to +19 points.
- d holds more than missing companies: member lists, sector labels (old and new agree on 97 of 100 days), endings.
- One vendor for the vanished companies. Twelve index members have too low a traded value for long stretches; rules with a size floor leave them out. Not measured, believed small.
- 5 bp a side is too kind before 2001. The five names of the S&P 500 make 18.2% at 10 bp.
- Sectors are today's. Nasdaq-100 members before February 2007 are not verified and not used.

## What it touches

- **Paper books: nothing is changed.** The figures are past data and no forecast.
- **`multi_premium` (Passed):** `mom_div` was about 8% of it in 2009 to 2018, at most 11%, not the fifth that is its cap. d in those years -0.7 points (-1.8 to 0.5), times 8%: **-0.05 points a year;** at the cap -0.14. No condition is touched. Arithmetic, no rerun.
- `reruns_wave1` and `reruns_wave2` hold for their own windows only.
- On the same old prices and not asked: `tech_momentum`, `ath_trend`, `trend_factor`, `turnover_continuation`, `same_month_stocks`.

**Trials:** one in the line of each of the seven parents (A16); 134 register rows; about 460 looks of the skeptic and the lead at the finished series, none a proposal (`skeptic_looks.csv` in the store).

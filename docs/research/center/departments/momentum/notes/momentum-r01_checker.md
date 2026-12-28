# momentum-r01, independent check of `mo_narrow_or_wide`

Checker. Code: `scripts/research/center/momentum/recheck_mo_narrow_or_wide.py`. 2,000 books, own random numbers, data to 31 December 2021.

## First table (own figures, saved before the quant's notes, tables and code were opened)

Saved 2026-12-28 20:56 local time. Each cell: before / after trading costs once.

| Figure, three names | Stocks 2001-21 | Stocks 2001-15 | Stocks 2016-21 | Industries 1927-2021 | Industries 1963-2021 | Countries 1987-2021 |
| --- | --- | --- | --- | --- | --- | --- |
| Growth cost of median three vs slice, points a year | 0.55 / 0.57 | 0.46 / 0.47 | 0.86 / 0.87 | 0.38 / 0.59 | 0.28 / 0.50 | 0.24 / 0.42 |
| Books behind slice after 1 y, % | 53.27 / 53.35 | 52.74 / 52.82 | 54.65 / 54.72 | 52.03 / 53.01 | 51.62 / 52.64 | 51.00 / 52.26 |
| Unlucky tenth after 1 y, % vs slice | -11.76 / -11.78 | -11.99 / -12.00 | -11.50 / -11.52 | -10.14 / -10.37 | -9.77 / -10.00 | -7.77 / -7.97 |
| Lucky tenth after 1 y, % vs slice | 12.64 / 12.63 | 12.93 / 12.92 | 12.18 / 12.17 | 10.63 / 10.49 | 10.27 / 10.13 | 7.82 / 7.71 |
| Books behind slice after 10 y, % | 56.37 / 56.59 | 55.42 / 55.66 | - / - | 54.74 / 57.65 | 54.15 / 57.06 | 52.68 / 56.13 |
| Unlucky tenth after 10 y, % vs slice | -35.77 / -35.90 | -35.79 / -35.92 | - / - | -30.36 / -31.91 | -30.47 / -32.04 | -23.78 / -25.27 |
| Lucky tenth after 10 y, % vs slice | 42.70 / 42.49 | 41.14 / 40.92 | - / - | 34.79 / 32.70 | 36.27 / 34.17 | 26.80 / 25.12 |
| Real three, compound % a year | 15.36 / 15.14 | 12.13 / 11.91 | 22.43 / 22.20 | 17.70 / 16.80 | 18.60 / 17.68 | 12.51 / 11.71 |
| Slice, compound % | 11.46 / 11.27 | 9.75 / 9.57 | 15.79 / 15.58 | 15.02 / 14.49 | 15.12 / 14.59 | 11.21 / 10.67 |
| Index, compound % | 8.72 / 8.72 | 5.39 / 5.39 | 17.26 / 17.26 | 10.21 / 10.21 | 10.82 / 10.82 | 7.72 / 7.72 |
| Median random three, compound % | 10.91 / 10.70 | 9.30 / 9.09 | 14.93 / 14.71 | 14.64 / 13.90 | 14.84 / 14.09 | 10.97 / 10.25 |
| 10,000 became, real | 189,398 / 182,105 | 53,077 / 51,630 | 33,678 / 33,294 | 48,892,169,948 / 23,652,351,588 | 215,438,361 / 137,132,056 | 619,274 / 481,849 |
| 10,000 became, slice | 93,285 / 90,026 | 38,855 / 37,897 | 24,096 / 23,843 | 5,519,138,361 / 3,583,313,281 | 37,738,860 / 28,885,170 | 412,208 / 347,469 |
| 10,000 became, index | 55,886 / 55,886 | 21,493 / 21,493 | 26,002 / 26,002 | 97,693,667 / 97,693,667 | 4,074,594 / 4,074,594 | 134,945 / 134,945 |
| Largest loss real, month ends, % | -67.50 / -67.64 | -67.50 / -67.64 | -26.65 / -26.72 | -72.68 / -73.42 | -65.15 / -65.42 | -68.01 / -68.25 |
| Largest loss slice, month ends, % | -54.77 / -54.86 | -54.77 / -54.86 | -19.79 / -19.81 | -77.13 / -77.36 | -48.75 / -48.94 | -64.87 / -65.14 |
| Largest loss index, month ends, % | -50.78 / -50.78 | -50.78 / -50.78 | -19.45 / -19.45 | -83.65 / -83.65 | -50.31 / -50.31 | -57.66 / -57.66 |
| Largest loss real, daily, % | -70.77 / -70.94 | -70.77 / -70.94 | -36.63 / -36.85 | - / - | - / - | - / - |
| Largest loss slice, daily, % | -58.55 / -58.64 | -58.55 / -58.64 | -34.83 / -34.84 | - / - | - / - | - / - |
| Largest loss index, daily, % | -55.19 / -55.19 | -55.19 / -55.19 | -33.72 / -33.72 | - / - | - / - | - / - |
| Largest loss median random three, month ends, % | -57.15 / -57.27 | -57.15 / -57.27 | -23.38 / -23.44 | -78.05 / -78.40 | -51.67 / -52.11 | -64.77 / -65.11 |
| Sharpe real three (monthly, no T-bill) | 0.688 / 0.681 | 0.566 / 0.559 | 0.978 / 0.970 | 0.787 / 0.756 | 0.868 / 0.835 | 0.673 / 0.639 |
| Lead over slice, points a year (t) | 5.23 (1.80) / 5.22 (1.79) | 3.99 (1.12) / 3.97 (1.12) | 7.26 (1.57) / 7.25 (1.57) | 3.41 (3.05) / 3.09 (2.75) | 4.09 (2.82) / 3.76 (2.58) | 1.87 (1.33) / 1.63 (1.16) |
| Lead over index, points a year (t) | 8.18 (1.87) / 7.98 (1.82) | 8.64 (1.50) / 8.45 (1.47) | 6.12 (1.12) / 5.92 (1.09) | 8.02 (4.87) / 7.24 (4.38) | 8.27 (3.88) / 7.49 (3.50) | 5.28 (2.03) / 4.55 (1.74) |
| k | 1.33 / 1.33 | 1.28 / 1.28 | 1.49 / 1.49 | 1.32 / 1.32 | 1.39 / 1.39 | 1.19 / 1.19 |
| Score | 1.74 / 1.74 | 1.18 / 1.18 | 1.14 / 1.14 | 2.95 / 2.82 | 2.60 / 2.49 | 1.35 / 1.30 |
| Percentile of real three, mean return | 98.5 / 98.5 | 93.4 / 93.4 | 94.0 / 94.0 | 100.0 / 100.0 | 100.0 / 100.0 | 95.2 / 94.2 |
| Percentile of real three, growth | 95.8 / 95.8 | 84.6 / 84.5 | 91.4 / 91.4 | 100.0 / 100.0 | 99.9 / 99.8 | 88.3 / 86.9 |

Joined score (sum over root 3; stocks 2001-21, industries 1927-2021, countries): 3.49 before, 3.38 after costs; plain mean 2.01 / 1.95.
Arithmetic of the cost, points a year: stocks one start 1.13 (to 2015 1.16, 2016 on 1.05); industries 0.36; countries 0.21.
Simulated cost of one start (median over draws and starts): 1.23 / 1.25 points.
Seven `false_days`: all seven are real falls in the raw closes that no holder had (ratios -0.4917, -0.3745, -0.5131, -0.4927, -0.1252, -0.3534, -0.5691); the delisted set has no split row for any of them. Raw closes checked: COG January 2012, CERN, MRO, VAR, TGNA, ARNC against `us_stocks_delisted/clean/prices.parquet`; NVDA, AAPL, XOM, MSFT against `daily/`: equal.

### Choices where the plan was silent

1. Slice size: a tenth (a third) of the rankable names, rounded half up.
2. Monthly series of the stock books: values at calendar month ends, base end of May 2001 (the sixth part fills on the first June session); 2016-21 base end of December 2015.
3. Largest loss: month ends and daily both shown.
4. A stock without a price on the fill day is filled at its last real close and bears the loss after it. A known payment (`paid`) beats the table; match of ticker and end date within 10 calendar days.
5. Watch time "months 12 to 2": a return in each of the eleven ranked months.
6. Mean return of the score: 12 times the mean monthly return. k from monthly active returns.
7. Arithmetic: variance with n-1 per holding time, averaged over the full holding times of all six starts, times two.


## Comparison with the quant (opened after the first table was saved; written 2026-12-28 21:01)

**Agrees.** The first table is unchanged; no mistake of mine was found. After costs once unless said.

| Figure | Checker (first table) | Quant | Difference | Cause |
|---|---|---|---|---|
| Stocks six parts 2001-21, compound %: real / slice / SPY | 15.14 / 11.27 / 8.72 | 15.13 / 11.26 / 8.69 | 0.01 / 0.01 / 0.03 | valuation day |
| Stocks 2001-15 | 11.91 / 9.57 / 5.39 | 11.62 / 9.41 / 5.24 | 0.29 / 0.16 / 0.15 | period ends 4 January 2016 for him |
| Stocks 2016-21 | 22.20 / 15.58 / 17.26 | 22.92 / 15.97 / 17.54 | -0.72 / -0.39 / -0.28 | period begins 4 January 2016 for him |
| Stocks largest loss, daily %: real / slice / SPY | -70.94 / -58.64 / -55.19 | -70.96 / -58.64 / -55.19 | 0.02 / 0 / 0 | |
| Industries, compound %: real / slice / market | 16.80 / 14.49 / 10.21 | 16.80 / 14.49 / 10.21 | 0.00 | |
| Countries, compound %: real / slice / region | 11.71 / 10.67 / 7.72 | 11.71 / 10.67 / 7.72 | 0.00 | |
| Largest loss industries, countries (real) | -73.42, -68.25 | -73.45, -68.27 | 0.03, 0.02 | cost of the first purchase |
| Lead over slice (t): stocks, industries, countries | 5.22 (1.79), 3.09 (2.75), 1.63 (1.16) | 5.21 (1.79), 3.09 (2.75), 1.64 (1.16) | 0.01 | |
| Lead over index (t) | 7.98 (1.82), 7.24 (4.38), 4.55 (1.74) | 8.03 (1.82), 7.24 (4.38), 4.55 (1.75) | 0.05 stocks | valuation day |
| Cost before costs, points: stocks, industries, countries | 0.55, 0.38, 0.24 | 0.61, 0.37, 0.23 | -0.06, 0.01, 0.01 | random numbers; he counts log growth |
| Cost one start, stocks; formula | 1.23; 1.13 | 1.19; 1.13 | 0.04; 0 | random numbers, log growth |
| Unlucky tenth 10 years, before costs, % | -35.8, -30.4, -23.8 | -36.0, -30.6, -24.2 | 0.2 to 0.4 | random numbers |
| Behind after 10 years, before costs, % | 56.4, 54.7, 52.7 | 57.7, 55.6, 54.1 | -1.3, -0.9, -1.4 | random numbers |
| Score: stocks, industries, countries; joined | 1.74, 2.82, 1.30; 3.38 | 1.75, 2.75, 1.30; 3.34 | within 0.07 | random numbers (2,000 books) |

**Monthly series, real three and slice, his code against mine.** On the same days (his: first session of the next month): stocks correlation 1.000000, largest monthly gap 0.0000, Sharpe above T-bills 0.6188 / 0.6188 (real), 0.5976 / 0.5976 (slice); industries 0.99996 and 0.99999; countries 0.99996 and 0.99998, Sharpe within 0.0001. On calendar month ends the stock series correlate only 0.94 / 0.93 (one session apart) with Sharpe 0.633 / 0.634 (SPY 0.560) against 0.619 / 0.598 (0.518).

**Random books.** With his seed, 5,000 books and his days, my engine gives his cost, chances, tenths and money table to every digit (stocks, industries; countries after putting the columns in the order of the settings). The remaining difference is the industries and countries score (2.751 against 2.748, 1.294 against 1.298): he leaves the cost of the first purchase out of a period, I charge it (10,000 end 0.1% higher for him).

**How far chance among books goes (6 seeds, 5,000 books):** cost of six-part stock threes, log growth, 0.45 to 0.61 (mean 0.54); industries 0.34 to 0.38; countries 0.20 to 0.27. The reading "below 0.5 points" for three stock names in six parts is therefore not settled by the books: one seed of six falls below. Score of each place varies by 0.02 to 0.03.

### Findings

1. In the quant's notes, section 3, chances, tenths and the largest-loss comparison stand under "All after costs once", but chances and tenths are **before** costs (`chance` table, columns "behind, before costs", "unlucky tenth"). After costs: unlucky tenth after 10 years industries -32 (not -31), countries -26 (not -24); behind after 10 years industries 58% (not 56), countries 57% (not 54).
2. His periods start and end on fill days, so "2016 to 2021" begins 4 January 2016 and "2001 to 2015" includes it. SPY 17.5 against 17.3 by calendar years. No verdict changes.
3. Unclear in the plan: "growth a year" (compound per cent or log); the day a monthly value is taken; before or after costs for chances and tenths; whether the first purchase is charged in a period; month-end or daily largest loss; rounding of the slice.
4. `false_days`: confirmed. A zero return on a spin-off day (MRO, VAR, TGNA, ARNC) is an approximation of what the holder got, not the figure.

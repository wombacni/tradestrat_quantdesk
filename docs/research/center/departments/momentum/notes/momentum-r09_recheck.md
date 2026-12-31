# momentum-r09: the checker's recomputation of reruns_wave3

31 December 2026. Own code `scripts/research/center/momentum/recheck_reruns_wave3.py`, written from the plan, the panel specification and the parents' rule texts. Nothing of the desk's strategy or engine code is imported. Of path B only the columns `net` and `rf` of the daily files were read.

## 1. My figures, written before `result.json`, the program or its daily files were opened

Path C, `sharadar_reason_v1`, 5 bp a side. Return a year / 10,000 became / Sharpe above bills / largest loss.

**Word span, and d = C less B (points a year, 95% interval), s = change of Sharpe**

| Book | C | fund, same days | B | d [95%] | s | word |
|---|---|---|---|---|---|---|
| mom_rot_sp500 | 16.06 / 86,418 / 0.610 / -58.5 | 6.67 / 25,481 / 0.363 / -55.2 | 19.64 / 134,105 / 0.700 / -67.4 | -3.35 [-11.74, 4.79] | -0.090 | weaker |
| mom_rot_ndx100 | 14.67 / 35,834 / 0.586 / -60.3 | 12.02 / 28,819 / 0.599 / -53.4 | 19.13 / 51,158 / 0.719 / -52.3 | -3.67 [-11.13, 3.66] | -0.133 | weaker |
| mom_div | 7.50 / 23,942 / 0.391 / -56.1 | 7.53 / 24,034 / 0.409 / -55.2 | 8.44 / 26,605 / 0.433 / -54.4 | -0.86 [-2.47, 0.70] | -0.042 | stands |
| top tenth S&P 500 | 7.40 / 28,110 / 0.372 / -58.6 | as row 1 | 8.84 / 34,104 / 0.440 / -57.6 | -1.09 [-3.08, 0.92] | -0.069 | weaker |
| top tenth Nasdaq-100 | 15.89 / 39,569 / 0.658 / -56.2 | as row 2 | 17.35 / 44,475 / 0.714 / -56.2 | -1.09 [-5.24, 3.07] | -0.056 | weaker |
| equal S&P 500 | 9.45 / 36,983 / 0.466 / -60.9 | as row 1 | 10.72 / 43,717 / 0.522 / -58.9 | -1.11 [-2.00, -0.22] | -0.056 | flattered |
| equal Nasdaq-100 | 9.86 / 24,040 / 0.491 / -58.8 | as row 2 | 11.93 / 28,607 / 0.565 / -58.1 | -1.94 [-3.43, -0.44] | -0.074 | flattered |

The strict table gives the same words. Headline years: mom_rot_sp500 d -2.46 [-10.71, 5.58], s -0.040; mom_rot_ndx100 d -0.60 [-7.55, 6.61], s -0.048.
B leads its fund in return and Sharpe and C does not: mom_rot_ndx100 and mom_div (the first sentence must say so).

**Whole span** (S&P 500 from 2 Feb 1999, Nasdaq-100 from 2 Mar 2007, to 2021)

| Book | C | fund | t of monthly log lead | against fund and equal weights | stands out |
|---|---|---|---|---|---|
| mom_rot_sp500 | 19.06 / 541,960 / 0.664 / -58.5 | 7.88 / 56,804 / 0.403 / -55.2 | 2.79 | ahead | no (t below 2.8) |
| mom_rot_ndx100 | 24.00 / 242,839 / 0.812 / -60.3 | 17.16 / 104,760 / 0.798 / -53.4 | 1.42 | ahead | no |
| mom_div | 9.69 / 83,131 / 0.457 / -56.1 | 7.88 / 56,804 / 0.403 / -55.2 | 0.80 | ahead in one of two | no |
| top tenth S&P 500 | 8.53 / 65,179 / 0.393 / -58.6 | as above | 0.23 | behind | no |
| top tenth Nasdaq-100 | 20.99 / 168,683 / 0.789 / -56.2 | as above | 0.95 | ahead in one of two | no |
| equal S&P 500 | 10.49 / 98,066 / 0.503 / -60.9 | as above | 1.53 | | |
| equal Nasdaq-100 | 13.74 / 67,457 / 0.651 / -58.8 | as above | -2.27 | | |

## 2. Where the plan left something open, and what I chose

1. Trade tolerance 0.05 of the paper books: not named in the plan; not applied (full reset to target at each fill).
2. Cost booked on the first day the new weights earn.
3. T-bill: dtb3 of the day before, over 100 and 252.
4. "Mean of its six cells": mean of the six daily return series, not one netted average book.
5. A name whose last price lies before the fill: its share stays in cash.
6. Nasdaq labels matched day by day; hand list first for the labels it names.
7. "Without its best year": the calendar year with the largest log lead over that comparator, removed; "both halves": equal numbers of days.
8. Not computed (not asked): C cut, so the cause sentence of section 5 is unchecked; double cost.

## 3. Comparison (after section 1 was saved)

**Verdict: agrees.** The same on both sides: the words of the three records (weaker, weaker, stands) and of the four plain books, the leads, "lost the lead" (mom_rot_ndx100, mom_div) and "no form stands out" for the five forms computed here. The "blamed on missing companies" flag was not checked.

| Book | daily corr. | word span: mine / theirs (return a year, Sharpe) | d mine / theirs | whole span: mine / theirs |
|---|---|---|---|---|
| mom_rot_sp500 | 0.99995 | 16.06 0.610 / 16.06 0.610 | -3.35 / -3.35 | 19.06 0.664 / 19.05 0.663 |
| mom_rot_ndx100 | 0.99997 | 14.67 0.586 / 14.67 0.585 | -3.67 / -3.67 | 24.00 0.812 / 23.99 0.812 |
| mom_div | 0.99999 | 7.51 0.392 / 7.51 0.391 | -0.85 / -0.85 | 9.71 0.458 / 9.70 0.457 |
| top tenth S&P 500 | 0.99998 | 7.40 0.372 | -1.09 / -1.09 | 8.53 0.393 / 8.53 0.392 |
| top tenth Nasdaq-100 | 0.99999 | 15.89 0.658 | -1.09 / -1.09 | 20.99 0.789 / 20.98 0.788 |
| equal S&P 500 | 1.00000 | 9.45 0.466 | -1.11 / -1.11 | 10.49 0.503 / 10.49 0.502 |
| equal Nasdaq-100 | 1.00000 | 9.86 0.491 | -1.94 / -1.94 | 13.74 0.651 / 13.74 0.650 |

Intervals agree within 0.03 points (different random draws). The strict table: same words on both sides.

### Causes of the gaps (all named)

With their two conventions and the tie fix, all seven daily series are equal to about 1e-16 (scratch script, path C, headline table).

1. **Cost.** They charge it on the fill day, `(1+r)(1-c)-1`; I charged `r-c` on the next day. Up to 10 bp on two days a fill, 0.00 to 0.01 points a year. The plan says "fill at the close": theirs is the better reading.
2. **T-bill.** They use dtb3 of the day before, over 360, per calendar day; I used over 252 per session. 0.024 points a year. Theirs is right for a bill rate. The plan says only "tbill".
3. **Ties in mom_div: my fault.** I averaged float percentiles, so equal rank sums did not tie exactly and the ticker did not decide. Mended in my code (rounded to 12 places); mom_div d moved from -0.86 to -0.85. Theirs is right.

### Shared inputs, checked against their sources

- S&P 500 member flags of the panel rebuilt from `clean/sp500.parquet`: 2,998,331 member days from 31 March 1998, none different.
- Endings by my own reading of panel specification rule 6: 516 lines, all equal in both tables; 10 elective payments not implemented.
- Cleaned prices against the vendor's zip, 40 lines, 151,487 values each of closeadj, closeunadj and dollars traded: none different.
- SPY and QQQ against the vendor's fund table: 7.884 / 7.887 and 17.164 / 17.178 a year.

### What the plan does not fix (findings)

- **The t of the lead.** The plan says "t of the monthly lead". The frozen program takes the difference of monthly log returns, Newey-West 12 lags. mom_rot_sp500 passes the other four conditions and has t 2.79 against a bar of 2.8. With the difference of monthly simple returns, 12 lags, it is 3.10; log with no lag 2.27. "No form stands out" holds as the program was frozen, but by a definition the plan's words do not give. The page should say how close it was and what t was used.
- "Still ahead in both without its best year": the program tests return and Sharpe against the fund only; "both" can also mean fund and equal weights. No word changes.
- "Mean of its six cells", the cost day, the T-bill day count, and the paper books' trade tolerance of 0.05 (applied by neither side) are not in the plan.

### Not checked

Path C cut, so C less C cut and the sentence that lays a fall on the missing companies; path B itself (its daily files were taken as given); path A; double cost; the chance beside "stands"; the Sharpe interval; ndx_leaders (both), the two sector rules and slope_rank; the foreign Nasdaq-100 lines' prices against the zip beyond the sample.

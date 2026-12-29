# momentum-r03: second computation of path C of best_stock_d1 (checker)

## 1. Own figures, written 29 Dec 2026 19:30:13, before any file of the quant was opened

Program: `scripts/research/best_stock/recheck_d1.py` (own simulation, nothing of run.py or rerun_d1.py). 5 bp a side, record form. Panel meta 38930961ddc7. Daily series and picks: scratch `momentum-r03/check_d1/`.

| Span | Path | a year | 10,000 became | Sharpe above T-bills | largest loss | alpha | beta |
|---|---|---|---|---|---|---|---|
| 2001-06..2014 (2001-06-04 to 2014-12-31) | C | 3.07% | 15,061 | 0.205 | -74.77% | -0.69% | 1.153 |
| | SPY | 5.66% | 21,095 | 0.301 | -55.20% | | |
| 2001-06..2021 (2001-06-04 to 2021-12-31) | C | 8.84% | 57,031 | 0.392 | -74.77% | 1.30% | 1.154 |
| | SPY | 8.70% | 55,568 | 0.464 | -55.20% | | |
| 1999-01..2001-05 (1999-01-05 to 2001-06-01) | C | 35.85% | 20,942 | 0.750 | -42.90% | 39.73% | 1.546 |
| | SPY | 2.25% | 10,551 | -0.025 | -27.33% | | |
| 1999..2015 (1999-01-05 to 2015-12-31) | C | 7.74% | 35,453 | 0.333 | -74.77% | 5.41% | 1.209 |
| | SPY | 4.90% | 22,536 | 0.244 | -55.20% | | |
| 2015..2021 (2015-01-02 to 2021-12-31) | C | 20.96% | 37,867 | 0.799 | -37.00% | 5.14% | 1.157 |
| | SPY | 14.85% | 26,342 | 0.826 | -33.70% | | |

**Verdicts.** P2: met (Sharpe 0.392 > 0, below 1.67). **P4: missed** (alpha 1.30% above zero, but Sharpe 0.392 below SPY's 0.464). P5: met (Sharpe 0.750 against SPY -0.025, 29 months).

Picks: 843 at 281 signals 1998-07-31 to 2021-11-30, 272 names, 55 ended while held, 1 payment missing; marked days on signal or fill: 0, in a watch window: 0; picks without a row on the fill day: 0.

10 bp a side, June 2001 to 2021: 8.64%, Sharpe 0.386. Half spread: 8.64%. Depot form, June 2001 to 2014: 3.33%; 2001-2021: 9.05%.
Six starts, June 2001 to 2014: -6.65%, 2.44%, -3.46%, 10.99%, 0.69%, 4.21%.
Without the best name (left out of the ranking): 2001-06..2014 NFLX 2.35%; 2001-06..2021 NVDA 7.40%; 1999-01..2001-05 QCOM 28.13%; 1999..2015 QCOM 6.85%; 2015..2021 NVDA 14.20%.

### Choices where the plan is silent
1. Watch return: level at the month's last session over the level at the last session six months earlier, a price on both days.
2. Cost on |target less drifted holding| (a kept name trades the difference); the money of an ended line pays no sale.
3. T-bill: dtb3 of the previous session, actual days / 360. Return a year: growth to the power 252/days. Alpha, beta: daily excess returns on SPY's.
4. Spans: June 2001 starts 4 June; January 1999 starts 5 January (second session; the side read says 4 January); "1999 to 2015" includes 2015 and so overlaps "2015 to 2021".
5. Start k takes every sixth signal from July 1998; the signals of June 1998 and December 2021 are not traded (843 traded of 849 counted).
6. "Without the one name that helped most": out of the ranking, the next takes its place (the plan does not say whether the place stays money).

## 2. Comparison, written 29 Dec 2026 19:44, after the table above

**Agrees.** All 849 picks of the 283 month ends are the same, in the same order. One convention differs; with it, every return day and every cell of C (record, 10 bp, half spread, depot; all spans) equals the quant's to 1e-13.

| C, record, 5 bp | Own (text) | Quant | Gap |
|---|---|---|---|
| June 2001 to 2014: a year / Sharpe | 3.07% / 0.205 | 3.06% / 0.204 | charge below |
| June 2001 to 2021 | 8.84% / 0.392 | 8.83% / 0.392 | charge |
| January 1999 to May 2001 | 35.65% / 0.747 | 35.63% / 0.747 | charge |
| 1999 to 2015 | 7.74% / 0.333 | 7.74% / 0.333 | charge |
| 2015 to 2021 | 20.96% / 0.799 | 20.96% / 0.799 | charge |
| d against B mended | -9.93 (-17.9 to -2.3) | -9.93 (-18.1 to -2.3) | own draws; point equal to 1e-15 once aligned |
| C cut, June 2001 to 2014 | 12.89% / 0.494 | 12.99% / 0.497 | own matching, below |

Daily correlation C 0.99999999, largest daily gap 6e-05, 52 days apart; largest gap of a return a year 0.09 point, of a Sharpe ratio 0.0013. Picks (trades) equal. SPY and T-bill equal to the last bit. P2 met, **P4 missed**, P5 met, word **flattered**: same. The falsification line of the front matter (whole interval above -1.0) is not met.

My first table had the P5 span to 1 June 2001 (608 days); June belongs to no May. He is right (to 31 May, 607 days): 35.65%, 0.747, SPY 1.99%, -0.036.

### Causes
1. **A paid-out line is charged as sold** at the next renewal by the frozen code (run.book keeps its weight in `held`). The plan says 5 bp "on what is traded", and money already paid out is not traded. By the text mine is right; by "the rule unchanged, functions imported" his. 55 cases; his figures are lower by at most 0.09 point. Not an error that moves a verdict; it sits in B and A too.
2. **C cut, own matching.** My first matcher (equal returns only) lost NVDA, whose small adjusted prices carry rounding: 13.74% (2001 to 2014), 11 month ends apart. Adding a correlation of 0.98 (his matcher has the like) gives 12.89%, 754 of 756 picks alike. The two left are faults of his matcher: in October 2006 BellSouth, which the old source does not hold, is matched to AT&T's series (correlation 0.980, a merger pair) and enters C cut; in December 2011 the old series "GOOG", equal to "GOOGL" and unranked, takes GOOGL's place, so a name B ranks and picks is left out. Description only, 0.1 point; d does not use C cut.

### Unclear in the plan
- "On what is traded" against the imported code (cause 1).
- "Without its best year": his code removes the year of the largest lead over SPY (printed as such); the plan can also be read as the rule's own best year (mine). One row turns: first year 2014, C against SPY without that year, 14.8 against 15.1 (his, without 2016) or 14.1 against 12.8 (mine, without 2021). All other rows of my reading-aligned run equal his table.
- Lead t: "as in the record" means the difference of monthly log returns (his); simple returns give 0.49 instead of 0.03 (2001 to 2021). It decides nothing.
- "1999 to 2015" holds 2015, so it overlaps "2015 to 2021"; side read starts 4 January 1999, the returns on 5 January.
- C cut "matched by equal daily returns": no tolerance in the plan, and the figure hangs on it (above).

### By hand against stocks.parquet and actions
Five picks without a price in the old source (251 of 756 from December 2000, 42 of them taken over while held), seed 11:

| Name | Fill | Booked | Raw file and payment | Verdict |
|---|---|---|---|---|
| AWE (cash, while held) | May 2004 | +7.68% | +7.68% | agrees |
| ANDV (cash and shares, while held) | Sep 2018 | -3.86% | -3.86% | agrees |
| MTLQQ | Nov 2006 | -8.41% | -8.41% | agrees |
| BIGGQ | Jul 2008 | -54.28% | -54.28% | agrees |
| X | Aug 2008 | -81.18% | -81.18% | agrees |

The three picks that cost C most, June 2001 to 2014 (all real; adjusted and traded price move alike on every day, within 2 points):
- PALM, April to October 2002: -83.3%, no action on file in the window, no split or spin-off read as a fall.
- X (US Steel), June to December 2008: -84.9%, two dividends only; the traded price fell alike.
- X (US Steel), August 2008 to February 2009: -81.2%, two dividends only; the traded price fell alike.

### Limits of this check
The panel (returns, members, endings) is shared by both computations; only the eight holdings above were held against the raw files. B was read from the quant's saved series, not rebuilt; its figures repeat A (12.2%, -71.5%, 0.473). Program: `recheck_d1.py` own, extras, diff, cut.

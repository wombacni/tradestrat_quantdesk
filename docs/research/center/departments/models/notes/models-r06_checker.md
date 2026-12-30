# models-r06, gate 1, form A: independent rebuild

**Figures fixed on 30 December 2026 at 17:13:50 +01:00**, before the quant's code, note, numbers, series, config, test or log rows were opened.
Code: `scripts/research/center/models/check/r06/form_a.py`. Series and all figures: scratch `models6/checker/form_a_monthly.parquet`, `form_a.json`.
Every market read is cut at 31 December 2021 in the read call. Spot check of 5 signals, 2005-2021: raw source = clean table, monthly and daily (difference 0).

## Answer: **closed**

The first condition before costs fails with either timing; after costs 0.7 is not reached even with 0.25 left.
## Ratio (mean over swing, times root 12; a dollar on each side)

| | 2005-21 published | 2005-21 delayed | 2013-21 published | 2013-21 delayed | needed |
|---|---|---|---|---|---|
| before costs | 0.733 | **0.621** | 0.794 | **0.659** | 1.0 and 0.75 |
| after costs, K | 0.107 | -0.003 | 0.284 | 0.148 | |
| after costs, larger of K and 0.55 | -0.108 | -0.218 | 0.032 | -0.105 | 0.7 |
| after costs, 0.25 | 0.253 | 0.142 | 0.346 | 0.210 | 0.7 |

Delay with `daily_predictor` (beside): before 0.603 (2013-21 0.624); after K -0.026, max -0.243, 0.25 0.120. No "hangs on the delay": it is closed anyway.

## 2005-2021, a year: mean / swing / largest loss (compounded monthly)

| | published | delayed |
|---|---|---|
| before costs | 1.74% / 2.37% / -7.5% | 1.47% / 2.37% / -8.0% |
| after, K | 0.26% / 2.41% / -12.7% | -0.01% / 2.40% / -13.6% |
| after, max(K, 0.55) | -0.26% / 2.41% / -15.6% | -0.53% / 2.41% / -16.5% |
| after, 0.25 | 0.60% / 2.38% / -11.9% | 0.34% / 2.38% / -12.7% |

Costs a year: trading 0.42%; dollars short 1.29 on average; fee and T-bill on all of them 2.86% (times the share left). Turnover: 145 of 212 found by name, last month's return 74.0%, middle signal 6.6%. Monthly signal-months without a first day: 0.

## Signals and K by year

| year | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| signals | 70 | 84 | 103 | 113 | 131 | 135 | 141 | 149 | 156 | 162 | 170 | 170 | 174 | 175 | 175 | 174 | 174 |
| of them monthly | 30 | 37 | 45 | 48 | 60 | 62 | 66 | 69 | 75 | 78 | 83 | 84 | 86 | 87 | 87 | 86 | 86 |
| K | .45 | .57 | .48 | .29 | .31 | .33 | .33 | .31 | .32 | .30 | .29 | .29 | .32 | .32 | .32 | .32 | .27 |

## Where I had to choose a reading

1. **M and n of K: which month is not said.** Taken: December of the year before; n over the signals counting that year, both sides 20 or more. June, the year's mean and the 60-month mean move K by at most 0.01 and no ratio by more than 0.003. My M 2,396 to 2,910, n 660 to 915; the skeptic's ranges (2,443 to 2,931; 677 to 904) are not met exactly by any of these.
2. Swing is the sample deviation (n-1), times root 12. K is not capped at 1 (largest 0.57).
3. Turnover: mean of all rows of ports 1 and 10, 2005 to 2017. Class middles over the 145 found by name, so without `STreversal` and the five seasonal signals that take 74%. Empty portfolio period: monthly.
4. First day: the first date of the month in the daily file, the same for all signals.
5. Largest loss: on the compounded monthly series; the rule does not say. Summed instead of compounded: before costs -7.7% published, -8.2% delayed.
6. K's parts: size times the signal's swing over its good months, plain mean over the signals of the year; in the book a missing month is zero.
7. The `daily_predictor` delay is shown only; it does not enter "the lower figure counts".
The beside lines (B, C, long side, floor of 50, months left out, the 26) were not rebuilt: form A only was asked.

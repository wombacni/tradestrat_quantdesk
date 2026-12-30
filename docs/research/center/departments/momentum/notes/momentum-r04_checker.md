# momentum-r04, checker: gate mo_semis_close

Verdict: **agrees with gaps**. Gate closed: conditions yes, NO, yes, NO in both. All gaps are named; one is a small fault in the quant's pool.

Own figures were saved 2026-12-30 15:55, before the result file and the program were opened; nothing on the forbidden list was seen before that.
Program: `scripts/research/center/momentum/recheck_mo_semis_close.py` (two-way weighted demeaning, errors by day; reads nothing after 2021).

## Side by side (bp before costs; error and t in brackets)
| | checker (saved) | quant |
|---|---|---|
| days / cases / median order | 148 (82, 66; 37 spring) / 4101 / 21.6% | same / same / 21.6% |
| main | 9.11 (2.02, 4.50) | 9.04 (2.01, 4.49) |
| size slope | -0.13 (2.32, -0.06) | -0.10 (2.33, -0.04) |
| less matched | 11.36 (2.82, 4.04) | 11.52 (2.81, 4.09) |
| without spring: main / slope / matched | 9.38 (t 5.36) / -0.39 (-0.16) / 9.57 (4.57) | 9.37 (5.36) / -0.36 (-0.14) / 9.58 (4.58) |
| 2020 / 2021 main | 7.57 / 11.04 | 7.43 / 11.04 |
| larger less smaller orders | 3.68 (t 2.78) | 3.79 (2.88) |
| without five best days | 6.58 | 6.52 |
| 2016 to Aug 2019: main / matched | 1.01 (t 0.79) / 5.58 (4.10) | 1.00 (0.78) / 5.35 (3.92) |

Daily correlation: main 0.9996, matched 0.9990. Mean over sd of the daily figure times sqrt(74): 3.18 / 3.17 and 2.85 / 2.89.
Sum over 148 days: main 13.5% / 13.4%, matched 16.8% / 17.0%. Worst day: main -56 / -60 bp, matched -121 / -123. Same 4101 case keys.

## Gaps, each reproduced by moving my code onto the quant's choice (it then gives the quant's figures)
1. **Matched 11.35 to 11.52: a fault in `r04_gate_run.py`.** BRK-B and BF-B are S&P 500 members, but Sharadar calls them BRK.B and BF.B; the
   program finds no daily row and drops them from the pool without a word. The plan puts them in: the checker's figure is right. No condition moves.
2. Main 9.11 to 9.04, 2020 7.57 to 7.43, five best days 6.58 to 6.52: the quant takes log returns, I took simple ones. Plan silent; neither wrong.
3. Slope -0.12 to -0.10, larger less smaller 3.69 to 3.78: "20 days before" as 20 sessions with early closes blank (me) or 20 full days with bars.
4. Larger less smaller 3.78 to 3.79: the middle order of an odd day left out (me) or counted as smaller (quant).
5. Early matched 5.58 to 5.35: filter for a wrong share under a label at 10% (me) or 5% (quant); with no filter 5.94. A described line that
   leans on a threshold chosen after the plan.

## Unclear in the plan
- **"Weights as reported"**: share of the fund's net assets (the share lines are only 53 to 86% of them) or of the share lines. I took the first,
  saw median order 13% against the plan's 22%, and switched before saving. Under the first reading the slope is -1.29 (2.01, t -0.64), without
  spring -1.73; gate the same.
- Not said: log or simple return; whether the 99th percentile and the means are taken anew without the spring (kept: -0.39; anew: -0.77, t -0.27);
  what "larger" means on an odd day; which days make the usual half hour. The settings file does not hold these either.

## Two attacks on the data behind the main figure (after the fact, simple returns; base 9.11)
- Stale or odd prices at 15:41: entry at the close of the 15:42 bar 8.77 (t 4.40); exit at the last regular bar 8.42 (4.76); both 8.09 (4.79);
  only cases with a 15:39 and a 15:41 bar 8.89. Entry later than 15:41 in 1.5% of cases, last price older than 15:39 in 2.2%.
- A few shares: median of members 9.13; leaving out one share 8.62 to 9.53; without the five that help most 7.44 (t 4.00, biased down by the
  choice); 16 of 32 shares above the day's mean. **Not carried by a few shares or by stale prices.**
- Raw check, 150 cases: entry and 15:39 price equal the raw files in 150; the official close lies in the 16:00 bar within 1 bp in 147 (worst 71 bp).

## Looks to enter, if wanted (dataset as the quant's; all 2020 to 2021 unless said)
The rule under weights of net assets (slope -1.29, without spring -1.73); slope with scales anew without spring (-0.77); entry 15:42; exit last
bar; both; fresh bars only; median of members; one, three, five shares out; pool filter at 10%, 5%, none (2016 to 2019 matched 5.58 / 5.33 / 5.94).

# masters-r08: recomputation (checker, 31 December 2026)

Own code `scripts/research/center/masters/recheck_r08_week.py`, from the plan alone. Figures and choices written **before** the look, the program and its stored table were opened. Panel values of 150 lines in 2014 equal the source file (return, price, dollars: all rows).

## Own figures (bp a day, lead over like shares; error = larger of blocks of 1 and 3 months)
| | lead | error | t | days | months |
|---|---|---|---|---|---|
| Step 0 (gate, more than 9) | +19.77 pass | 5.54 | 3.57 | 497 | 25 |
| L (A and B) | **-7.60** | 4.10 | -1.85 | 1435 | 69 |
| A | -7.42 | 4.44 | -1.67 | 1061 | 51 |
| B | -8.11 | 9.24 | -0.88 | 374 | 18 |
| Inside the industry (1.6% of cases left out) | -5.02 | 3.12 | -1.61 | 1435 | 69 |
| Highest tenth | +8.78 | 3.91 | 2.25 | 1435 | 69 |

Old weeks, common days (1435, L -7.60): w45 -3.54, w48 +0.69, w54 +1.98, w57 +0.03; C -0.21, D +1.00; L-C -7.39, L-D -8.61, half of L -3.80.
Years: 2012 -14.39 (250 days), 2013 +0.58, 2014 +0.41, 2015 -10.69 (252 each), 2016 -33.35 (55), 2020 +2.85 (128), 2021 -13.81 (246).
Signal days 1435 (A 1061, B 374), none without a lead; chosen and bought a day 207.0 (A 198.7, B 230.4).
Conditions: 1 missed, 2 missed, 3 missed, 4 missed, 5 missed. **Verdict: dropped.**

## Choices where the plan left one
1. "Exits inside the span" taken for step 0 too (last signal six sessions before 31 December 2018), though its line names signals to that day.
2. Median dollars over all rows on file in the 63 sessions (days without trade count as zero), at least 40; swing = standard deviation of daily total return, at least 40.
3. "On file" includes the day before the five (t-251). On an exchange = no `otc` bit; traded = no `no_volume` bit.
4. Thirds by (place+0.5)/n, sorted separately (not one inside the other) over the eligible of the day with a signal; a cell's 20 counted before the purchase test.
5. Tie numbers: own generator, seed 11. Line ending: the return on the session after its last price, then cash.
6. Month blocks circular, A and B drawn apart and pooled; "as in discovery" not looked up.
7. Old weeks: each week has its own signal, marks and cells among the eligible of t (not limited to shares with the week-52 signal). C, D and half of L on common days.
8. Industry: "others" include other chosen shares, itself not; SIC padded to four digits; missing SIC left out; a day needs five covered cases.
9. Years by signal date; highest tenth = (place+0.5)/n above 0.90, at least five a day.

## Comparison with the look (written after the figures above)
**Agrees. Verdict unchanged: dropped, all five conditions missed, step 0 passed.**
- Daily lead against `lead_by_day.parquet`: 1435 common days, none one-sided, correlation 1.000000, largest gap 4e-13 bp; cases 297,017 both, no day differs.
- Every lead equal to the printed digits (step 0, L, A, B, old weeks, C, D, industry, highest tenth, years, day counts).
- Errors differ (own / look): step 0 5.54 / 5.59; L 4.10 / 3.99 (t -1.85 / -1.90); A 4.44 / 4.61; B 9.24 / 9.29; industry 3.12 / 3.01. Cause: `discovery` scales the error by sqrt(months/(months-1)) and draws with one generator; choice 6 had not looked it up. **A reading of mine, the program is right.** Its function on my daily series gives its errors exactly; with 200,000 draws theirs and mine times that factor agree within 0.5%. The rest is draw noise (2,000 draws).
- No fault found. Signal days: step 0 30.12.2016 to 20.12.2018, A 3.1.2012 to 22.3.2016, B 1.7.2020 to 22.12.2021; none in April to 29 December 2016, none after 2021.
- Plan unclear: whether "exits inside the span" also binds step 0 (both say yes, the other reading was not run); choices 2, 4 and 7 are not fixed by the text, yet both codes landed on the same days and cases.

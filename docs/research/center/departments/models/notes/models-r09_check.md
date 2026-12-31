# models-r09: recomputation by rc-checker

**Verdict: agrees. The gate is missed.** Own figures were written down 2026-12-31 16:10 UTC, before r09_money.py, r09_links.py, money.txt or links.txt were opened.
Program: scripts/research/center/models/check/r09_check.py (50 draws, fixed seed). 2017-02 to 2021 moves used for scatter only; nothing after 2021 used.

Half size unless said: points a year / swing like shares off / swing market in / chance in 100. "Quant" is r09_money.py.

| Form | Checker | Quant |
|---|---|---|
| main, 10 places | -0.79 / 13.2 / 17.8 / 4 (full 2.05, quarter -2.21) | -0.8 / 13.4 / 18.1 / 4 (2.1, -2.2) |
| 20 places | -0.78 / 9.8 / 14.3 / 3 | -0.8 / 9.8 / 14.0 / 3 |
| 40 places | -0.80 / 7.5 / 11.9 / 3 | -0.8 / 7.5 / 12.1 / 3 |
| four own places per idea | 1.77 / 6.0 / 6.9 / 16 (full 8.0) | 1.8 / 6.1 / 7.0 / 16 (8.0) |
| ceiling, 10 places | 6.12 / 14.4 / 20.7 / 24 (full 18.0) | 6.0 / 14.1 / 20.9 / 24 (17.5) |

Main form: 277 cases a year (quant 276), money over night 100% (100), bought less sold -23% (-22).
By part: A3 155, B 46, NC08 22, P04B 20, NC01C 11, R1 7, V_break 7, V_air 4, NC01B2 3, IS02B 1, NC09C 1, results 0.2.
Largest loss, main, fixed stake, middle / worst twentieth: 33 / 66 (quant 30 / 52); market in 43 / 86 (39 / 61).
Net a case at half, bp: all 15 parts equal to the quant's table. Overlap: V_break with V_round 34%, with R1 30% (same).
## Lists
No double cases. Years per part fit the record within 3%. Entry is never before the signal.
Rebuilt from definitions, share of the list found / share of mine in the list: P04B 100 / 99, A3 99 / 99, B_traded 99 / 98.
47 cases (45 of IS02B) have no price series and add no swing.

## Faults in the quant's work, none turns the verdict
1. Largest loss is compounded (cumprod). The account is fixed stake. Compounding my days gives 30 / 49, so this is the whole gap. Worst case understated by about 15 points.
2. The ceiling drops losing CASES, not parts. It keeps the bought half of A3 and drops the sold half. Effect on return 0.1.

## Kinder readings (mine, shown only; all pick parts by their saved gain)
| Reading, half size | points | chance |
|---|---|---|
| ceiling, 5 / 20 places | 7.3 / 4.8 | 22 / 30 |
| positive parts, by lot, 10 places | 2.3 | 11 |
| positive parts, 2 / 8 / 16 own places each | 5.2 / 2.8 / 1.7 | 28 / 37 / 35 |
Some reach 5 points. None reaches 60 in 100. That needs gain over swing of 0.85; the best seen is about 0.6.
At FULL saved size own places give 8.0 and 90 in 100 (quant). So the verdict rests on the halving, which the order sets.

## Unclear in the plan
Like shares (which shares, which window). Scatter of 9:31 and 10:01 cases (I used open to close). "Positive net": by part or by case.
"Net a session" for same-day cases (I counted one). One share held once across own places (I kept it). Loss compounded or not.

## Not checked, and slips
Saved gains are taken from source rows, not recomputed. V, NC, IS02B, results, IN01, P10C lists not rebuilt. r09 case programs not read.
A basis check printed price levels of AAPL, T, NVDA on four days and the unsigned median open-to-close gap. No part, no group.
Early helper runs loaded whole price files and cut them at 2021 before use. The program now filters at load; same figures.

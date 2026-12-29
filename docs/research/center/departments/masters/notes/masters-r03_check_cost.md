# masters-r03: checker's recomputation of step 1 (costs)

## Own figure, written 29 December 2026 13:09 CET, before opening the quant's script, note or tables

Code: `scripts/research/center/masters/check_cost.py`. No return computed; no price after 2021 loaded.

| 1,441 cases, stake 1,700 dollars | mean round trip | median |
|---|---|---|
| **all (main figure)** | **0.811%** | 0.570% |
| both sides covered (313 cases) | 0.359% | 0.277% |
| uncovered sides | 78.3% (2,256 of 2,882), all for want of minute bars | |
| under 0.5 million a day (341) | 1.640% | 1.373% |
| 0.5 to 1 (283) | 0.773% | 0.654% |
| 1 to 2 (303) | 0.649% | 0.530% |
| 2 to 5 (514) | 0.379% | 0.312% |
| upper figure (uncovered at half the estimate) | 1.044% | 0.790% |
| stake 170 | 0.817% | 0.573% |
| reference = mean of last five traded minutes | 0.870% | 0.634% |

Above the bar of 0.6%.

## Comparison (quant's files opened after the figure above)

**Agrees.** Main figure 0.800% (quant) against 0.811% (own), gap 0.011 points. Both above 0.6%.

| | quant | own |
|---|---|---|
| mean / median, all cases | 0.800 / 0.555 | 0.811 / 0.570 |
| covered cases alone | 0.360 (315 cases) | 0.359 (313) |
| uncovered sides | 78.3% (2,209 of 2,821) | 78.3% (2,256 of 2,882) |
| under 0.5 / 0.5-1 / 1-2 / 2-5 million | 1.62 / 0.75 / 0.64 / 0.38 | 1.64 / 0.77 / 0.65 / 0.38 |
| upper figure | 1.035 | 1.044 |
| stake 170 / five-minute reference | 0.805 / 0.862 | 0.817 / 0.870 |

Case by case, main figure: correlation 0.9914; 161 cases differ by over 0.05 points, the largest by 2.4.

### Every gap, named (each step added to the ones before; all cases)

| step | mean | who is right |
|---|---|---|
| own | 0.811 | |
| exit copy of an entry side counted once in the class means | 0.8085 | quant's is cleaner; plan silent |
| BIOS taken from OPCH, SLD from RC (4 sides) | 0.806 | quant; own code had matched labels only |
| daily estimate over 41 products (42 sessions of prices) in place of 42 (43 sessions) | 0.800 | both readings fit "42 sessions"; neither wrong |
| half cent and commission on the daily close | 0.800 | no difference to the mean |

After these steps the two agree in every case (largest difference 7e-18). Single sides: 177 uncovered sides differ by over
0.05 points, all from the 41/42 window (one day of March 2020 in or out of the average); covered sides differ by at most
0.003 points (price used for the half cent), apart from the four BIOS and SLD sides.

### Fault found (in both runs)

Three more renamed companies have bars under their later symbol and were counted as uncovered: **BDGE under DCOM** (4 sides,
auction prints too), **NCBS under NIC** (6), **CTRA@2020 under AMR** (2). The quant's line "none is only written
differently, except two" is wrong: five. With them: 0.799% (quant's readings), 0.807% (own). No effect on the verdict.
Found by matching each uncovered company's panel closes with every other panel column and by the action feed's name changes.

### Cases and coverage

- Entry and exit day from the filing time: 30 random cases (seed 20261229) all agree; all 1,441 agree too.
- 10 random uncovered companies (ARAY, BBGI, BOMN, CBAN, CRVS, ETON, FFKT, FLDM, FNHC, RYI): no minute folder, no auction
  row under label or symbol, no auction series with matching closes; the later symbols of BOMN, FLDM and RYI have no bars either.
- Five auction sides compared with the raw print and the last bars: equal.

### Attack

Class under 0.5 million charged the mean of its covered sides times the ratio (not half the estimate): **0.651%** (quant's
readings and own), class 1.64% to 0.96%. It rests on **18 covered sides of 8 companies** (8 auction, 10 minutes). Still above
0.6%. **But** together with the quant's other reading of step 5 (one ratio a class) the mean is **0.544%, under the bar**
(one ratio a class alone: 0.714%). So "above the bar" holds under the fixed readings, not under every defensible pair of
assumptions for the 78% of sides nobody measured. This variant is mine, not in the plan.

### Unclear in the plan

1. "42 sessions up to the day before": sessions of prices or of products (single sides move by up to several points).
2. Step 5 ratio per side or per class (0.80 against 0.71).
3. Whether the copied entry side counts in the class means.
4. Which price turns half a cent and the commission into per cent.
5. A large auction with no trade after 15:30, and a print without minute bars.
6. Nothing on renamed companies.
7. No minimum commission per order (the quant's note says so).

# models-r01: checker's second version of ml_setting_persistence

Own code from the plan and the config alone: `scripts/research/center/models/check/` (`engine.py`, `selftest.py`, `recheck_ml_setting_persistence.py`, `figures_*.json`). Years to 2021 only. Self test on made-up panels passed (RS members and weights by hand, TS weights by hand, costs with drift, signal and volatility end before the fill, choice window ends in November, tie to the shorter look-back, error formula by hand).

## 1. Readings of the text (chosen before the first version was opened)

- Futures, weekends: weekend price rows are dropped first, then returns are computed (no move is lost). Other reading: returns first, weekend returns dropped. Both computed.
- A unit's 'value' is a return. Other reading: a price (a futures row with no linkable return counts 0). Both computed.
- 'Cut at 25%' is clipping, not dropping.
- Present = more than 5 returns in the last 25 rows, nothing else: a member that just ended can still be picked at the next fill and then earns zero.
- Holding period of member volatility: present on the two fill days themselves; volatility and book volatility with n - 1.
- A trade at fill m-1 is charged to period m; the old weight drifts by the member's return in period m-1 (for TS industries the excess return).
- Average and single settings enter from cash at the first month of the unit's history. The yearly choice's book enters at the start of D and keeps running through F.
- Without one month: six settings, choice and average anew, on the D and F months of seven settings.
- 'F hangs on a part' is judged on the estimate.
- Sharpe ratio of the average: 12 x mean over unit-months at volatility one (same pooling as D). Also given: the portfolio of all units in equal parts by month.
- Agreement: a setting's value in a year is the year's sum of net (or gross) equal-risk returns of the continuous single-setting book; mean per unit, units weighted by years. Also pooled over all pairs.
- Long-only: T-bill subtracted where member returns are total returns (industries); countries, futures are excess returns already, factors are self-financing. Other reading: subtracted in all RS units. Both computed.

## 2. Figures of the second version (saved before opening the first)

### single cost

| Measure | estimate | error | low | high | unit-months | unit-years | from |
|---|---|---|---|---|---|---|---|
| D | -0.0411 | 0.0329 | -0.0980 | +0.0157 | 6684 | 557 | 1941 |
| F | +0.0358 | 0.0325 | -0.0205 | +0.0921 | 5004 | 417 | 1951 |
| K | +0.0582 | 0.0297 | +0.0068 | +0.1096 | 6684 | 557 | 1941 |
| smoothing | +0.0993 | 0.0169 | +0.0700 | +0.1286 | 6684 | 557 | 1941 |
| D without industries | -0.0374 | 0.0391 | -0.1051 | +0.0303 | 4740 | 395 | 1965 |
| F without industries | +0.0385 | 0.0351 | -0.0223 | +0.0992 | 3300 | 275 | 1975 |
| D without countries | -0.0317 | 0.0299 | -0.0834 | +0.0201 | 6180 | 515 | 1941 |
| F without countries | +0.0494 | 0.0290 | -0.0008 | +0.0996 | 4740 | 395 | 1951 |
| D without factors | -0.0393 | 0.0380 | -0.1050 | +0.0265 | 5316 | 443 | 1941 |
| F without factors | +0.0516 | 0.0344 | -0.0079 | +0.1110 | 3876 | 323 | 1951 |
| D without futures | -0.0636 | 0.0413 | -0.1351 | +0.0079 | 3816 | 318 | 1941 |
| F without futures | -0.0078 | 0.0566 | -0.1057 | +0.0900 | 3096 | 258 | 1951 |
| D without one month | -0.0328 | 0.0308 | -0.0861 | +0.0204 | 6684 | 557 | 1941 |
| F without one month | +0.0175 | 0.0350 | -0.0431 | +0.0782 | 5004 | 417 | 1951 |

Sharpe of the average 0.5087 (portfolio 0.9337), of the choice 0.4675 (0.9705). Verdict: 2 take the average. Second: not shown. Choice changes: 159 of 543 (29.3%).

| Unit | history from | first year | years | F years | D | K | F | SR average | SR choice | changes |
|---|---|---|---|---|---|---|---|---|---|---|
| RS industries | 1930-09 | 1941 | 81 | 71 | -0.0206 | +0.1115 | -0.0133 | +0.6686 | +0.6480 | 21 |
| RS countries | 1990-03 | 2001 | 21 | 11 | -0.1316 | -0.0756 | +0.0156 | +0.1524 | +0.0208 | 7 |
| RS factors | 1954-03 | 1965 | 57 | 47 | -0.0016 | +0.0951 | -0.0212 | +0.5275 | +0.5258 | 13 |
| RS futures_commodities | 1974-06 | 1985 | 37 | 27 | +0.0241 | +0.1154 | -0.0642 | +0.3660 | +0.3901 | 9 |
| RS futures_fx | 1999-11 | 2010 | 12 | 2 | +0.3660 | +0.2144 | +1.3317 | -0.4479 | -0.0819 | 1 |
| TS industries | 1930-10 | 1941 | 81 | 71 | -0.0797 | +0.0434 | +0.0743 | +0.6363 | +0.5566 | 29 |
| TS countries | 1990-04 | 2001 | 21 | 11 | -0.1824 | -0.0615 | -0.4338 | +0.6149 | +0.4325 | 9 |
| TS factors | 1954-04 | 1965 | 57 | 47 | -0.0951 | +0.0376 | -0.0159 | +0.7737 | +0.6786 | 13 |
| TS futures_farm | 1974-03 | 1985 | 37 | 27 | -0.0852 | +0.0262 | -0.0936 | +0.5700 | +0.4847 | 11 |
| TS futures_metals | 1974-09 | 1985 | 37 | 27 | +0.0887 | +0.1443 | +0.2086 | +0.2185 | +0.3071 | 11 |
| TS futures_energy | 1984-05 | 1995 | 27 | 17 | -0.0385 | +0.0564 | +0.1318 | +0.5439 | +0.5054 | 7 |
| TS futures_fx | 1976-12 | 1987 | 35 | 25 | +0.0384 | +0.0911 | +0.3516 | +0.2597 | +0.2981 | 11 |
| TS futures_bond | 1982-09 | 1993 | 29 | 19 | -0.1981 | -0.0739 | +0.0553 | +0.5247 | +0.3266 | 7 |
| TS futures_shares | 1986-12 | 1997 | 25 | 15 | -0.1057 | -0.0214 | +0.0541 | +0.4409 | +0.3352 | 10 |

Agreement by distance (by unit-years / pooled pairs):

- after_costs: 1-5 +0.0112 / +0.0115; 6-10 +0.0136 / +0.0132; 11-20 +0.0057 / +0.0068; over 20 -0.0044 / -0.0007
- before_costs: 1-5 +0.0095 / +0.0098; 6-10 +0.0119 / +0.0114; 11-20 +0.0048 / +0.0058; over 20 -0.0056 / -0.0025
- long_only: D -0.0277 (se 0.0190, -0.0605 to +0.0051); smoothing +0.0526 (se 0.0075, +0.0397 to +0.0655); K +0.0249 (se 0.0202, -0.0101 to +0.0599)
- long_only_tbill_everywhere: D +0.0505 (se 0.0283, +0.0015 to +0.0995); smoothing +0.0118 (se 0.0052, +0.0028 to +0.0207); K +0.0623 (se 0.0278, +0.0142 to +0.1103)

### double cost

| Measure | estimate | error | low | high | unit-months | unit-years | from |
|---|---|---|---|---|---|---|---|
| D | -0.0331 | 0.0288 | -0.0829 | +0.0168 | 6684 | 557 | 1941 |
| F | +0.0292 | 0.0342 | -0.0299 | +0.0884 | 5004 | 417 | 1951 |
| K | +0.0674 | 0.0263 | +0.0219 | +0.1128 | 6684 | 557 | 1941 |
| smoothing | +0.1004 | 0.0171 | +0.0709 | +0.1300 | 6684 | 557 | 1941 |
| D without industries | -0.0331 | 0.0337 | -0.0914 | +0.0252 | 4740 | 395 | 1965 |
| F without industries | +0.0309 | 0.0342 | -0.0282 | +0.0900 | 3300 | 275 | 1975 |
| D without countries | -0.0232 | 0.0247 | -0.0660 | +0.0196 | 6180 | 515 | 1941 |
| F without countries | +0.0371 | 0.0348 | -0.0231 | +0.0974 | 4740 | 395 | 1951 |
| D without factors | -0.0164 | 0.0358 | -0.0784 | +0.0456 | 5316 | 443 | 1941 |
| F without factors | +0.0674 | 0.0364 | +0.0044 | +0.1304 | 3876 | 323 | 1951 |
| D without futures | -0.0720 | 0.0387 | -0.1389 | -0.0052 | 3816 | 318 | 1941 |
| F without futures | -0.0324 | 0.0564 | -0.1300 | +0.0653 | 3096 | 258 | 1951 |
| D without one month | -0.0207 | 0.0313 | -0.0750 | +0.0335 | 6684 | 557 | 1941 |
| F without one month | +0.0307 | 0.0384 | -0.0357 | +0.0972 | 5004 | 417 | 1951 |

Sharpe of the average 0.4654 (portfolio 0.8693), of the choice 0.4324 (0.9129). Verdict: 2 take the average. Second: not shown. Choice changes: 153 of 543 (28.2%).

| Unit | history from | first year | years | F years | D | K | F | SR average | SR choice | changes |
|---|---|---|---|---|---|---|---|---|---|---|
| RS industries | 1930-09 | 1941 | 81 | 71 | +0.0246 | +0.1595 | -0.0191 | +0.5998 | +0.6244 | 15 |
| RS countries | 1990-03 | 2001 | 21 | 11 | -0.1826 | -0.1274 | +0.0668 | +0.0624 | -0.1202 | 4 |
| RS factors | 1954-03 | 1965 | 57 | 47 | -0.1619 | -0.0626 | -0.1742 | +0.4648 | +0.3028 | 20 |
| RS futures_commodities | 1974-06 | 1985 | 37 | 27 | +0.0564 | +0.1487 | -0.0456 | +0.3297 | +0.3861 | 9 |
| RS futures_fx | 1999-11 | 2010 | 12 | 2 | +0.3692 | +0.2116 | +1.3120 | -0.4871 | -0.1179 | 1 |
| TS industries | 1930-10 | 1941 | 81 | 71 | -0.0905 | +0.0334 | +0.0712 | +0.6149 | +0.5244 | 31 |
| TS countries | 1990-04 | 2001 | 21 | 11 | -0.1242 | -0.0036 | -0.2925 | +0.5968 | +0.4727 | 9 |
| TS factors | 1954-04 | 1965 | 57 | 47 | -0.0334 | +0.1038 | -0.0294 | +0.6924 | +0.6590 | 9 |
| TS futures_farm | 1974-03 | 1985 | 37 | 27 | -0.0143 | +0.0975 | -0.0589 | +0.5403 | +0.5260 | 9 |
| TS futures_metals | 1974-09 | 1985 | 37 | 27 | +0.0957 | +0.1513 | +0.2119 | +0.1988 | +0.2945 | 11 |
| TS futures_energy | 1984-05 | 1995 | 27 | 17 | -0.0435 | +0.0523 | +0.1269 | +0.5348 | +0.4912 | 7 |
| TS futures_fx | 1976-12 | 1987 | 35 | 25 | +0.0208 | +0.0733 | +0.2601 | +0.2426 | +0.2634 | 13 |
| TS futures_bond | 1982-09 | 1993 | 29 | 19 | -0.0913 | +0.0305 | +0.2694 | +0.4782 | +0.3870 | 5 |
| TS futures_shares | 1986-12 | 1997 | 25 | 15 | -0.0774 | +0.0079 | +0.0826 | +0.4221 | +0.3447 | 10 |

Agreement by distance (by unit-years / pooled pairs):

- after_costs: 1-5 +0.0159 / +0.0162; 6-10 +0.0181 / +0.0179; 11-20 +0.0091 / +0.0105; over 20 -0.0006 / +0.0047
- before_costs: 1-5 +0.0095 / +0.0098; 6-10 +0.0119 / +0.0114; 11-20 +0.0048 / +0.0058; over 20 -0.0056 / -0.0025
- long_only: D -0.0151 (se 0.0171, -0.0448 to +0.0145); smoothing +0.0566 (se 0.0074, +0.0437 to +0.0695); K +0.0415 (se 0.0180, +0.0103 to +0.0727)
- long_only_tbill_everywhere: D +0.0367 (se 0.0242, -0.0052 to +0.0786); smoothing +0.0158 (se 0.0052, +0.0069 to +0.0247); K +0.0525 (se 0.0240, +0.0109 to +0.0941)

### Other readings of the futures rows

| Reading | cost | D (se) | F (se) | K low | verdicts |
|---|---|---|---|---|---|
| primary | single | -0.0411 (0.0329) | +0.0358 (0.0325) | +0.0068 | 2 take the average; not shown |
| primary | double | -0.0331 (0.0288) | +0.0292 (0.0342) | +0.0219 | 2 take the average; not shown |
| weekend_after | single | -0.0526 (0.0347) | +0.0179 (0.0459) | -0.0054 | 2 take the average; not shown |
| weekend_after | double | -0.0431 (0.0314) | +0.0119 (0.0463) | +0.0100 | 2 take the average; not shown |
| price_calendar | single | -0.0446 (0.0323) | +0.0354 (0.0325) | +0.0048 | 2 take the average; not shown |
| price_calendar | double | -0.0361 (0.0286) | +0.0289 (0.0342) | +0.0197 | 2 take the average; not shown |

## 3. Comparison with the first version (opened after section 2 was saved)

**Agreed on the verdicts; not within the plan's tolerance on the figures under my first reading; exact agreement once the weekend rows are handled as the first version does.**

| cost | measure | first | mine, own reading (se) | mine, first's weekend order (se) |
|---|---|---|---|---|
| single | D | -0.0526 (0.0347) | -0.0411 (0.0329) | -0.0526 (0.0347) |
| single | F | +0.0179 (0.0459) | +0.0358 (0.0325) | +0.0179 (0.0459) |
| single | K | +0.0495 (0.0318) | +0.0582 (0.0297) | +0.0495 (0.0317) |
| double | D | -0.0431 (0.0314) | -0.0331 (0.0288) | -0.0431 (0.0314) |
| double | F | +0.0119 (0.0463) | +0.0292 (0.0342) | +0.0119 (0.0463) |
| double | K | +0.0601 (0.0289) | +0.0674 (0.0263) | +0.0601 (0.0289) |

Verdict in all three: 2, take the average; second question: not shown. No part carries either.

- With the first version's order, all 60 comparable lines of `figures.csv` (measures, repetitions, smoothing, long-only, units, both costs) agree to 0.00002 in estimate and 0.000005 in error; `units.csv` (years, changes, turnover), the eight agreement means and the Sharpe ratio of the average agree. My turnover times 12 x 10% / volatility of the book gives their yearly figure.
- **Only cause of the gap:** `persistence/books.py` lines 237 to 244 computes `roll_safe_returns` on all rows and then drops weekend rows. I dropped the price rows first. All 7,250 weekend rows in the futures are Sundays (7,246 carry a return), mostly 2009 to 2021. The first version therefore loses the move from Friday to Sunday evening: summed log price change missing from silver about 1.4, Brent -0.6 (the other sign), heating oil and gas oil about -0.4. Monday's return starts from Sunday's price.
- **Whose fault by the text:** neither. 'Rows on weekends dropped' can mean price rows or return rows (plan, section 6: both figures are published; verdicts are equal, so the verdict stands). On substance the first version's order is the poorer one: a holder of the contract earns that move. The plan should say which.
- Size of the gap: D 0.011 (tolerance 0.01), F 0.018, error of F 0.013 (tolerance 0.005). Countries, industries and factors are identical (D without futures agrees).
- What the gap changes beside the verdict, at single cost: K low end -0.005 (first) against +0.007 (mine); long-only D -0.046, below zero, against -0.028 with an interval that crosses zero; unit RS currency futures D -0.29 against +0.37 (12 years), so no single futures unit's D should be quoted.
- Not recomputed (not in my task): shrunk choice, all past months, choice made once, periods, D by family, fixed 12 months, `years.csv`, agreement bands and readings.
- Long-only, T-bill subtracted in all RS units (other reading), with the first version's weekend order: D +0.0387 single, +0.0264 double, against -0.0459 and -0.0280. The sign of item 5 hangs on a sentence the plan should fix.
- Other open readings: 'by the years of a unit' (their figures equal unit-year weights; pooled pairs give +0.0003 instead of -0.0055 over 20 years); 'the Sharpe ratio of the average' (pooled unit-months 0.51; one portfolio of all units 0.94); whether 'any of them is not above zero' for F means estimate or lower end (no effect here).
- Raw values checked against source: French 49 industries on four days, JKP country returns on three, silver around a Sunday in the raw pysystemtrade file: all equal to the clean files. In silver, the last sample of 12 January 2009 sits 5% from the hour before; daily futures values are last samples, not settlements.

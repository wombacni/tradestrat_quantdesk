# masters-r11: blind recount of kinds A, B, C (checker)

Written from SPEC.md alone, before any of the quant's code, plan, notes or tables were opened. Program:
`scripts/research/center/masters/recheck_r11_kinds.py`. Data end 31 Dec 2021. A = low swing, B = momentum,
C = hedge fund copies and mixes of alternatives. Seen on the way: the last rows of trials.csv (counts of this round,
no lead of any of the three kinds).

Choices where the specification is open: fault judged on the fund's traded prints; dollar mean over all 21 sessions;
entry once met stays met, out while fewer than 6 of 63 sessions traded, back in afterwards; week 1 = first week in;
T-bill of the previous week end times calendar days / 365; four-week sums without overlap from the first week,
incomplete tail dropped; halves = halves of the four-week sums.

## First figures (lead in points a year; t = lead / error)

| kind | menu | all | error | t | first half | second half | funds | weeks | from |
|---|---|---|---|---|---|---|---|---|---|
| A | narrow | -0.03 | 0.96 | -0.03 | 1.79 | -1.82 | 47 | 549 | 2011-07-01 |
| A | wide | 0.48 | 0.73 | 0.67 | 1.44 | -0.46 | 47 | 549 | 2011-07-01 |
| B | narrow | 0.99 | 1.02 | 0.97 | -0.36 | 2.34 | 51 | 875 | 2005-04-01 |
| B | wide | -0.41 | 1.05 | -0.39 | -2.05 | 1.23 | 51 | 875 | 2005-04-01 |
| C | narrow | -2.73 | 0.91 | -3.02 | -1.94 | -3.52 | 22 | 632 | 2009-11-27 |
| C | wide | -3.19 | 0.93 | -3.44 | -2.44 | -3.93 | 22 | 632 | 2009-11-27 |
{'faults': 14, 'short': {}, 'listed': {'A': 53, 'B': 53, 'C': 22}}


## Comparison with masters-r11_result.txt (opened after the figures above were saved)

Rule: agrees when leads differ by no more than 0.3 points a year and no sign of a figure above 0.5 flips.
Each cell: whole / first half / second half / t.

| kind, menu | quant | checker, first | checker, own readings, mistake corrected | checker, quant's readings |
|---|---|---|---|---|
| A narrow | 0.07 / 1.75 / -1.59 / 0.07 | -0.03 / 1.79 / -1.82 / -0.03 | -0.05 / 1.76 / -1.83 / -0.05 | 0.07 / 1.75 / -1.59 / 0.07 |
| A wide | 0.50 / 1.37 / -0.36 / 0.75 | 0.48 / 1.44 / -0.46 / 0.67 | 0.46 / 1.40 / -0.48 / 0.63 | 0.50 / 1.38 / -0.36 / 0.75 |
| B narrow | 0.07 / -0.37 / 0.50 / 0.07 | 0.99 / -0.36 / 2.34 / 0.97 | 0.99 / -0.36 / 2.34 / 0.97 | 0.07 / -0.36 / 0.50 / 0.07 |
| B wide | -1.34 / -2.05 / -0.64 / -1.30 | -0.41 / -2.05 / 1.23 / -0.39 | -0.40 / -2.04 / 1.25 / -0.38 | -1.32 / -2.03 / -0.62 / -1.28 |
| C narrow | -2.74 / -1.98 / -3.49 / -3.02 | -2.73 / -1.94 / -3.52 / -3.02 | -2.74 / -1.98 / -3.50 / -3.02 | -2.74 / -1.98 / -3.50 / -3.02 |
| C wide | -3.17 / -2.47 / -3.87 / -3.41 | -3.19 / -2.44 / -3.93 / -3.44 | -3.18 / -2.47 / -3.89 / -3.43 | -3.18 / -2.47 / -3.89 / -3.43 |

**A and C agree** from the first run. **B did not agree** (up to 1.87 points, one sign flip in the second half,
weekly correlation 0.87 narrow, 0.89 wide). It agrees once the quant's readings are taken (all cells within 0.02;
weekly correlation 1.00; A 1.00, C 0.9998).

### Causes

1. **Coming back after going out (all of B's gap).** The plan says a fund is in once the entry test was met "at that
   week end or at any day before" and goes out below 6 traded sessions of 63; it does not say whether and when it
   returns. I let it back on 6 of 63; the quant asks for the entry test again. One thin fund differs: 200 weeks held
   only by me, with price jumps that do not revert the next day (one lead above 100 points in a week, at a time when
   it was under the entry test's 50,000 dollars a day). Those weeks are the whole gap, nearly all of it in a few weeks of 2013. **The quant is
   right**: the fund could not really be traded then. The plan must say it.
2. **Weeks out of the market inside the fits.** The quant fits on tradable weeks only (and keeps old weights when
   fewer than 26 remain); I used every week of life, so the same fund's jumps entered the weights. With cause 1 fixed,
   this and cause 3 are what remains in B (up to 0.15 points). The quant is right on intent; the plan is silent.
3. **Four-week blocks.** The quant lays one calendar grid from 2004, drops the incomplete blocks at the start and
   counts a block with 3 weeks; I counted from each kind's first week and dropped the tail. Moves A by up to 0.24
   points (second half) and changes the errors. Neither is wrong; the plan is silent.
4. **My mistake (corrected, small).** A closed fund whose last session fell before Friday lost its last week, and the
   0.5 point closing loss with it (11 funds in A, 5 in C). At most 0.04 points. The quant is right.
5. **Rest.** 3 fund weeks of C: the quant's dollar mean runs over the listed sessions (at least 15), mine over 21.
   T-bill formula: 0.02 points a year on a single series, nil on a lead. The fault rule read on traded prints or on
   all sessions gives the same table.

### Raw values and what was not checked

base.parquet against ext/sharadar/clean/funds.parquet, the 128 funds and the 23 menu funds to 2021-12-31: 318,959
rows, none differs in close, closeadj or volume, none is missing on either side; first and last dates of the list
match. Not checked against the downloaded zip. The kind lists were given to me and match the quant's; the sorting
of names into kinds was not recounted, nor the other 26 kinds, the pass rule or the luck lines.

### Unclear in the plan

Return after going out; "next day" in the fault rule (traded print or session); whether the dollar mean is over 21
sessions or the sessions listed; whether fits use weeks out; where the four-week blocks start and how a half is cut.
A kind's weekly figure is a plain mean with no cap, so one week of one thin fund could move a kind by 0.9 points a
year: the entry and exit rule is not a detail.

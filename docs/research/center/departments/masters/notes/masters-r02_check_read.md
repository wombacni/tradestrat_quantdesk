# masters-r02: checker's own rebuild of the read of ma_gmx_follow

Own program `scripts/research/center/masters/check_follow.py read`, from the plan (sections 2, 3, 6 and 10), the settings and `markets.csv`. Section 1 was saved before `read.json`, `read.md`, `read_daily.csv`, the round page or the later journal lines were opened. No file of December 2026; no single account; no variant of the rule. The dev figures of steps A and B come out of the rewritten program unchanged.

**Not blind to the word:** a `git log` of the data sheet showed me a commit subject that says AGAINST, before I computed. No figure of the read had been seen. For step A I had earlier read `follow.py`, `rules.py`, `load.py` and part of `study.py`.

**Bars:** a stretch of more than a day without a trade counts as no bars (readings 7 and 17): HYPEUSDT and DOLOUSDT before their listing stay cash for good, and a position held into such a stretch (the list has ANT, CVX, LIT, PUMP) closes at the last traded close.

## 1. First figures (saved before comparing)

1 January 2025 to 30 November 2026, shares of 25,000 dollars.

| Figure | Both years | 2025 | 2026 to November |
|---|---|---|---|
| Money a year after costs | -32.95% | -28.38% | -37.94% |
| Money, sum of the days | -63.10% | -28.38% | -34.72% |
| Largest loss | -74.66% | -40.25% | -41.76% |
| Swing a year | +20.57% | +23.97% | +16.09% |
| Money at work: net positions | +51.91% | +57.01% | +46.33% |
| Money at work: stakes | +78.44% | +77.81% | +79.12% |
| Orders a day | 21.95 | 22.50 | 21.36 |
| Fee and half-spread a year | +15.60% | +15.50% | +15.71% |
| Funding paid a year | +0.08% | +0.82% | -0.71% |
| Usual weights' own result a year | -6.06% | -15.55% | +4.31% |
| **Lead a year, whole weeks** | -28.56% | -14.44% | -43.75% |
| Newey-West error a year | +8.60% | +11.05% | +11.49% |
| t | -3.322 | -1.307 | -3.809 |
| One-sided p | 0.9994 | 0.9014 | 0.9998 |
| Weeks | 99 | 51 | 47 |

Positions of the chosen opened in their month (from 2025): 11802; no place in the list 2787; **no room in the 25,000: 373**; followed 8642.

**Word: AGAINST.** The lead is below zero in both years.

Beside the word:

| Form | Money a year, both | 2025 | 2026 | Lead a year, weeks | t | Largest loss |
|---|---|---|---|---|---|---|
| Costs twice | -48.55% | -43.88% | -53.65% | -44.16% | -5.03 | -103.72% |
| One hour instead of 60 s | -30.57% | -22.95% | -38.91% | -26.31% | -2.81 | -70.69% |
| With a loan | -50.95% (sum -97.58%) | | | | | -118.84% |

Loan: closed by force at the close of **2026-06-05 15:40:00 UTC**; nothing after. Largest loss is in shares of the 25,000 of capital, so a fall from a higher point can exceed 100%.

## Step A for the new months, described only

Not in the plan's list for the read: a further look at years now spent, asked by the lead. No verdict, and no ground for choosing another version. y = sum of daily leads of the month, stake of one account; chosen by the score after costs; "before" = without fee and half-spread.

| Month | Eligible | 50 best | Rest | Gap | 50 before | Rest before | Gap before | Rank corr. | Before |
|---|---|---|---|---|---|---|---|---|---|
| 2025-01 | 841 | -2.94 | -1.94 | -1.00 | -2.38 | -1.49 | -0.88 | -0.002 | -0.002 |
| 2025-02 | 575 | +0.13 | +0.42 | -0.29 | +0.64 | +0.87 | -0.23 | -0.033 | -0.030 |
| 2025-03 | 458 | -1.36 | -0.93 | -0.43 | -0.49 | -0.36 | -0.13 | +0.111 | +0.097 |
| 2025-04 | 373 | -0.02 | -0.31 | +0.29 | +0.75 | +0.37 | +0.38 | +0.046 | +0.047 |
| 2025-05 | 370 | -1.88 | -0.86 | -1.02 | -0.93 | -0.20 | -0.72 | -0.062 | -0.056 |
| 2025-06 | 451 | +1.39 | -0.61 | +2.00 | +1.90 | +0.00 | +1.90 | +0.010 | +0.003 |
| 2025-07 | 435 | -0.30 | +0.13 | -0.43 | +0.32 | +0.82 | -0.50 | +0.070 | +0.069 |
| 2025-08 | 552 | -5.57 | -1.73 | -3.84 | -5.08 | -1.13 | -3.96 | -0.119 | -0.121 |
| 2025-09 | 613 | -1.02 | -0.50 | -0.52 | -0.59 | -0.07 | -0.52 | -0.027 | -0.023 |
| 2025-10 | 582 | -4.74 | +0.61 | -5.35 | -4.40 | +1.12 | -5.52 | -0.095 | -0.100 |
| 2025-11 | 618 | -1.50 | -0.18 | -1.33 | -1.09 | +0.17 | -1.26 | -0.046 | -0.041 |
| 2025-12 | 424 | -1.16 | -0.77 | -0.39 | -0.84 | -0.37 | -0.47 | +0.004 | +0.009 |
| 2026-01 | 262 | -3.99 | -1.03 | -2.96 | -3.40 | -0.51 | -2.90 | -0.091 | -0.092 |
| 2026-02 | 403 | -0.32 | -0.89 | +0.57 | +0.36 | -0.45 | +0.81 | +0.147 | +0.146 |
| 2026-03 | 308 | -1.12 | -0.51 | -0.61 | -0.57 | +0.08 | -0.64 | +0.025 | +0.011 |
| 2026-04 | 287 | -0.36 | -0.74 | +0.38 | +0.26 | -0.19 | +0.45 | +0.066 | +0.068 |
| 2026-05 | 242 | -1.81 | -0.84 | -0.97 | -1.13 | -0.29 | -0.84 | -0.100 | -0.100 |
| 2026-06 | 261 | -1.42 | -0.04 | -1.38 | -0.86 | +0.44 | -1.30 | +0.038 | +0.044 |
| 2026-07 | 239 | +0.23 | +0.51 | -0.28 | +0.51 | +0.92 | -0.40 | -0.042 | -0.046 |
| 2026-08 | 180 | -3.12 | -0.68 | -2.44 | -2.58 | -0.11 | -2.47 | -0.065 | -0.058 |
| 2026-09 | 221 | -0.88 | +0.56 | -1.44 | -0.21 | +1.12 | -1.34 | -0.098 | -0.102 |
| 2026-10 | 249 | -0.97 | -0.72 | -0.25 | -0.40 | -0.17 | -0.23 | -0.072 | -0.058 |
| 2026-11 | 229 | -0.48 | +0.42 | -0.90 | +0.04 | +1.13 | -1.09 | -0.018 | -0.018 |
| **Mean of 23** | 399 | -1.44 | -0.46 | -0.98 | -0.88 | +0.07 | -0.95 | -0.015 | -0.015 |

Points of the stake a month. Error of the mean gap: 0.32 after costs, 0.33 before.

y by fifths of the score, worst to best: after costs -0.34, -0.48, -0.44, -0.47, -1.32; before costs +0.21, +0.03, +0.07, +0.10, -0.76.

## 2. Compared with read.json and read_daily.csv (opened after section 1)

Nothing in my program was changed after the comparison: the figures of section 1 are first and final.

- **Daily series, 699 days:** correlation 1.000000; largest gap of a day in the book's net result 4e-17 of the capital, in the usual weights 3e-16 (rounding).
- **Equal:** money a year, largest loss, swing, orders a day, cost a year, left out for lack of room, lead by weeks with its error, t and p, costs twice, one hour later, usual weights' result, money and lead of 2025 and of 2026, the loan's money, largest loss and day of closing (5 June 2026). The word: AGAINST.
- Money at work, net positions: theirs 51.907%, mine 51.907% to within 0.0004 points (not traced).
- **No difference above 0.5 points a year.**
- The department treats a gap inside a contract's life differently (a position waits for the next bar; mine closes before the stretch). The results are the same, so no position of the book met such a gap.
- **Step A for the new months is not in read.json.** It stands on my program alone and has no second computation.

**What the independence covers.** The book and the read's sums were built without sight of `book.py` or of the parts of `study.py` for the read. The follower's list underneath was brought to agreement with the department's in step A.

## 3. Does the word stand

Yes, AGAINST. The lead over the usual weights is -28.56% a year over 99 weeks (t -3.32), below zero in 2025 (-14.44%) and in 2026 (-43.75%), and below zero with one hour of delay and with costs twice. The plan's word for a lead of zero or below is AGAINST whatever the error.

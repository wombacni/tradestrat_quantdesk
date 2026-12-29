# masters-r02: checker's own step A of ma_gmx_follow

Own program `scripts/research/center/masters/check_follow.py`, from the frozen plan (7e7e3604), the settings and `markets.csv`. No program, result, round page or journal of the department was opened before this section was written. No file of 2025 or 2026. Statistics over many accounts only.

## 1. First figures (saved before comparing)

Gap = mean y of the 50 best less mean y of the rest, in points of the stake a month.

| Month | Eligible | Lead of the 50 | Lead of the rest | Gap | Rank correlation |
|---|---|---|---|---|---|
| 2023-10 | 169 | -2.467 | -0.475 | -1.992 | -0.0904 |
| 2023-11 | 298 | -0.316 | +0.084 | -0.400 | +0.0297 |
| 2023-12 | 414 | -0.268 | -2.224 | +1.956 | -0.0581 |
| 2024-01 | 515 | +0.379 | -2.126 | +2.504 | +0.0785 |
| 2024-02 | 561 | -1.520 | -1.311 | -0.210 | +0.0215 |
| 2024-03 | 433 | -0.645 | -2.217 | +1.572 | +0.0246 |
| 2024-04 | 539 | +0.456 | +0.381 | +0.075 | -0.0806 |
| 2024-05 | 430 | -2.321 | -1.325 | -0.995 | +0.0310 |
| 2024-06 | 353 | +1.967 | -0.342 | +2.309 | +0.0540 |
| 2024-07 | 294 | -2.832 | -1.954 | -0.878 | -0.1017 |
| 2024-08 | 395 | +3.483 | -0.953 | +4.436 | +0.1259 |
| 2024-09 | 422 | +0.149 | -0.880 | +1.029 | +0.0197 |
| 2024-10 | 309 | -1.617 | -0.584 | -1.033 | -0.1012 |
| 2024-11 | 388 | -2.493 | -1.585 | -0.907 | +0.0172 |
| 2024-12 | 746 | +2.185 | -0.363 | +2.548 | +0.0504 |

- Mean gap +0.668 points a month, error 0.469 (standard deviation of 15 months over root 15).
- Mean lead of the 50 -0.391, of the rest -1.058 points a month.
- Mean rank correlation +0.0014.
- y by fifths of the score after costs, worst to best: -0.942, -1.354, -1.652, -0.530, -0.599; best less middle three +0.579.
- Gap without the account that adds most: +0.553.
- Gate (0.5 points a month): passed.

Choices where the plan is silent: the largest size includes the peak inside a block; places from entry bars of the 183 days before, month of a place by the entry bar; usual weights from the position held after each bar's orders, mean over the day's 288 bars; funding of the usual weights as the plain sum of the day's rates; bars after a contract's last trade do not exist; eligibility counts all markets, listed or not; the account that adds most is sought among the 50, and the next one moves up.

## 2. Compared with step_a.json (opened after section 1 was written)

| Month | Eligible, both | Gap: first | Gap: theirs | Gap: mine mended | Correlation: first | theirs | mine mended |
|---|---|---|---|---|---|---|---|
| 2023-10 | 169 | -1.992 | -1.717 | -1.717 | -0.0904 | -0.0807 | -0.0807 |
| 2023-11 | 298 | -0.400 | -0.348 | -0.348 | +0.0297 | +0.0217 | +0.0217 |
| 2023-12 | 414 | +1.956 | +1.721 | +1.721 | -0.0581 | -0.0507 | -0.0507 |
| 2024-01 | 515 | +2.504 | +2.728 | +2.728 | +0.0785 | +0.0891 | +0.0891 |
| 2024-02 | 561 | -0.210 | -0.417 | -0.417 | +0.0215 | +0.0242 | +0.0242 |
| 2024-03 | 433 | +1.572 | +1.691 | +1.691 | +0.0246 | +0.0252 | +0.0252 |
| 2024-04 | 539 | +0.075 | -0.018 | -0.018 | -0.0806 | -0.0813 | -0.0813 |
| 2024-05 | 430 | -0.995 | -1.044 | -1.044 | +0.0310 | +0.0283 | +0.0283 |
| 2024-06 | 353 | +2.309 | +1.833 | +1.833 | +0.0540 | +0.0560 | +0.0560 |
| 2024-07 | 294 | -0.878 | -1.884 | -1.884 | -0.1017 | -0.1385 | -0.1385 |
| 2024-08 | 395 | +4.436 | +3.467 | +3.467 | +0.1259 | +0.1281 | +0.1281 |
| 2024-09 | 422 | +1.029 | +0.988 | +0.988 | +0.0197 | +0.0296 | +0.0296 |
| 2024-10 | 309 | -1.033 | -0.725 | -0.725 | -0.1012 | -0.0979 | -0.0979 |
| 2024-11 | 388 | -0.907 | -0.517 | -0.517 | +0.0172 | +0.0091 | +0.0091 |
| 2024-12 | 746 | +2.548 | +2.464 | +2.464 | +0.0504 | +0.0575 | +0.0575 |

| Figure | Mine, first | Theirs | Mine, mended |
|---|---|---|---|
| Mean gap, points a month | +0.668 | +0.548 | +0.548 |
| Error of the gap | +0.469 | +0.436 | +0.436 |
| Lead of the 50 | -0.391 | -0.510 | -0.510 |
| Lead of the rest | -1.058 | -1.058 | -1.058 |
| Mean rank correlation | +0.0014 | +0.0013 | +0.0013 |
| Gap without the account adding most | +0.553 | +0.418 | +0.421 |

y by fifths after costs, worst to best, mended = theirs: -0.790, -1.509, -1.642, -0.588, -0.617; best less middle three +0.630. Gate passed on both sides, and on the first figures.

### Causes

Each switch of `check_follow.py` was run alone and all together. These runs only explain the gap between the two programs; nothing was chosen by them.

1. **Places, openings on one bar (`together`): the whole difference.** I counted them one after another (first 1, second 2); theirs counts all of them for each, so places are more and stakes smaller. This switch alone brings every month within 0.005 points and 0.0005 correlation, the gap to +0.547. **Theirs is right:** the plan says "positions open at a time when it opened one", and counting in turn needs an order inside a bar that the plan does not give.
2. Negligible, each moves the mean gap by 0.001 points or less: peak inside a block (no change); month of a place by block or by entry bar (no change); weight over closes 00:00 to 23:55 (theirs; time held, mine was one bar late); funding of the usual weights at the price of the stamp (theirs, more exact).
3. Gap without one account, 0.004 left (mended +0.421, theirs +0.418): theirs takes the account with the largest summed lead among the 50 and lets nobody move up; mine moves the next one up. Same account both ways. With their rule my program gives +0.418. The plan says "moves up" for the book's table and is silent for step A.
With all switches on: every month, the fifths and the mean correlation agree to the digits shown.

### To keep in mind

- The pass is thin: +0.548 against 0.5, with an error of 0.436. Without the account that adds most the gap is below 0.5 (+0.418). The fifty themselves lead by -0.510 a month.
- The plan says "median over the followed trades". Read as the list limited by places it would stay at one place for ever; both programs took unlimited places.
- Section 1 of the plan gives a middle of 422 eligible accounts; both step A programs have 414 (same 169 to 746).
- 24 raw closes and funding rates read straight from the zip files equal what my loader holds. Both programs read the same files; there is no second source for the changes themselves.

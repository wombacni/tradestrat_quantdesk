# models-r02, checker: recomputation of step 1 of `ml_coin_week_rank`

29 December 2026. Plan frozen at commit ccb212b795 (180a6657e699) and its settings. Own code:
`scripts/research/center/models/check_week_rank/`. Nothing dated 2025 or later. Until section "Comparison" no file of
the quant and no result of the run was opened.

## Own figures, written down block by block

### Block 1: inputs

- Published spread (00:00, unfilled, perpetual outcome net of beta): yearly **88.026**, monthly **106.691** bp a week
  (plan 88.03, 106.69). Before beta 93.06 and 112.01. By year (yearly fits) 119.7 / 91.5 / 52.3.
- D0, her trees alone on her 60, unfilled, 2 Jul 2021 to 29 Dec 2024: daily **0.549**, half way **0.711** (0.55, 0.71).
- C daily 1.380, half way 1.412 (mean 1.396); D daily 0.802, half way 1.012 (mean 0.907); C - D = **0.489**.
- Holes filled: 48 and 49 contracts. Common coins at 00:00: 54.8 a day.

### Block 2: main form (net, 8 Jan 2022 to 31 Dec 2024, 1,089 days)

| form | return a year | vol | Sharpe | largest loss | before costs | cost | funding | traded a day | 2022 | 2023 | 2024 | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 main, 5 bp | 40.25% | 29.17% | 1.380 | 23.75% | 48.54% | 8.29% | 10.99% | 0.335 | 1.53 | 1.88 | 0.71 | 2.78 |
| 4 at 10 bp | 34.14% | 29.18% | 1.170 | 24.69% | 48.56% | 14.42% | 11.00% | 0.335 | 1.35 | 1.64 | 0.48 | 2.35 |
| 5 10 bp, 2 x half-spread | 31.97% | 29.19% | 1.095 | 24.99% | 48.56% | 16.59% | 11.00% | 0.335 | 1.28 | 1.56 | 0.40 | 2.20 |

(Years: Sharpe ratios. Funding is what the book received, positive = gained.)

### Block 3: safe forms

| form | return a year | vol | Sharpe | largest loss | before costs | cost | funding | traded a day | 2022 | 2023 | 2024 | forced closings | largest short |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 safe | **14.62%** | 27.33% | 0.535 | 25.50% | 22.08% | 7.46% | 7.81% | 0.302 | 0.97 | 0.96 | -0.34 | 644 (401 short) | 5.9% |
| 7 cap alone | 32.51% | 26.18% | 1.242 | 20.34% | 40.07% | 7.57% | 8.40% | 0.306 | 1.49 | 1.55 | 0.72 | 0 | 7.0% |
| 8 forced alone | 22.65% | 30.53% | 0.742 | 24.11% | 30.81% | 8.15% | 10.27% | 0.330 | 0.90 | 1.41 | -0.16 | 642 (398) | 17.3% |

Safe: free-cash scaling on 0 days; margins bound mean 65%, largest 86% of equity; margin lost in the closings 3.74 x
equity summed over three years; 483 of the 644 closings would not have happened from the price of the coin's last part.

### Block 4a: rest book and known part

| form | return a year | vol | Sharpe | largest loss | before costs | cost | funding | traded a day | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17 rest book | **12.85%** | 19.97% | **0.644** | 23.81% | 22.85% | 10.00% | 0.41% | 0.405 | 1.80 | 0.86 | -0.95 |
| 18 known part | 30.74% | 30.10% | 1.021 | 24.69% | 38.72% | 7.98% | 14.26% | 0.322 | 0.69 | 1.47 | 0.93 |

### Block 5: hours, 60 largest, late fills, monthly, trees alone

| form | return a year | Sharpe | largest loss | before costs | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| 10 hour 00 | 42.27% | 1.398 (to 29 Dec 1.420) | 24.50% | 50.55% | 1.56 | 1.92 | 0.71 |
| 11 hour 04 | 39.84% | 1.322 | 24.68% | 48.02% | 1.50 | 1.85 | 0.59 |
| 12 hour 08 | 41.51% | 1.375 | 24.22% | 49.80% | 1.52 | 1.77 | 0.84 |
| 13 hour 12 | 39.29% | 1.376 | 21.13% | 47.66% | 1.38 | 1.78 | 0.98 |
| 14 hour 16 | 39.18% | 1.281 | 25.52% | 47.57% | 1.42 | 1.99 | 0.39 |
| 15 hour 20 | 39.50% | 1.406 | 22.85% | 47.74% | 1.74 | 1.70 | 0.72 |
| 16 60 largest | 47.81% | 1.523 | 32.13% | 55.94% | 1.72 | 1.96 | 1.06 |
| 27 filled 24 h later | 31.08% | 1.150 | 28.62% | 39.36% (81% of main) | 1.54 | 1.52 | 0.36 |
| 9 monthly fits | 47.06% | 1.475 | 29.53% | 55.50% | 1.23 | 2.45 | 1.14 |
| 28 trees alone M1 | 24.64% | 1.114 | 19.77% | 33.62% | 0.24 | 1.92 | 1.10 |

Ladder: B 1.028 and E 0.266 to 29 December (A = 1.420).

### Block 4b: regression and sister books

- Sister books rebuilt hourly on the filled tables (hourly sums agree with her daily `book()` to 3e-8): neutral 13.98% a
  year, Sharpe 0.91; trend 15.45%, 0.92; mean coin -1.58%; Bitcoin (perpetual) 42.0%, 0.77.
- Weekly regression, 155 weeks from 10 Jan 2022: constant 0.576% a week = **30.03%** a year (x 365/7) = 74.6% of the main
  form; **t 2.34** (4 lags, small-sample factor). Slopes: neutral 0.81 (t 5.5), trend -0.01, mean coin -0.03. R2 0.24.
- Own beta of the main form -0.004.

### Block 6: ladder, rank test, ranking by year, left out, parts against the published outcome

- Ladder, 00:00, net, 8 Jan 2022 to 29 Dec 2024: A 1.420, B 1.028, C 1.396 (1.380 daily, 1.412 half way), D 0.907
  (0.802, 1.012), E 0.266. Steps A to B -0.39, B to C +0.37, C to D -0.49. D0 0.549 / 0.711.
- Rank test (common coins, net of beta): ours 0.0752, her trees 0.0849, difference -0.009, one-sided p 0.75, 156 weeks.
  C - D = 0.489 is not above 0.5, so it does not decide.
- Ranking by year (6,533 decisions): 2022 0.0443, 2023 0.0381, 2024 0.0318.
- Without the ten best days 18.35% a year. Without SOL, RUNE, INJ 23.94% = 59.5% of the main form.
- Parts against the published outcome (1,089 parts at 00:00, unfilled): signed mean **0.442 bp a day**, mean size 0.856,
  largest 66.5; unfilled 43, late exits 77, ended 51 of 42,360 coin-parts. Spread before beta less net of beta 5.0 bp
  a week. The whole signed gap is the funding unit: with funding as the plain sum of rates it is -0.005.
  A fault of mine, found and mended before the result was opened: my check (and the yearly rank correlation) charged an
  ended coin funding stamps after its last trade. Before: 0.720 bp a day (would have failed), ranks 0.0454 / 0.0382 /
  0.0321, rank test p 0.74. The engine of the books did not have this.

### Block 7: hurdles and verdict (own figures, before comparison)

| hurdle | own figure | floor | met |
|---|---|---|---|
| 1 | Sharpe 1.380 / 1.170 at 10 bp | 1.3 / 0.9 | yes |
| 2 | safe form 14.62% a year, loss 25.5% | 15%, 50% | **no** |
| 3 | 2024 Sharpe 0.711 | 0.8 | **no** |
| 4 | 60 largest 1.523 | 0.8 | yes |
| 5 | t 2.34, constant 75% of main; rest 12.85% (32% of main), Sharpe 0.644 | 2.0, 50%; 50%, 0.8 | **no** (rest book) |
| 6 | 18.35% without ten days; 59.5% without three coins | 0; 50% | yes |
| 7 | lowest hour 1.281 | 0.8 | yes |
| 8 | 0.044 / 0.038 / 0.032 | above 0; 2024 at least 0.021 | yes |
| 9 | spreads and D0 exact; money 0.442; C - D 0.489 (no test); late fills keep 81% | | yes |

**Verdict: STOP** (not SUSPECT): hurdles 2 and 5 of the gate are missed, and 3.

## Comparison (opened after blocks 1 to 7 were written)

**Agrees with named differences.** Same yes or no at hurdles 1 to 8. Hurdle 9 differs by one open reading, and with it
the verdict word: mine STOP, the run's SUSPECT. Under both the gate is missed by hurdles 2 and 5; no read.

| form | return own / run | Sharpe own / run | daily correlation |
|---|---|---|---|
| main | 40.251 / 40.251% | 1.3800 / 1.3800 | 1.00000 |
| main 10 bp | 34.136 / 34.136% | 1.1697 / 1.1697 | 1.00000 |
| safe | 14.619 / 14.619% | 0.5350 / 0.5350 | 1.00000 |
| cap alone, forced alone | 32.51, 22.65 / same | 1.242, 0.742 / same | 1.00000 |
| rest book | 12.854 / 12.807% | 0.6437 / 0.6414 | 1.00000 |
| known part | 30.737 / 30.626% | 1.0212 / 1.0180 | 0.99994 |
| six hours, 60 largest, late, monthly, trees alone, B, E, C, D0 | equal | equal | 1.00000 (E 0.99999) |
| D daily | 10.13 / 9.80% | 0.802 / 0.777 | 0.99939 |
| D half way | 11.26 / 11.07% | 1.012 / 0.995 | 0.99969 |

Also equal: published spreads; money check 0.4419; regression (30.03%, t 2.342); without ten days and three coins;
forced closings 644 and 642; traded a day; 95% interval 0.469 to 2.368; Bitcoin.

### Every difference and its cause (each reproduced to the last digit unless said)

1. **D, and with it C - D: 0.489 own, 0.510 run. Decides the word.** I took her `z` of the trees' score over her 60 (as
   `crypto_learn.py` makes it) and cut to the common coins; the run takes `z` over the common coins. With the run's
   reading my code gives 0.77723 and 0.99528, no day apart. Plan line 81 names `z` for C and D without saying over whom;
   my own note (A13) had flagged it. **The run's reading is the better one**: C to D is called the forecasts' step, so
   the ranking set should be the same in both. But the plan did not settle it, and the verdict word hangs on 0.010.
2. **Rest book:** the run keeps signals and final score in single precision, I in double. In single precision: 0.12807,
   no day apart. Either fits plan line 80.
3. **Known part:** the run takes the mean of the eight ranks in single precision (as `with_mix` does), I in double;
   ties differ. The run's way: 0.30626 / 1.01799, no day apart. The run is better supported.
4. **Rank test** (p 0.749 own, 0.750 run): the run takes the beta mean over the common coins (I: over step 4, which "as
   in section 6" says) and whole weeks only (154; I had the 156 with stubs, against "whole weeks"). With both of its
   choices: 0.07698 / 0.08571, p 0.7504.
5. **Ranking by year** (2022 0.04433 own, 0.04446 run): the run's outcome is that of `readings.fills`: an ended coin
   pays 3 x (10 bp + half-spread) and funding runs on to the 168th hour. Reproduces 2023 and 2024; 0.0001 left in 2022,
   presumably its wait for an entry (not reproduced).
6. **Leftovers "ended"** 51 own, 12 run: I counted coin-parts whose exit finds no later trade, the run closed
   positions. **Money lost in closings** 3.736 own, 3.759 run: share of equity at the hour, or at the day's start.
7. **Closings owed to an old entry price** (safe): 483 own at first, 478 run. My fault: a part the cap left at nothing
   counted as the coin's last part. Mended after the result was open (no book figure moves): 478.

### Was unclear in the plan

Line 81 (`z` for D over whom); line 110 and section 6 (beta mean over which coins in the rank test); line 80 (precision
of signals, mean and score); line 82 points to two notes, one of which the checker may not open before his figures.
The verdict rests on 9.3, a test whose trigger (0.5) lies 0.01 from both readings.

### Not recomputed

SPY, size classes, long and short side, months, years without the holes, the stress, the worst fifth's falls, shares
of missing signals, and the figures in the result text that are the skeptic's (13% to 20%, 19.5%, the ranks by year of
the rest book).

## Rows for `trials.csv` (to be entered by the lead)

All: ml_coin_week_rank, step 1, role "recheck" (no new version), 29 Dec 2026, 2022-01-08 to 2024-12-31 unless said.

| forms | what |
|---|---|
| 1, 2 | published spreads again |
| 3 to 8, 9 to 18, 26, 27, 28 | recheck of the run's forms (B and E also to 29 Dec) |
| 19 to 25 | B, C, D, D0 (C and D end 29 Dec; D0 2 Jul 2021 to 29 Dec 2024) |
| diagnostics after the result was open | D with z over common coins (daily, half way); rest and known in single precision; rest and known with the 30-day median opened; main with a single-precision score; rank test and ranking by year with the run's choices; parts gap taken apart (funding unit, late funding, ended cost) |

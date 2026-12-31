# crypto-r09, second recheck (rebuilt rate, bill, spread)

Code: `scripts/research/center/crypto/r09_check2.py` (`all`, then `compare`). 2021-2024 only. No mean or sign of a move.

## Own figures (saved before the lead's files were opened; condensed here)

A. 33,265 stamps rebuilt. Fit at 0 minutes, median |expected - paid| bp, without / with hours/8:
2 h 2022 0.28 / 9.2; 2 h 2023 0.45 / 11.2; 4 h 2022 0.50 / 7.1; 4 h 2023 0.31 / 5.5; 4 h 2024 0.25 / 2.6; 8 h 0.10-0.17 (same).
So 2 h and 4 h: without. 2 h 2021 (6 stamps) fits neither (1329 / 152).

| minutes ahead | 60 | 15 | 5 | 1 | 0 |
|---|---|---|---|---|---|
| paid <= -0.3% (n 2547): median error bp | 15.3 | 3.9 | 1.3 | 0.3 | 0.3 |
| same, 90% | 182 | 149 | 147 | 145 | 144 |
| expected <= -0.3%: stamps | 2734 | 2637 | 2579 | 2553 | 2550 |
| of these paid <= -0.3% | 85.2% | 95.1% | 98.1% | 99.1% | 99.1% |
| of these paid <= -0.2% | 98.5% | 99.7% | 99.8% | 99.8% | 99.8% |

B. sd and error by day in bp:

| years | cases / days / contracts | expected / paid % | -5..+1: sd, error | +1..+15: sd, error |
|---|---|---|---|---|
| 2021-23 | 1640 / 529 / 159 | -1.544 / -0.799 | 155.8, 6.72 | 303.5, 8.36 |
| 2024 | 688 / 205 / 112 | -1.001 / -0.782 | 126.1, 7.54 | 197.4, 7.20 |
| all | 2328 / 734 / 208 | -1.384 / -0.794 | 147.6, 5.23 | 276.4, 6.26 |

C. Half spread bp, 60 stamps, middle / mean / ratio of means: reference 1.49/1.94/1.00; -6..-5 1.50/1.89/0.98;
-1..0 1.44/1.90/0.98; 0..15 s 2.51/2.84/1.46; 15..60 s 1.68/2.11/1.09; 1..2 1.52/1.98/1.02; 5..6 1.39/1.89/0.97;
10..15 1.30/1.83/0.94; 30..60 1.43/1.89/0.97. Other method (quote at each second): means within 0.03 bp.
D. Round trip on the 60 stamps, middle / mean bp: form 1 13.1 / 13.9; form 2 12.9 / 13.8 (exact fill minutes: the same).

## Comparison

- **Rebuilt rate: identical.** 33,265 joined, correlation 1.000000 at every lead, largest gap 0.000 bp. Tables of the lead equal.
  2 h 2021 is OMGUSDT 11 Nov 2021: paid -2.4% each time, premium -12 to -26%. A cap, not the formula.
- **Bill:** with the lead's sign draw every sd, 1 in 100 and worst case equals his (155/304, 126/197, 147/277 bp); errors
  agree to 0.05 bp. His cases 2327, mine 2328: **TRBUSDT 29 Aug 2023 16:00** (expected -0.40%, paid -0.06%). Fault 1. I am right.
- **Spread:** all nine windows equal (middle, mean, ratio). Dollars at best: his USD 298 is the thinner side, geometric
  time mean; arithmetic 587; mean of both sides 1,864. "About USD 300" depends on that definition.
- **Carried round trip:** I reproduce his 14.8 / 14.6 bp (<= -0.3%, 2021-23 / 2024) from my own windows.
- **Raw check:** store five-minute dollars against raw minute files, 16 stamps, gap below 1e-7.

## Faults

1. `r09_bill.py` filters `k.day >= 1e6`, but `r09_count.py` fills `day` only where |paid| >= 0.1%. The case list drops
   stamps by the rate paid AFTER the order (look-ahead). Effect here: 1 case. The line must compute dollars for all stamps.
2. Same kind, at the source (`r09_draw.py`): premium days were fetched only for stamps with |paid| >= 0.1% and USD 100,000
   in the last five minutes. 11 of 2,328 cases are present only because another stamp drew their day; like cases on
   undrawn days are missing and cannot be counted from these files. Probably small, not shown. Before the first look:
   draw by something known in advance (all coin days, or a premium-free rule).
3. **Largest loss depends on the one sign draw.** His 9% (form 1) and 15% (form 2) middle reproduce; over 30 other sign
   draws the middle runs 8-17% and 8-25%, 1 in 10 14-29% and 15-42%. Quote a range over many draws.
4. The loss is computed at the pool's rate (about 582 cases a year) but printed beside 688 and 7,552. Rough, my signs,
   7,552 a year: form 1 middle 32% (net 0), 18% (net 5 bp); form 2 98% and 49%. Not "9%" and "15%".
5. `r09_spread.py` also multiplies by quotes/table = 0.53 (2023-24 stamps, put on 2021 too). The page names only the minute
   factor. Without it the round trip is about 19 bp instead of 14.8 (cost rule of the first look).

No fault found: minute boundaries of premium bars, first prices and dollar filter; no premium bar after a stamp used;
no signed mean; spread arithmetic; depth formula.

## Unclear in the page

- Interest (0.01%) and clamp (0.05%) not stated; caps not mentioned. Without caps the mean expected rate is twice the
  mean paid (-1.54 against -0.80%), and "lowest expected first" ranks by an amount never paid.
- Which hour of the hourly table (program: bar ending one hour before the stamp; bar at the stamp gives 14.4-14.6 bp),
  and the 0.53 level. Which sample decides the formula (program: |paid| >= 0.1%). "Dollars at the best price": which side.

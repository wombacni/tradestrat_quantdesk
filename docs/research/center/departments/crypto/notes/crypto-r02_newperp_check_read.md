VERDICT: agrees with named differences. Both words are NOT SHOWN. All 270 cases, the claim, both gates' figures of the read, forced closings and both accounts are the same; two small differences, both from my first program; the program of the quant follows the plan.

# Checker: the one read of `cr_new_perp_short`, 1 January 2025 to 30 November 2026

29 December 2026. Order of the head: `departments/crypto/JOURNAL.md`, log, 02:18 UTC; row in `locked_reads.csv`; plan `2d8863fcc331...` at `f7fe5370a3`, hash and files checked before the start.

## A. The read

`run.py build read`, then `run.py step2`, once each, 02:19:40 to 02:20:44 UTC, both exit 0, nothing changed. The bench's rehearsal (`scripts/nl/bench/rehearse.py`) takes a panel reader of the bench and does not fit this program; the order named these two commands only.
**Word of the program: NOT SHOWN** ("no find, no name").

## B. Own figures (checker's program, `second read`)

**I had seen the printed page of the program before I computed these**, so they are a recomputation by other code, not blind. Written before `step2_cases.csv` or the page file was opened. After step 1 I had read some lines of `cases.py` and `book.py` to find the causes of two differences.

**My word: NOT SHOWN** (mean above zero, p 0.480 above 0.10; mean without the three best below zero).

| | n | mean % | weeks | error | t | one-sided p |
|---|---|---|---|---|---|---|
| net, hedged: the claim | 270 | +0.139 | 74 | 2.711 | 0.051 | 0.480 |
| 2025 | 228 | -1.023 | 50 | 3.034 | -0.337 | 0.631 |
| 2026 | 42 | +6.446 | 24 | 5.682 | 1.135 | 0.134 |
| lead over the same coins four weeks later, before costs | 270 | +0.716 | 74 | 3.180 | 0.225 | 0.411 |
| lead over old coins on a like day, before costs | 261 | -1.611 | 74 | 3.121 | -0.516 | 0.696 |
| without the week that adds most (20 Jan 2025, 6 cases, sum 2.09) | 264 | -0.649 | 73 | 2.653 | -0.244 | 0.596 |
| without the 7 cases open on 10 October 2025 | 263 | -0.056 | 74 | 2.766 | -0.020 | 0.508 |

Without the three best cases -0.678%. 242 to the exit, 28 forced closings (26 in 2025, 2 in 2026), no pause, no end.
Split: price of the short +2.147, price of the ten -1.137, funding -0.559, costs -0.312; before costs +0.450. No stored book (0 of 270), so 48,000 dollars everywhere. Mean half-spread at the fill 3.7 bp.

| Account | taken / without a place | money a year % | largest loss % | 2025 money / loss from the top | 2026 money / loss from the top |
|---|---|---|---|---|---|
| fully paid | 224 / 46 | +2.39 | -59.3 | -22.5 / -59.3 | +27.1 / -52.7 |
| loan, twice the stake (75 of 270 forced) | 234 / 36 | +5.90 | -83.6 | -8.4 / -83.6 | +19.7 / -63.0 |

Money a year: here days / 365. 270 cases; three names under 10 million (ZKJ, CHIP, PREDICT); nine cases without an old coin on a like day.

## C. Comparison with `step2_cases.csv`, `step2.json`, `step2_daily.csv`

**Case by case** (270 against 270, none on one side only; same ending for each, 242 exit and 28 forced; same "known", same cases taken by the account):

| Column | compared | within 0.01 points of a stake | largest difference |
|---|---|---|---|
| net, before costs, price of the short, price of the ten, funding, costs, four weeks later | 270 | 270 | below 0.000001 |
| like day, before costs, first figures | 261 | 258 | 0.209 (PIPPINUSDT) |
| like day, before costs, second figures | 261 | 261 | below 0.000001 |

| Figure | mine, first | quant | mine, second (`second third read`) |
|---|---|---|---|
| cases, mean %, error, t, p | 270, +0.139, 2.711, 0.051, 0.480 | the same | the same |
| word | NOT SHOWN | NOT SHOWN | NOT SHOWN |
| lead over old coins % (p, cases) | -1.611 (0.696, 261) | -1.594 (0.695, 261) | -1.594 (0.695, 261) |
| account fully paid: a year, largest loss, ratio | +2.39, -59.3, 0.048 | +2.39, -59.3, 0.049 | +2.39, -59.3, 0.049 |
| account with loan: a year, largest loss, ratio | +5.90, -83.6, 0.071 | the same | the same |
| daily series of the account: correlation, largest daily difference | 0.9995, 0.0161 | | 1.0000, 6e-16 |

Every other figure of section B agrees to the digits printed. The loan has no daily series in the program's file (`gain_2x` is costs twice), so only its summary and years were compared.

**The differences and their cause**

1. **Comparison 2: BERA (8 Feb 2025), MELANIA (22 Jan 2025), PIPPIN (26 Jan 2025).** I let the old coin's day lie between 26 and 29 December 2024, its seven days ending in 2025; the program asks that its decision lie in the period. The plan says the decisions of 25 to 31 December 2024 "fall in neither and are lost", so **the program is right**. No gate, no word.
2. **29 and 30 June 2025, daily series.** DMCUSDT was closed by force in the 5-minute bar that opens at 00:00 of 30 June; my program booked it at the bar's opening, so on 29 June. **The program is right.** Sum, largest loss and money a year are not touched.

Raw zips checked for the read, outside both loaders' tables: price of the short of SXT, MUSDT and 币安人生 (MUSDT rose 101% and paid the funding until its forced closing), their funding payments, and the first 5-minute high of 0G beyond the level (82.67 hours after the fill, as booked).

## D. What 2025 and 2026 bring that 2021 to 2024 did not (my own look at the files)

- **Funding every hour:** 84,327 hourly rows in the files of the listed contracts; 18 cases have payments one hour apart in their week. Heaviest sums of rates in a case week: MUSDT -35%, HUSDT -27%, NEWTUSDT -25%, BIRBUSDT -22% (the short pays).
- **Funding stamps** run up to **1,002 ms** late, not "up to 50 ms" as the plan says. None lies before its hour, so flooring to the hour holds.
- **Jumps beyond threefold** in one step: 27 in the listed contracts, **none inside a case week** of the short or its ten. SIRENUSDT (17 April 2026) lies in the ten of two comparisons, as the page says.
- **A symbol back after a long pause in another unit or as another thing:** MDT (x1,501, after 888 days), NU (x23), ANT (x11), LIT (x6.3), AERGO (x5.8), PUMP (x0.11). None held in a case. Their days with trades from the earlier life count towards the 60 days.
- **Contracts that end:** 116 listed contracts stopped trading in 2025-26, 38 of them had been cases; none within its case week (no end, no pause among the 270).
- **Names in Chinese letters:** five, all cases, files complete (+0.20, +0.12, +0.43, +0.26, +0.24).
- **Missing funding files** for a held contract: none. **Hours without a Bitcoin trade:** none. **Stored books:** none, so impact rests on 48,000 dollars in all 270.
- Kline stamps are milliseconds throughout.

## E. Unclear in the plan

- "Only days whose seven days end inside the period": whether the old coin's decision must lie inside too (difference 1).
- "Files run up to 50 ms late": they run to 1 second in 2025 and 2026.

## F. Not recomputed

Every line "beside it" of the page that was not ordered (known and new, short alone, Bitcoin alone, costs twice, 10 bp, maintenance 10%, fill a day later, names to November 2025, cases taken, crash hour), deviation, time in the market, turnover, "to pay in", the interval of the ratio. No file of December 2026 or later was opened.

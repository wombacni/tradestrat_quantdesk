VERDICT: agrees with named differences. All 282 cases, D1, D2, mean, p, forced closings and the account are the same; two differences, in a comparison without a gate and in one shown account line, both from my first program; the quant's program follows the plan.

# Checker: `cr_new_perp_short` step 1 (2021 to 2024), recomputed

29 December 2026. Own program `scripts/research/center/crypto/checker/r02_newperp.py`, from the raw monthly zips to 2024-12.
The section below was written **before** any program file, result page or `step1*` file was opened.

## A. Own figures (first and only run before the comparison)

282 cases (12 names under 10 million; DEXE, HIVE, DF, PHA outside the period). 17 forced closings, 1 end (BTCSTUSDT), 0 pauses, 264 to the exit. Net per case in percent of one stake.

| | n | mean | weeks | error | t | one-sided p |
|---|---|---|---|---|---|---|
| net, hedged (D1) | 282 | +1.374 | 119 | 2.077 | 0.662 | 0.255 |
| D2: before costs, case less same coin 28 days on | 256 | +1.306 (+2.299 against +0.994) | 115 | 2.735 | 0.477 | 0.317 |
| comparison 2: less old coin on a like day | 277 | +1.024 | 119 | 2.162 | 0.473 | 0.318 |
| without the week that adds most (4 Nov 2024, 7 cases, sum 2.81) | 275 | +0.386 | 118 | 1.879 | 0.205 | 0.419 |
| short alone | 282 | -0.497 | 119 | 2.078 | -0.239 | 0.594 |
| against Bitcoin alone | 282 | +0.754 | 119 | 2.065 | 0.365 | 0.358 |
| known coins | 143 | -1.907 | 79 | 2.432 | -0.784 | 0.782 |
| new coins | 139 | +4.750 | 71 | 3.432 | 1.384 | 0.085 |
| maintenance 10% (20 forced) | 282 | +0.708 | 119 | 2.140 | 0.331 | 0.371 |
| costs twice | 282 | +1.050 | 119 | 2.077 | 0.506 | 0.307 |
| 10 bp and twice the spread | 282 | +1.094 | 119 | 2.077 | 0.527 | 0.300 |
| fill a day later | 282 | +1.295 | 119 | 2.241 | 0.578 | 0.282 |

Median +8.24; share won 68.8%; without the three best +0.777. No case open on 10 October 2025.
Split of the mean: price of the short -0.123, price of the ten +2.197, funding short -0.171, funding ten -0.204, costs short -0.203, costs ten -0.121. Before costs +1.699.

| Year | cases | mean | median | won % | forced | D2 (pairs) |
|---|---|---|---|---|---|---|
| 2021 | 49 | +0.12 | +8.24 | 69.4 | 3 | +0.61 (48) |
| 2022 | 20 | +3.38 | +6.72 | 70.0 | 0 | +5.20 (20) |
| 2023 | 92 | -1.32 | +6.40 | 65.2 | 7 | -2.74 (92) |
| 2024 | 121 | +3.60 | +11.26 | 71.1 | 7 | +4.72 (96) |

Ten largest: DRIFT 58.6, COW 58.4, SWELL 53.8, BAN 51.7, GRASS 47.2, BIGTIME 43.4, OP 41.5, CATI 41.2, CELR 40.4, ARPA 40.4.
Ten smallest: MOCA -114.2, XAI -105.2, ONE -103.7, PNUT -103.6, RAY -102.8, RARE -99.1, GAS -97.7, ORDI -97.7, POLYX -97.6, FRONT -97.4.

| Account | taken / skipped | money a year % | largest loss % | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| as planned | 260 / 22 | +9.99 | -37.0 | -1.1 | +8.0 | -20.9 | +53.9 |
| maintenance 10% | 261 / 21 | +6.33 | -44.6 | -14.5 | +8.0 | -21.0 | +52.7 |
| 10 bp, twice spread | 260 / 22 | +8.16 | -39.1 | -2.6 | +7.4 | -23.2 | +51.0 |
| loan, twice the stake (50 forced of 282) | 263 / 19 | +22.94 | -51.2 | +11.8 | +12.1 | -39.2 | +107.1 |
| hour of the crash (4 hours, 6 closed) | 260 / 22 | +10.10 | -36.8 | -3.2 | +10.6 | -20.9 | +53.9 |

Year columns: change of marked equity over 25,000. Largest loss: hourly marks, from the highest point. Crash hours (mean listed coin -15% or more): 23 Feb 2021 08:00, 19 May 2021 12:00, 7 Sep 2021 14:00, 11 May 2022 12:00.

Choices where plan and "I take" are silent or thin: funding price = close of the hour ending at the floored stamp; hole also checked for the fill hour; after a pause reopens beyond the barrier the ten go at that hour (none occurred); loan: impact on an order of 5,000; comparison 2: the old day's seven days must end after 1 Jan 2021 and by 31 Dec 2024.

## B. Comparison with `step1.json`, `step1_cases.csv`, `step1_daily.csv` and the result page

Frozen plan hash `2d8863fc...` as in `frozen.csv`; plan, settings and `newperp/` unchanged since `f7fe5370a3`; `universe.csv` hashes to `cc452af7283fe1ff`, the `source_sha256` of the settings.

**Case by case** (282 against 282, none on one side only; same ending for each: 264 exit, 17 forced, 1 end):

| Column | cases compared | within 0.01 points of a stake | largest difference |
|---|---|---|---|
| net, before costs, price of the short, price of the ten, funding, costs, short alone | 282 | 282 | below 0.000001 (the file's rounding) |
| four weeks later, before costs | 256 | 256 | below 0.000001 |
| like day, before costs | 276 | 276 | below 0.000001; one case only on my side (below) |

Cases the account took: the same 260. Daily series of the account: correlation 1.0000, largest daily difference 7e-10; monthly 1.0000.

| Figure | mine, first | quant | mine, second |
|---|---|---|---|
| cases / forced | 282 / 17 | 282 / 17 | same |
| D1, mean net % | +1.374 (t 0.662, p 0.255) | +1.374 (t 0.662, p 0.255) | same |
| D2 % | +1.306 (p 0.317, 256) | +1.306 (p 0.317, 256) | same |
| lead over old coins % | +1.024 (p 0.318, 277 cases, 119 weeks) | +1.030 (p 0.318, 276, 118) | +1.030 (p 0.318, 276, 118) |
| account: money a year % / largest loss % / Sharpe | +9.99 / -36.96 / 0.373 | +9.98 / -36.96 / 0.373 | same |
| crash-hour line: a year / loss / taken | +10.10 / -36.81 / 260 | +10.19 / -36.69 / 261 | +10.19 / -36.69 / 261 |

Every other line of the page (years, known and new, without the best three and the top week, costs twice, 10 bp and twice the spread, maintenance 10%, fill a day later, short alone, Bitcoin alone, loan, account with costs twice, cases taken, without missing funding files) agrees to the digits printed.

**The differences and their cause**

1. **GMTUSDT, 17 March 2022, comparison 2.** I found a like day, WAVESUSDT 1 March 2022; the program finds none. 28 February has no bars (the 72-hour hole), and my program took the last close before the hole as "the close of the day before", a move over several days. The program leaves such a day out. **The program is right** ("close over the close of the day before"). Cause: my fault. No gate.
2. **Hour of the crash, account.** My first program closed the open positions but kept their places taken until the planned exit, and kept the exit costs of the planned exit. The program frees the place and charges the costs of that hour. **The program's reading is the natural one**; the plan does not say. Six cases closed in both; one more case finds a place. Shown line only.
3. **Money a year,** 9.99 against 9.98: I divide by four years, the program by days / 365. Neither is wrong.
4. **The column "like day" of `step1_cases.csv`** holds the decision date (the day after the like day), not the day named. A label, no figure.

Raw values checked against the zips: DRIFT entry and exit closes and its 42 funding rates (sum -0.02052), the entry closes of PNUT and MOCA, the files that are missing for ICP, TLM, BNX funding (they start at the relisting).

## C. Unclear in the plan (no effect on the two gates)

- "Close of the day before" when that day has no bars (the holes of 2022).
- Crash hour: whether the closing frees a place, and which exit costs are charged.
- "Rate x close of that hour": the hour ending at the stamp or starting there. Both programs took the ending one; the program was written after my list, so this agreement is not independent. The same holds for every other point of section 10 and of "I take".
- "Money a year": over calendar years or days / 365.

## D. Not recomputed

Deviation, time in the market, mean exposure, turnover, "to pay in", the interval of the Sharpe ratio, the doubled-stake daily series; the made-up worlds and the power table; `names.csv` (taken as given, `names.py` not run); the remarks about holes case by case; the reduced book tables against the raw book files. No file dated 2025 or later was opened.

# crypto-r03: checker's count of the funding gap (29 December 2026)

Code: `scripts/research/center/crypto/checker/r03_checker_{bn,a,b,s3,cmp,cmp2}.py`. Written from the brief; the lead's files were not opened before my figures (both tables below) stood here.

**Result: the deciding figure agrees within 1 point a year (five widest, single Mondays, 2026: mine 72.0, his 72.9; both above the bar of 42 for single days). Not every other figure does (2025: 83.9 against 88.1); every gap is named below.**

## Readings where the brief was silent, part A
- calc_time rounded to the minute; a day = payments after 00:00 to the next 00:00. 31 Dec 2024 left out (its last Binance payment is in a 2025 file).
- Sums brought to 24 hours whenever a day counts (also 23 h days); before 8 June 2023 only the 00/08/16 rows.
- Binance day needs dollars > 0 and a full day of payments (as in part B) (ended contracts, e.g. RNDRUSDT, keep flat zero-volume bars with 0.01% payments). RNDR/RENDER: the symbol with volume.
- Hyperliquid day dollars = last state of the day, not scaled up in the hole months. 14-day median ends with the day. 7-day mean = 7 calendar days all present; volume test on its last day. Ceiling: coin needs 10 of 14 counted days, block assigned by its middle.
- kDOGS, kNEIRO matched to DOGSUSDT, NEIROUSDT (quoted per unit; prices agree). 17 Hyperliquid names without a Binance file in the store; no name fails the 2% price check.

## Part A figures (points a year, one leg)
| | 2023H1 | 2023H2 | 2024H1 | 2024H2 |
|---|---|---|---|---|
| middle abs gap | 34.47 | 27.08 | 8.96 | 5.98 |
| five widest | 94.12 | 73.37 | 60.23 | 36.09 |
| ten widest | 76.54 | 61.11 | 50.22 | 30.02 |
| ten: share Hyperliquid dearer | 0.015 | 0.378 | 0.868 | 0.815 |
| coins counting at end / on both | 23 / 28 | 78 / 84 | 88 / 119 | 124 / 142 |
| ceiling / 2, 14 starts (min-max) | 33.2-43.3 | 26.3-28.9 | 20.2-22.7 | 12.7-13.1 |

Funding against `hyperliquid_perps` (BTC, ETH, ATOM, DYDX, MATIC): 13,504 shared payments each, correlation 0.9998-0.99995, middle difference under 0.001 bp, largest 0.9 bp, sums 0.999-1.005; 301 hours of the hole are missing from the table.

## Readings, part B
Payments as in A; Binance day full = first payment by 08:00, one at 24:00, no gap over 8 h (the interval label is no test on a day of change). Hyperliquid at least 13 hours, brought up to 24; dollars = last state. The five of the day before are followed whether or not they still count. Pair figures booked to the later drawn day. Names by name; kDOGS, kNEIRO as in A.

## Part B figures
| | 2025 | 2026 | 25H1 | 25H2 | 26H1 | 26H2 |
|---|---|---|---|---|---|---|
| drawn days used | 52 | 38 | 26 | 26 | 26 | 12 |
| middle abs gap | 6.28 | 5.77 | 5.56 | 7.00 | 6.36 | 4.58 |
| five widest | 83.93 | **72.01** | 64.68 | 103.17 | 78.54 | 57.86 |
| ten widest | 59.23 | 52.94 | 48.00 | 70.46 | 57.46 | 43.16 |
| yesterday's five, same side | 10.40 | 7.74 | 7.58 | 13.11 | 9.57 | 3.77 |
| Hyperliquid dearer: ten / all | .706/.636 | .542/.615 | .773/.612 | .638/.658 | .485/.598 | .667/.656 |
| beyond 20 stays beyond 20 | .252 | .223 | .171 | .307 | .234 | .176 |
Refetch of 2025-01-06, 03-10, 06-02 from the bucket: 13,296 coin-hours, rate and dollars identical.

## Faults and traps found (before the comparison)
1. **`day_ntl_vlm` is a rolling 24-hour figure, not "since 00:00 UTC"** (data sheet and brief are wrong): 48% of hourly steps within a day fall (2023-24). The last state of the day is still that day's dollars.
2. **All ten drawn days from 28 September to 30 November 2026 hold only 4 to 12 hours** (every coin). Source or loader: not verified. With 13 hours they drop; 2026H2 rests on 12 days. Five widest 2026: 72.0 (at least 13 h), 76.3 (9 h), 98.3 (4 h).
3. The 13-hour rule lets listing days in: 0G, 22 September 2025, 14 hours brought to 24 gives -1,611 points and lifts 2025H2 five widest from 90.7 to 103.2. 2026 untouched.
4. Ended Binance contracts keep flat bars with 0.01% payments (RNDRUSDT): dollars > 0 needed. Partial Binance days (listing, end) need dropping: with any payment 2025 five widest 88.1.
5. Names: no two-coins case proven (LIT: by my memory, not checked, Binance had Litentry before Lighter; Hyperliquid lists it only later). About to be taken off: OM, TON, TST, ZEREBRO (2026), FTM, NEIROETH, OMNI (2025). Five widest 2026 without OM, TON, TST, ZEREBRO: 66.1; without coin-days within 42 days of an end: 67.0.

## Against the lead's figures
`notes/crypto-r03_look.txt` did not exist when I compared; I ran his `r03_look.py look` myself (read only, output in the scratch folder).

| Figure (points a year) | mine | his | cause |
|---|---|---|---|
| five widest, 2026 | 72.0 | 72.9 | partial Binance days |
| five widest, 2025 | 83.9 | 88.1 | partial Binance days (LINEA, MELANIA, OMNI, a few coin-days) |
| five widest, 25H1 / 25H2 / 26H1 / 26H2 | 64.7 / 103.2 / 78.5 / 57.9 | 71.2 / 105.1 / 79.8 / 57.9 | the same |
| yesterday's five, 2025 / 2026 | 10.4 / 7.7 | 11.7 / 7.5 | the same, and flat bars of ended contracts |
| middle gap, 2025 / 2026 | 6.3 / 5.8 | 6.8 / 6.0 | pooled median against mean of daily medians |
| beyond 20 stays, 2025 / 2026 | .25 / .22 | .26 / .20 | pooled against mean of daily shares, a last day counted as nought |
| days of 2026 / 26H2 | 38 / 12 | 48 / 22 | **his counts include 10 Mondays without data** |
| coins counting a day, 2026 / 26H2 | 108 / 102 | 86 / 56 | the same (zeros in his mean) |
| 2024H2 drawn Mondays: beyond 20 stays | .35 | .24 | pooled against daily mean (.26) and the empty last day |
| 7-day five widest, 23H1-24H2 | 94.1 / 73.4 / 60.2 / 36.1 | 94.5 / 74.7 / 61.4 / 36.2 | **his volume median** (below) |
| 7-day ten widest | 76.5 / 61.1 / 50.2 / 30.0 | 76.8 / 62.0 / 50.9 / 30.1 | the same |
| ten: share Hyperliquid dearer | .015/.38/.87/.815 | .01/.38/.87/.81 | rounding |
| ceiling / 2, 14 days, 10 coins | 33-43 / 26-29 / 20-23 / 12.7-13.1 | 42.7 / 27.2 / 19.5 / **11.9** | **an empty last block counted as nought** |

With his choices switched on, my data give his 2025-26 table (middle, five, ten, yesterday's five, stays, coins) to the printed digits. Daily gaps 2023-24: 52,735 shared coin-days, correlation 0.99996, 2 differ by over 10 points (TRB 8 January 2024: he drops a paid hour because the book was empty; EIGEN's first Binance day). Coins on both at half-year ends: mine 28/84/119/142 (June 2023: APT, BCH with 22 hours; end 2024: kDOGS, kNEIRO).

## Who is right
- **Volume median (`r03_count.py`, `r03_count2.py`): his is wrong.** `np.fmin` takes Hyperliquid's dollars alone when Binance has none, so a coin counts before 10 days on both: 695 coin-days, 693 in a coin's first nine days on both. Effect up to 1.3 points.
- **Ceiling (`r03_count.py` section 8): his is wrong.** `shift(-n).iloc[14::n]` leaves a last block of no data that `sum()` turns into 0. 2024H2 is 12.9, not 11.9; I reproduced 11.9 with his formula. The other rows share the code (8b not rebuilt).
- **Partial Binance days (`r03_look.py`): mine.** A full day of Hyperliquid against part of a day of Binance.
- **Empty Mondays (`r03_look.py`): mine.** Its "days with fewer than 24 hours: 0" is printed after they were dropped.
- Medians and shares: both are fair readings; the brief did not fix them.

## Unclear in the plan
Full Binance day; pooled or per-day medians and shares; whether "13 hours, brought up to 24" is meant for listing days (it was written for the 2024 hole); start of the 14-day blocks (ceiling moves by up to 10 points in 2023H1, under 3 later); mapping of kDOGS, kNEIRO; what to do with days the source cuts short.

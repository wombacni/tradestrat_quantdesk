# models-r10: blind check of ca_home_market_closed and ef_deposit_rank

Code: scripts/research/center/models/check/r10_check_events.py (own loaders; no import from r10_*).

## 1. My figures, saved 2026-12-31 22:49 CET before any builder file was opened

| | ca_home_market_closed | ef_deposit_rank |
|---|---|---|
| tested lead a year | 0.80% | 4.47% (46 months); mean block 0.714% |
| ratio / t / point | 0.86 / 1.92 / 1.67 | 1.31 / 0.89 / 1.71 |
| hurts (second line) | +14.0 bp a case (12.64 less -1.38) | +1.07% a block (past alone -0.36%) |
| periods / cases | 60 months (52 used) / 316 | 24 blocks / 1,108 positions |
| first line / pass | yes / yes | no / no |
| largest fall | 1.82% months, 2.22% days | 12.3% days, 9.5% blocks |
| lead by year, % | 17 .49, 18 2.00, 19 -.47, 20 -.04, 21 2.02 | 21 7.66, 22 2.60, 23 3.95, 24 2.94 |
| beside | double cost .53, no best year .50 | double cost .58, no 2021 .53 a block |

Choices made blind: fifth = round(n/5); America with the US day equal to the last home day:
move from the close before d; ordinary day = home open on d and the next weekday (America: also
the day before); ten places by lot, seed 20261231; SPY leg free of cost; months from Jan 2017.
(A fault of my own, block days with different dates lost in the average, was mended before saving.)

## 2. Against models-r10_looks.jsonl

**Home market: agrees; passes on the sheet as built, but thinly.**
- Theirs 0.730% / ratio 0.801 / t 1.791 / hurts 13.35 bp / 316 cases; mine 0.799 / 0.857 / 1.916 / 14.03 / 316.
- 312 cases common, gains equal to 0.15 bp. 4 against 4 differ: three days with 11 to 13 signals for
  10 places, another draw. With their draw I get 0.730% / 0.801 / 1.791 / mean case 11.55 bp.
  Monthly correlation 0.995 with my draw. Neither is right: the sheet gives a seed, not a method.
- Over 200 draws: lead 0.62 to 0.84%, t 1.56 to 1.94, above 1.671 in 96.5%.
- Ordinary days: with their reading of America 8,165 signals and 2,048 refused, as theirs.

**Deposit rank: no pass agreed; the figure differs, cause found.**
- Theirs: block 1.212%, t 1.65, ratio 2.43, hurts +1.58, 1,066 positions. Mine 0.714%, 0.89, 1.31,
  +1.07, 1,108. All 1,066 are in mine with the same side; the 42 more are round against floor.
- With floor mine gives 1.2096%, t 1.652, ratio 2.431, block correlation 1.00000 (rest: price of 01:00
  as close of the bar ending or open of the bar beginning). "Highest fifth" allows both; the builder's
  floor is not in the list of readings. The 21 more shorts lost 23% each in the middle of the mean:
  the figure hangs on a few pumping coins.
- Their "lead a year 63.0%" is mean block times 52, a rate on money at work. The account made 7.6% a
  year (mine with round: 4.5%). Do not quote 63%.
- Largest fall: theirs is measured against the peak (-5.1%, home -2.2%), mine in points of the stake.

## 3. Home card: opening price and closed days
- Daily open against first regular minute bar, all 316 exits: distance mean 0.76 bp, middle 0.00,
  93% within 0.5 bp; signed, the daily file is better for the position by 0.20 bp a case in the mean
  (lead 0.787 instead of 0.799). First bar after 09:30 in 0.6%. No cost fault. The opening auction
  price itself is not in these files.
- Ten cases drawn: nine real closures (Brazil Corpus Christi, India two, Japan two, Korea and Taiwan
  New Year, New Year's Day in France, a Hong Kong typhoon day, unplanned), one hole: Swiss index
  2021-03-03, on which the Swiss fund CSSMI.SW has a price. 2021-05-11 is another. Swiss index 2021
  lacks 18 weekdays against 7 to 12 in other years.
- 41 of 316 cases have the US day equal to the last home day: the "closed" weekday is a US holiday
  too, the home market was not shut while the US traded. Both programs count them; not the card's idea.

## 4. Faults and open points
- **The SPY leg pays no cost** (both programs). Read as a yardstick that is allowed; as a hedge one
  trades, R6 asks 1.3 bp a side: lead 0.566%, t 1.40, ratio 0.63 (their draw), **no pass**. The sheet
  does not say which. The head should decide before the pass is used.
- Unclear in sheet 12: method of the draw, "ordinary day", America on a shared holiday, H = d.
  Sheet 2: rounding of the fifth, meaning of "lead a year".
- Closed days are read from a file known only afterwards (holes, typhoon).
- Coins: the wallet labels were written from August 2022 on, so 2021 carries later knowledge.
- Raw values checked: 316 fund fills against the vendor file (equal), 3 coin entries and exits against
  Binance zips (equal), 6 coin-days of deposits against raw transfers (1.00 to 1.04).
- No look-ahead found in the fills: 15:40 signal, closing price; coins from 01:00 of the next day.

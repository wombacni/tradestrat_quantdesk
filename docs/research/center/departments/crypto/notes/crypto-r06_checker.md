# crypto-r06 step 0: recomputation by the checker (30 December 2026)

Own code `scripts/research/center/crypto/r06_check.py`, from the plan alone. The quant's files were not opened.

## Readings, written before any cost was seen
| # | Open in the plan | My choice (the other reading) |
|---|---|---|
| 1 | h of a coin that left the ranking: the published cost has no value there and charges 20 bp | value of the hourly table for yesterday's contract (20 bp); the other is shown for the hurried check |
| 2 | "the bar opens beyond the limit": which bar | the bar at whose start the order is set: the first one, in F5 every renewal; a later gap through a standing order fills at the limit (fill at that open) |
| 3 | open beyond the limit in the strict reading | same as kind: filled only if the low passes by the margin, price = the open |
| 4 | "one price step" | smallest gap between distinct open/high/low/close of the 24 hours before the moment |
| 5 | reference and waits when the 01:00 bar has no trade | reference = first open from 01:00 to 01:55; waits run from 01:00 (not from the first trade) |
| 6 | no trade at all after the wait | remainder at the last traded close (counted) |
| 7 | "open beyond" at exactly the limit | a touch: price = limit = open, no difference |
| 8 | net position, "share of the capital" | sum of weights held / 2 (gross of the book is 2); an order left out keeps yesterday's weight |
| 9 | "move of the mean coin, 01:00 to 02:00" | equal mean over coins with a perpetual in the ranking that day, last close by 02:00 over first open from 01:00; ten largest by size of move, either sign |
| 10 | "less than a fifth of a position" | same side both days and change below 0.2 of the larger of the two weights; a same-side change above that is counted apart |
| 11 | plus h on the remainder | price = first open x (1 + side x h), fee 5 bp on the reference |
| 12 | size third (by year and third) | thirds by the 30-day median dollar volume among coins with a perpetual that day; a left coin takes yesterday's |
| 13 | first day, 1 January 2022 | no order (no day before), as in the published turnover |

Figures below came after these readings. Cost in bp a trade, weighted by size, all orders, 2022 to 2024.

## Check of the program, and what was left out
- Orders 51,957. Taken at market: **2.361 traded and 16.02 bp a day, 6.79 a trade** with the published half-spread (left coin 20 bp);
  15.61 and 6.61 with the hourly table (reading 1). On the kept orders, reading 1: hurried **6.61**.
- **Left out 130** (0.20% of trading): no open within the hour 49; no trade in 24 hours 44; contract without 5-minute bars 37 (all December 2024). Kept 51,827.

## Six forms
| Form | Kind (decides) | filled by size | 90% of months drawn again | Strict | filled by size |
|---|---|---|---|---|---|
| F1 30 min | 3.38 | 96.6% | 3.00 to 3.77 | 5.91 | 93.5% |
| F2 1 h | 3.32 | 97.5% | 2.92 to 3.72 | 5.91 | 95.3% |
| F3 2 h | 3.30 | 98.2% | 2.84 to 3.79 | 6.00 | 96.4% |
| F4 4 h | 3.36 | 98.7% | 2.92 to 3.81 | 6.01 | 97.3% |
| F5 1 h renewed | 3.15 | 100.0% | 2.92 to 3.37 | 5.68 | 99.9% |
| F6 last close, 2 h | 2.16 | 99.5% | 1.92 to 2.44 | 5.48 | 97.4% |

All six are at or below 4.8 by the kind reading; none by the strict one. Filled at the open (limit already passed): 21% in F1 to F4, 23% F5, 30% F6.

## By the wish (kind)
| Group | orders | share of trading | hurried | F1 | F2 | F3 | F4 | F5 | F6 |
|---|---|---|---|---|---|---|---|---|---|
| strong | 13,656 | 34.93% | 6.65 | 3.33 | 3.27 | 3.40 | 3.50 | 3.16 | 2.16 |
| weak openings | 11,727 | 22.66% | 6.60 | 3.41 | 3.38 | 3.57 | 3.63 | 3.13 | 2.22 |
| closings | 21,391 | 41.89% | 6.58 | 3.40 | 3.31 | 3.06 | 3.09 | 3.15 | 2.14 |
| small adjustments | 5,009 | 0.47% | 6.54 | 4.44 | 4.27 | 4.14 | 4.07 | 3.22 | 2.31 |
| same side, a fifth or more (no group in the plan) | 44 | 0.05% | 6.61 | -0.31 | -0.31 | -0.31 | -0.31 | 0.89 | 0.67 |

Best split with hindsight: 2.16 (F6 for every one of the four groups).

## By year and third of size (kind / strict)
| | hurried | F1 | F2 | F3 | F4 | F5 | F6 |
|---|---|---|---|---|---|---|---|
| 2022 | 6.74 | 2.61/4.98 | 2.89/5.28 | 2.97/5.50 | 2.91/5.52 | 2.93/5.29 | 2.08/5.10 |
| 2023 | 6.60 | 3.28/5.96 | 3.15/6.01 | 3.16/6.25 | 3.54/6.47 | 3.00/5.89 | 2.03/5.76 |
| 2024 | 6.49 | 4.27/6.79 | 3.93/6.44 | 3.78/6.24 | 3.62/6.02 | 3.51/5.85 | 2.39/5.57 |
| smallest third | 6.69 | 3.67/6.34 | 3.59/6.54 | 3.50/6.48 | 3.62/6.70 | 3.39/5.97 | 2.30/5.76 |
| middle | 6.83 | 3.45/6.34 | 3.33/6.34 | 3.30/6.41 | 3.36/6.28 | 3.01/6.12 | 2.02/6.00 |
| largest | 6.32 | 3.03/5.06 | 3.04/4.89 | 3.10/5.14 | 3.10/5.09 | 3.04/4.98 | 2.16/4.71 |

## Net position, F2 kind, before the remainder (share of capital = sum of weights held / 2)
Ten days of largest mean move 01:00 to 02:00 (move; net): 2023-03-03 -9.1%; +2.5%. 2024-06-18 -7.4%; 0. 2024-08-05 -6.3%; 0. 2022-06-14 -4.5%; 0.
2023-05-08 -4.4%; +9.4%. 2022-01-21 -4.4%; 0. 2022-11-28 -4.4%; 0. 2022-05-12 -4.4%; 0. 2022-01-27 -4.2%; +35.7%. 2024-04-19 -4.1%; +3.9%.
Mean size of the ten 5.2%, all against the move. **Largest of all days +35.7%, 2022-01-27** (all 23 buys filled, 12 of 21 sells not). Mean size over all days 2.8%.

## Five orders followed by hand (lot 20261230; bp from the reference; raw archive files agree with the tables to 6e-8, 305 values each)
1. Buy, limit +1.1: the first bar opens at the reference, below the limit: filled at the open in every form, cost 2.00. Strict the same (low -62).
2. Sell, limit +6.6: highs never above +4.6 in 4 hours. F1 to F4 unfilled: 62.3, 85.4, 99.2, 80.7. F5 fills in the third bar at its open -18.4 (renewed limit -21.1): 20.44.
   F6 (limit +4.6) touched in the first bar: -2.61; strict not filled: 99.18.
3. Buy, limit -0.5: low -16 in the first bar: filled at the limit, 1.48; F6 1.98.
4. Buy, limit +0.7: opens beyond: 2.00 in every form.
5. Sell, limit +1.6: high +60 in the first bar: filled at the limit, 0.45; F6 2.00.

## Other readings (only to attribute a gap between two builds; decide nothing)
| | hurried | F1 to F6 kind | F1 to F6 strict |
|---|---|---|---|
| left coin at 20 bp | 6.76 | 3.40 3.34 3.34 3.39 3.15 2.17 | 5.94 5.94 6.03 6.02 5.70 5.49 |
| every gap through a standing order fills at the open | 6.61 | 3.38 3.32 3.30 3.36 3.15 2.16 | 5.88 5.88 5.97 5.97 5.68 5.45 |

## Doubts about the plan
- **Fill at the open for 2 bp** (a fifth to a third of orders): an order that would trade at once is a taking order; here it pays no half-spread and the resting fee.
  The reference is that same trade, so these cost exactly 2.00. Step 1 of the plan sets such an order one step back; step 0 does not.
- The limit is not rounded to the price step. The step is above 1 bp of the price for 56% of orders (median 1.18 bp), h averages 1.6 bp: many limits cannot be placed as computed.
- "46,934 orders" is the count **without** the 5,023 small adjustments; the order definition includes them (0.47% of trading, so costs hardly move).
- The 2022 holes are not one hour at 01:00: 48 to 49 contracts have no bar from 00:00 for whole days (26 to 28 February, 1 to 2 April), in the raw files too (one checked).
- Silent on: h of a left coin, contracts without 5-minute bars, a same-side change of a fifth or more, the denominator of the net position.

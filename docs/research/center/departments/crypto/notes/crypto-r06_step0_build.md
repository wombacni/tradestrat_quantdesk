# crypto-r06, step 0: how the plan was read and built

Quant, 30 December 2026. Program `scripts/research/center/crypto/r06_step0.py`, tests `tests/test_cr_patient_step0.py`, tables `crypto-r06_step0.txt`.
**Section "Readings" was written before any fill or cost was computed.** Known then: counts and sizes of orders only.

## Readings

1. **Ranking:** trees = `M1`, monthly, column of 24 hours. An order is the plain difference of two target weights (no drift), days 2 January 2022 to 31 December 2024, 1,095 days.
2. **Change of contract** while a coin is held (2 orders): one order of the size of the weight change, on today's contract, as in the published cost.
3. **h:** the hourly table's own value of the order's contract at 00:00, so a coin that left the ranking has its true h of that hour. The published cost charges those (0.94% of the trading) 20 bp, because its table was cut to ranked coins. The check of the program uses the published way (16.0); the forms and the hurried order beside them use the true one. Hurried is then 6.61 instead of 6.79 a trade. The other reading could move a form by about 0.2 bp at most.
4. **Last close:** last bar with a trade among the 288 that end by 01:00. **Reference:** open of the first bar with a trade among the 12 that start from 01:00 on. Neither found: left out. A contract that has no row in the 5-minute tables: left out, counted apart.
5. **Opens beyond the limit** is asked only where an order is new: standing forms at the bar that gives the reference, F5 at every bar. A standing order passed over by a later bar is filled at its limit, not at the better open.
   Beyond includes equal. Fee 2 bp there too (kind).
6. **Strict:** always at the limit, never at the better open; low at least the larger of step and 1 bp below the limit. Step = smallest difference between any two prices of the contract's bars in the 24 hours before 01:00 (`price_step` of the desk). Tolerance 2e-7 of the price for 4-byte rounding.
7. **Limits** are not rounded to the price grid (kinder).
8. **Wait of W minutes:** the bars that start from 01:00 to before 01:00 + W, with or without a trade. A bar without a trade fills nothing; F5 then keeps the last close known.
9. **Remainder:** open of the first bar with a trade that starts at 01:00 + W or later, at most 24 hours later; none there: last close seen before; counted.
10. **Signs:** cost = side x (price / reference - 1) + fee; the remainder adds h and 5 bp, both as shares of the reference.
11. **Groups:** turned round = sign changes in one day, whatever the rank. Adjustments of a fifth of a position or more (44 orders, 0.05% of the trading, all in the days of the two holes) are put to the small ones, so that four groups make the whole.
12. **Thirds by size:** the 30-day turnover (`volu`) of the coins ranked that day, cut in three from the largest down, as in the draw. A coin that left: its third of the day before.
13. **Net position:** (yesterday's target weights + filled orders) / 2, because the fully paid book is half long, half short. Yesterday's book is taken as complete. Orders left out are taken as done, so that a hole in the data does not look like an uneven fill.
14. **Mean coin:** plain mean over the coins ranked that day: last close by 02:00 against the reference.
15. **Interval:** 36 calendar months drawn again 10,000 times, 2.5% to 97.5%.

## Checked (written after the run)

- Program against the published figures: 2.36 traded, 16.0 bp a day, 6.79 a trade. Run twice, same output.
- 27 tests on made-up bars: the plan's six cases by hand for purchase and sale, end of every wait, a slow twin bar by bar (200 orders, each form, both readings), mirror, noise after the wait.
- 1,500 real orders drawn by lot, priced a second time bar by bar from the raw tables, all six forms, kind reading: 9,000 costs, none differs. Own second way of the same author, not the checker's.
- No single order moves a form by more than 0.09 bp, no day by more than 0.14. Without the ten dearest days the forms cost 0.2 to 0.6 less, without the ten cheapest 0.03 to 0.05 more.
- Purchases and sales cost alike (within 0.4 bp). Months above 4.8 bp, of 36: F1 9, F2 6, F3 5, F4 5, F5 1, F6 1.
- Largest net position, 27 January 2022: the coins fell between 0.3 and 7% in that hour (middle 4.3%), all 23 purchases were filled, 12 of 21 sales not. One market move, no fault of one price.

## Odd, or to be known by the reader

1. **Orders that would trade at once.** 21% of the trading in F1 to F5 and 70% in F6 is filled at the reference itself, the bar's open, for the resting fee of 2 bp, as the plan orders for the kind reading.
   In truth such an order takes, or is refused. Arithmetic only: at the taking fee and h (3 bp more fee and 1.6 of mean half-spread) this alone adds about 1.0 bp to F1 to F5 and about 3.2 bp to F6.
2. The published cost charges coins that left the ranking 20 bp half-spread although the table knows them (1.7 bp on average): 6.79 against 6.61. Reading 3; it cannot turn the verdict.
3. The round page counts 46,934 orders. There are 51,957; the difference is exactly the 5,023 adjustments of less than a fifth of a position, 0.5% of the trading.
4. Left out: 130 orders, 0.20% of the trading (0.49% in 2022), 75 of them in the two holes. 37 belong to six contracts without 5-minute bars.
5. The first start broke off with a wrong variable name before any fill was computed. Nothing was changed after the first cost was seen, but for a warning on an empty mean (F5 has no unfilled order).

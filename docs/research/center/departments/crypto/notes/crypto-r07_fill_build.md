# crypto-r07: how I read the plan of the measurement (rc-quant)

Written on 30 December 2026 before any trade or quote of a USDC contract gave a figure. What I had seen: the plan, the list of files, the names of the columns and the row counts of one coin-day (WLDUSDC, 26 March 2024).
Where the plan is clear, nothing is repeated. Program: `scripts/research/center/crypto/r07_fill.py`; settings: `config/research/cr_usdc_fill.yaml`.

## Readings

1. **Rows.** Sorted by time, equal times stay in the published order. Prices rounded to ten decimals, so that equal prices are equal.
2. **Step.** From all prices of the coin-day, also later ones (the plan says "that day"). It only sets the other side of a crossed price. A day with a single price has no step; moments that need it are left out and counted.
3. **Crossed at every reading**, not only at the moment: also on arrival and at the end of the hour.
4. **"After the arrival":** later than moment + 1,000 ms. A trade in that very millisecond fills nothing. **"Up to the end":** moment + 3,600,000 ms counts.
5. **Fee** is 4 bp added to the cost, not 4 bp of the price paid (difference under 0.01 bp).
6. **Fresh** is asked at the moment only; exactly five minutes is fresh. A remainder that is sold at an old price stays in; the share is counted.
7. **Coin-days without a fresh moment** are missing in the fresh figure and present in the other; counted.
8. **What is shown** (parts, thirds, hours, sides, periods, touch) is computed on the moments that gave the dearer figure, before the addition.
9. **Test, true price:** the last row of the published order with transaction_time up to the millisecond, however old; quotes older than a minute are counted. A moment without any true quote so far is left out of the test and counted. Middle and half-spread are each a share of the true middle.
10. **Test 3 on fresh and on all moments;** the larger of the two differences is the addition (dearer), at least 0. The fresh moments are those of the trades in both.
11. **"Trades do not reach the hour":** coin-days whose last trade is before 23:55:00, the end of the last order. Used as they are, counted. Same for quotes.
12. **Interval:** drawn over the judged moments; the addition is put on top as a constant, so its own error is not in it. Within a drawn day as many coin-days are drawn as it has. Seed 20261230.
13. **Thirds:** coin-days in order of price times quantity of the day, cut into three equal numbers.
14. **00:30 to 02:30:** both ends in, 25 moments.
15. **Side the ranking wants:** the ranking over ALL coins with a stored forecast (as in round 6), not only the 35, because the plan here says "the ranking of that day" and many USDC contracts lie outside the 35. The exact middle and coins without a forecast have no side; counted.
16. **USD 1,000 and 5,000 against the hour:** value traded after arrival to the end; the middle moment of each coin-day, then the middle coin-day and the worst tenth.
17. **Funding:** stamped to the hour at which it is paid; days run from 01:00 to 01:00 as the ranking holds. A coin's day counts if both contracts paid in it and the USDC contract had already paid before it. Mean by coin over its days, then coins alike; coin-days alike beside it.
18. **Funding on the ranking's positions:** the book of `r07_edge.py` (35 coins, best and worst fifth), May 2024 to 30 December; positions without such a day count as unchanged. In bp a day of the edge (long less short); the fully paid book gets half.

## Doubts written down beforehand

- The data sheet of the archive says "do not use for quotes, spreads or fills". The head approved this use for trades and best prices; the sheet means the bars.
- The test lies in January to March 2024, before the free order; the contracts measured begin trading more later. That the test holds there is assumed.
- 18 of the 20 test coin-days belong to six large coins (BTC, ETH, SOL, BNB, XRP, DOGE). The thin contracts are hardly tested.

## Log
- 30 December 2026: program and tests on made-up trades done, before real data. One hand-worked answer was wrong (I had forgotten that only two prices make the step 0.2); the program was right, the test now has both cases.
- 30 December 2026: test on the 20 coin-days run once. **Line 1 passed (-0.117 bp), line 2 STOP (+0.701 bp against 0.3), line 3 addition 0** ([`crypto-r07_fill_test.txt`](crypto-r07_fill_test.txt)). By the plan the measurement stops here.
- Checked because it is a stop: a second program, row by row, written apart from the first, gives -0.1166 and +0.7009 as well. Side of the trades and clock are right: 47 to 96% of the trades lie exactly on the true best price of their side one row before. Quotes are in order, no gap over a minute at a moment.
- Seen in the test: the error is above zero on all 20 coin-days (0.28 to 1.48), so it is no accident of the draw. My explanation, not tested: when the price moves between the two last trades, a gap that became too wide stays wide, and one that crossed is set to one step.
- **Next:** stage 3 is not run. The program for it is written and tested on made-up trades, but `figures` refuses to start as long as line 2 says STOP. Waits for the lead.

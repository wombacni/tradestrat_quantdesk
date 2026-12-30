# crypto-r07: recomputation of the fill (rc-checker)

Own code: `scripts/research/center/crypto/r07_check_fill.py`, written from the section "Plan of the measurement"
and "Step 3" alone. The quant's program, test, tables and build note were not opened before the figures below
were saved.

## Readings, written before any figure (30 December 2026)

Where the plan is silent, the dearer reading; where neither is clearly dearer, the plain one.

1. Moments: 276 a day, 00:00, 00:05, ... 22:55 UTC. Arrival = moment + 1,000 ms; end = moment + 3,600,000 ms.
2. A resting fill needs a trade with arrival < time < end, both ends left out ("after the arrival", "up to the
   end of the hour": the dearer is not to count the last millisecond).
3. The rebuilt price at a time counts every trade up to and including that millisecond, in file order. It is
   used at the moment, at the arrival and at the end of the hour (no further delay for the remainder).
4. Prices are compared as whole numbers (price x 1e8), so that "bid + one step" is exactly the price it names
   and a trade at that price is not taken for one beyond it.
5. Price step: smallest difference of two different trade prices of that coin-day's file.
6. Age of the last trades (fresh: both at most 300,000 ms) is measured at the moment, on the trades
   themselves, also when one price was moved by a step.
7. Cost of a purchase = (paid - middle at the moment) / that middle + fee; a sale mirrored. Fee 4 bp on the
   order taken at once and on the remainder.
8. Coin-day mean over its orders, then coin-days alike. A coin-day without a fresh moment is left out of the
   fresh figure and counted.
9. Parts: price paid of the filled, of the taken at once and of the remainder ("run away"), and the fee, each as
   a mean over all orders, so that the four add up to the cost. Shares filled / taken / missed by the same
   weights.
10. Test, middle and half spread: rebuilt less true, both in bp of the true middle. True best price = last row of
    bookTicker (file order) with transaction_time up to and including the moment. A moment before the first
    quote is left out; after the last quote the last row is used and the moment is counted.
11. Test, paired strict cost: the same moments for both (rebuilt price exists and a true quote exists). Addition =
    the larger of true less rebuilt on fresh moments and on all moments, and nothing if both are negative.
    "Fresh" is by the trades in both.
12. Thirds: coin-days ranked by value traded that day (sum of price x quantity), cut in three over all.
13. Hours "00:30 to 02:30": moments 00:30 to 02:30, both included (25 a day). "To 3 July": 3 July included.
14. Interval: 36 days drawn with replacement, within each its coin-days drawn with replacement, 5,000 times,
    5th and 95th percentile of the mean over the drawn coin-days; the addition is added as it stands.

## Stage 2: the test of the rebuilt price, 20 coin-days of January to March 2024

Own figures, saved before any file of the quant was opened. 5,500 moments, 5,497 fresh (0.05% not fresh);
20 of 5,520 moments left out (no trade on both sides yet, or no true quote yet: the first of each day).
No quote or trade file ends before an hour of a moment is over. Program: `r07_check_fill.py test`.

| Rebuilt less true, mean of coin-days, bp | Fresh | All | Without sign (fresh) | Stop at |
|---|---|---|---|---|
| middle | -0.117 | -0.115 | 2.18 | 0.3: passes |
| **half the spread** | **+0.701** | **+0.701** | 1.07 | **0.3: STOP** |

- **The stop rule of the plan fires on half the spread** (also "Step 3": "if not, stop"). True half spread 0.72 bp,
  rebuilt 1.43: twice as wide. 19 of 20 coin-days are off by 0.3 or more (the smallest 0.28).
- A second way of my own (merge_asof over the raw files) gives the same -0.1166 and +0.7009. It is a mean with a
  long tail: the mean of the coin-days' medians is 0.13. The one-step fix applies at 32% of moments.

| Thirds by value traded (7, 7, 6 coin-days), fresh | Middle | Half spread | True half spread |
|---|---|---|---|
| small | -0.24 | +0.71 | 0.93 |
| middle | -0.05 | +0.79 | 0.86 |
| large | -0.05 | +0.58 | 0.32 |

| Strict cost on the same orders, bp (fresh; all is the same to 0.003) | Rebuilt prices | True prices |
|---|---|---|
| all in | 3.00 | 2.98 |
| fee | 0.42 | 0.69 |
| price of the filled (over all orders) | -1.28 | -0.63 |
| price of the taken at once | -0.05 | -0.07 |
| run away | 3.90 | 2.99 |
| share filled / taken at once / missed | 89.4 / 5.9 / 4.7% | 82.9 / 13.4 / 3.7% |

- True less rebuilt: -0.022 (fresh), -0.018 (all), one error 0.18. **Addition: 0.000.**
- The totals agree while the parts do not: the rebuilt price is further from the middle, so a filled order looks
  cheaper and fewer orders meet the other side.
- Source: rows of the 40 files equal the load ledger; 99.6% of seller-forced trades are at or below the true bid of
  the millisecond before, 99.6% of buyer-forced ones at or above the offer, so the side flag is read the right way.
  The zips are not kept, so the values themselves could not be set against the download.

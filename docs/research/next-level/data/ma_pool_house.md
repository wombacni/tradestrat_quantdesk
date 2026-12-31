# GMX version 2 (Arbitrum): fees that reached the pools, by day and market, October 2023 to December 2024

**Verdict: limits.** Good for what the pools earned and how large they were. No price of a pool share, no 2025 or 2026.

**What and origin.** GMX's own public index of the chain (run by Envio), request `ma_pool_house`, part A, loaded 1 January 2027 by `scripts/research/center/masters/r10_load.py`. Files in the main checkout: `data/store/ext/ma_pool_house/`. Terms as for [ma_gmx_accounts](ma_gmx_accounts.md): no key, no account, private copy, no row leaves the store.

| File | Rows | Columns that count (dollars) |
|---|---|---|
| `CollectedFeesInfo` | 10,987 (62 markets) | `feeUsdForPool`; `feeUsdPerPoolValue` (sum over the day of fee / pool value); `borrowingFeeUsdForPool` |
| `PositionFeesInfoWithPeriod` | 458 days | `totalPositionFeeUsd`, `totalBorrowingFeeUsd` (both before the split); `totalPositionFeeUsdForPool` (the pool's part of trading **and** borrowing fees) |
| `SwapFeesInfoWithPeriod` | 458 days | `totalFeeUsdForPool` |

`second` is midnight UTC at the start of the day; a day's row is complete at the next midnight.

**`feeUsdForPool` is more than fees.** It holds the pool's part of trading, borrowing, swap and deposit fees **and the pay-out of the pot of price impact** (read in GMX's published program, `gmx-subgraph`, `synthetics-stats/src/entities/fees.ts`; that the index run by Envio does the same follows from the sums: `feeUsdForPool` less the two other tables is 0 on every day before 2 November 2023 and after 21 August 2024, and a steady number of coins a day between; 13.7 million dollars in 2024).

**Checks.** No row outside the days, no double id. 458 of 458 days. Trading fees of 2024: 39.4 million, our traded size times 0.06%: 39.5. Borrowing for the pool equals 63% of all borrowing in every month. 231 rows (5,352 dollars in all) have no size of the pool. Size of a pool = fees / fees per dollar, weighted within the day by fees.

**Not checked.** No other source for size or pay-out. Search summaries gave 284 million for 6 January 2024 and 422 at the end of 2024 (with Avalanche); here 337 is the mean of the first quarter and 416 the highest day.

**Trap.** Rows of the period `total` carry the time 0 and run to today. Every query needs a first and a last second.

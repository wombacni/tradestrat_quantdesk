# GMX version 2 (Arbitrum): position changes by account, August 2023 to December 2024

**Verdict: limits.** Good for who held which side of which coin, when and how large, over many accounts; not for gain or loss, leverage, liquidations, the order of changes inside one block, or anything about 2025 and later.

**What and origin.** Every increase and decrease of a perpetual position on GMX version 2, from GMX's own public index of the chain (run by Envio), request `ma_gmx_accounts`, loaded 29 December 2026 by `scripts/research/center/masters/gmx_load.py`. Files: `data/store/ext/ma_gmx_accounts/changes_YYYY-MM.parquet` in the main checkout.

**Terms** (read 29 December 2026, text and address in the request). No key, no account, use counts as consent. Section 4.1 claims the rights in data used through the site or interface: a private copy only.

**Columns.** `account` (private number), `block`, `timestamp` (Unix seconds, UTC), `market` (contract of the market), `isLong`, `type` (increase, decrease), `sizeDeltaUsd` and `sizeInUsd` (dollars; `sizeInUsd` is the size **after** the change), `executionPrice` and `sizeDeltaInTokens` (raw integers of the chain). Price in dollars = `executionPrice / 10^(30 - d)`, `d` the decimals of the coin (kPEPE and kSHIB 21).

**Coverage.** 1,961,707 changes, 150,558 accounts, 57 markets (43 named coins and 5 markets not in today's list). Traded size 9.19 billion dollars in 2023, 63.72 billion in 2024. Accounts whose address begins with 0x30 to 0x37 (1 in 32) were **left out on purpose** (looked at in step 1); they are 2.9% of the rows sent. Accounts that stopped or lost everything are in.

## Checks (protocol section 7)

`scripts/research/center/masters/gmx_checks.py`, with the public market list of GMX as argument.

| Check | Result |
|---|---|
| Rows by month against the load log | equal in all 17 months; no row outside its month; no missing value |
| Exact duplicate rows | 0 |
| Time order | time never steps back, but **file order is not chain order**: rows of one second are sorted by a text id. Sort by `block` (stable). Order inside one block is unknown (0.13% of rows share block, account, market and side) |
| Days, hours without a row | 0 days; 28 of 12,456 hours (1 before the first row, 1 August 2023 01:03 UTC) |
| Longest gap | 313 minutes, 2 August 2023. 25 gaps over 1 hour: 23 in August 2023, 2 in December 2023 |
| Zero or negative sizes | negative none. `sizeDeltaUsd` 0 in 102,047 rows (5.2%; collateral only). `sizeInUsd` 0 in 675,464 (full closes, 77% of decreases). Price never 0 |
| `sizeInUsd` before or after | after: agrees with the previous size of the group plus the change in 99.44%; the before reading in 4.7% |
| Running sum (increases less decreases by account, market, side) | below -1 dollar in 222 rows (0.011%), 31 of 249,147 groups (0.012%). Not zero at 3,067 of 675,464 full closes (0.45%), 157 (0.023%) where no second position is known to be open |
| Two positions in one group (different collateral) | following the stated sizes, a second one is open at 0.93% of changes. Episodes (flat to flat) with two or a break: at most 0.28%, holding 1.9% of rows and 1.5% of size. Groups ever affected: 0.43%, holding 6.4% of rows |
| Changes that continue no known position | 55 (0.003%), 29 of them in August and September 2023; 48 groups do not start from zero. Missing events cannot be excluded |
| Open at the end of 2024 | 3.3% of groups |
| Price against the Binance perpetual, same 5 minutes | 1,956,120 changes, 43 coins, all 17 months: median 12.9 bp from the close, 95 of 100 within 69 bp, 99 within 145 bp. 33% outside the bar's low and high (59 to 63% in September and October 2023, 20 to 21% in November and December 2024) |
| Far off | over 100 bp 2.2%; over 500 bp 1,770 changes, mostly on a few days (9 December 2024, 3 January 2024, 17 August 2023, 7 June 2024) |
| Time zone | UTC: median gap 12.9 bp; 57 bp against the bar an hour earlier, 44 bp an hour later |
| Stale prices | price equal to the previous one of the market at another time: 0.01% |
| Mapping of markets to coins | confirmed: median gap by coin 9 to 26 bp; one power of ten per coin |
| Coins without a Binance perpetual | among the 43 named: none, and a Binance bar exists at every change. 2023 and 2024: share 0 |
| Markets not in today's list | 5, 0.28% of rows, 0.000% of size in 2023 and 0.024% in 2024; coin unknown, price not checked |
| Size by coin | Bitcoin 42%, Ether 39%, Solana 7%; all others below 2.3% each |

## What could not be checked

- **No second source for the rows themselves.** The events of the contracts through the SQD Portal (named in the request) were not asked. Binance confirms prices, times and coins, not that each row happened or that none is missing.
- **No published figure rebuilt** (for example GMX's volume). The totals above also leave out 1 in 32 accounts.
- The index is rebuilt now and then; a later load may differ.
- `sizeDeltaInTokens` was not used to rebuild positions in coins.

## Conditions of use

- Nothing by account leaves the store: no row, no table by account, no address, no chart of single accounts. Only finished statistics over many accounts. Never open or copy the key file.
- Sort by `block`. Take the position from `sizeInUsd` (after the change), not from a running sum; where a group holds two positions, follow each by its size or drop the episode.
- Rows with `sizeDeltaUsd` 0 are not trades.
- A liquidation cannot be told from a voluntary close: there is no field for it, nor for gain, fees, collateral or leverage.
- `executionPrice` contains GMX's price impact; a follower's fill must come from another price (Binance bar), not from the leader's.
- Several markets can trade the same coin: add them by coin where the question is the coin.
- Data end at 31 December 2024.

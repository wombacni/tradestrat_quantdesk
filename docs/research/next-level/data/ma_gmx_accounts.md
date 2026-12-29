# GMX version 2 (Arbitrum): position changes by account, August 2023 to November 2026

**Verdict: limits.** Good for who held which side of which coin, when and how large, over many accounts; not for gain or loss, leverage, liquidations or the order of changes inside one block.

**Locked.** 2025 and 2026 are locked years. They were loaded under the head's order of 29 December 2026 06:08 UTC for the one read of `ma_gmx_follow` (`locked_reads.csv`). The checks below computed counts, sizes and price gaps of those years, no gain, direction or return.

**What and origin.** Every increase and decrease of a perpetual position on GMX version 2, from GMX's own public index of the chain (run by Envio), request `ma_gmx_accounts`, loaded 29 December 2026 by `scripts/research/center/masters/gmx_load.py` (to 2024 first, 2025 and 2026 after the order). Files: `data/store/ext/ma_gmx_accounts/changes_YYYY-MM.parquet` in the main checkout.

**Terms** (read 29 December 2026, text and address in the request). No key, no account, use counts as consent. Section 4.1 claims the rights in data used through the site or interface: a private copy only.

**Columns.** `account` (private number, the same in all months), `block`, `timestamp` (Unix seconds, UTC), `market` (contract of the market), `isLong`, `type` (increase, decrease), `sizeDeltaUsd` and `sizeInUsd` (dollars; `sizeInUsd` is the size **after** the change), `executionPrice` and `sizeDeltaInTokens` (raw integers of the chain). Price in dollars = `executionPrice / 10^(30 - d)`, `d` the decimals of the coin (kPEPE and kSHIB 21).

**Coverage.** 5,588,364 changes, 176,102 accounts, 146 markets. Accounts whose address begins with 0x30 to 0x37 (1 in 32) were **left out on purpose** (looked at in step 1); they are 2.9% of the rows sent to 2024 and 3.4% after. Accounts that stopped or lost everything are in.

| | Aug 2023 to 2024 | 2025 | 2026 to November |
|---|---|---|---|
| Changes | 1,961,707 | 2,234,314 | 1,392,343 |
| Accounts active | 150,558 | 29,027 | 11,726 |
| of these first seen in this period | 150,558 | 18,888 | 6,656 |
| Markets traded | 57 | 112 | 145 |
| Traded size, billion dollars | 72.91 | 78.91 | 33.18 |

## Checks (protocol section 7)

`scripts/research/center/masters/gmx_checks.py`, with the public market list of GMX and `follow/markets.csv` as arguments. Positions are followed from August 2023 across the years.

| Check | Aug 2023 to 2024 | 2025 | 2026 to November |
|---|---|---|---|
| Rows by month against the load log | equal, 17 months | equal, 12 | equal, 11 |
| Rows outside their month, missing values | 0 | 0 | 0 |
| Exact duplicate rows | 0 | 0 | 14, all with size change 0 (harmless) |
| Days / hours without a row | 0 / 28 | 0 / 0 | 0 / 0 |
| Longest gap, minutes | 313 (2 Aug 2023) | 24 | 44 |
| Rows sharing block, account, market, side | 0.13% | 0.11% | 0.42% |
| Negative sizes; price 0 | none | none | none |
| `sizeDeltaUsd` 0 (collateral only) | 5.2% | 7.5% | 6.4% |
| `sizeInUsd` is the size after: agrees / before reading | 99.44% / 4.7% | 99.42% / 7.9% | 98.50% / 11.6% |
| Running sum below -1 dollar: rows (groups) | 222 (31) | 177 (10) | 3 (2) |
| Full closes where running sum is not zero / with no second position known | 0.45% / 0.023% | 0.49% / 0.026% | 0.94% / 0.046% |
| Changes that continue no known position | 55 (0.003%) | 6 | 5 |
| Changes made with a second position open in the group | 0.93% | 1.06% | 2.79% |
| Episodes with two positions or a break: of episodes / rows / size | 0.29% / 1.9% / 1.5% | 0.30% / 2.0% / 1.4% | 0.49% / 4.1% / 1.2% |
| Groups ever affected / their rows | 0.44% / 6.4% | 0.76% / 6.5% | 0.77% / 9.2% |
| Open at the end of the period | 3.3% | 3.0% | 3.5% |
| Price against Binance, same 5 minutes: changes compared | 1,956,120 | 2,133,520 | 1,295,073 |
| median / 95 of 100 / 99, bp | 12.9 / 69 / 145 | 12.7 / 67 / 143 | 11.8 / 71 / 157 |
| Outside the bar's low and high | 33% | 23% | 21% |
| Over 100 bp / over 500 bp (changes) | 2.2% / 1,770 | 2.2% / 1,742 | 2.5% / 1,041 |
| Median against the bar an hour earlier / later, bp | 57 / 44 | 67 / 52 | 64 / 48 |
| Markets outside the frozen list: rows / size | 0.28% / 0.02% | 4.2% / 0.46% | 7.0% / 2.96% |
| Listed markets with no Binance bar at the change: size | 0 | 0.076% | 0 |

"Group" is account, market and side; an episode runs from flat to flat. The order of rows: time never steps back, but **file order is not chain order** (rows of one second are sorted by a text id). Sort by `block` (stable); order inside one block is unknown. Unmatched changes of 2023-24 cluster in August and September 2023 (29 of 55). 2026 has more second positions; the chain of sizes holds as well as before.

**Price by market** (frozen list, 126 markets; contract as listed, one power of ten per market).

- No market has a median gap over 100 bp in any year or any month, so none is near 5% off. Highest median by contract: 48 bp (0G, 2025), 40 bp (ORDI, 2026).
- ANT (44 changes, 2026) 16.9 bp and LIT (12,215 changes, 2026) 26.1 bp: today's Binance contracts of these names are the coins GMX traded.
- Bars missing while GMX traded: HYPEUSDT 5 March to 30 May 2025 (6,849 changes, 0.072% of the size of 2025), DOLOUSDT 24 April to 1 May 2025 (890 changes, 0.003%). No other.

**Outside the frozen list**, share of size. 2025: markets not in today's list 0.37%, CRO 0.04%, SPX6900 0.03%, MNT 0.02%, OKB under 0.01%. 2026: oil (WTI 0.92%, Brent 0.40%), silver 0.35%, gold 0.24%, XAUT 0.24%, natural gas 0.23%, SPCX 0.08%, SPX6900 0.07%, QQQ, CRO, SPY, MNT, OKB under 0.02% each, not in today's list 0.37%. The coins of markets not in today's list are unknown and their prices unchecked.

## What could not be checked

- **No second source for the rows themselves.** The events of the contracts through the SQD Portal (named in the request) were not asked. Binance confirms prices, times and coins, not that each row happened or that none is missing.
- **No published figure rebuilt** (for example GMX's volume). The totals above also leave out 1 in 32 accounts.
- The index is rebuilt now and then; a later load may differ.
- `sizeDeltaInTokens` was not used to rebuild positions in coins.

## Conditions of use

- Nothing by account leaves the store: no row, no table by account, no address, no chart of single accounts. Only finished statistics over many accounts. Never open or copy the key file.
- 2025 and 2026 are locked: no look beyond these checks without an order of the head.
- Sort by `block`. Take the position from `sizeInUsd` (after the change), not from a running sum; where a group holds two positions, follow each by its size or drop the episode.
- Rows with `sizeDeltaUsd` 0 are not trades.
- A liquidation cannot be told from a voluntary close: there is no field for it, nor for gain, fees, collateral or leverage.
- `executionPrice` contains GMX's price impact; a follower's fill must come from another price (Binance bar), not from the leader's.
- Several markets can trade the same coin: add them by coin where the question is the coin.
- Data end at 30 November 2026.

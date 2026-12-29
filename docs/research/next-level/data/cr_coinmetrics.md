# cr_coinmetrics: Coin Metrics community data, market value, price and supply by day, to 31 December 2024

Loaded 29 December 2026 for request `cr_coinmetrics_supply` (department crypto). Store: `data/store/ext/cr_coinmetrics/` (55 MB).
Code: `scripts/research/center/crypto/r04_cm_load.py`, checks `r04_cm_check.py` (prints every figure below).

**Verdict: limits. Usable for slow supply growth (28 days and more) of coins with a Binance perpetual. Not for daily changes, the dating of unlocks, point-in-time claims before 2023, or without treating zeros and flat stretches. Price: take Binance's. No return was computed; no row after 2024-12-31 was asked for or kept.**

| | |
|---|---|
| Source | community API (`community-api.coinmetrics.io/v4`, no key); old states from public forks of `github.com/coinmetrics/data` |
| Terms (read 29 December 2026) | CC BY-NC 4.0 (LICENSE and README of the repository; community page on kb.talostrading.com, 10 requests per 6 s). `robots.txt`: none at the API (404) nor at raw.githubusercontent.com and api.github.com; kb.talostrading.com allows. Owner, 29 December 2026: non-commercial data allowed for this private research. **Nothing of it is published or committed** |
| `daily.parquet` | 1,027,436 rows, 754 assets, 2009-01-03 to 2024-12-31: `CapMrktEstUSD` (632 assets), `PriceUSD` (749), `SplyCur` (139), `CapMrktCurUSD`, addresses, transactions, issuance, fees, `AssetEODCompletionTime`; exchange flows for 2 assets only |
| `vintages/<date>.parquet` | the files as they stood on 30 June and 31 December 2021 to 2024, 31 to 85 assets (the request's names): price, reference rate, market values, `SplyCur` |
| `vintages/dropped.parquet` | 628 assets of those files that have no price in the API today |
| Others | `catalog_1d_community.csv.gz`, `catalog_by_metric.csv` (3,644 assets; free daily measures), `ticker_map.csv`, `provenance.jsonl` |
| Implied supply | `S = CapMrktEstUSD / PriceUSD` |
| Not in the free data | adjusted transfer value, free float (`SplyFF`), reference rates beyond the last 7 days |

## Old states

The repository's history was cut on 26 March 2026 ("Initial commit", 65 commits left). Six public forks still hold the daily commits (author "CoinMetrics Bot", unsigned; commit ids in `vintages/commits.json`). Each file of date d was committed about 13:00 UTC and, for `CapMrktEstUSD`, held the value of d-1 for 327 of 328 coins and dates.

| Against today, same coin and day | Files of 2022-12 | 2023-06 to 2024-12 |
|---|---|---|
| `CapMrktEstUSD` more than 1% / 5% / 20% apart | 0.8% / 0.19% / 0.01% (supply, not price; ATOM 110 days, FTT 1) | 0.16 to 0.25% / 0.00% / 0.00% |
| `PriceUSD`, `SplyCur` more than 5% apart | none | none |
| 28-day growth of S at month ends over 2 points apart | 0.3% | 0.0% |
| Last 30 days before the file's date, S over 1% apart | 0.0% | 0.0% |

- **`CapMrktEstUSD` is not in the files of 2021 and June 2022.** It first shows at end-2022: everything before was written afterwards.
- Written later: Bitcoin Cash, Dogecoin, Litecoin March 2018 to 2019; POL, MANTA, ALT, without a market value in the files of December 2024. Withdrawn: FLOW 689 days, NEAR 39 (files of December 2022).
- Vintage files without `PriceUSD` carry `ReferenceRateUSD`, **stamped at the start of the day**: the row d is the price of d-1 (exact).
- The comparison covers large, older coins. Whether young small coins are restated was not looked at.

## Checks (protocol section 7)

| Check | Result |
|---|---|
| Double rows, rows after the end date | none |
| Gaps inside a coin's span | market value 214 days in 12 assets, price 49 in 1, `SplyCur` 10 in 3; 1,681 days with a market value and no price |
| **Zeros** | **`CapMrktEstUSD` is 0 on 6,647 coin-days in 46 assets** (1,083 in 15 matched perpetuals: ALPACA, BTTC, CKB, DUSK, FLOKI, HIGH, KLAY, MBL, MOVR, NU, PEOPLE, STRAX, STX, VOXEL, XVS). Treat as missing. No negative value; no zero price |
| **Flat stretches** | **S is exactly unchanged on 59 to 63% of days (2021 to 2024); 48 to 53% of the matched perpetuals' coin-days lie in flat runs of 28 days or more; 69 of 310 were flat through all of 2024.** 28-day growth exactly zero at 40 to 45% of month ends |
| Noise | the price inside the market value is `PriceUSD` of the same day: moves of 0.01 to 1% are 90% upward and unrelated to the price change (rank correlation -0.02). No dividing noise |
| Jumps | S moves over 20% in a day 1,215 times in 334 assets (1,003 supply figure alone, 207 with the price, 5 price alone); 172 undone within 7 days; 290 beyond twofold. Worst: TRYB 267, GUSD 60, SLP 25 |
| Time zone | row d is the UTC day d, value at its end: price against Binance close of d, median gap 0.20%; a day earlier or later 2.9% |
| When known | completion stamp on 22% of market-value days only. Where present, median 1 to 3 hours after the day for 2021 to 2024, but 28 to 44% stamped more than a day late. Old states: in the file by 13:00 UTC next day |
| Second source (Binance perpetual closes) | 251,392 coin-days: median gap 0.20%, over 1% on 4.1%, over 5% on 0.12% (worst 1000BTTC 8%, ANC 6% of their days) |
| Published figure | Bitcoin's `SplyCur` first reaches 19,000,000 on 1 April 2022, as widely reported; at the end of 19 April 2024 it is about 100 coins short of the schedule's 19,687,500 |
| S against `SplyCur` (84 assets) | median ratio within 3% for 35, below 0.97 for 47 (circulating against issued), above for 2. 28-day changes: correlation median 0.56 (quartiles 0.04 and 0.99), rank 0.82; over 5 points apart on 5% of 28-day steps |
| Delisting | 49 of 59 perpetuals ended by 2024 are matched, all with a market value; the coin's series usually runs on after Binance ends it. Only 35 of 632 market values end before 2024-12-31 |
| **Names removed by the source** | between the files of June and December 2024, 60 assets went (AGIX, COCOS among them) and have no price or market value in the API now; `dropped.parquet` has a price for some, a market value for 2. The free data are not the history as it was |

## Matching to Binance perpetuals (`ticker_map.csv`)

397 perpetuals with a bar to 2024-12; matched means ticker (or by hand) and median price ratio 0.97 to 1.03 on at least 30 shared days.

| Traded in | All | Matched | with a market value that year | ended by 2024: all / matched |
|---|---|---|---|---|
| 2021 | 139 | 129 | 126 | 29 / 25 |
| 2022 | 164 | 152 | 150 | 36 / 32 |
| 2023 | 246 | 221 | 214 | 38 / 32 |
| 2024 | 372 | 300 | 297 | 34 / 31 |

- Unmatched: 50 without a price (young or small listings such as ID, EDU, MAGIC, PIXEL, BB, TON; ended AGIX, BTT, BZRX, COCOS, BTCST, BNX), 28 with fewer than 30 shared days (listed late 2024, ratio right), LUNA2 (`luna` is the old coin).
- By hand: 1000LUNC to `luna`, OP to `op_op.eth`, IOTA to `miota`, RONIN to `ron`, DODOX to `dodo`, NEIRO to `neirocto`, VELODROME to `velo_velodromefinance`, and others in the column `by_hand`. MATIC, POL, RNDR, RENDER, FTM keep their own ids; series are not joined.

## Traps

- `asset` ids with a suffix are other representations or other coins; use the map, not the ticker.
- Supply is project-reported for most young coins: flat, then a step. A step dates the source's update, not the release.
- Use S with at least one day's lag (d-1 is known on d); two is safer for a live rule, because the source publishes daily files, not at a fixed minute.

# ef_eth_flows: transfers of 204 token contracts on Ethereum, drawn days of 2021 to 2024

Loaded 30 December 2026 for request `ef_eth_flows` (department events_flow, steps 1 and 2). Store: `data/store/ext/ef_eth_flows/`. Code: `scripts/research/center/events_flow/r05_load.py` (loader), `r05_flows.py` (deposits), `r05_collectors.py` (what the wallet list misses).

**Verdict: limits. The transfers are complete; who stands behind an address is known only by lists written from August 2022 on. Good for counts and sizes; a rule built on it would carry labels of later years.**

| | |
|---|---|
| Source | Amazon's open bucket `aws-public-blockchain`, `v1.0/eth/token_transfers/date=YYYY-MM-DD/`, one file a day, 94 to 241 MB. No account, no key; MIT-0 text. Read by column ranges over one connection, no raw file kept |
| Read | token, from, to, value, time of block: 55 to 83 MB a day of the file (the hashes are left out) |
| `days/<date>.parquet` | transfers of the listed contracts, addresses as 20 bytes, value in the smallest unit (**not** divided by the decimals; the export pads addresses to 32 bytes) |
| Days | 24 blocks of four days in a row, one every two months, first day by lot (`drawn_days.txt`), and 15 May 2023 |
| `exchange_wallets.csv` | 4,957 addresses of Dune Spellbook (Business Source License 1.1, non-production use) and 16 of Bitfinex's own list. **Never committed.** |
| `ledger.jsonl` | bytes, rows, first and last block time, seconds of each day |
| Contracts | `events_flow-r05_contracts.csv` (notes of the department): 396 perpetuals of 2021 to 2024, 197 with a contract, 160 of them named by two lists. The months in which contracts moved are mostly from memory |
| When known | time of the block. Every file was written again in September 2025: content as of then, not as of the day |
| Whole span | 1,461 files, 165.3 GB, of which about 92 GB in the five columns; 9 seconds a day on a good line, 2.5 minutes on the slow line of the evening of 30 December; about 3 GB kept |

## Checks

| Check | Result |
|---|---|
| Complete | transfers a day against Coin Metrics' `TxTfrCnt` (own node, own program), 27 coins, 48 days: middle ratio 1.00, by coin 1.00 for 22; UMA 1.02, LPT 1.01, BAL 1.06, CRV 1.08, SUSHI 1.11 (why is not known). First block of each day before 00:02, last after 23:57 UTC |
| Active addresses | senders here against Coin Metrics' active addresses, 27 coins: rank correlation 0.98 |
| Wallet list | of the dollars that run into collectors found from the transfers alone (30 or more pass-through addresses) it names 74% in 2021, 85, 90, 87% in 2022 to 2024; part of the rest are pools and staking contracts |
| Deposits | the program's deposits add up to the raw inflow (149 coins of 20 June 2023, middle 1.000; the rest is exchanges filling their own addresses); two cases traced by hand |
| Not known | whether a deposit is a sale, collateral or custody (Coinbase Prime is on the list); addresses of coins that moved in months taken from memory |

## More days: `ef_eth_flows_weeks` (1 January 2027)

Request `ef_eth_flows_weeks`, loader `scripts/research/center/events_flow/r10_load.py` (same reader, columns and contracts), store `data/store/ext/ef_eth_flows_weeks/`: 325 days, among them 162 pairs (a drawn day d and the day before) of January 2021 to December 2024; `weeks_read.txt` names the days d, `deposits.parquet` holds the deposits of day d. Against Coin Metrics' count: 28 coins, 324 days, middle 1.001; ANT 3.5 times (cause not known). Every file covers its day.

**Fault to mend before the next use:** six pairs of tickers share one contract (MATIC and POL, GAL and G, DODO and DODOX, TLM and its settled line, KEEP and T, NU and T). `block` in `r05_flows.py` gives all transfers to the later row, so the coin that was trading has none. This holds for `step2_drawn_.parquet` and `deposits.parquet`; the transfers themselves are whole. **Mended reader since 1 January 2027:** `whose` and `one_day` in `scripts/research/center/events_flow/r12_ground.py` give a contract to the ticker that traded that day; `r12_ground.py nolist` also leaves the wallet lists out. The old programs and tables stay as they ran.

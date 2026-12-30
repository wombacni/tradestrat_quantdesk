# cr_usdc_trades: trades and best prices of drawn coin-days, Binance perpetuals settled in USDC

**Verdict (30 Dec 2026): good for the 20 drawn coin-days with best prices. Trades alone do not give the best price: half the spread rebuilt from the last trades is 0.70 bp too wide (limit 0.3), so the other 913 files were not loaded.**

Request `docs/research/center/data_requests/cr_usdc_trades.yaml`. Used by `crypto-r07`. Store: `data/store/ext/cr_usdc_trades/` (`reduced/`, `ledger.jsonl`, `funding_2024.parquet`), 0.26 GB. Loader
`scripts/research/center/crypto/r07_load.py`, built on that of [cr_binance_trades](cr_binance_trades.md), whose terms, columns and traps hold here too. This sheet was written after the first use, on the same day.

| What | Holds |
|---|---|
| Trades, 20 coin-days | 1.37 million rows, 8 January to 26 March 2024, 8 contracts; no number missing, no time running back |
| Best prices, the same 20 | 29.8 million rows; longest hole 75 seconds; never crossed |
| Funding 2024 | 27 contracts, 28,662 rows, monthly files put together; **not yet checked or used** |

- **Origin and second source:** checksum of each file; the table read back against the zip. Trades against best prices: 99.6% of the trades forced by sellers at or below the bid of the millisecond before, 99.6% of those by buyers at or above the offer.
- **Limits:** best prices of futures end on 30 March 2024 in the archive, the first fee of 0 on these contracts began on 3 April 2024. No day has both. 18 of the 20 coin-days are six large coins.
- **Dead names:** the one contract that ended in 2024 (MATIC) is in the draw, not among the loaded days. Never in git, never on the site.

# Other coin exchanges: Coinbase, Upbit, Bybit, Hyperliquid, Deribit

Fetched 28 December 2026 through the public market-data interfaces, no key, below the stated rates. Private research; never committed, not to be republished. **Coinbase and Gemini: the owner read the terms himself and says that private use for research is allowed (28 December 2026, in chat); no redistribution.** The terms of Upbit, Bybit and Hyperliquid were **not read**; Deribit's allow personal use, but bar "systematic or automated data collection" (read again 29 December 2026, `models-r04_sources.md`; the two sets here were fetched by program before that; the owner was told and allows private use as before, 29 December 2026)
(earlier note in `search/areas/crypto_other.md`). Code: `scripts/research/coin_premia/fetch_*.py`. Every folder has a `provenance.jsonl` unless noted.

| Folder in `ext/` | What | Span | Dead coins |
|---|---|---|---|
| `coinbase_daily`, `coinbase_daily_full` | daily close and dollar volume, USD pairs | 2021-24; 2021 to 24 Dec 2026 | served after delisting (REN, BLZ, OCEAN) |
| `upbit_daily`, `upbit_daily_full` | daily close and won volume, KRW pairs | the same | **living pairs only** |
| `bybit_perps` | daily close, dollar volume, funding of perpetuals, 361 coins | 2021-24 | served (LUNA) |
| `deribit_dvol` | 30-day implied volatility index, daily, Bitcoin and Ether | 24 Mar 2021 to 2024 | |
| `deribit_option_trades` | trades near midnight UTC on options of BTC, ETH, SOL, XRP, BNB: volatility, side, index | December 2024 to 24 Dec 2026 (read once by `coin_options`) | |
| `hyperliquid_perps` | daily closes; funding of 5 coins only, **fetch stopped, no provenance file** | May 2023 to 2024 | |
| `kraken_daily` | cut from `ext/crypto` by `kraken_check.py`, USD pairs | to Dec 2026 | see `crypto.md` |

- Rows are labelled by the 00:00 UTC at which the day ended. Day-by-day returns line up with the perpetuals of Binance at lag 0 (correlation 0.94 to 1.00) and with no other day.
- Bitcoin on Bybit against Binance: mean gap -0.2 bp, deviation 3.9 bp, 1,461 days without a gap.
- Coinbase and Upbit from 2025 on were read once by `coin_premia`. Bybit, Deribit and Hyperliquid from 2025 on were not fetched.
- Two processes wrote `coinbase_daily_full` for some minutes at the same time; the results computed afterwards in three separate runs are identical.

# crypto_archive: Binance public archive, spot and USD-margined perpetuals

Scoped 25 Dec 2026; the owner released the download the same day. **Complete (27 Dec 2026):** tier A with the metrics 745,446 files, 8.1 GB;
tier B 74,723 files, 15.3 GB; tier C 58,743 files, 218 GB read and reduced, no failed file. On the disk: 39 GB. The expired BTC and ETH quarterly
futures are a separate set (section below). The files were read by the three crypto tests, to 31 Dec 2024 only. Store: `data/store/ext/crypto_archive/`. Code: `scripts/data/crypto_archive.py`, settings
`config/crypto_archive.yaml`, tests `tests/test_crypto_archive.py`. No key, no account.
It is separate from [crypto](crypto.md) (`ext/crypto`, Bitstamp and Kraken), which this never touches. That sheet
says the Binance download of 22 Dec was cancelled; starting a pull reverses that decision, so the owner says so.

```
python scripts/data/crypto_archive.py plan                                   # listings only, about 30 min
python scripts/data/crypto_archive.py pull --tier A --kinds klines,fundingRate
python scripts/data/crypto_archive.py pull --tier A --kinds metrics
python scripts/data/crypto_archive.py pull --tier B
python scripts/data/crypto_archive.py plan --tier C                          # draws the coins; needs tier A's daily bars
python scripts/data/crypto_archive.py pull --tier C                          # draws if need be, then batch by batch
python scripts/data/crypto_archive.py prepare --tier A                       # not used by the crypto programme
python scripts/data/crypto_archive.py status
```

`plan` must run once on the real store before a pull (it writes the file lists to `plan/`). A pull can be stopped
and started again; each file is checked against its published `.CHECKSUM`.

## Terms (read before the first pull)

[Binance Vision Dataset Terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md)
v1.1 of 21 Dec 2026 and the [FAQ](https://data.binance.vision/faq.html) of the same day (both read):

- CC BY-NC-SA 4.0, plus permission for personal trading with one's own funds (4.2). No redistribution, no hosting
  for others: **never in git, never on the site**. Charts and aggregate statistics may be published if free and
  without advertising (FAQ 15).
- Automated download, FAQ 8: "Yes, subject to the posted download protocols, script guidelines and technical
  access limits." No numeric limit for the archive was found. The script stops on HTTP 403, 418, 429 or 451.
- 28 Dec 2026: the owner has the working tables of the extra depot (`docs/DESK_ACCOUNT.md`) kept in his private repository, which only he can open; he also sees the depot's prices and gains on his private site, behind his login. Nothing is passed on, and nothing of it is in this repository or a public build.
- An AI provider may see the data only as a processor that does not keep it or train on it (4.6, FAQ 13).
  **The owner checks the training setting of the AI account before a session reads prices.**
- The general Binance Terms of Use also apply (1.2) and were not read. Whether the owner's country may use the
  service was not checked.

## Two holes in the perpetual bars of 2022

Found on 28 December 2026 by the research center (`models-r02`, `crypto-r01`): **48 perpetuals have no bars for 72 hours from 26 February 2022, 01:00 UTC, and 49 none for 48 hours from 1 April 2022, 01:00 UTC**, while the same coins traded on spot in every hour. A rule that takes a missing bar for a standing price sees a jump at the end.
Tables built before that day hold them (`crypto_base/dev`, the panels of `coin_neutral` and `coin_premia`). New tests fill them from spot or shut them out and say which. What they do to the older records is not measured yet.

## Missing funding reads as zero (1 January 2027)

Found by the skeptic of `models-r12`, counted by [`r12_missing_funding.py`](../../../../scripts/research/center/models/r12_missing_funding.py). The archive has **no file of funding** for three perpetuals over months in which they traded. `build_funding` in `scripts/nl/crypto_base/tables.py` starts from zeros, so `nl_results/crypto_base/dev/um_60/funding.npy` says 0 there, not "unknown".

| Perpetual (its first life) | Months without a file | Quarters with 45 days or more above 5 million dollars a day | Usual trade a day |
|---|---|---|---|
| ICPUSDT | May 2021 to June 2022 | 2021 Q3, 2021 Q4, 2022 Q1, 2022 Q2 | 179 million dollars |
| TLMUSDT | July 2021 to June 2022 | 2021 Q3, 2021 Q4, 2022 Q1, 2022 Q2 | 85 million |
| BNXUSDT | April 2022 to January 2023 | 2022 Q2, 2022 Q3, 2022 Q4 | 31 million |

**How large it can be:** 11 of 2,652 coin-quarters, never more than three of 115 to 140 coins at a time. If a book had held all three through all these quarters, each with a twentieth of the account, and the unknown funding had been 30% a year, always on the wrong side, it would be 1.0 point a year over 2021 to 2024; a ranking that changes its coins holds them for a small part of that. Rules that use funding as a signal saw a quiet coin where nothing was known. The table is unchanged. 2025 and 2026 are not counted: files of ended contracts run on without trades, and their trade was not read.

## What exists

Read on the bucket listing and on
[binance-public-data](https://github.com/binance/binance-public-data).

| Kind | Spot | USD-M futures | Files | Columns |
|---|---|---|---|---|
| klines 1s to 1mo (spot), 1m to 1mo | from 2017-08 | from 2020-01 | monthly and daily | open, high, low, close, volume, quote volume, **number of trades, taker buy base and quote volume** |
| aggTrades, trades | yes | yes | monthly and daily | price, quantity, time, **buyer is maker** (the side) |
| fundingRate | | from 2020-01 | monthly | time, interval, rate (schema not sampled) |
| metrics, 5-minute (each row is the state at the END of its five minutes) | | **Bitcoin from 2020-09, every other coin from 2021-12-01 or later** (counted 31 Dec 2026) | daily only | open interest (and value), top-trader and all-account long/short ratios, taker buy/sell volume ratio |
| bookDepth | | from 2023-01-01 | daily only | every 30 s: depth and notional within 1, 2, 3, 4, 5% on each side (the files of 2023 and 2024 have no 0.2% band) |
| mark, index, premium index klines; bookTicker | | yes | not planned | bookTicker range not checked |
| liquidation snapshots | | no such folder under `data/futures/um/` | | |

Spot stamps are microseconds from 1 Jan 2025, milliseconds before; futures files have a header line, spot files
none. Prepared bars carry `bar_end`, the time the bar **ended**: the daily bar of 1 January is dated 2 January
00:00 UTC. Lag rules as in `prereg/crypto_trend.md`: a signal from `bar_end` t fills at the next close.

## Survivorship

**Delisted symbols stay in the archive**, with their files up to the end. Checked in the listing: spot BCCUSDT
(2017-11 to 2018-11), VENUSDT (to 2018-10), MCOUSDT (to 2020-10), SRMUSDT (to 2022-11), ANCUSDT, MIRUSDT and
TORNUSDT (to 2022-12), HNTUSDT (to 2022-10), BTSUSDT (to 2023-12); futures LUNAUSDT (to 2022-05), ANCUSDT,
SRMUSDT. Traps:

- **Reused symbol:** spot LUNAUSDT runs from 2020-08 to today and is two coins (old chain to May 2022, new chain
  from 31 May 2022). The config splits it; any other hole above 5 days also starts a new identity.
- Futures contracts that ended and were relisted appear as `XUSDTSETTLED`; they are kept.
- FTT never left the listing although its value did.
- This is one exchange's list. Coins never listed on Binance are absent, and a listing is itself a selection.
- Whether the last days before every delisting are complete was not tested.

## Development tables and token swaps

The tests read tables cut once from the raw files, `nl_results/crypto_base/dev`, bars to 31 Dec 2024, version `crypto_archive@4284c263`.
Builder and loader: `scripts/nl/crypto_base/tables.py`. Files dated 2025 or later are refused before they are opened.

**Token swaps.** Five spot coins came back from a halt of about four days in another unit, up to 1,000 to 1, under the same symbol: COCOS, BTCST,
DREP, SUN (2021) and QUICK (2023). A hole that short starts no new coin, so the swap stood in the first tables as a return. List with sources:
`config/token_swaps.yaml`. The builder ends the old coin at the halt and starts a new one. The loader refuses tables with any further jump beyond threefold
between two traded bars; `scripts/data/crypto_swaps.py --scan` lists them. **The files of 2025 and 2026 were not scanned.** Whoever is allowed to read
them scans first.

**Spreads** are estimated from what buyers and sellers paid on average in 5-minute bars. A coin without an estimate is not eligible.

## Universe

USDT quote, spot and perpetuals. From `plan` of 25 Dec 2026, excluded: 50 leveraged tokens, 24 stable and fiat,
7 wrapped and gold, 23 metal or share perpetuals by name, 131 tokenised shares (spot names ending in B, new in
2026) and 241 perpetuals first seen from Dec 2025 that have no spot pair and are not on the coin list in the
config. **The last two groups are rules of thumb and the coin list was written from the names, unchecked.**

Kept, by year of the first file (alive / ended):

| Market | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | All |
|---|---|---|---|---|---|---|---|---|---|---|---|
| spot | 5/1 | 9/6 | 35/30 | 56/48 | 60/63 | 22/19 | 32/21 | 55/6 | 95/3 | 29/0 | 399/197 |
| perpetual | | | | 72/9 | 50/9 | 21/7 | 93/5 | 130/1 | 239/9 | 45/6 | 650/46 |

### Size by date (market capitalisation)

| Source | Result |
|---|---|
| **Coin Metrics community API** (`community-api.coinmetrics.io`, keyless) | usable beside the fallback. `CapMrktEstUSD` for 864 assets, dead ones included, mostly from mid-2019; supply is project-reported (via CoinGecko) times price. CC BY-NC 4.0 per its [community page](https://kb.talostrading.com/coinmetrics/packages/coin-metrics-community-data) (10 requests per 6 s). By ticker it matches 476 of 727 spot names we saw before the share filter and **only 128 of 197 ended ones**. NC: the owner decides whether own-account trading is allowed under it. Not wired into the script |
| CoinMarketCap historical snapshots | not to be used: [terms](https://coinmarketcap.com/terms/) 5.1.4 forbid robots and even manual copying or storing |
| CoinGecko | not usable: free plan has 1 year of history, historical supply is enterprise only, the [API terms](https://www.coingecko.com/en/api_terms) forbid storing data |
| CoinPaprika | free plan: 1 year of history (search result, plan page not read) |
| Messari | needs a key |
| Exchange announcements | binance.com terms not read; not needed for dates, the files show first and last trade |

**Fallback and default: rank by trailing traded value on the exchange** (`quote_volume` of the daily klines). It is
point in time and complete for dead coins. Weakness: it is not size; wash trading and attention spikes lift small
coins, and a large, quiet coin ranks low. Use a median over 30 to 90 days, and a minimum age.

## Tiers

Sizes from the listing of 25 Dec 2026; parquet is an estimate from sample ratios. Times assume 10 requests a second
and 10 MB a second (**not measured**); each file needs two requests.

| Tier | Content | Files | Zip GB | Parquet GB | Hours |
|---|---|---|---|---|---|
| A, bars and funding | 1d and 1h, funding | 170,659 | 1.7 | 2.1 | 9.5 |
| A, metrics | open interest, long/short | 574,787 | 6.5 | 11.6 | 32 |
| B | 5m klines | 74,723 | 15.3 | 19.2 | 4.2 |
| B, instead | 1m klines | 74,723 | 63.3 | 79.1 | 4.2 |
| C, trades | spot aggTrades of the chosen coins, 2021 to 2024 | 4,503 | 195 downloaded | 12 kept | not measured |
| C, book | bookDepth of the same coins, 2023 and 2024 | about 60,000 | about 26 downloaded | about 13 kept | |
| not included | futures aggTrades of the same coins | 6,921 | 390.6 | 23.4 | 11 |

**Disk:** the script keeps 40 GB free. A, B (5m) and C fit. B at 1m does not fit together with A and C.

**Tier C rule** (`config`, rule `floor-5m-v2`, 26 Dec 2026): for each year 2021 to 2024, the 30 spot coins with the most dollar
volume in October to December of the year before that had cleared the floor by then (median daily volume of 30 days in a
row of at least 5 million USD), plus 70 drawn at random with a fixed seed from the others above the floor on some day of
the year. **2025 and 2026 are not drawn and not downloaded:** drawing the random part reads volumes of the locked years,
and nothing of the crypto programme reads those before the owner opens them. The draw reads the daily bars of tier A and
stops if they are incomplete. Data are fetched only for the member year; dead coins are in the draw.

**Tier C pull:** in batches of at most 40 GB of zips. Every zip is checked against its checksum, reduced to a one-minute
table, the table compared with the rows of the zip, and the zip deleted at once, so that only a few GB lie on the disk at
a time. It can be stopped at any point and started again with the same command. The tables hold, for trades, buy and sell
value and orders per minute, and those of large orders from 10,000 and 100,000 USDT; for the book the last snapshot of
each minute. Changing the reduction means downloading again. `buy_orders` counts aggregate trades, not people.

## Other venues (for cross-checks; nothing fetched)

| Venue | Free, no account | Terms |
|---|---|---|
| Kraken | every trade with side `b`/`s`, from the start to 30 Sep 2026, 14 parts of about 2 GB, plus 2026 quarters ([support page](https://support.kraken.com/articles/360047543791-downloadable-historical-market-data-time-and-sales-)); OHLCVT already in `ext/crypto` | no separate terms on the page; see [crypto](crypto.md) |
| Coinbase Exchange | candles 1m to 1d, 300 per request, no key, gaps where nothing traded ([docs](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles)) | market-data terms page answered 403: **not read**, so no download |
| Bitstamp | OHLC API, in `ext/crypto` | terms behind a bot check: not read |
| OKX | trades from 2021-09, candles 2023-07, funding 2022-03, order book L2 2023-03 ([page](https://www.okx.com/en-us/historical-data)); file sizes not shown | [API agreement](https://www.okx.com/en-us/help/okx-api-agreement) 9.4: personal, non-commercial use, no redistribution, no automated pulls beyond personal trading needs |
| Bybit | `public.bybit.com`: daily futures trades from 2020-03, spot trades, monthly and daily | no terms found; `bybit.com` refuses automated reading (403), so its order-book page was not opened |
| Hyperliquid | L2 snapshots and fills in S3, the reader pays the transfer: needs an AWS account | no terms on the [page](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data); may have holes |

## Cash leg

- USDT and USDC against USD: already in `ext/crypto/clean/kraken_daily.parquet` (`USDT` 2017-03 to 2026-12-21,
  low close 0.904, 339 days more than 0.5% off par, many in the thin early years; `USDC` from 2020-01, 7 days).
  A USDT price series is not a USD series: convert or show both on those days.
- T-bill: `meta/rates.csv` (DTB3) ends 2026-12-10 and needs a refresh. Money held in USDT earns no T-bill rate.

## Known faults to plan for

- Exchange outages and maintenance leave missing or zero-trade bars; `QUALITY_<tier>.md` counts them. Their dates
  were not collected here.
- Renames and swaps: MATIC to POL, FTM to S, EOS to A, RNDR to RENDER, GAL to G (60), BTT to BTTC (1000), VEN to
  VET (100), LEND to AAVE (100), ERD to EGLD. In the config, **unchecked** except LUNA. The script labels them and
  never computes a return across the join.
- `1000SHIB`-style contracts: one contract is 1000 coins; `units_per_asset` says so, prices stay as traded.
- Wash volume on small pairs: not measured. Cross-check a small coin's volume with a second venue before using it.
- Archive files are sometimes replaced (changes are logged in the repository). A pull keeps what it verified.
- Fills: a kline close is a trade, not a quote. Small coins need a spread and impact assumption.

## Dated (quarterly delivery) futures, BTC and ETH (26 Dec 2026)

Code `scripts/data/crypto_dated.py` (reuses the downloader: checksums, ledger, layout), test
`tests/test_crypto_archive_dated.py`. Store: `ext/crypto_archive/dated_futures/`, its own root with `ledger.jsonl`,
`plan/files_D.csv.gz`, `listing/` and `raw/data/futures/{um,cm}/monthly/klines/`. 4 requests a second.
Zips only: `prepare` was not run. Terms as above.

**Fetched:** 68 contracts, all that expired by 31 Dec 2024, 1d and 1h, 828 monthly files, 11.5 MB, all checksums
matched, no file of a month after 2024-12.

| Market | Contracts | Quarterly expiries (symbol `_YYMMDD`) | Bars from |
|---|---|---|---|
| coin-margined (`cm`), BTCUSD and ETHUSD | 18 + 18 | 200925 to 241227, every quarter | BTC 2020-06, ETH 2020-07 |
| USD-margined (`um`), BTCUSDT and ETHUSDT | 16 + 16 | 210326 to 241227, every quarter | 2021-02 |

Checks on stamps and trade counts (no price was looked at):

- **Files run past delivery.** Some contracts have rows for days or months after expiry. Trades after delivery
  (08:00 UTC on the expiry day) occur only in the one hourly bar 08:00 to 09:00; later rows have no trades. Drop
  hourly bars ending after 08:00 of the expiry day and daily bars after the expiry day.
- The daily bar of the expiry day covers 00:00 to delivery, although `bar_end` reads the next midnight.
- Coin-margined 230929 and 231229 (BTC and ETH) lack 28 Aug to 1 Sep 2023 (96 hourly bars).
- Coin-margined `volume` counts contracts (BTC 100 USD, ETH 10 USD each, from memory, check) and `quote_volume` is in
  coins; USD-margined `volume` is in coins and `quote_volume` in USDT.
- The two 200925 contracts and the first weeks of others are thin (many hours without a trade in 200925).

## Sample files fetched (25 Dec 2026, checksums matched)

`spot LUNAUSDT-1h-2026-11.zip` (30 kB), `um BTCUSDT-metrics-2026-12-20.zip` (12 kB),
`um BTCUSDT-bookDepth-2026-12-20.zip` (553 kB). Kept in a session scratch folder, not in the store.

## Bars written twice (29 Dec 2026)

Of 75,137 hourly files two hold bars more than once: spot JUVUSDT 2022-03 (every bar four times, the 5-minute file too) and spot EDUUSDT 2026-06 (two bars). The JUV rows are identical copies, so dropping repeated times is enough; sums of volume without that step count them again.

## Do not use for

Live signals (files arrive a day late); quotes, spreads or fills; market capitalisation; anything about coins never
listed on Binance; joined histories of unchecked renames; publication of prices or series.

# models-r04: which exchange can deliver coins that Binance lacks (scouting, 29 December 2026)

Data engineer, `models`. No return computed or looked at; no price stored; nothing added to the store; no data request written.
Marks: [read] page opened (curl) ; [fetch] through WebFetch (a small model's rendering) ; [summary] search summary only ;
[asked] answer of the interface or bucket ; [local] counted from files already in the store ; [memory] ; [inference].

## Result in short

**No source looked at can carry the rule on coins absent from Binance.** The one that serves dead markets (Hyperliquid) has
far too few such coins (median 1 to 3 above 1 million dollars a day, never more than 7 above 0.5 million on a sampled date). HTX
drops ended contracts and has almost no coin that Binance lacks. The others are closed by their terms, gone, or unasked.
**Bitget was not asked at all** (403, below): that is the one open case.

| Source | Terms (read 29 Dec 2026) | Ended contracts | Coin perpetuals Binance lacks | History | Verdict |
|---|---|---|---|---|---|
| Bitget API | owner's word for the public API; `api.bitget.com/robots.txt` answered 403 "you have been blocked" | **not asked** | not counted | not asked | **stopped: needs the lead's / owner's word** |
| Hyperliquid (Amazon bucket) | no licence named, no account (as `cr_hl_state`) | yes | 26 Dec: 4 coins with open interest; above 5/2/1/0.5 M$: 0/0/0/1 by the day, 0/0/2/3 by 30-day median | 20 May 2023 on | data good, **too few coins** |
| HTX | agreement of 13 Jul 2023: no clause on bots; no commercial use of its material | **no** | 29 Dec: 0 above 0.5 M$ | funding from Oct 2020 for old names | **do not use** |
| Bybit (files in the store only, no request) | site refused earlier | yes (2021-24) | lower bound: median 7.5 to 11 above 1 M$ | 2021-24 | **cannot be judged, not to be fetched** |
| OKX | API agreement 28 Jul 2026, 9.4: market data only for personal trading | not asked | not counted | not asked | **owner** (research pull is outside 9.4) |
| dYdX | dydx.xyz terms (6 Jun 2025) bar robots; dydx.trade terms unreadable (script page) | not asked | not counted | not asked | **owner** |
| Kraken Futures | EEA terms 11.5 bar extraction (read by `cross_asset`); futures data were not "used so far" | not asked | not counted | not asked | **owner** |
| Coinbase International | owner cleared Coinbase | gone: the interface redirects (301) to deribit.com | none | | **gone** |
| Deribit | terms clause: no "systematic or automated data collection" | not asked | few altcoins [memory] | | **closed** (see the conflict below) |
| BitMEX | ceased 23 Sep 2026; terms 18.6(c) bar data mining and robots | not asked | none today | | **closed** |
| CoinEx | ceased operations 22 Dec 2026 | | none | | **gone** |
| BingX | customer agreement 6.2 (28 Dec 2026) bars robots and storing | not asked | not counted | | **closed** |
| Phemex | terms of 10 Jul 2025 bar crawlers; API only for trading there | not asked | not counted | | **closed** |
| Gate, KuCoin, MEXC | closed by `cross_asset-r02` | | | | not touched |
| Free publisher with all exchanges and dead names | two searches | | | | **none found** |

## 1. Bitget: not asked

- [read] `https://www.bitget.com/robots.txt` 200.
- [asked] `https://api.bitget.com/robots.txt` **403**, Cloudflare page: "Sorry, you have been blocked. You are unable to access
  api.bitget.com". House rule: one refusal ends the site. **No further request went to Bitget**, so points 1a to 1c are unanswered.
- [inference] It may be only the firewall's answer to a path the interface does not have; the desk's own job calls
  `api.bitget.com/api/v2/mix/market/` (code `quantdesk/desk_account/prices.py`). I did not test that. The lead or the owner decides.
- If allowed, the calls are: `contracts`, `tickers` (3 times), `history-candles` and `history-fund-rate` for the 30 ended and 10 living
  names and windows in `htx_ended_probe.csv`, then the depth of candles and funding. About 15 minutes of my time.
- [memory, do not rely] the interface keeps about 60 days of hourly bars in the recent-candles path (the desk's code says so);
  open interest, account ratio and taker flow have short histories or none.

## 2. Hyperliquid, bucket `aws-public-blockchain` [asked: names and sizes]

| What | Figure |
|---|---|
| Parquet `asset_ctxs`, Jan 2025 to Sep 2026 | 8.42 GB, 637 daily files; median day 12 to 15 MB |
| Raw `asset_ctxs` CSV.lz4, same span | 6.82 GB |
| Missing days, parquet | 8 Jul 2026, 28 and 29 Nov 2026; December has only the 2nd |
| Missing in raw | one day in July; raw runs to 26 Dec 2026 |
| Short files (under 10 MB) before October | 30 May, 8, 9, 27, 30 Aug, 15, 16, 18, 22 to 30 Sep 2026 |
| 22 Sep to about 1 Dec 2026 | most days short (October median 4.4 MB, 4 full days) in parquet **and** raw |
| December 2026 | raw is whole again (median 9.8 MB; short only 2 Dec) |
| Room | `disk 9`: enough (66 GB free) |

- **The raw asset_ctxs do not mend the gap.** [inference from names and sizes, no file opened for it] `parquet/funding_payments` (hourly,
  from 27 Sep 2025, sizes on 25 Sep, 15 and 31 Oct like any day) could rebuild funding and open interest;
  `market_data` has all 24 hour folders on 15 and 31 Oct (order books by coin), `parquet/fills` (from 25 May 2025) prices and volume.
  That is several hundred MB a day of reading for about 70 days.
- Signals: funding 7d yes; return 29 to 1 days yes; volatility yes; largest day yes; OI change 7d yes; account ratio and top traders
  **not in asset_ctxs** (could be derived from holdings from 27 Sep 2025, not the same definition); taker flow not there
  (fills from May 2025). Nothing before 20 May 2023, so no 2022.

### Coins absent from Binance [local]

Absent = no Binance USD-M perpetual file for that name **in that month** (all names of `files_A`, dead ones too). Month grain: a coin
listed by Binance in mid-month counts as present for the whole month. `k`, `1000`, `1000000` and the renames MATIC/POL,
RNDR/RENDER, MKR/SKY, KLAY/KAIA, EOS/A, AGIX and OCEAN/FET are folded. Dollar volume is the 24 hours to a Monday.

| Year (sampled Mondays) | all coins, median | absent, median | above 5 M$ | above 2 M$ | above 1 M$ | above 0.5 M$ | most above 0.5 M$ |
|---|---|---|---|---|---|---|---|
| 2023 from June | 51 | 8 | 0 | 0 | 0 | 0 | 4 |
| 2024 | 131 | 13 | 0 | 0 | 1 | 2 | 4 |
| 2025 (drawn Mondays) | 173 | 8 | 1 | 3 | 3 | 4 | 7 |
| 2026 (drawn Mondays) | 179 | 5.5 | 1 | 1 | 2 | 2 | 5 |

Today (26 Dec 2026, a Saturday; raw file): 235 contracts, 177 with open interest, 5 absent from Binance, of them PAXG no coin.
Half-spread is of the impact prices (an order of 6,000 dollars, not the top of the book) at 12, 14 and 16 UTC.

| Coin | 24 h, $ | 30-day median, $ | half-spread bp (12, 14, 16 h) |
|---|---|---|---|
| CASHCAT | 726,000 | 1,472,000 | 23, 21, 20 |
| PURR | 361,000 | 713,000 | 72, 71, 58 |
| XTEN | 286,000 | 1,536,000 | 53, 52, 56 |
| MNT | 273,000 | 479,000 | 12, 12, 11 |

## 3. HTX [asked]

- `robots.txt` of www.htx.com allows all; api.hbdm.com has none (404). Agreement [read, keyword search] "Last updated on: 13 July 2023".
- `swap_contract_info`: 441 contracts, 437 trading; 383 created in 2026. No list of ended ones.
- **Ended contracts are not served.** For 28 of 30 ended names (MATIC, FTM, RNDR, AGIX, OCEAN, EOS, SRM, FTT, LUNA, LUNC, WAVES, OMG,
  XEM, REEF, BLZ, KLAY, LINA, BOND, UNFI, ALPACA, TOMO, GLMR, CVC, STMX, MKR, OMNI, KEY, NULS):
  bars `status error, invalid-parameter, "invalid symbol"`; funding `err_code 1332 "The perpetual contract does not exist."`.
  ANT and MDT: `ok`, 0 bars in 2022/2024, funding only from Nov and Oct 2026 (a new contract under the old name).
  Control, 10 living names at 1 Apr 2022 and 1 Jun 2023: 30 bars each, funding from Oct 2020 to Jan 2021 on.
- Universe today (three calls 12:32, 12:34, 12:37 UTC): 437 quoted, 355 no coins (shares, indices, commodities, by HTX's labels),
  76 coins also at Binance, 6 not: of these SNPS and CMCSA look like shares and USDBRL a currency. **None above 0.5 M$.**
- A file download page exists (from 3 June 2026 new, the old path frozen after 3 Aug 2026) [read]; whether it keeps ended contracts
  is **unknown**, the page needs a script and I did not guess its bucket. No history of account ratio looked at: it no longer matters.

## 4. Bybit from the store [local, no request]

`ext/bybit_perps` was fetched only for names of Binance's own development list (`fetch_bybit.py`), so coins **never** at Binance are
missing and the figures are a lower bound: only coins Binance had at another time. Median per Monday of coins absent that month:
above 1 M$ 7.5 (2022), 8 (2023), 11 (2024); above 0.5 M$ 12, 12, 14; above 5 M$ 2, 2, 5; most above 1 M$ 21.
These are largely coins shortly before Binance listed them or after it dropped them [inference from the names].

## 5. Others, details

- **OKX** [fetch, `okx.com/en-gb/help/okx-api-agreement`, 28 Jul 2026]: 9.4 applies "equally to Market Data accessed through public
  endpoints"; data for personal, non-commercial trading and account management; automated pulls beyond what that reasonably
  needs are barred. A multi-year pull of every contract for research is not trading. No call made.
- **BitMEX** [read, terms PDF]: 1.2 "ceased exchange operations on 23 September 2026"; 18.6(c) "you may not use any data mining,
  robots or similar data-gathering or extraction methods". static.bitmex.com answered 403 on robots.txt (its terms PDF was taken
  from www.bitmex.com).
- **dYdX** [read] dydx.xyz/legal/terms-of-use, 6 Jun 2025: no "robot, spider, crawler, scraper, or other automated means or interface
  not provided by us"; [summary] dydx.trade terms bar automatic means "for any purpose". The software terms (dydx.exchange/v4-terms,
  12 Mar 2026, [fetch]) say nothing on it. The indexer was not called.
- **Deribit** [read, `statics.deribit.com/files/TermsofServiceDeribit.pdf`, no date seen]: market data "for personal use only"; "you
  will not ... conduct any systematic or automated data collection activities (including ... scraping, data mining ...)".
  **Conflict with the store:** `coin_exchanges.md` says Deribit's terms allow personal use, and `deribit_dvol` and
  `deribit_option_trades` were fetched by program. For the head.
- **Coinbase International** [asked]: `api.international.coinbase.com/api/v1/instruments` 301 to `www.deribit.com/`.
  [fetch] migrated 1 October 2026; only account histories stay about 12 months.
- **BingX** [fetch] support/articles/11263322387471; **Phemex** [fetch, first 100,000 characters] help-center/phemex-terms-of-use.
- **CoinEx** [read] its robots.txt address returns a page "CoinEx ceased operations on December 22, 2026".
- **Publisher search** (two): Hugging Face `rogerdehe/klines-*` (unnamed person, Binance, Bybit, OKX, funding partial, no interest or
  ratios) [summary]; Zenodo 20938723, CC BY 4.0, eight coins only [fetch]. Nothing named and complete.

## 6. Fees, taker, ordinary account

| Exchange | Taker | Source |
|---|---|---|
| Hyperliquid | 4.5 bp (maker 1.5); builder-run markets may add | [fetch] hyperliquid.gitbook.io, trading/fees |
| HTX | 6 bp (another of its pages says 5) | [summary] htx.com/support/900000089923 |
| Bitget | 6 bp | the desk's `config/desk_account.yaml`, not re-read |

## Lapses, for the record

- The 403 of static.bitmex.com/robots.txt came in the same command as the download of the terms PDF from www.bitmex.com.
- dydx.trade/terms was opened through WebFetch before its robots.txt was asked (404, no file). hyperliquid.gitbook.io answered
  robots.txt with a redirect (307) that I did not follow before reading the fee page.

## Files

In `/private/tmp/claude-501/s/348917095205/scratchpad/models-r04/data/` (names, dates, volumes, spreads; no prices):
`hl_today_20261226.csv`, `hl_absent_by_date.csv`, `hl_absent_names.csv`, `hl_asset_ctxs_sizes.csv`, `hl_raw_asset_ctxs_sizes.csv`,
`htx_ended_probe.csv`, `htx_today_all.csv`, `htx_absent_today.csv`, `bybit_local_absent_by_date.csv`, `bybit_local_absent_names.csv`.
Code beside it in `code/`. About 0.3 GB of raw Hyperliquid days passed through memory for today's table (with price columns, dropped).

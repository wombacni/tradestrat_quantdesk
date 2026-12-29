# cross_asset-r03, step B: perpetuals on things that are not coins (facts, no returns)

Data engineer, 29 December 2026 (a Tuesday in a holiday week: the dollar volumes below are of the thin days). Access as in [the access note](cross_asset-r03_access.md).
No price, mark, oracle, premium or funding rate was stored, joined or printed. One line a market: [cross_asset-r03_markets.csv](cross_asset-r03_markets.csv),
built by `scripts/research/center/cross_asset/r03_markets.py`. Kinds are my judgement from the names (84 marked doubtful).

## B1. Markets

### Hyperliquid (HIP-3): 373 names, 10 operators; only three still run

| Operator | Listed | Held at a midnight | Ended | Held from | Dollars traded, 24 h |
|---|---|---|---|---|---|
| xyz (trade.xyz) | 171 | 148 | 18 | 14 Oct 2025 | 1,881 million |
| io (Entropy) | 40 | 32 | 7 | 20 Aug 2026 | 53 million |
| para (Paragon) | 41 | 36 | 7 | 2 Apr 2026 | 3 million |
| flx, vntl, km, cash, hyna, mkts, abcd | 16, 15, 23, 17, 25, 24, 1 | 15, 11, 22, 15, 23, 5, 0 | **all** | - | 0 |

flx, km and vntl were last held in April to June 2026, cash in June and July, hyna up to September. 153 names are ended, 94 of them were held at some midnight.

Markets still running (220), by kind:

| Kind | Markets | Dollars 24 h, million | Days held (middle) | Accounts at midnight, December (middle) | Largest account's share of its side (middle) |
|---|---|---|---|---|---|
| US share | 121 | 537 | 161 | 198 | 40% |
| Index | 5 | 447 | 263 | 292 | 32% |
| Foreign share | 21 | 279 | 145 | 128 | 63% |
| Leveraged fund | 10 | 233 | 34 | 142 | 44% |
| Share not yet listed | 19 | 201 | 3 | 119 | 46% |
| Fund | 18 | 91 | 128 | 175 | 40% |
| Metal | 5 | 73 | 348 | 704 | 30% |
| Energy | 4 | 69 | 320 | 1,099 | 33% |
| Currency | 3 | 6 | 211 | 595 | 37% |
| Coin, coin index, rate, other | 14 | 0.8 | - | 26 to 114 | - |

- Total 1.94 billion dollars in 24 hours; 143 live markets above 100,000, 83 above 1 million, 30 above 10 million, 5 above 100 million (xyz:SP500 261, ANT 193, XYZ100 185, SKHX 149, SOXL 125).
- History is short: 20 names have 365 midnights or more, 87 live ones 180 or more. 66 names were never held at a midnight.
- **The same underlying at two or more operators:** 71 counting ended ones, 40 among live ones (NVDA, TSLA, AAPL, MU, SNDK, SKHYNIX, EWY, DRAM, SOXL, OPENAI, ANTHROPIC ...). xyz:ANT is Anthropic (search excerpt), io and para write ANTH; whether it has listed is unverified.
- **Also at Binance:** 120 live Hyperliquid underlyings, matched by name (column `venues_with_underlying`). Binance has SPY and QQQ (funds) where Hyperliquid has the indices; these are not counted as the same.
- Trap: a market with funding exactly zero in the hour has no holdings row. xyz:EUR, GBP, JPY miss 112 to 159 days between first and last.
- Settings (API, `meta`, `perpDexs`): max leverage mostly 10; margin mode `noCross` for 171 live markets, `strictIsolated` for 5; open-interest caps xyz 25 million for 90 markets, up to 1.25 billion; io mostly 10 million; para mostly 25 million. Open interest in contracts is in the table (no dollar value: that needs a price).

### Binance (USD-margined): 266 contracts that are not in the coin universe, of which 14 look like coins and 2 are gold tokens

| | 241 contracts first seen since 2026 without a spot pair | 25 older ones (XAU, XAG, XPT, XPD, COPPER, NATGAS, TSLA, NVDA, AAPL, ..., QQQ, SPY, PAXG, XAUT) |
|---|---|---|
| First and last file | in the table; first bars March to December 2026; all still there on 24 December | **unknown**: never listed by our loader; search excerpts: XAU 5 Jan, XAG 7 Jan, TSLA 28 Jan 2026 |
| Sizes (all files to 24 December) | 1d 3.5 MB, 1h 33 MB, 1m 1,028 MB, funding 0.7 MB, metrics 291 MB (the 227 non-coin ones: 6,343 daily-bar files) | unknown |

- Ended: none of the 241 by the listing of 25 December (a search excerpt names FLEXUSDT for delisting on 29 December).
- Kinds: 166 US shares, 28 foreign shares, 22 funds, 20 leveraged funds, 5 metals, 4 energy, 4 not yet listed, 1 currency (USDBRL), 14 coins, 2 gold tokens.
- Folders in the archive: monthly `klines, fundingRate, indexPriceKlines, markPriceKlines, premiumIndexKlines, aggTrades, trades, bookTicker`; daily also `bookDepth, metrics`. Index, mark and premium files exist as kinds; **their sizes and whether each contract has them are unknown** (not listed; see slips).
- Weekends: yes. The daily metrics files of the 241 include 9,952 Saturdays and Sundays. The names list is of 25 December and was not refreshed.

## B2. Rules (all read or searched 29 December 2026; "excerpt" = search summary of a page not opened)

| Topic | Hyperliquid, the protocol ([HIP-3](https://hyperliquid.gitbook.io/hyperliquid-docs/hyperliquid-improvement-proposals-hips/hip-3-builder-deployed-perpetuals), [deployer actions](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/hip-3-deployer-actions); undated) |
|---|---|
| Reference price | the operator sets oracle, mark inputs and `externalPerpPx` itself, at most every 2.5 s; mark moves clamped to 1% an update; all prices clamped to 10 times the start of day |
| Price limit | a new order may not trade or rest more than min(20%, 1 / max leverage) from `externalPerpPx`; the operator may only narrow it |
| Funding | hourly, one eighth of an 8-hour rate F = premium + clamp(interest - premium, -c, c); premium from impact mid against the oracle, averaged over the hour; times the operator's multiplier (0 to 10); cap 0.5% an hour. c default 0.03% (deployer actions; the general [funding page](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding) says 0.05% for the exchange's own perps); interest default 0.01% per 8 h |
| Fees, base tier, a side | twice the exchange's own (0.045 / 0.015%) at a fee share of 100%: **0.090% taker, 0.030% maker**; growth mode divides by 10: **0.009 / 0.003%** ([fees](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees); volume tiers and HYPE staking lower them) |
| Market ends | operator halts: orders cancelled, positions settled at the mark price; the same market can be reopened |
| Splits, dividends | nothing at protocol level; no rescaling of open positions |

| Operator | What differs |
|---|---|
| xyz | own pages closed to us. Excerpts: weekend session Friday 20:00 to Sunday 20:05 ET without an outside price; the oracle then follows the own book (EWMA, 30 minutes) inside "discovery bounds" (widths per market, **unknown**). Splits: market halted, all positions settled, reopened at the split price (SNDK 19 November, KIOXIA). Dividends: no payment, through price and funding (third party). API: multiplier 0.5 on 140 live markets, 0.005 on 13 (ten not yet listed, and PERP, SSI, THINK); interest 0 for EUR, GBP, JPY. Growth mode on all live markets but BMNR, GOLD, MSTR, PURRDAT, STRC, WULF (API, today) |
| io ([Entropy docs](https://docs.entropy.io/llms.txt), pages undated) | closed hours: oracle = w x own book (5-minute EMA) + (1 - w) x last public price or approved after-hours venue, w by book depth up to 95%; mark = own book clipped to +-1/max leverage around a centre reset each hour and up to 2 more times an hour (so **no limit on the whole weekend move**). Funding multiplier 0.5 in market hours, 0.125 outside; c 0.03%, interest 0.01% per 8 h. Fees as HIP-3 above; growth mode on all live markets but PRL. SNDK split: settled at the close, reopened at close / 8 |
| para | pages closed. From the API: multiplier 0.6 (29 markets), 0.1 (rates), 1.0 (DRV, HYPE2); four markets with own clamp, one with the spread premium formula; 7 crypto-type markets without growth mode. Weekend pricing, splits, dividends: **unknown** |

| Binance TradFi perpetuals (all excerpts, pages closed) | |
|---|---|
| Index while the home market is closed | since May 2026 an EWMA of its own impact mid (before: frozen) |
| Mark | median of two index-based prices and the contract price; basis over 1 minute since 31 August 2026 |
| Band | reported as 3% around the index at weekends and holidays, 5% otherwise for shares; sources disagree: **treat as unknown** |
| Funding | interest 0 for share contracts, cap +-2% an interval (some new ones 1%), every 8 or 4 hours; goes to 1 hour around leveraged-fund dividend events |
| Fees, ordinary account, a side | base taker 0.040%; promotion with maker 0 and taker 20% off (0.032%), announced to go on from 30 December 2026 until further notice |
| Splits, dividends | BITO split: contract size adjusted by 0.5, trading paused. Dividends paid as a funding-like amount (Samsung); leveraged funds differ |
| Market ends | delistings are announced; settlement rule **unknown** |

## B3. Amazon's bucket (manifest, field lists and listings only, plus our own old copies)

- **`asset_ctxs` does not hold the markets with a colon.** Two days still lying in scratch from the step 1 count (15 August 2025, 15 November 2026), coin column only: 0 colon names among 202 and 235 coins. So no oracle, mark, impact prices or open interest of HIP-3 there. The table also ends on **2 December 2026** (13.24 GB, 1,289 daily files from 20 May 2023, middle day 4 to 15 MB; raw `mainnet/asset_ctxs` csv.lz4, about 9 MB a day, goes to 26 December; its content for colon names was not looked at).
- **The order book (`mainnet/market_data`) has no colon markets either** (names of one hour on 15 June, 15 November, 26 December 2026).
- `fills` (the fields include `coin`, `px`, `sz`, `crossed`, `deployer_fee`) holds them: 584 days from 25 May 2025, 349 GB; about 282 GB from 14 October 2025.
- `funding_payments` (`time, coin, user, funding_amount, szi, funding_rate, ...`): 459 days from 27 September 2025, 127 GB. The reference price of an hour should follow as funding_amount / (szi x rate) where the rate is not zero (**not tried**).
- No candle table. Raw `node_fills_by_block` (hourly) is the exchange's own copy of the fills.
- The API offers `candleSnapshot` (the newest 5,000 bars only: daily covers everything, hourly only about 208 days) with volume and number of trades, and `fundingHistory` (hourly rate and premium, 500 rows a call). Whether it still answers for ended markets: not tried.
- Fault: `asset_ctxs` cut short from 22 September 2026 (2 to 6 MB instead of about 13; 540 of 1,440 minutes on 15 November).

## B4. Home prices in our store (by ticker; manifests and file dates only)

US shares and funds on the two lists: 232 tickers (of them Hyperliquid live 118, Binance 208).

| Set | All 232 | Hyperliquid live 118 | Until | Pre-market |
|---|---|---|---|---|
| `ext/alpaca_minutes` (1 min, raw, whole tape) | 141 | 78 | 23 or 24 December 2026 | yes |
| `ext/alpaca_daily` | 144 | 78 | 23 December 2026 | daily only |
| `ext/databento` (1 min, auction prices) | 61 | 40 | 22 December 2026 | yes |
| `daily/` (Yahoo) | 187 | 101 | 11 December 2026 | daily only |

- Minute bars by kind: shares 113 of 185, funds 20 of 27, leveraged funds 8 of 20. EWY, EWJ, EWT, SOXL, KORU, SNDK (from 2025; the old SanDisk before May 2016 is another company), SPCX (from 12 June 2026) are there. PALL is not.
- The minute archive took stocks by index membership, so which names have bars leans upward (`docs/DATA.md`, known faults).
- Gold, silver, oil, gas, copper, platinum: funds GLD, SLV, USO, BNO, UNG, CPER, PPLT in minute bars to 23 December; Yahoo `=F` series (GC, SI, CL, BZ, NG, HG, PL) daily to 22 December, not fit for returns. **No intraday futures**, so nothing for Sunday evening.
- Index futures: ES, NQ, NKD only as Yahoo daily (the ticker `ES` in the minute bars is Eversource, a share). SPY, QQQ minute bars to 23 December.
- Currencies: UUP, FXE, FXY, FXB minute bars; ECB daily rates.
- Korea, Japan: index dailies (^KS11, ^N225) to 18 December, EWY and EWJ minute bars. **No Korean shares at all**; Japanese shares only as far as `ext/intl_stocks` (Nikkei, daily, survivors; its end date not checked). No Hong Kong, China or India shares looked for beyond the index dailies (^HSI, ^NSEI to 18 December).

## Faults, in short

1. Three operators left; anything on flx, km, vntl, cash, hyna or mkts is a dead market's history.
2. No free record of the order book or impact prices of HIP-3 markets: **the cost of a real order in the past is not measurable**; only fees and trades.
3. Binance: 25 oldest and busiest contracts have no dates or sizes; its rules are excerpts.
4. Histories of months, not years.

## Slips

- `s3-ap-northeast-1.amazonaws.com/robots.txt` (the listing host of the Binance archive) answered **403** (an S3 "AccessDenied" for a name that does not exist). By the desk's rule that ends the site; my command had two listing calls (the folder names of `futures/um/monthly` and `daily`) chained behind it, which ran. After that no further request to that host; B1(c) rests on our cached listings of 25 December. Whether this 403 is a refusal is the head's to say: the desk's own loader uses this host. If not, the missing 25 and the new names take about 15 minutes.
- Search results from closed sites (binance.com, news sites) are used as excerpts and marked.
- No page's instructions were followed (GitBook pages ask agents to use an `ask` query; not used).

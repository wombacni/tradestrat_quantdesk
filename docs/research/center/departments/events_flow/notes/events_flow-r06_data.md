# events_flow-r06: can open interest of expiring Deribit options be had for 2021 to 2024?

**Correction by the lead, 30 December 2026, 22:05 UTC: the answer below no longer holds.** The method is switched off (error 13025); by Deribit's changelog since 27 November 2026, although it still answered the samples below. Nothing was loaded.

**Answer: yes for open interest by strike and call/put (state at 08:00 UTC), no for who bought and who sold.**
`public/get_last_settlements_by_currency` (type=delivery) on www.deribit.com, no key, gives one row an expired
instrument and day back to May 2017, about 125 calls for BTC and ETH 2021-2024. Trades are served only from about
mid November 2024, so no trade side for 2021 to October 2024. Checked 30 December 2026, 42 interface calls, none refused
(3 "bad request"). Sample answers in scratch only; nothing loaded into the store. No price after an expiry looked at.

| Method | Host | Earliest answered | Gives | Verdict |
|---|---|---|---|---|
| get_last_settlements_by_currency, delivery | www | 26 May 2017 | timestamp, instrument_name, position, index_price, mark_price, profit_loss, session_profit_loss | use this |
| same | history | - | HTTP 400 | no |
| get_last_settlements_by_instrument | www | - | refuses expired instrument ("instrument is not active") | no |
| get_delivery_prices (btc_usd) | www | 1 July 2016 | date, delivery price; paged by offset | prices only |
| get_last_trades_by_currency_and_time | both | 2021-24 samples empty; first answer between 8 and 22 Nov 2024 | price, amount, direction, iv, index_price, trade_id | late 2024 only |
| get_last_trades_by_instrument_and_time / by sequence | both | empty for BTC-26MAR21-40000-P | - | no |
| get_instruments expired=true | history (www: none before 2025) | 15 July 2016 | 89,026 BTC options before 2025: strike, type, listing and expiry times | list of strikes |

Paging of the settlements: 1,000 rows a page, newest first, `continuation` token; `search_start_timestamp` is the newest
time wanted. Rows a day: BTC about 28-31 (2021-22), 40-56 (2023-24); ETH about 40 (end 2023). Four years: about 60
pages a coin, under 10 minutes, about 30 MB raw, under 5 MB as parquet.

## What `position` is

The public method is not in the current documentation index, so the meaning rests on the figures, not on a definition.
- From 22 September 2021: one-sided open interest in coins. 24 Sep 2021: 64,553 BTC (published "nearly 65,000" at
  Deribit). 29 Dec 2023: 178,579 BTC (published "more than 178,000") and ETH 3.48 bn USD (published 3.5 bn).
- Up to 21 September 2021 (and in 2017-18): **twice** the open interest. Every position is an even number of 0.1 lots
  (share even 1.00 every day; after the change about 0.50). 26 Mar 2021: 197,645 / 2 = 98,823 (published about 100,400).
  22-24 Sep 2021 pages show about 0.5 even: the change is one day, 22 September 2021.
- ETH parity was tested for December 2023 only; test ETH before the change after the load.
- Rows are only strikes with a position (e.g. 29 Dec 2023: 108 rows, 118 listed; none delivered unlisted).
- Published totals: [CoinDesk/The Block via search, 29 Dec 2023](https://www.coindesk.com/markets/2023/12/28/a-record-11b-crypto-options-expiry-looms-as-btc-shows-little-volatility/),
  [March 2021](https://cointelegraph.com/news/bulls-favored-ahead-of-record-6-1b-bitcoin-options-expiry-on-march-26),
  September 2021 (CoinDesk piece). Read as search excerpts only, not the articles.

## 07:00 against 08:00

Trades alone cannot give open interest: no field says whether a trade opened or closed. The settlement row is the state
at 08:00. Change since 07:00 is at most the volume traded between, in that strike:

| Expiry (BTC) | delivered | traded 07-08 in expiring | share | largest single strike |
|---|---|---|---|---|
| 27 Dec 2024 (quarter) | 149,355 | 259 (first 1,000 trades of the hour only) | at least 0.17 % | 8 % (same limit) |
| 29 Nov 2024 (month) | 98,047 | 98 | 0.10 % | 2 % |
| 4 Dec 2024 (day) | 2,929 | 39 | 1.3 % | 65 % |
| 7 Dec 2024 (day) | 8,655 | 40 | 0.5 % | 34 % |

So the total is nearly the same; single strikes of small daily expiries can differ much. Three of four samples are
complete hours. For 2021 to October 2024 the bound cannot be measured (no trades). The figure was not published before
08:00: a rule using it as "known at 07:00" leans on this closeness and must say so. Live, the ticker gives open
interest at any time.

## Trade side and other sources

Sellers' sign cannot be estimated for 2021 to October 2024 from Deribit. The store's `ext/deribit_option_trades` starts
December 2024. The boundary (between 8 and 22 November 2024, about 25 months before today) looks like a rolling window
(an inference, not stated by Deribit): late 2024 trades may vanish soon. Other sources (tardis.dev first-of-month files,
Binance options, CryptoDataDownload, academic deposits) were **not checked**: open interest did not need them; for trade
side or an intraday open-interest check they are the next place to look.

## Open doubts

No second source by strike. Terms bar automated collection; allowed for private use by the owner (29 Dec 2026).
The settlement endpoint is undocumented for public use and could change. Request: `data_requests/ef_deribit_expiries.yaml`.

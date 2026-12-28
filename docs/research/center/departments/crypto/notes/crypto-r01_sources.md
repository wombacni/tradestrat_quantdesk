# crypto-r01: source check (data engineer, 28 December 2026)

Nothing loaded. Terms read on 28 December 2026. Sample requests: Gemini (symbol list, 12 candle calls, 3 of them "not a symbol"),
Coin Metrics (catalog twice, repository metadata, `btc.csv`), Binance.US (two listings, then a 403: stopped). No price was printed.

## Bottom line

**No unread source found that can decide the question today.** Before April 2021 there is too little American data with 20 coins a day
(about nine months from mid-2020). For 2021 to 2026 the only American venue with free bulk history is Binance.US: a new signal, but on
years whose coin returns the desk has seen, and thin from mid-2023 (not measured). Otherwise months to come.

## 1. Terms of Coinbase: owner must decide

- [Market Data Terms](https://www.coinbase.com/legal/market_data): **HTTP 403, not read, not worked around.** Developer Platform terms and
  coinbase.com/blog answer 403 too. A search snippet (second hand, not relied on) says use is limited to personal or research purposes and
  forbids passing on works "derived from the Market Data" without consent.
- [Exchange docs](https://docs.cdp.coinbase.com/exchange/introduction/welcome): "By accessing the Exchange Market Data API, you agree to be
  bound by the Market Data Terms of Use." and "Market Data APIs provide market data and are public."
- robots.txt: www.coinbase.com does not exclude /legal or /blog for `*` (the 403 is a block all the same); api.exchange.coinbase.com answers 401.
- So: **accepted terms that nobody has read.** `coinbase_daily` and `coinbase_daily_full` were fetched under them, and `America` rests on them.

## 2. Before April 2021 (counts and volumes only; no return, no price gap)

Binance spot USDT (files in `crypto_archive`, leveraged and stable names excluded, at least 30 traded days in the half-year), median daily
volume per half-year; Kraken USD pairs from `ext/crypto/clean/kraken_daily` (dollar volume there is approximated).
"Kraken" = of the Binance coins, number that have a Kraken USD pair; "med" = their median daily dollar volume, million; ">=1m" = of them at least 1 million.

| Half | Binance >1m | Kraken | med | >=1m | Binance >5m | Kraken | med | >=1m |
|---|---|---|---|---|---|---|---|---|
| 2017H2 | 5 | 2 | 20.2 | 2 | 3 | 1 | 25.1 | 1 |
| 2018H1 | 12 | 6 | 4.8 | 6 | 10 | 5 | 6.4 | 5 |
| 2018H2 | 19 | 9 | 0.84 | 4 | 17 | 8 | 0.98 | 4 |
| 2019H1 | 28 | 9 | 0.68 | 4 | 14 | 6 | 2.1 | 4 |
| 2019H2 | 26 | 14 | 0.24 | 5 | 10 | 7 | 1.5 | 5 |
| 2020H1 | 35 | 20 | 0.27 | 5 | 17 | 14 | 0.46 | 5 |
| 2020H2 | 100 | 37 | 0.29 | 9 | 48 | 28 | 0.47 | 9 |
| 2021H1 | 220 | 57 | 1.25 | 36 | 162 | 55 | 1.25 | 36 |

Coinbase, no call made:
- **Lower bound from the store** (`coinbase_daily_full`, only coins that later ranked in Binance's top 60; delisted or small ones largely absent):
  32 USD pairs have candles by 1 January 2021 (AAVE ALGO ATOM BAL BAND BCH BNT BTC COMP DASH EOS ETC ETH FIL GRT KNC LINK LRC LTC MKR NMR
  OMG REN SNX UMA UNI XLM XRP XTZ YFI ZEC ZRX), 39 by 1 April 2021. Of the 32, on Binance above 1m / 5m: 2019H2 12 / 7, 2020H1 14 / 12,
  2020H2 29 / 22. A coin in that list was not necessarily listed during the earlier half-year on Coinbase.
- **Third-party figures, low confidence:** all assets on Coinbase about 4 (2017), 14 (2018), 40 (end 2019), 90 (end 2020), including USDC-only and
  custody, so USD pairs were fewer. No official list was readable.
- Reading: 20 scored coins a day on Coinbase from about mid-2020 only. Kraken never had 20 liquid ones before 2021.
  A study of July 2020 to March 2021 (about 270 days) is too short to decide the claim.

## 3. Other American venues

| Venue | Terms, access | History, dead coins | Volume, American? | Verdict |
|---|---|---|---|---|
| Binance.US | [history page](https://www.binance.us/institutions/market-history): "Candlestick, Trade, and AggTrade data for all pairs available for download", with a programmatic recipe; commercial uses named there are forbidden without consent; "subject to Binance.US' [Terms of Use](https://www.binance.us/terms-of-use)". Page shows only the introduction ("You agree to BAM's Terms by creating an account"); **the full PDF answers 403: not read** | bulk zips with checksums from Sep 2019 (BTCUSD: 69 months to Nov 2026); 172 USD and 235 USDT symbols, delisted ones included | US residents. Volume **not measured**: a 403 on the first sample file (I had asked the storage host behind the listing, not the documented data.binance.us); stopped. From memory, check: collapse and end of USD pairs after June 2023 | **owner must decide** |
| Gemini | [Market Data Agreement](https://www.gemini.com/legal/market-data-agreement), 12 Oct 2025, accepted by use: may "receive, download, store, and copy" for "personal and/or internal use"; no redistribution; not for making an "investment product" | daily candles return **364 days only**; about 79 USD coins; dead ones not served | 2026 median a day: BTC 13.5m, LINK 0.18m, LTC 0.08m, AAVE 0.05m, UNI 0.03m, FIL 0.02m, DOT 0.012m, INJ 0.010m, OP 0.002m | **not usable**: too thin, too short |
| Bitstamp | terms page is a bot check: not read. **robots.txt disallows /api/** for all agents | BTC and a few old coins already in the store (fetched through that API) | European company | **owner must decide**; do not fetch |
| Kraken | see `crypto.md` | in the store, from 2013 | American, 2021 to 2026 already read; before 2021 unread but too thin (table above) | usable now, cannot decide |
| CME futures | site terms forbid bots (search result; the page timed out) | BTC, ETH, few others | American institutions, no cross section | **not usable** |
| Bittrex | trading ended 4 Dec 2023; no official archive or API found | | | **not usable** |
| Poloniex, Crypto.com, Robinhood, LMAX, itBit/Paxos, Cboe Digital | not examined: from memory not American demand, no public history, or too thin for 40 coins | | | **not checked**, low priority |

## 4. Flows of the US coin funds: no usable source

- Farside: farside.co.uk answered 403: **not usable** by script.
- SoSoValue: API needs a key asked for by email, and serves 1 month to 300 days (docs disagree): **owner** (not worth asking).
- Issuers (BlackRock [terms](https://www.blackrock.com/corporate/compliance/terms-and-conditions)): no "robot, spider ... or manual process to ... copy": **not usable**.
- The Block: terms not read. Exchanges' data: not checked. SEC.gov not requested.
- Timing, from memory and second hand: a day's flow is complete only in the US evening or the next morning, with late corrections.

## 5. Supply of tokens

- **Coin Metrics community** (CC BY-NC 4.0, [LICENSE](https://github.com/coinmetrics/data/blob/master/LICENSE)): `SplyCur` daily for only **139** assets
  (none of SOL, AVAX, ATOM, NEAR, APT, ARB, SUI, FIL); `CapMrktEstUSD` (size) for **864**, first year of data 2018: 8, 2019: 146, 2020: 101,
  2021: 110, 2022: 66, 2023: 62, 2024: 138, 2025: 169, 2026: 64; 69 ended before 2026. **Not point in time:** rows of 2015 and 2020 carry a
  completion time of February 2021. GitHub copy last pushed 24 May 2026; the API is current. **owner must decide** (non-commercial).
- DefiLlama ([terms](https://defillama.com/terms), effective 24 June 2025): no "robots, spiders or other automated means to access the Site";
  personal, non-commercial use; liquidated damages; unlocks are in the paid API: **not usable** (free). This also settles the "unsettled" note: read for unlocks only, not for the stablecoin set.
- Tokenomist: paid API: **owner**. CryptoRank: unlocks in a paid tier, key; terms not read: **owner**. Messari: key: **owner**.
  CoinGecko: API terms forbid storing (`crypto_archive.md`): **not usable**.
- No free, point-in-time unlock history found.

## 6. Binance delisting and listing announcements

- www.binance.com/robots.txt disallows `*/bapi/` (only `/bapi/fe/` allowed), which holds the announcement list; the [terms](https://www.binance.com/en/terms)
  page returns HTTP 202 with no text: **not read**. The [developer page](https://developers.binance.com/docs/cms/announcement) documents a live push topic only, no history.
- **Not usable** by script. First and last trade dates are already in `crypto_archive`; they are not announcement times.

## For the head

1. Ask the owner about Coinbase's terms (he can open the page in a browser): the standing data and the rule depend on them.
2. Binance.US is the one candidate for an unread American signal; it needs the owner's reading of the terms.
3. Else: freeze the rule and let months to come judge.

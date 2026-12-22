# crypto: daily and hourly spot bars (Bitstamp, Kraken)

Retrieved 2026-12-22. Store: `data/store/ext/crypto/{raw,clean}/`, provenance in
`provenance.jsonl`. Build: `scripts/nl/data/build_crypto.py`, loaders `loaders_crypto.py`.
No key or account was used. No strategy performance was computed. The data tables and checks
here are Bitstamp and Kraken only.

## Binance: cancelled, not to be used

The download from `data.binance.vision` was stopped on 2026-12-22 at 05:08 UTC by decision of the
main session, unfinished. Partial raw files remain under `raw/binance/` (spot 1d and 1h,
funding). They are **unchecked and not to be used**; no Binance table exists and no check is
claimed for them. `load_crypto_daily(..., "binance")`, the hourly loader and `load_funding` raise
`FileNotFoundError` saying so. Terms read, should this be taken up again: Binance Vision Dataset
Terms v1.1 (CC BY-NC-SA 4.0 plus trading one's own money, no redistribution); its FAQ allows an
external AI provider only as a processor that does not train on the data (**owner to check the AI
account's training setting**).

## Sources and terms (paraphrased)

- **Bitstamp** public API `https://www.bitstamp.net/api/v2/ohlc/` (BTC, ETH, LTC, XRP, BCH, ETC,
  ZEC against USD; XMR, DASH, EOS answer 404). The API page allows 400 requests a second and
  10,000 per 10 minutes, and asks companies using the data commercially to sign a data licence.
  The terms-of-use page returned a JavaScript bot check: **not read**, not worked around.
- **Kraken** OHLCVT archive, direct file links on support article 360047124832, served without
  login (the article addresses it to customers), plus the public `OHLC` and `AssetPairs` API for
  days after 2026-09-30. The API guide requires permission for non-personal commercial use. The
  global terms grant use "for your own benefit" and forbid scraping and bots on Kraken content;
  only the published files and the documented API were used (first 100,000 characters of the
  terms read).

Raw and clean files are never committed. Do not republish bars from any exchange.

## Stamp convention (checked, the point that matters)

Both exchanges stamp a bar with its **opening** time in UTC (Kraken: archive README; Bitstamp:
not documented, but the running bar carries the start of the running period). Clean tables:
`date` = UTC day covered, `bar_end` = `available` = 00:00 UTC next day. Evidence:

- Daily close equals the close of the last traded hour of the same UTC day on **100.0%** of days
  for every Bitstamp and Kraken coin series; with the date shifted by one day, under 4%.
- The 12 March 2020 crash is in row 2020-03-12 (Bitstamp BTC close 7,934.57 then 4,841.67).
- IBIT 10-K: 93,365.36 USD per bitcoin (principal market, 23:59 New York, 2024-12-31). Bitstamp
  at that hour: 93,355.0 (-0.01%); one day earlier -1.1%, one day later +2.3%.

## Published numbers reproduced

| Number (document opened) | Theirs | Ours | Difference |
|---|---|---|---|
| BRRNY on 2024-12-31 (Bitwise BITB 10-K, sec.gov); an average over 15:00-16:00 New York | 93,730.35 | 93,699.75 (Bitstamp, mean of OHLC of that hour) | -0.03% |
| same, against the last trade at 16:00 (`ny_close`) | 93,730.35 | 93,415.0 | -0.34% (rate is an average) |
| IBIT price above (sec.gov, bit20241231_10k.htm) | 93,365.36 | 93,355.0 | -0.01% |
| Kraken archive MANIFEST: bars / pairs / files | 598,910,464 / 1,760 / 12,350 | 598,906,737 / 1,759 / 12,349 | exactly the one stray file `BTCUSD_Daily_OHLC.csv` (3,727 lines) |

Integrity: the five Kraken parts match the published SHA-256 sums and the joined file matches the
hash on the support page. Full archive and 2026 Q1 to Q3 files agree on every common USD daily
bar; archive and API agree on 297,291 daily bars (39 differences, all in EURR and USDR, at most
0.4%).

The three sec.gov filings cited in this sheet (IBIT, BITB and ETHA 10-K) were read on 2026-12-22
with the assistant's web search and web fetch tools, not by a script. Automated requests to
sec.gov are now ruled out for this programme and they were not reopened; the two prices in
`build_crypto.py` are typed constants.

## Coverage, gaps and quality

Daily bars with trades; "thin from" = first month with median daily dollar volume of at least
500,000 USD (a 5,000 USD order is then 1% of a day), "steady from" = never below it again.

| Coin | Source | From | Thin from / steady from | Days without trade | Hours without trade |
|---|---|---|---|---|---|
| BTC | Bitstamp | 2011-08-18 | 2013-04 / 2013-04 | 33 | 6,443 |
| BTC | Kraken | 2013-10-06 | 2016-03 / 2016-11 | 12 | 12,124 |
| ETH | Bitstamp | 2017-08-16 | 2017-08 / 2017-08 | 0 | 35 |
| ETH | Kraken | 2015-08-07 | 2016-03 / 2017-03 | 6 | 4,743 |
| LTC | Kraken | 2013-10-24 | 2017-05 / 2020-01 | 187 | 23,519 |
| XRP | Kraken | 2017-05-18 | 2017-05 / 2017-05 | 1 | 1,343 |
| XMR | Kraken | 2017-01-02 | 2017-09 / 2023-08 | 1 | 2,775 |
| BCH | Kraken | 2017-08-01 | 2017-08 / 2026-09 | 0 | 1,398 |
| ETC | Kraken | 2016-07-27 | 2017-05 / never | 1 | 5,536 |
| DASH | Kraken | 2017-04-12 | 2017-09 / never | 1 | 5,626 |
| ZEC | Kraken | 2016-10-29 | 2017-06 / 2025-10 | 1 | 5,222 |
| EOS | Kraken | 2017-07-01 to 2025-06-30 | 2017-07 / never | 177 | 5,637 |

Median daily dollar volume (USD, about): BTC on Bitstamp 7,000 in 2012, 1.0 million in 2013,
5 million in 2014; BTC on Kraken 4,000 to 11,000 in 2013-2015; ETH on Kraken 800 in 2015;
LTC on Kraken **170 to 3,100 in 2013-2016**. ETC, DASH and ZEC on Kraken were mostly 0.05 to 0.45
million in 2019-2024. Dollar volume is approximated from hourly volume times typical price.

- No duplicates, non-positive prices or OHLC inconsistencies in the priority series.
- Outages: Bitstamp 2015-01-05 10:00 to 01-09 21:00 UTC (107 hours, no daily bar 01-06 to 01-08);
  Kraken about 50 hours from 2018-01-11. **Kraken hourly bars are missing from 2026-10-01 to
  about 2026-11-21** (1,249 hours; the archive ends and the API keeps only 720). Daily is complete.
- Kraken holes: EOS has no trade from 2017-08-22 to 2018-02-15 (a +664% "daily return" across it
  is an artefact of the hole). 20 pairs have holes above 60 days.
- **Kraken archive, delisted pairs:** 71 of 152 ended pairs stop exactly on a quarter end (40 on
  2025-12-31). This suggests the last partial quarter before a delisting is missing.
  It cannot be tested (only 2026 quarters are linked). Do not use for delisting returns.
- Wicks: hours with a low under 80% or a high over 125% of the neighbouring closes are rare
  (BTC 13 Bitstamp, 8 Kraken, e.g. Kraken 2013-11-07 high 3,484 at a price near 300; Bitstamp
  LTC 2020-06-09 low 20 at 46). ZEC's launch week on Kraken is unusable. A close-only rule is
  not affected by them.

Agreement of daily closes (median / largest difference, date of the largest):

| Coin | Bitstamp vs Kraken, days | Median | Max |
|---|---|---|---|
| BTC | 4,810 | 0.05% (about 1% in 2013-2014) | 26.5% (2013-10-22, thin Kraken) |
| ETH | 3,414 | 0.03% | 5.1% (2018-01-11) |
| LTC | 3,473 | 0.07% | 11.0% (2017-06-16) |
| XRP | 3,504 | 0.05% | 16.6% (2018-01-11) |
| BCH | 3,305 | 0.09% | 25.7% (2018-11-19, fork) |

Bitstamp ETC (from 2025-07) and ZEC (from 2026-03) are too sparse to use (ETC differs from
Kraken by up to 103%). Before 2013-10 Bitstamp BTC has **no second source** here.

## Survivorship and symbol traps

`clean/listing.parquet` has one row per exchange and pair: `first_bar`, `last_bar`, `delisted`,
`kind`, `status_now`. **`delisted` is computed from bars, not from an exchange notice**: no trade
in the 14 days before 2026-12-22 (`status_now` separately says what Kraken's API reports).

- **Kraken** (from `clean/kraken_daily`): 775 USD pairs ever listed, 623 still trading, 152
  delisted. Coins: 753 / 606 / 147; stablecoins 19 / 14 / 5; fiat 3 / 3 / 0.
- **Bitstamp**: the 7 coins fetched, all trading; not a survivorship count of the exchange.
- **Binance rows (787): listing only, not checked.** Pair names are those in the public bucket;
  `first_bar` and `last_bar` are read from each pair's first and last monthly daily file (both
  downloaded in full); `delisted` means no bar on 2026-11-30 in them; `kind` is guessed from the
  ticker (for `tokenized` also from the first month). 5 pairs without a monthly daily file are
  absent. No history between those files has been checked. Do not use these rows for research.

Kraken coins by year (alive = listed by then and trading after the year end or today):

| Year | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| New | 2 | 0 | 1 | 3 | 7 | 3 | 12 | 22 | 43 | 119 | 17 | 79 | 284 | 161 |
| Alive | 2 | 2 | 3 | 6 | 13 | 16 | 28 | 50 | 93 | 212 | 228 | 301 | 556 | 606 |

- A `delisted` flag does not say why; a surviving-coin universe chosen today is biased upwards.
- BCH: a BTC holder received BCH in August 2017; the BTC price does not contain it.
- Kraken `LUNA` is the old chain (Luna Classic prices), `LUNA2` the new one. Kraken `AUSD` is
  A/USD (Vaulta). EOS was swapped 1:1 into A. Do not join.
- XMR: Binance delisted it on 2024-02-20. Kraken closed it in Ireland and Belgium (2024-05),
  the EEA (2024-10-31) and Canada (2025-09-02); India lost XMR, DASH and ZEC (year not on the
  page). The global Kraken series continue, but an EEA resident could not have traded them there.

## Alpaca (public pages, no account)

Spot fees per side, 30-day volume tier 1 (under 100,000 USD): maker 0.15%, taker 0.25%; falling
to 0.00% / 0.10% above 100 million. Charged on the asset received. 24/7. Market, limit, stop
limit; `gtc`, `ioc`. No margin, no shorting. At most 200,000 USD per order. Minimum for USD
pairs: 10 USD (docs page updated 2026-11-17; a support FAQ dated 2026-06 says 1 USD). USD pairs
(support article, March 2026) include BTC, ETH, LTC, BCH, XRP, **not** XMR, DASH, ZEC, ETC, EOS
or A. Eligibility of the owner's country or state was not checked. Spreads were not measured.

## Spot ETFs (first trade from Yahoo, fee from the issuer or filing)

| Fund | First trade | Fee | Launch waiver |
|---|---|---|---|
| IBIT | 2024-01-11 | 0.25% (ishares.com) | not on the page |
| FBTC | 2024-01-11 | 0.25% (Fidelity release) | six months |
| BITB | 2024-01-11 | 0.20% (bitwiseetfs.com) | not on the page |
| ETHA | 2024-07-23 | 0.25% (ishares.com) | 0.12% on the first 2.5 bn to 2025-07-23 (10-K) |
| FETH | 2024-07-23 | 0.25% (Fidelity release) | to 2025-01-01 |

## Which source per coin (data quality only, no splicing)

| Coin | Use | Usable for a 5,000 USD order from | Reason |
|---|---|---|---|
| BTC | Bitstamp | 2013-04 | longest, liquid, complete hourly. 2012-08 to 2013-03 is very thin |
| ETH | Kraken | 2016-03 | the only source that covers 2015-08 to 2017-08 (Bitstamp starts 2017-08) |
| LTC | Kraken | 2017-05 | almost untraded before; Bitstamp starts 2017-06 |
| XRP | Kraken | 2017-05 | Bitstamp from 2016-12 has 27 empty days at the start |
| XMR | Kraken | 2017-09 | only USD source here |
| BCH | Kraken | 2017-08 | from the fork (Bitstamp from 2017-12) |
| ETC | Kraken | 2017-05, often thin | only usable source |
| DASH | Kraken | 2017-09, often thin | not on Bitstamp |
| ZEC | Kraken | 2017-06, often thin | launch 2016-10 unusable |
| EOS | Kraken | 2018-02-16 to 2025-06-30 | hole before; ends with the swap to A |

## Loaders

`load_crypto_daily(coin, source)`, `load_crypto_hourly` (indexed by `bar_end`),
`ny_close(coin, source)` (last trade at or before 16:00 New York, daylight saving handled),
`load_crypto_listing()`, `alpaca_crypto_fees()`. Source `"binance"` and `load_funding` raise (see
above).

Timing: row d is known at d+1 00:00 UTC (19:00 or 20:00 New York on day d). The New York close
of d+1 comes **20 to 21 hours** later (the pre-registration says 16 to 17; its backtest timing,
the close of row d+1, is unaffected). Days without a trade are absent: reindex to calendar days
and hold, do not trade, on them.

## Do not use for

Delisting returns; fills or spreads (bars are trades, not quotes); volume before 2017 as a
capacity measure on Kraken; anything from Binance; joining sources or renamed symbols;
republishing.

# events_flow-r05: exchange wallets on Ethereum, deposit detection, and the size of the transfer table

Data engineer, 30 December 2026. No data file of the bucket was read; no price, no return. Merged list (scratch, not committed):
`/private/tmp/claude-501/s/873273256953/scratchpad/events5/data/exchange_wallets.csv`. Contracts: `events_flow-r05_contracts.csv` beside this note.

## Contracts in one table (396 perpetuals with a bar 2021-2024; `LEND` ended 2020 and is out)

| home | symbols | graded sure |
|---|---|---|
| ethereum | 124 | 108 |
| multi (Ethereum and another chain) | 74 | 52 |
| own_chain | 150 | 57 |
| bnb | 25 | 1 |
| other (L2, other chain, index) | 23 | 3 |

197 of the 198 ethereum/multi symbols have a contract (CGPT has none). "sure" = address found in two lists (trustwallet `info.json` per address; Uniswap
default list; Optimism list; trustwallet tokenlist). "likely" contract rows rest on one list, with the name matching. HIFI and LEVER: a web search summary only.
Rows without a contract are recall, not looked up. FLUX is doubtful (lists disagree on decimals). Extra rows give predecessor or old contracts with `from`/`to`
months; **only the GALA, VANRY, LUMIA, G and HIFI months were checked against a search summary, the others are from memory.**
Filter on `home`: a `multi` coin's Ethereum transfers are a part of its flow only (AXS/SLP on Ronin, ARB on Arbitrum, BNB-chain coins).

## Exchange wallet lists

Read 30 December 2026. Counts are unique Ethereum (or all-EVM) addresses in the file read.

| Source | URL | Licence or terms | Read | Addresses | As of | Retired wallets | Hot/cold/deposit |
|---|---|---|---|---|---|---|---|
| Dune Spellbook `cex_evms_addresses.sql` | raw.githubusercontent.com/duneanalytics/spellbook/main/dbt_subprojects/hourly_spellbook/models/_sector/cex/addresses/chains/cex_evms_addresses.sql | Business Source License 1.1 (LICENSE read in full): copying and non-production use allowed, no data platform; GPL from 2027-03-03 | whole file (parsed) | 4,957, 328 exchange names | each row `added_date` 2022-08 to 2026 (439 / 1,231 / 1,171 / 2,055 / 61 by year 2022-26) | yes, FTX and others kept; **no start or end date of use** | by name only: 54 hot, 31 cold, 38 deposit, 4,834 not told |
| DefiLlama-Adapters, `projects/<exchange>/index.js` | raw.githubusercontent.com/DefiLlama/DefiLlama-Adapters/main/projects/... | **no licence file and none in package.json found**: read only | binance, okex, bitget, kucoin, gate-io, huobi, bitfinex, gemini | 508 | main branch today | some old ones in comments; history not read | rarely (comments) |
| Bitfinex own list | raw.githubusercontent.com/bitfinexcom/pub/main/wallets.txt | no terms in the file | whole file | 16 | today | one "old hot wallet" | hot/cold told |
| brianleect/etherscan-labels | github.com/brianleect/etherscan-labels | MIT, but scraped from etherscan.io, whose terms forbid scraping | read, **left out of the merged file** | 29,945 labels; 225 exchange rows matched, only 4 not in the others | last scraped 18 June 2023 | what etherscan showed then | partly |
| dawsbot/eth-labels | github.com/dawsbot/eth-labels | MIT; also etherscan labels | README start only, data not read | "144k" across chains (search summary) | not read | - | - |
| Paper dataset (Park et al. 2026) | arxiv.org/abs/2610.41888 ; github.com/dunamu-labs/cex-address-classification | CC BY-NC-ND (paper) | paper text extracted in part, README, data_sources | 1.58 M exchange addresses in the paper; **raw list not published** | May 2026 | - | - |

Merged file (Dune, DefiLlama adapters, Bitfinex; without the etherscan dump): 5,225 addresses, 328 exchange names; columns address, exchange, kind, source, as_of, label.

| Exchange | merged addresses | of which Dune |
|---|---|---|
| OKX | 408 | 274 |
| Coinbase | 288 (+177 Prime) | 287 |
| Kraken | 254 | 254 |
| Huobi/HTX | 243 | 242 |
| Binance | 150 | 150 |
| KuCoin | 108 | 81 |
| Bitget | 87 | 36 |
| Crypto.com | 61 | 61 |
| Gate.io | 59 | 12 |
| Bybit | 50 | 50 |
| Bitfinex | 47 | 38 |
| FTX (+US) | 19 (+5) | all |

**Well-known hot wallets of 2021-2024.** 22 addresses checked (from memory): Binance 1-5, 8, 14, 15, 16; Coinbase 1 and 10; OKX; Kraken 1 and 4; Huobi 1;
KuCoin 1; Gate 1; Bybit; FTX 1 and 2; Bitfinex; Crypto.com 1. **All 22 are in the Dune file.** This is a spot check of famous ones, not a coverage measure.

**Exchanges' own proof-of-reserve pages.** Not opened by program or by hand. Links as listed in dunamu-labs `docs/data_sources.md` (read): binance.com/en/proof-of-reserves,
okx.com/en-sg/proof-of-reserves/download, bybit.com (audit report), bitget.com, kucoin.com, htx.com, mexc.com, gemini.com; Bitfinex on GitHub (read). Binance first published
hot and cold addresses on 10 November 2022 (theblock.co/post/185230, search snippet only), so a PoR page cannot show what was retired before then.
Gate, Crypto.com, Kraken, Coinbase: their pages and terms were not read; whether they list addresses is open. The DefiLlama Binance adapter fetches a binance.com endpoint: not used.

**The best list is Dune's. Its worst hole:** no address carries the period in which it was used, and every label was written in August 2022 or later (hindsight: a wallet
retired or an exchange closed before anyone labelled it may be missing, and nothing shows which). Second: the per-customer deposit addresses, where a seller's tokens
arrive first, are in no list. Third: coverage differs widely by exchange and year, so counts across exchanges are not comparable.

## Finding deposit addresses and hot wallets from transfers

| Method | What it does | Precision reported | Token transfers only? |
|---|---|---|---|
| Victor 2020, deposit-address reuse (fc20.ifca.ai/preproceedings/31.pdf; text extracted, parts read) | address that forwards to a known exchange address what it just received: amount gap at most 0.01 ETH (for tokens typically 0), within 3,200 blocks; never forwards to two; 186 exchange addresses from etherscan's label list; 6.67 M deposit addresses (data: first four years of Ethereum) | **none**: the paper says ground truth is lacking | yes: tokens are part of it; needs known hot wallets |
| Dune macro `cex_deposit_addresses` (spellbook, `macros/sector/cex/`, read in full) | candidate forwards to a known exchange within a day of its first token received; only one exchange; forwards 0.9-1.1 of what came in; drops addresses that also send elsewhere | none | yes, apart from a fee join that only matters for ether |
| Park et al. 2026 (arxiv.org/abs/2610.41888) | classifier on 58 behaviour features, tested on exchanges left out | PR-AUC 0.96 (17 features, 730 days); recall on outside lists, hot 96%, deposit 93%, cold 84% at 1% false positives (digits read from a PDF extraction) | **no**: gas and internal transactions are among the strongest features |

Victor's rule fits `from, to, value, token_address, block_timestamp`. What is lost without ether transfers: the gas top-up that precedes a sweep (a strong tell),
ether deposits (irrelevant here), and whether an address is a contract (needs the bucket's `contracts` or `traces` table). A wallet found from its behaviour has no name;
finding **new** hot wallets (many senders, few receivers) has no published precision that I found. Deposit addresses must be found with data up to the day of use only,
or the flag looks ahead. Who sent = the sender one hop before the deposit address; a custodian or another exchange there is not a seller.

## The transfer table: listing only (public S3 listing, no account, no file read)

`aws-public-blockchain.s3.us-east-2.amazonaws.com/?list-type=2&prefix=v1.0/eth/token_transfers/date=<year>` (all four years listed, so exact, not estimated):

| Year | objects (one a day) | GB | smallest / largest day, MB |
|---|---|---|---|
| 2021 | 365 | 42.39 | 94 / 134 |
| 2022 | 365 | 37.22 | 79 / 206 |
| 2023 | 365 | 38.75 | 80 / 138 |
| 2024 | 366 | 46.93 | 94 / 241 |
| 2021-2024 | 1,461 | **165.28** | |

The 15th of February, May, August, November, MB: 2021 125, 116, 123, 101; 2022 91, 93, 96, 106; 2023 123, 109, 112, 114; 2024 111, 123, 124, 142.
**Every one of the 1,461 objects is stamped September 2025** (the sampled days 30 September 2025, 20:19 to 20:23 UTC): old days were written again in bulk. These are not
files as they stood then; the chain does not change, but the export code may have. A report "data is incorrect at multiple days" exists (repost.aws, title from a search;
the site answered 403, not read). A completeness check by day (row and log counts against a second source) is needed before use.

Published schema (raw.githubusercontent.com/aws-samples/digital-assets-examples/main/analytics/consumer/schema/eth.md, table section read; follows ethereum-etl,
from an Erigon node): `date, token_address, from_address, to_address, value (double: amount of token), transaction_hash, log_index, block_timestamp, block_number, block_hash`.
ERC-20 transfers. `value` as a double keeps about 15 digits (enough for shares, not for exact matching of wei); whether it is divided by the decimals is not stated: check on the sample.
Licence: MIT-0 text in the same repository (start read).

## Refused or not used

- `api.github.com`: HTTP 403, rate limit of the shared address, on the first calls; not used again, so **no repository history** (the way to see retired wallets in old versions of the adapters) and no repository metadata.
- `repost.aws`: HTTP 403; not used again. etherscan.io, defillama.com, binance.com: not visited by program.

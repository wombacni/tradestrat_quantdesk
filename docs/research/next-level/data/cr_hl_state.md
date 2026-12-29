# cr_hl_state: market state of Hyperliquid by the hour, May 2023 to December 2024

Loaded 29 December 2026 for request `cr_hl_state` (department crypto). Store: `data/store/ext/cr_hl_state/`: `state/<month>.parquet`, `book/<day>_<hour>.parquet` (four drawn hours), `provenance.jsonl` (day, bytes, rows, coins, minutes).
Code: `scripts/research/center/crypto/r03_hl_load.py`, checks `r03_hl_check.py`, [output](../../center/departments/crypto/notes/crypto-r03_hl_check.txt).

**Verdict: good for funding, prices and trading costs at hours to weeks. Not for anything that needs an hour without holes from August to mid December 2024. 2025 and 2026 were not opened except for the funding of 100 Mondays (below).**

| | |
|---|---|
| Source | table `asset_ctxs` by minute in Amazon's open bucket "AWS Public Blockchain Data", kept by Amazon from the exchange's own record; order book: raw files of the exchange in the same bucket. No account, no key |
| Terms (read 29 December 2026) | registry page: "No AWS account required"; no licence named for these tables. **No row is published or passed on, only finished statistics** |
| Rows | one a coin and hour, 1,432,496 rows, 166 coins, 20 May 2023 to 31 December 2024; 4.54 GB read, 154 MB kept |
| A row "hour" H | the **last state before H** (minute 59), so known at H: `funding`, `open_interest` (coins), `day_ntl_vlm` (dollars of the past 24 hours, rolling; the last state of a day is that day), `premium`, `oracle_px`, `mark_px`, `mid_px`, `impact_bid_px`, `impact_ask_px`. Columns ending in `_h` are means over the sixty minutes before H, `mark_low` and `mark_high` the extremes, `funding_first` the rate shown in the first minute, `minutes` the number of minutes seen |
| Ended coins | in, from the record of each day |

## Checks

| Check | Result |
|---|---|
| **Is `funding` the rate paid at the stamp?** | Yes. Against the exchange's own interface (`ext/hyperliquid_perps`, 5 coins, 13,504 payments each): correlation 0.9998, middle difference below 0.001 bp, sums over the period equal to 0.0004. The rate at the beginning of the hour is only a forecast (0.61 to 0.88) |
| Payment rhythm | **every eight hours before 8 June 2023, 01:00 UTC**, hourly since. The table shows a rate for every hour all the same |
| Closes of the day | 148 coins, 43,779 days against the interface: middle difference 4 bp (prices a minute apart). Far apart: names that changed their unit or began as a contract before the coin (BANANA, ZRO, EIGEN, JUP, W) |
| **Order size behind the two impact prices** | today's documentation: 20,000 dollars for Bitcoin and Ether, 6,000 for all others. In the order book of four drawn hours they cost 1.04 to 1.17 times what 6,000 dollars cost in the middle coin, so the size held then too. For 2,500 dollars they are too dear by a tenth to a half: a careful cost |
| Cost of 2,500 dollars, half of buying and selling at once | middle coin 5.7 bp in June 2023, 1.8 in November 2023, 1.6 in May 2024, 1.8 in October 2024; nine tenths of coins below 6.8, 12.1, 9.5, 3.7 |
| Double rows, rows outside their day | none |

## Gaps and traps

- **301 hours without any coin between 11 August and 15 December 2024:** on most of those days the file ends in the evening, up to nine hours early. The count fills missing funding with the mean of the day's other hours (10,868 of 23,371 coin-days of that half-year). The raw files in the same bucket may be whole; not looked at.
- Mark prices of zero in two hours (6 June 2023, 15:00; 12 July 2023, 09:00). 43,000 coin-hours without a price on both sides: coins after their end (FRIEND, STRAX, NFTI, RNDR, MATIC and others) keep rows with zero open interest.
- Names: `k` in front means a thousand (`kPEPE` is `1000PEPE` at Binance). RNDR became RENDER, MATIC became POL.
- The state is one minute older than Binance's close of the same hour. In wild hours that alone looks like a price gap of 60 to 100 bp; it is gone an hour later in nine cases of ten.
- Cap on the rate: 0.5% an hour today; hourly rates up to 2.9% stand in the data of 2023, so the cap was higher.
- **From 22 September 2026 on the source's files are cut short** (by their size, a sixth to a half of before; ten Mondays opened, 4 to 12 hours each). Not usable as they are.

## The look at 2025 and 2026 (order of the head, 29 December 2026)

`look/hl_<day>.parquet`: coin, hour, rate, dollars, for the 100 Mondays from 6 January 2025 to 30 November 2026 (drawn by the number 20261229), 1.26 GB read. `look/bn_funding.parquet`, `look/bn_usd.parquet`: Binance's payments and dollars a day, January 2025 to November 2026, cut from `ext/crypto_archive`. Code `r03_look.py`.
**Seen of the closed years: the gap in funding on 90 Mondays. No price, premium or return.** Any later test of this gap is not blind for its size.
Recomputed by a second person: three days fetched again are identical, tables agree ([note](../../center/departments/crypto/notes/crypto-r03_checker.md)).

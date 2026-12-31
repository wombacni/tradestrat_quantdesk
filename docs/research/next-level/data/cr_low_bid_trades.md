# cr_low_bid_trades: single trades around 256 drawn fills of the low bid

Loaded 31 December 2026 on the request [`cr_low_bid_trades`](../../center/data_requests/cr_low_bid_trades.yaml). Store `ext/cr_low_bid_trades/cut/<SYMBOL>-<DAY>.parquet`, 291 files, 0.3 GB. Loader `scripts/research/center/crypto/r10_load.py`.

- **Source and terms:** Binance public archive, daily `aggTrades` of USD-margined perpetuals; terms as in [crypto_archive](crypto_archive.md): private use, statistics only, nothing in git.
- **Content:** time (ms, UTC), price, quantity in coins, `buyer_is_maker` (true: a seller hit a resting buyer), id. Cut: 10 minutes before the hour of the bid to 5 after it ends, and 1 minute before the sale to 15 after. Not whole days.
- **Which:** by lot, `departments/crypto/notes/crypto-r10_draw.csv`: 20 hours with over 50 fills, 20 with fewer than 4, and the fault hours of 22 February and 19 May 2021. 2021 to 2024.
- **Checks:** published checksum of every zip; rows and sums of the table against the zip; low and dollars of every bar against the store: 238 of 256 fills agree within 0.1%. Four of five crowd misses are trades in the neighbouring bar; BIGTIME, 28 February 2024, 17:30, is 0.15% off without a reason found.
- **Hole:** 19 May 2021, 13:15:33 to 13:40:10: ids and trades are missing in all ten contracts looked at, while the five-minute bars go on, with lows up to 11.6% under any published trade.
- **Dead names:** in the draw. **Known when:** the exchange's own time; the files come a day later.
- **Not for:** orders that were refused or late, queues, quotes, anything outside the windows.

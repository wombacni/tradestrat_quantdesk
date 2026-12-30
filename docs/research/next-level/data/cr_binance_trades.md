# cr_binance_trades: trades and best bid and offer of drawn coin-days, Binance perpetuals

**Verdict (30 Dec 2026): good for the 126 drawn coin-days, to set trades against the best price; not for the book behind the best price, not as a series, not for dates outside May 2023 to March 2024.**

Request: `docs/research/center/data_requests/cr_binance_trades.yaml` (approved in the smaller form). Used by
`crypto-r06`, step 1: where between a touch and a trade-through a place in the queue lies. Store:
`data/store/ext/cr_binance_trades/` (`raw/`, `reduced/`, `ledger.jsonl`, `check.json`). Loader
`scripts/research/center/crypto/r06_load.py` (`trial`, `all`, `check`, `status`), test `tests/test_cr_binance_trades.py`.

## Source and terms

Binance public archive, `data.binance.vision/data/futures/um/daily/{aggTrades,bookTicker}/`, a `.CHECKSUM` beside
each zip. Terms as in [crypto_archive](crypto_archive.md) (v1.1 of 21 Dec 2026 and FAQ): CC BY-NC-SA 4.0 with permission
for trading one's own funds, automated download allowed, no key, no account, no passing on: **never in git, never on the
site**. robots.txt of the archive host: none (looked up 30 Dec 2026). Stop on 403, 418, 429, 451.

## What it holds

126 coin-days drawn by lot (21 days, May 2023 to March 2024, both kinds of file), listed with `quotes` = True in
`departments/crypto/notes/crypto-r06_draw.csv`; 3.36 GB of zips; 21 days, 85 contracts. All loaded; the first 20 were the trial.

| Table, one per coin-day | Columns | Rows |
|---|---|---|
| `reduced/.../aggTrades/` | `time` (ms), `price`, `quantity`, `buyer_is_maker`, `id` | all aggregated trades, published order |
| `reduced/.../bookTicker/` | `transaction_time`, `event_time`, `update_id` (ms, ms, count), `bid_price`, `bid_qty`, `ask_price`, `ask_qty` | every change of one of the four values, published order |

The raw zips are deleted once the tables are read back against them: a column not kept means loading again.

## Traps

- `buyer_is_maker` true: the seller took.
- One aggregated trade joins fills of one taking order at one price; it is not one person.
- Best price only: the quantity behind it, hidden orders and the order within a millisecond are not seen.
- **ETHUSDT quotes of 23 Feb 2024 are not in time order as published** (15.6 of 34.3 million rows step back). Sort stably by
  `transaction_time` before any lookup. In `update_id` order the times never step back, and the last best price of each
  millisecond is the same either way. No other quote or trade file is out of order.
- Older files may have no header line. Archive files are sometimes replaced; the ledger keeps the checksum loaded.
- A hole between rows of the quote table is time without a change. The hole in the file itself is in the ledger.
- Names are contracts (`1000SHIBUSDT` is 1000 coins). Ended contracts stay in the archive.

## Point in time, dead names

Exchange stamps in milliseconds, UTC. The files are published after the day. The draw takes contracts of the day, ended
ones included. Days are a sample: not a series, no return may be chained across them.

## Checks (protocol section 7), all 126 coin-days, loaded 30 Dec 2026

| Check | Result |
|---|---|
| Files | 252 of 252 loaded; none missing, failed or differing from its zip. Column names as expected, header line present |
| Size and time | zips 3.36 GB, on disk 2.2 GB of tables; 23.5 million trades, 247 million quote rows; load about 15 min, `check` 80 s |
| Memory | largest day (ETH 23 Feb 2024, 294 MB zipped): load 2.4 GB after reading back in pieces, `check` 5.1 GB |
| Duplicate or missing ids, times outside the day | none |
| Times out of order | ETH 23 Feb 2024 quotes only (see Traps) |
| Quote rows equal to the one before (dropped) | a few on 5 Mar 2024 (at most 17 of 4 million in a coin-day) |
| Zero or negative price or quantity; crossed or locked quotes | none |
| Longest hole in the quotes | 34 s at most (BTC 14 Jul 2023; limit 10 min) |
| Trades before the first quote of the day | 29 in all |
| Stale runs (longest time without a trade) | median coin-day 40 s, at most 173 s (BOND 24 Nov 2023) |
| Jumps between consecutive trades over 1% | 932 in 24 coin-days, largest 4.8%; most on 5 Mar 2024 (YGG, AI, PENDLE). Not repaired |
| Units | trades: price x quantity of the day equals the store's traded value within 0.002%: coins of the contract's name. Quotes: see below |
| Vanished names | 11 of the 85 contracts end before 2025 in the store |
| (a) five-minute high and low against `crypto_base/dev/um_5` | at least 99.65% of bars in every coin-day (limit 99%): none falls out |
| (b) sellers at or below the bid shown just before / buyers at or above the offer | median coin-day 99.8% / 99.8% (limit 90%); lowest coin-day 98.5% / 99.1% |
| (c) coin-days with a hole over 10 min | 0 of 126 (limit 1 in 10) |
| (d) clock: exact fits, quotes shifted -250, -100, 0, +100, +250 ms (plus = quotes later) | sellers 24.4, 26.0, **62.8**, 48.5, 42.7%; buyers 24.3, 26.4, **65.6**, 48.7, 43.6%. No coin-day where another shift beats 0 |
| Unit of the quoted quantity | a single trade that empties the best price has the quantity shown in 97.3% (sellers) and 97.4% (buyers) of cases in the median coin-day, middle ratio 1.0 in every coin-day: same unit as the trades. Lowest share 57% (CRV 23 Feb 2024). Median 5,800 cases a coin-day, at least 45 |
| Published figure rebuilt | the store's daily traded value (from the exchange's klines), as under Units |

- About 2 in 3 milliseconds with a trade also hold a quote change: "just before" must be strict.
- Trades often walk past the shown best price, hence exact fits well below 100%.
- Limit of the second source: the store's bars come from the same exchange, so they show a faithful load, not a true price.

## Draft of the index row (for the head)

| Dataset | What it enables | Coverage | Verdict | Loader |
|---|---|---|---|---|
| [cr_binance_trades](cr_binance_trades.md) | trades against best bid and offer: queue position, cost of resting orders | 126 drawn coin-days, 85 perpetuals, May 2023 to Mar 2024 | good for those coin-days; a sample, best price only, no series | `scripts/research/center/crypto/r06_load.py` |

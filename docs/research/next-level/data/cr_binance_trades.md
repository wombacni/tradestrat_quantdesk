# cr_binance_trades: trades and best bid and offer of drawn coin-days, Binance perpetuals

**DRAFT, 30 Dec 2026. Nothing is loaded yet. Verdict: open (filled in after the checks).**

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
`departments/crypto/notes/crypto-r06_draw.csv`; 3.4 GB of zips by the listing. The first 20 are the trial.

| Table, one per coin-day | Columns | Rows |
|---|---|---|
| `reduced/.../aggTrades/` | `time` (ms), `price`, `quantity`, `buyer_is_maker`, `id` | all aggregated trades, published order |
| `reduced/.../bookTicker/` | `transaction_time`, `event_time`, `update_id` (ms, ms, count), `bid_price`, `bid_qty`, `ask_price`, `ask_qty` | every change of one of the four values, published order |

The raw zips are deleted once the tables are read back against them: a column not kept means loading again.

## Traps

- `buyer_is_maker` true: the seller took.
- One aggregated trade joins fills of one taking order at one price; it is not one person.
- Best price only: the quantity behind it, hidden orders and the order within a millisecond are not seen.
- Published order is not always time order. Sort stably by `transaction_time` before looking a quote up.
- Older files may have no header line. Archive files are sometimes replaced; the ledger keeps the checksum loaded.
- A hole between rows of the quote table is time without a change. The hole in the file itself is in the ledger.
- Names are contracts (`1000SHIBUSDT` is 1000 coins). Ended contracts stay in the archive.

## Point in time, dead names

Exchange stamps in milliseconds, UTC. The files are published after the day. The draw takes contracts of the day, ended
ones included. Days are a sample: not a series, no return may be chained across them.

## Checks (protocol section 7), to be filled in

| Check | Result |
|---|---|
| Files: loaded, missing, checksum failed, table differed from zip | |
| Duplicates (repeated trade or update id), gaps in trade ids | |
| Longest hole in the quotes per coin-day; coin-days with one over 10 minutes | |
| Zero or negative price or quantity; crossed or locked quotes | |
| Jumps and stale runs | |
| Times out of order; rows outside the day (time zone) | |
| Vanished names | |
| Second source 1: five-minute high and low against `crypto_base/dev/um_5` (limit: 99 of 100 bars) | |
| Second source 2: trades against the best price shown just before, sellers / buyers (limit: median coin-day 90 of 100) | |
| Published figure rebuilt | |

Limit of the second source: the store's bars come from the same exchange, so they show a faithful load, not a true price.

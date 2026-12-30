# cr_binance_trades: trades and best bid and offer of drawn coin-days, Binance perpetuals

**DRAFT, 30 Dec 2026. Only the trial (20 of 126 coin-days) is loaded and checked. Verdict: good for the trial's 20 coin-days as a measurement of best price against trades; not for anything about the book beyond the best price, and not as a series.**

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

## Checks (protocol section 7), trial of 20 coin-days (20 May to 11 Jul 2023), loaded 30 Dec 2026

| Check | Result |
|---|---|
| Files | 40 of 40 loaded; none missing, failed or differing from its zip. Column names as written from memory, header line in all 40 |
| Size and time | zips 0.363 GB, tables 0.253 GB; 1.84 million trades, 24.5 million quote rows; about 100 s; `check` 9 s, peak 1.4 GB of memory |
| Duplicate or missing ids, times out of order, outside the day | none |
| Quote rows equal to the one before | none: the file already holds changes only |
| Zero or negative price or quantity; crossed or locked quotes | none |
| Longest hole in the quotes | 18 s at most (limit 10 min) |
| Stale runs (longest time without a trade) | median coin-day 53 s, at most 130 s |
| Jumps between consecutive trades / mid prices over 1% | trades: ADA 9, GALA 4, EOS 2, KEY 1 (largest 2.5%); mid: EOS 2, ADA 1, KEY 1. Not repaired |
| Units | price x quantity of the day equals the store's traded value within 1e-7: trade quantity is in units of the contract's name. Unit of the quoted quantity: not tested |
| Vanished names | KEYUSDT and RNDRUSDT end before 2025 in the store (11 of the 85 contracts of the whole draw) |
| (a) five-minute high and low against `crypto_base/dev/um_5` | 100% of bars in all 20 (limit 99%) |
| (b) sellers at or below the bid shown just before / buyers at or above the offer | median coin-day 99.9% / 99.8% (limit 90%) |
| (c) coin-days with a hole over 10 min | 0 (limit 1 in 10) |
| (d) clock: exact fits, quotes shifted -250, -100, 0, +100, +250 ms (plus = quotes later) | sellers 29.7, 32.3, **71.4**, 57.0, 52.7%; buyers 30.7, 33.1, **72.5**, 55.8, 51.5%: no shift beats 0 |
| Published figure rebuilt | the store's daily traded value (from the exchange's klines), as under Units |

- About 6 in 10 milliseconds with a trade also hold a quote change (up to 96%: RNDR, XMR): "just before" must be strict.
- Exact fits at shift 0 differ much by coin-day (sellers 39% to 97%): trades often walk past the shown best price.
- Limit of the second source: the store's bars come from the same exchange, so they show a faithful load, not a true price.

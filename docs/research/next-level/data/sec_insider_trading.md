# sec_insider_trading: Form 4 insider transactions (ZipLime)

Store: `data/store/ext/sec_insider_trading/{raw,clean}/`. Build: `build_archive.py download:sec clean:sec check:sec`.
Loader: `loaders_archive.load_sec_table("sec_insider_trading", "open_market_trades")`. Status: limits.

## Source and terms
https://huggingface.co/datasets/ZipLime/insider-trading , revision `5748bebce3573c32d7af5b2f5cc59de639c11153`.
Apache-2.0 for ZipLime's work; the NOTICE says the filings themselves are not thereby licensed (file kept).
Downloaded 2026-12-24 from huggingface.co by public file URLs at a pinned revision, no account, generic client name: the
documents and every parquet file under `data/`; no code of the repository was downloaded or run. Sizes and LFS SHA-256
match the server listing (`download_check.json`, `provenance.jsonl`). **A third-party build of SEC filings, not fetched
from the SEC and not compared with SEC originals.**

## What it holds
Raw (2,469 files): `transactions` (9.87m rows), `pit` (the same events with amendment lineage, plus a Delta log),
`filings`, `owners`, `features`, `acceptance`. Tidy: `open_market_trades` (non-derivative codes P and S: 852,801 buys,
2,671,767 sales, 19,245 tickers) and `features` (per issuer and day, 6.73m rows). Known 2006-01-03 to 2026-12-23
(the dataset card says complete to 2026-06-30: treat later months as possibly partial).

## Point in time
Use `knowledge_date` (EDGAR acceptance, UTC), never `transaction_date`. Amendments are later rows.

## Checks
No duplicate (transaction, revision) and no duplicate (issuer, day) in features. Bad filer values are kept: 674 trades
dated after they were filed, 348 before 2000, 26,463 without a price, 325 prices above USD 1m, 1,162 values above USD
10bn: filter before use. 20,794 rows without ticker. `features` has 16,242 rows dated after 2026-12-24 (to 2027-03-04)
with no transaction of their own (trailing windows running on): cut at the decision day. No second source.

## Do not use for
Signals keyed on the trade date; dollar aggregates without filtering the values above.

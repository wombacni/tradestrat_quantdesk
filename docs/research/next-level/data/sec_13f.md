# sec_13f: institutional holdings from Form 13F (ZipLime)

Store: `data/store/ext/sec_13f/`. Build as [sec_insider_trading.md](sec_insider_trading.md). Loader:
`load_sec_table("sec_13f", "features")`. Status: limits.

## Source and terms
https://huggingface.co/datasets/ZipLime/institutional-portfolio-13f , revision `8f562235a6dae8fe881c130930ffa6c032d9a6a3`.
Apache-2.0 for ZipLime's work; the NOTICE keeps the filings' and CUSIP Global Services' rights (CUSIPs: local use only).
Downloaded 2026-12-24 from huggingface.co by public file URLs at a pinned revision, no account, generic client name: the
documents and every parquet file under `data/`; no code of the repository was downloaded or run. Sizes and LFS SHA-256
match the server listing (`download_check.json`, `provenance.jsonl`). **A third-party build of SEC filings, not fetched
from the SEC and not compared with SEC originals.**

## What it holds
Raw: `holdings` (124m rows), `positions` (88m, point in time), `features`, `managers`, `filings`, `quality`.
Tidy: `features` (11.1m rows, ticker and knowledge time, 2013-05-21 to 2026-12-22) and `managers` (327,319 rows, 28
curated managers, 2013-08 to 2026-11).

## Point in time and limits
Use `knowledge_date`. Positions are at a quarter end, public up to 45 days later, amended for months. Long US equity
only. The 28 managers were picked today for being well known: any test on them has selection bias.

## Checks
No exact duplicates, none on (ticker, knowledge time). Negative values only in `shares_change_qoq` (changes). Values
were not compared with a second source; the publisher corrects some units (`quality/unit_corrections`).

## Do not use for
Current holdings; a manager-following rule presented as free of hindsight.

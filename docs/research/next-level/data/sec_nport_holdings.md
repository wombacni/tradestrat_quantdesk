# sec_nport_holdings: fund and ETF holdings from Form N-PORT (ZipLime)

Store: `data/store/ext/sec_nport_holdings/`. Build as [sec_insider_trading.md](sec_insider_trading.md). Loader:
`load_sec_table("sec_nport_holdings", "etf_holdings")`. Status: limits.

## Source and terms
https://huggingface.co/datasets/ZipLime/fund-holdings-nport , revision `4a786a11c33d28e5f9f7ca17736a29a8cd42c12e`.
Apache-2.0 for the added work; source named as the SEC's N-PORT data sets (public domain).
Downloaded 2026-12-24 from huggingface.co by public file URLs at a pinned revision, no account, generic client name: the
documents and every parquet file under `data/`; no code of the repository was downloaded or run. Sizes and LFS SHA-256
match the server listing (`download_check.json`, `provenance.jsonl`). **A third-party build of SEC filings, not fetched
from the SEC and not compared with SEC originals.**

## What it holds
All funds in raw (`holdings`, `filings`, `flows`, `pit`, `returns`; 355,115 filings, 17,977 series, report dates
2019-09-30 to 2026-07-31). Tidy: `filings` and `etf_holdings` for:

| fund | index proxy | reports | range | equity positions (median) |
|---|---|---|---|---|
| IWB | Russell 1000 | 28 quarter ends | 2019-09 to 2026-06 | 1,010 |
| IWM | Russell 2000 | 28 | same | 1,989 |
| IJH | S&P MidCap 400 | 28 | same | 401 |
| IJR | S&P SmallCap 600 | 28 | same | 603 |
| IVV | S&P 500 (added: SPY is not there) | 28 | same | 504 |
| QQQ | Nasdaq-100 | 3 only | 2025-12 to 2026-06 | 101 |
| SPY | S&P 500 | **none** (unit investment trust, files no N-PORT) | | |

## Use and limits
Quarter ends only for these funds. Public about 60 days later: key on `filed_date`. An ETF holds cash and futures and
samples at times: it is a proxy for the index, not its membership list. The filings carry few tickers (none for IVV,
IWB, IWM, QQQ; 57% for IJH, IJR): `map_ticker` joins the CUSIP to the latest symbol in the security master of
`sec_fundamentals` (today's knowledge, a join key only), leaving 1 to 5% unmapped.

## Checks
No duplicate accession numbers; 8 duplicate CUSIP rows in IWM. Weights sum to 100-108% (IWM to 117%, not explained;
securities lending collateral is a guess). Against the desk's S&P 500 membership on the same day, IVV holds by symbol
87 to 93% of members (median 92%); the gap was not attributed (symbol changes are the likely main cause).

## Do not use for
Daily or monthly index membership; symbols of the report date.

## Fault found on 30 December 2026: the sign of redemptions

Many issuers filed redemptions with a minus. In the files `flows/kind=2019q4` to `2024q1` 25 to 30 of 100 redemptions are below zero, 7 of 100 in 2024q2, none after. `net_flow` subtracts them as they stand, so for these rows money that left the fund is counted as money that came in. **Use `sales + reinvestment - abs(redemption)`; never `net_flow` before the third quarter of 2024.** Found by `momentum-r04`, checked by the head in the raw files. The screen `HO11` (stocks sold by funds with outflows, +18.6 points, 22 months) read that column and is doubtful until rerun; its cleaner measure on other data had already weakened it.

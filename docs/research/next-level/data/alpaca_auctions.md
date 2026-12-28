# alpaca_auctions: opening and closing auction prints of US stocks, 2017 to 2021

Store: `data/store/ext/alpaca_auctions/`. Status: **open, nothing loaded yet** (draft of 28 Dec 2026). **Never in git, never on the site.**
Request: `docs/research/center/data_requests/ef_open_auctions.yaml` (approved by the owner). Using the owner's Alpaca access is **his
exception of 28 December 2026 to protocol section 8** ("do not use the owner's API keys"), **for this set only**.

Load: the owner starts `scripts/research/center/events_flow/auctions_pull.py` (no arguments) in his own terminal; the key comes from the
environment or is typed, and is written nowhere. Then `auctions_check.py` (no key, no network). Tests: `auctions_test.py` (made-up data).

## Source and terms
Alpaca market-data host, `/v2/stocks/auctions`, consolidated tape (`feed=sip`). Terms as noted in `docs/DATA.md` for the other Alpaca sets
(personal use, no redistribution); **not read again** for this set.

## Condition codes and exchange letters (read 28 Dec 2026)

| code | meaning | where read |
|---|---|---|
| `O` | market center opening trade (UTP: "opening prints") | Alpaca FAQ; CTS spec; UTP spec |
| `Q` | market center official open: "the market center generated opening price" | the same |
| `6` | market center closing trade (UTP: "closing prints") | the same |
| `M` | market center official close: "the market center generated closing price" | the same |
| `5` | market center reopening trade | Alpaca FAQ; CTS spec |

Exchange letters (CTS, participant ID): `A` NYSE American, `N` NYSE, `P` NYSE Arca, `T` Nasdaq, `Z` Cboe BZX, `B` Nasdaq BX, `K`/`J` Cboe EDGX/EDGA,
`V` IEX, `D` FINRA. The UTP spec gives `Q` for Nasdaq (tape C). "Market center" means any exchange that runs an opening, so a stock can carry `O` and `Q`
from more than its listing exchange. **Neither specification says which exchanges send which code**: open, to be counted in the data.

Pages read: [Alpaca market-data FAQ](https://docs.alpaca.markets/us/docs/market-data-faq) (table "How are bars aggregated"),
[historical auctions](https://docs.alpaca.markets/us/reference/stockauctions-1) ("every price / exchange / condition triplet is only shown once, with its
earliest timestamp"; the condition and exchange lists themselves are API calls that need a key and were not made),
[CTS Pillar output specification](https://www.ctaplan.com/publicdocs/ctaplan/CTS_Pillar_Output_Specification.pdf) (v2.11b, 29 Jan 2026),
[UTP binary specification](https://utpplan.com/DOC/UtpBinaryOutputSpec.pdf) (v4.1, Sep 2026). robots.txt: docs.alpaca.markets and ctaplan.com allow
these paths; utpplan.com has none. Terms: [Alpaca Terms and Conditions](https://files.alpaca.markets/disclosures/library/TermsAndConditions.pdf): personal,
non-commercial use; no copying or distribution for publication without written consent. The two plan sites show no terms link on the pages read.

## What it will hold
| file | content |
|---|---|
| `raw/<unit>.parquet` | one row per print: `label symbol date side t x p s c extra`; every print of every answer |
| `state/`, `plan.json`, `manifest.csv`, `provenance.jsonl` | units of names, counts, checksums, refused names |
| `sample.json`, `estimate.json` | the measured sample and the projection from it |
| `check.csv` | which exchange and condition code marks the official print |

Names: members of the day of the S&P 500, 400, 600 and Nasdaq-100, under the symbols and `asof` of the desk's minute and daily loaders.

## Checks
| check | result |
|---|---|
| names and symbol-days with prints | open |
| dead and renamed names served (`asof`) | open |
| official print: exchange and condition | open |
| Nasdaq-100: against the Databento opening and closing crosses | open |
| NYSE: against the large print of the first 15 minutes (not an official price) | open |
| duplicates, gaps, zero and negative prices, jumps, time zone (`t` is UTC as sent) | open |
| 50 values against the second source | open |
| one published figure rebuilt | open |
| bytes a row, size, requests, minutes | open |

## Known limits
No NYSE official price exists elsewhere in the store, so for NYSE names the choice of print rests on the tape. Later corrections in the
vendor's history: open.

## Verdict
open. Do not use before `check.csv` is read; never for anything from 2022 on (not asked for).

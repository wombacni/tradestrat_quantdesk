# futures_ext, part 2: Yahoo dated contracts and continuous symbols (snapshot 22 Dec 2026)

Store: `data/store/ext/futures_ext/raw/{yahoo_contracts,yahoo_continuous}/*.parquet`; request log with every symbol
asked and its row count: `futures_ext/yahoo_requests.csv`.

| item | value |
|---|---|
| Source | Yahoo Finance through yfinance (the project's convention: `auto_adjust=False`) |
| Fetched | 2026-12-22, one request per symbol with pauses |
| Terms | No licence attached; Yahoo's terms not re-read. Personal research only, do not redistribute |
| Dated contracts | 395 of 601 symbols answered, about 317,000 rows: December 2026 and 2027-2028 contracts of 48 roots on CME, CBOT, NYMEX, COMEX, ICE US. MCL and MHG returned nothing |
| Continuous | 49 `=F` series, mostly from 2000 (micros from 2010 or 2019). CC=F and CT=F return one bar only |
| Survivorship | **Expired contracts are not served** (probes of ESZ26, ESH26, ESH25, CLF26, CLM25, ZNH26 returned nothing) |
| Eurex | No dated contracts (probe of FGBL symbols returned nothing) |

## Checks
- Non-positive closes: 0. Last bar 2026-12-22 (276 files) or 12-21 (117); two files end earlier. No gap above 10 days.
- **Median share of zero-volume days per contract file is 65%** (deferred contracts). Such closes are not traded prices.
- **Rows dated 2026-12-22 were fetched during that day and are incomplete bars. Drop them.**
- Overlap with pst-csv on the same contract exists only for CORN (8 days, all within 0.5%) and WHEAT (6 days, all
  within 0.5%): too little to verify either source.
- `=F` series must not be used for returns (unadjusted splices; measured in `futures_proxies`).

## What it is good for
Forward collection: the contracts listed today, saved before Yahoo drops them; a look at the current curve; symbol
mapping. It cannot rebuild the front contract between 2025-09 and 2026-12. Running the same download monthly into
new dated folders would build a free archive from now on (not set up; needs the owner's wish).

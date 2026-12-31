# alpaca_daily: daily bars of the US universe, the dead names included, from 2016

Store: `data/store/ext/alpaca_daily/` (0.9 GB). Pulled 24 Dec 2026 with the owner's free Alpaca account. Status:
limits. **Never in git, never on the site.** No return of any rule was computed. All figures are measured.

Build: `scripts/data/alpaca_daily.py pull | actions` (keys in the environment, market-data host only), then
`closes | prepare` (no keys, no network; run `closes` first). Names: [us_smid_universe](us_smid_universe.md). Read it
with `quantdesk.alpaca_daily.read_bars(label, adjusted=True)`, never the files under `bars/` directly.
**For a test read [us_panel](us_panel.md) instead** (24 Dec 2026): it repairs faults found after this sheet was written,
above all dead stocks carried on without volume (the line "sessions present" below counts those bars as present),
splits counted twice and spin-offs the vendor ignores.

**Fault found 31 December 2026 (`events_flow-r08`):** the raw daily close is wrong on 8 share-days with a pause of trading late in the session, by up to 24%, 12 and 16 March 2020 among them. The official closing auction and the last minute bar agree with each other there: take the auction where it is stored. Which tests used these days was not looked at.

## Sources and terms
Alpaca market-data API, consolidated tape (SIP). Terms as read on 24 Dec 2026 (`docs/DATA.md`, "Alpaca minute bars"):
personal, non-commercial use; no redistribution; keep it on the owner's machine, publish statistics only; the service
is meant for residents of the United States.

## What it holds
| file | content |
|---|---|
| `bars/raw`, `bars/adj` | per label: `ts open high low close volume trades vwap`; adj = splits, dividends and spin-offs as of 24 Dec 2026 |
| `segments.parquet` | the span of each label's bars that belongs to its company |
| `corporate_actions.parquet` | the whole market from 2016: dividends, splits, mergers, name changes, removals |
| `coverage.parquet`, `manifest.csv`, `state/` | per name |
| `checks/` | `close_flags.parquet`, `minute_days.parquet`, `store_gaps.csv` |

5,665 names asked, 5,620 with bars of their company (13 nothing served, 32 another company's bars).

## Columns the reader adds
`close_suspect`: do not trust this day's close. `close_best`: the close to use (the minute bars' on flagged days,
else `close`). Flags come from minute bars where the name has them (742 names, 292 days), else from a list of five
dates (2019-08-12, 2020-03-09, 03-12, 03-16, 03-18).

## Checks (details in `QUALITY.md`)
| check | result |
|---|---|
| sessions present between a company's first and last bar | 100.000% |
| close against the official closing cross (180 Nasdaq names) | same price on 99.64% of days, over 50 bp 0.005% |
| close against the daily store, 3,193 names, 7.18m days | median 0.00 bp, over 50 bp 1.24%; of those 67% are the store's error, 2% Alpaca's, 5% another company under the symbol, 26% undecidable |
| adjusted daily return against the store | over 1% on 0.48% of days |
| member-days with a price, names that are gone | 93.7% (2016) to 98.5% (2020); 93.9% (2025) and 85.3% (2026) because a name counts until the next quarter end after its takeover |

## Known errors
- Daily closes wrong on a few days, nearly all in March 2020 and on 2019-08-12 (MRO 2020-03-09: 4.08 against 3.63).
  On those days the error reverses the next day: a reversal or gap rule would earn it.
- `vwap` and `volume` include extended-hours trades.
- A symbol can bring back another company's bars; `segments.parquet` cuts what the membership shows, not more. A name
  listed by one quarter only is the least certain.
- A rename inside a quarter can end a series early (`FI`).
- No delisting returns.

## Do not use for
Closes of flagged days; a fill at the close on the five listed dates without saying so; total returns after a
bankruptcy; index membership (that is `us_smid_universe`); anything before 2016; publication of prices or daily series.

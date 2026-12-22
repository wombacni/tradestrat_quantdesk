# fx_rates: exchange rates and interest rates

Store: `data/store/ext/fx_rates/{raw,clean}/`. Build: `python scripts/nl/data/build_xasset.py
fx-download fx-clean fx-check`. Loaders: `loaders_xasset.load_ecb_fx`, `load_fred`.
Retrieved 2026-12-22.

## Sources and terms
- ECB euro reference rates, `https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip`.
  Terms not stated in the file; not re-read.
- FRED CSV export, `https://fred.stlouisfed.org/graph/fredgraph.csv?id=<series>` (no key, requests'
  default agent). FRED republishes third-party series (ICE, Cboe, OECD, S&P, Nikkei) whose owners
  keep their rights; terms not re-read. Internal research only, do not redistribute.
- H.10 exchange rates were taken from FRED (`DEX*`), not from federalreserve.gov.

## Coverage
| table | content | span |
|---|---|---|
| `ecb_eur` | 41 currencies per 1 EUR, 7,162 days | 1999-01-04 to 2026-12-21 |
| `fred` | 160 series, long format with `available` | 1854 (USREC) to 2026-12-22 |

FRED groups: Treasury constant maturity DGS1MO to DGS30; DTB3/4WK/6, DFF, EFFR, SOFR, IORB;
curve, breakeven and TIPS series; DAAA, DBAA, AAA10Y, BAA10Y, ICE BofA indices; 23 H.10 currencies;
dollar indices; oil, gas, copper; VIX family; NFCI, ANFCI, STLFSI4, USREC, EPU; monthly OECD
3-month interbank, call money and 10-year government rates by country (US, euro area, Japan, UK,
Switzerland, Canada, Australia, New Zealand, Sweden, Norway, Denmark, Mexico and others).

## Not available or limited
- HTTP 404: DEXGEUS, DEXFRUS, DEXITUS; 3-month rates of Brazil, India, Colombia; call money of
  Colombia; 10-year yields of Brazil, India, Turkey, Colombia, Indonesia, China.
- ICE BofA series (BAMLH0A0HYM2 and others) start on 2023-12-22 only: three years. Use BAA10Y
  (from 1986) or DBAA/DAAA (from 1983) for long credit spreads.
- No gold price series on FRED. ECB has no rate after 2022 for RUB, none today for HRK and other
  euro entrants.
- DGS20 has a hole of 2,466 days (20-year note not issued). Several OECD rates stop early (euro
  area 2026-01, UK 3-month 2026-01, Turkey 3-month 2008, Russia 2022) or have holes.

## Publication lag (the `available` column)
These are assumed lags, not read from release calendars.

| group | first usable |
|---|---|
| daily rates, spreads, commodities, volatility | next business day, after 16:15 New York |
| H.10 currencies | the Monday after the observation week |
| OECD monthly rates, other monthly series | first day of the second month after |
| NFCI, ANFCI, STLFSI4, USREC, EPU | 45 days after (and see below) |

Market prices such as FX rates are observable in real time from other places; the lag above is the
lag of this file. **All values are today's vintage.** NFCI, STLFSI4, USREC and EPU are revised or
dated after the fact and are not point-in-time even with the lag: do not build signals on them
without vintage data (ALFRED needs an API key and was not used). ECB rates of day t are published
about 16:00 central European time, before the New York decision time.

## Checks
- Duplicates 0 in every series; no non-positive ECB rate.
- Second source, ECB cross rates (14:15 CET) against H.10 (noon New York), 6,921 common days for
  each of EUR, JPY, GBP, CHF, AUD, CAD: median absolute difference 0.17 to 0.20%, 99th percentile
  1.0 to 1.3%, maximum 2.4 to 4.8%, days above 2%: 3 to 14. The difference is consistent with the
  different fixing times; it was not attributed day by day.
- Index closes on FRED are used as the second source for `index_daily` (see that sheet).

## Reproduced published number
ECB Monthly Bulletin November 2000
(`https://www.ecb.europa.eu/pub/pdf/mobu/mb200011en.pdf`, opened): on 31 October the euro "was
recorded at JPY 91.9". Our file: 91.88. The same text gives USD 0.84 for that day (ours 0.8417) and
USD 0.82 for 26 October, where the file has 0.8252: that one only agrees if the bulletin truncated.

## Loader use
```python
from loaders_xasset import load_fred, load_ecb_fx
load_fred(["DTB3", "DGS10"], start="1990-01-01")           # indexed by first usable date
load_fred("DGS10", as_of_available=False)                  # indexed by observation date
load_ecb_fx("2005-01-01")[["USD", "JPY"]]
```

## Do not use for
Intraday or close-time-matched FX returns (fixings, not closes); FX carry from monthly interbank
rates without the two-month lag; signals on revised macro series; redistribution.

# trend_benchmarks: managed-futures funds and ETFs not already in etf_daily

Store: `data/store/ext/trend_benchmarks/raw/yahoo/*.parquet`; request log `trend_benchmarks/requests.csv`.
Source: Yahoo Finance through yfinance, `auto_adjust=False, actions=True`, fetched 2026-12-22. No licence attached;
personal research only. Names below are Yahoo's.

Already in `ext/etf_daily` (to 2026-12-21, not downloaded again): DBMF (from 2019-05), KMLM (2020-12), CTA (2022-03),
WTMF (2011-01), FMF (2013-08), RSST (2023-09; stocks plus managed futures, not a pure benchmark).

| symbol | name | from | rows |
|---|---|---|---|
| RYMTX | Guggenheim Managed Futures Strategy A | 2007-03 | 4984 |
| AQMIX / AQMNX | AQR Managed Futures Strategy I / N (share classes, one fund) | 2010-01 | 4267 |
| AMFAX / ASFYX | Virtus AlphaSimplex Managed Futures A / I (one fund) | 2010-08 | 4123 |
| EVOIX | Winton Managed Futures Trend I | 2011-10 | 3807 |
| GFIRX | Goldman Sachs Managed Futures Strategy | 2012-02 | 3725 |
| EBSIX | Campbell Systematic Macro I | 2013-03 | 3474 |
| QMHIX | AQR Managed Futures Strategy HV I | 2013-07 | 3380 |
| PQTIX | PIMCO TRENDS Institutional | 2014-01 | 3260 |
| ABYIX | Abbey Capital Futures Strategy I | 2014-07 | 3135 |
| AHLIX | American Beacon AHL Managed Futures | 2014-08 | 3103 |
| TFPN | Blueprint Chesapeake Multi-Asset Trend ETF | 2023-07 | 867 |
| AHLT | American Beacon AHL Trend ETF | 2023-08 | 831 |
| MFUT | name not returned | 2024-05 | 645 |
| ISMF | iShares Managed Futures Active ETF | 2025-03 | 448 |
| HFMF | Unlimited HFMF Managed Futures ETF | 2025-07 | 364 |
| CTAP | Simplify US Equity plus Managed Futures ETF | 2025-12 | 260 |
| DBMF.PA / DBMFE.PA | iMGP DBi Managed Futures UCITS, USD / EUR class (Paris) | 2025-03 / 04 | 455 / 422 |
| MFA8.PA | same, ex-commodities | 2025-04 | 428 |
| MFEH.DE | same, EUR hedged class (Xetra) | 2026-05 | 153 |
| DBMF.DE | same, USD class (Xetra) | 2026-11 | 35 |

No data: CSAIX, DBMF.MI, DBMFE.DE.

## Checks and known errors
- No non-positive close; largest gap 7 calendar days.
- **Fund distributions look missing around December 2026**: one-day adjusted moves of -16.6% (TFPN, 12-18), -13.9%
  (AMFAX, ASFYX, 12-15), -11.6% (EVOIX, 12-18) with no dividend recorded. GFIRX shows -8.1% then +12.4%
  (2026-11-10/11), MFA8.PA +12.1% (2025-11-17). Not verified against issuers; check against fund NAV and
  distribution notices before any use. Older years were not screened for the same problem beyond this.
- Rows dated 2026-12-22 are incomplete.
- Survivorship: today's funds only. Closed managed-futures funds are missing, so the group looks better than the past was.

## Index histories
SG CTA and SG Trend: the public page offers only methodology and constituent files; full daily data is on request or
licensed (Bloomberg tickers NEIXCTA, NEIXTRND per search excerpt, not verified). Not downloaded. AQR's published
time-series momentum factors are already in `ext/aqr` (gross, not tradable). BarclayHedge was not checked.

Bloomberg route: BDH `NEIXCTA Index`, `NEIXTRND Index` (PX_LAST); funds as `<ticker> US Equity` with
TOT_RETURN_INDEX_GROSS_DVDS; dead funds through FSRC/FUND screens including inactive. Not verified on a terminal.

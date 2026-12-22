# calendars: event dates and times, New York (no prices, no returns)

Retrieved 2026-12-22. Store: `data/store/ext/calendars/` (`raw/`, `clean/`, `provenance.jsonl`,
`clean/checks.json`). Build: `scripts/nl/data/build_calendars.py`
(`download`, `download-fed`, `download-alfred`, `build`, `check`). PDF reading needs macOS (PDFKit).

## Sources and terms

- FOMC: federalreserve.gov calendars, historical pages and press releases. Second source: Bauer-Swanson
  surprise file (frbsf.org) and Jarocinski-Karadi files (GitHub).
- Releases: ALFRED vintage dates and values (no key), OMB schedules of principal indicators (2001,
  2008-2016, 2018, 2020-2027), Census retail workbook, BEA schedule page.
- Auctions: fiscaldata.treasury.gov and treasurydirect.gov public APIs.
- NYSE: the exchange's special-closings list (copy hosted by a third party on s3.amazonaws.com, revised
  through January 2011), later closure statements, holiday rules.
- Other: House historian (funding gaps), IRS pages, OCC notice and Federal Register 2015-14362 (expiry
  rules), Nasdaq, LSEG and MSCI pages, ECB page.
- Terms were not reviewed source by source. US government pages are presumed public domain; index
  provider, exchange and third-party files are proprietary or unstated. Private research only.

## Coverage (`clean/`)

| Table / event | Rows | Dates |
|---|---|---|
| events: FOMC_SCHEDULED (1 cancelled, 2020-03-18) | 386 | 1980-01 to 2027-11 |
| FOMC_UNSCHEDULED / MINUTES / PRESSCONF | 48 / 270 / 95 | 1988, 1993, 2011 to 2025/2026 |
| CPI / EMPLOYMENT | 945 / 871 | 1949-04 / 1955-06 to 2027-12 |
| PPI / RETAIL_SALES / PCE | 550 / 885 / 743 | 1982 / 1953 / 1966 to 2027-12 |
| GDP_ADVANCE, SECOND, THIRD | 276 each | 1959-02 to 2027-12 |
| ECB_DECISION | 312 | 1999-01 to 2025-10 |
| S&P rebalance close and announcement | 92 each | 2005 to 2027 |
| Nasdaq-100 reconstitution and announcement | 22 each | 2005 to 2026 |
| Russell close; MSCI close / announcement | 24; 76 / 8 | 2004-2026; 2010-2028 / 2027-2028 |
| nyse_sessions / nyse_closures | 26,704 / 1,198 | 1928 to 2029 |
| expiries (669 monthly options, 297 VIX) | 966 | 1973-04 / 2004-04 to 2028-12 |
| auctions | 11,224 | 1979-10-31 to 2026-12-23 |
| first_releases (12 series) | 6,035 | 1949 to 2026-12 |
| shutdowns, dst, tax days, elections, SPX weeklies | 23, 126, 74, 51, 5 | |

## Timing rule and confidence

A date may be used from `known_since`; anything the release says only after `release_ts`.
`known_basis` says where `known_since` comes from. For releases from 1998 it is mostly 31 October of the
year before (the usual OMB publication; not verified year by year), before 1998 the previous release day,
and for delayed releases the announced day or the release day itself. Do not read `assumed_*` as observed.
`confidence`: high 2,740, medium 2,586, low 943 rows. Survivorship and price adjustments do not apply.
Cancelled events are kept with `cancelled_on`. First releases are unrevised values from one print.

## Checks

- NYSE calendar: 0 differences in either direction against ^GSPC (24,851 days, 1928-2026) and French daily
  factors (25,909 days to 2026-10-30). SPY and QQQ minute bars (2,752 days, 2016 to 2026-12-11): 0 date
  differences, 19 of 22 planned early closes confirmed. On 2025-07-03, 2025-11-28 and 2025-12-24 the raw
  files have bars until 15:59; `store.read_intraday_1min` cuts them at 13:00 (checked by the lead), a direct read does not. 1950-12-23,
  1964-05-29 and 1968-11-11 were set from the price series and are not independent.
- Releases against OMB schedules (matched / compared): CPI 163/168, EMPLOYMENT 174/180, PPI 163/168,
  RETAIL 186/192, PCE 185/193, GDP 207/216. Misses are the 2013 and 2025-26 funding lapses, except retail
  2010-02-11 (cause not verified). PCE and GDP rows are read by position and some years only partly.
- Retail dates come from the Census workbook, so it is not a check. Workbook against ALFRED vintage dates
  (exact): 355/358 since 1997, 203/204 in 1980-96, 139/155 in 1965-79; in 1953-64, 0 of 133 within 7 days.
- FOMC: 239/239 Bauer-Swanson dates present; 93 statement times against the second source, 0 differences;
  all 93 target changes since 1994 have an event; 8 meetings a year 1981-2026 except 2020 (7).
- Published facts: the Fed release of 2009-02-13 says all eight 2009 meetings are two days; here 8 of 8.
  Lucca and Moench (NY Fed Staff Report 512) show 132 daily observations (131 for the 2 pm series) for
  September 1994 to March 2011; this calendar has 133 meetings. One is unexplained.
- Auctions: 0 duplicate CUSIP-dates, weekend auctions or wrong date order; 13:00 assumed for 4,880 closing
  times; four fall on days the NYSE was closed. No source outside Treasury.
- Duplicates 0, `known_since` after the event 0. 30 release rows fall on a weekend, all flagged low.
  Releases on weekday market holidays (for example Good Friday jobs reports) are real and kept.

## Known errors, gaps and what not to do

- Do not use release days before 1965 as event days, or `low` rows for exact-day tests. Before 1997 ALFRED
  dates can be off by days. GDP second and third estimates before about 1975 are erratic.
- October 2025: CPI cancelled; payrolls released with November on 2025-12-16, no household survey.
- Missing: ISM (private), BoE, BoJ, ECB after 2025-10, OMB schedules 2002-07, 2017, 2019. ECB times are by
  rule. FOMC before February 1994 had no statement: times are inferred. Schedule announcement dates before
  1999 and for 2000-01 are assumed.
- Rule-based, announcement not verified: S&P rebalances (announcement rows are low), MSCI before 2027,
  most Nasdaq-100 years (8 releases checked). Russell before 2004 omitted; its second 2026 reconstitution
  is 11 December, not November.
- VIX settlement days are from the published rule only and are NOT checked against Cboe. The rule text is
  from 2015; that it applied unchanged in earlier years was not verified. Monthly option expiries have no
  second source.
- SPX weekly introduction dates cite Cboe pages and a Cboe press release read before Cboe access was
  stopped; terms of use are the owner's open question. Friday weeklies: year only.
- Index extension day = last bond-open session; extension sizes are not public. NYSE closing hours before
  1974 are weakly documented. Early closes after 2011 follow a rule.
- `month_end` and session positions are as they turned out: a backtest must not foresee special closings.

## Use

```python
import loaders_calendars as lc          # scripts/nl/data on sys.path
lc.load_events("FOMC", "2010-01-01", known_by="2015-06-30")
lc.load_nyse_calendar(); lc.scheduled_closes(); lc.load_expiries("VIX_MONTHLY")
lc.load_auctions(original_term="10-Year"); lc.load_first_release("PAYEMS")   # use from `available`
```

For bills, filter auctions on `security_term`: `original_term` is the term of the CUSIP's first issue.
In first releases check `unusual_lag` (late first sighting: a delay or a gap in the vintages).

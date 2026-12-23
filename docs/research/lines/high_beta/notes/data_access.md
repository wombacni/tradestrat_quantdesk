# High-beta line: what the data allows (23 Dec 2026)

Coverage, counts and dates only. No return or performance number was computed. Nothing was downloaded; the store was only read.
`S/` = `/Users/wombacni/Documents/tradestrat_quantdesk/data/store/`.

**Coverage rule used in sections 1 and 2.** Year-end = last session of the year (2026: 11 Dec, where the store ends). A member is
covered if its file has a close within the 5 sessions up to that date, after `config/ticker_changes.yaml`, with the 16 audited
wrong-company rows removed and the recoveries in (`S/ext/store_audit/clean/`). "+DL" adds `S/ext/us_stocks_delisted/clean/prices.parquet`
by ticker (IR, GEN, WTW cases excluded).

**Matching risk of +DL** (data sheet `us_stocks_delisted.md`): a symbol is not a company (no identifier; renamed firms split across
symbols; reused symbols carry later holders); starts 2011; rows before 16 Jan 2018 were filled in later and hold only survivors to
2018; no delisting returns; splits missing; origin doubtful. Ticker match here was not identity-checked, so +DL is an upper bound.
The sheet says "do not use until ruled"; INDEX.md records the hold lifted for local research (DECISION.md section 8), with faults to be stated.

## 1. Nasdaq-100 membership (`S/meta/ndx100_membership.csv`)

1 Feb 2007 to last change 9 Oct 2026 (the 21 Dec 2026 reconstitution is not in it). 311 intervals, 272 distinct labels (269 after renames).

| Year-end | Members | Store | +DL | Missing after +DL |
|---|---|---|---|---|
| 2007 | 98 | 58 | 58 | 40 |
| 2008 | 99 | 62 | 62 | 37 |
| 2009 | 99 | 61 | 61 | 38 |
| 2010 | 99 | 64 | 64 | 35 |
| 2011 | 100 | 66 | 79 | 21 |
| 2012 | 100 | 66 | 79 | 21 |
| 2013 | 100 | 70 | 82 | 18 |
| 2014 | 105 | 72 | 85 | 20 |
| 2015 | 105 | 76 | 92 | 13 |
| 2016 | 104 | 82 | 96 | 8 |
| 2017 | 103 | 85 | 97 | 6 |
| 2018 | 103 | 92 | 103 | 0 |
| 2019 | 103 | 92 | 103 | 0 |
| 2020 | 102 | 92 | 102 | 0 |
| 2021 | 101 | 94 | 101 | 0 |
| 2022 | 101 | 95 | 101 | 0 |
| 2023 | 101 | 96 | 101 | 0 |
| 2024 | 101 | 98 | 101 | 0 |
| 2025 | 101 | 99 | 101 | 0 |
| 2026 | 101 | 101 | 101 | 0 |

Labels that were members Feb 2007 to Dec 2012: 158. With **no** store price inside that membership: 69.
Of these, 54 have nothing in +DL either:
AEOS ALTR AMLN APCC APOL BEAS BMC BMET BRCM CA CDWC CELG CEPH CKFR CTRX DELL DISH DTV ERIC ESRX FMCN FOXA FWLT GMCR HOLX IACI
JAVA JNPR JOYG LEAP LIFE LLTC LMCA LVLT MEDI MICC NIHD NLTI PDCO PETM PPDI SEPR SHLD SIAL SNDK SPLS TLAB VIAB VMED WCRX WFM WFMI XMSR YHOO.
The other 15 have some 2011-12 rows in +DL: ALXN ATVI BBBY CERN CTXS DISCA EA FLIR GOLD MXIM NUAN QRTEA SRCL VOD XLNX (GOLD is a reused symbol: check).

## 2. S&P 500 membership (`S/meta/sp500_membership.csv`)

2 Jan 1996 to last change 18 Aug 2026 (20 later events missing). 1,262 intervals, 1,209 labels (1,173 after renames).

| Year-end | Members | Store | +DL | | Year-end | Members | Store | +DL |
|---|---|---|---|---|---|---|---|---|
| 2000 | 483 | 247 | 247 | | 2014 | 498 | 385 | 420 |
| 2001 | 485 | 254 | 254 | | 2015 | 501 | 400 | 439 |
| 2002 | 484 | 263 | 263 | | 2016 | 505 | 420 | 462 |
| 2003 | 483 | 267 | 267 | | 2017 | 505 | 435 | 477 |
| 2004 | 484 | 271 | 271 | | 2018 | 505 | 445 | 505 |
| 2005 | 486 | 284 | 284 | | 2019 | 505 | 456 | 505 |
| 2006 | 485 | 295 | 295 | | 2020 | 505 | 462 | 505 |
| 2007 | 485 | 312 | 312 | | 2021 | 505 | 467 | 505 |
| 2008 | 488 | 322 | 322 | | 2022 | 503 | 475 | 503 |
| 2009 | 488 | 336 | 336 | | 2023 | 503 | 481 | 503 |
| 2010 | 490 | 346 | 346 | | 2024 | 503 | 487 | 503 |
| 2011 | 492 | 358 | 391 | | 2025 | 503 | 493 | 503 |
| 2012 | 496 | 369 | 403 | | 2026 | 503 | 498 | 498 |
| 2013 | 496 | 378 | 413 | | | | | |

**Largest 100 or 200.** No point-in-time market cap, index weight or holdings field exists in the store (`universe.csv` has name,
sector, type only; no holdings files). Available: (a) dollar volume from the daily files (use adjusted close x volume, per store audit);
(b) XBRL cover-page shares outstanding and public float, filed from April 2009
(`S/ext/sec_fundamentals/raw/DenyTranDFW__edgar_xbrl_companyfacts/`), joined by CIK. S&P members with a positive share count filed in
the prior 460 days: 338 of 488 (2009), then 437 to 467 a year 2010-2025. Nasdaq-100: 55 (2009), 77 to 87 of about 100 (2010-2025).
The data sheet warns of uncleaned scale errors and incomplete multi-class counts; public float is 6 to 18 months old and is not market cap.
So before 2009 only dollar volume works.

## 3. Daily stock files (`S/daily/<TICKER>.parquet`)

Fields: date, open, high, low, close, volume, close_raw. `close` is adjusted (dividends and splits); open, high, low are on the same
adjusted basis; `close_raw` undoes splits only. There is no separate raw open (rebuild as open x close_raw / close). Dates only, from 2000.

Member-days during membership (S&P 500 and Nasdaq-100 together): **no missing and no zero open in any year.**
Share of opens equal to the previous close (percent):

| 2000 | 2001 | 2002 | 2003 | 2004 | 2005 | 2006 | 2007 | 2008-2016 | 2017 | 2018-2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| 17.0 | 14.4 | 12.6 | 16.0 | 12.6 | 10.9 | 9.9 | 6.2 | 2.2 to 3.5 | 4.6 | 1.5 to 2.9 |

Nasdaq-100 members alone (from 2007): 1.1 to 3.7%. Open equal to the same day's close: 3.75% in 2000, under 1.5% from 2001.
No opens outside high-low. Rows: 61,000 (2000) to 126,000 (2025) a year.
Verdict: overnight and intraday parts can be separated from about 2008; 2000-2006 is doubtful (10 to 17% of opens look copied).
Open quality against a second source was not tested. The delisted set has raw opens with under 1% null in every year.
Store adjustment errors on spin-offs are listed in `bad_price_ranges` (19 exclude rows).

## 4. Index histories (`S/ext/index_daily/clean/{daily,meta,paired_etfs}.parquet`)

Fields: open, high, low, close, adj_close, volume. Data end 18 or 21 Dec 2026.

| Index | From | Type | High/low real from | Open real from | Paired ETF from |
|---|---|---|---|---|---|
| ^NDX | 1985-10-01 | price | 1985 | 2000 | QQQ 1999-03-10 |
| ^IXIC | 1971-02-05 | price | 1986 | 1971 | ONEQ 2003-10-01 |
| ^GSPC | 1928-01-16 | price | 1972 | 2014 | SPY 1993-01-29 |
| ^SP500TR | 1988-01-04 | total | 2012 | 2014 | SPY |
| ^DJI | 1992-01-02 | price | 1992 | 2014 | DIA 1998-01-20 |
| ^RUT / ^RUTTR | 1987-09 / 1995-06 | price / total | 1989 / 2011 | 2007 / 1995 | IWM 2000-05-26 |

Total-return Nasdaq-100 (^XNDX) is **not** in the store. FRED `NASDAQ100` (from 1986-01-02) and `NASDAQCOM` (1971) are price closes in
`S/ext/fx_rates/raw/fred/`.
Non-US: 46 indices. Starts: Nikkei 1965, TSX 1979, FTSE 1984, AORD 1984, FTSE 250 1985, Hang Seng 1986, DAX 1987, STI 1987, CAC 1990,
SMI 1990, JKSE 1990, BFX and MXX 1991, most others 1992-1998, STOXX 2004-2007, NSEI 2007, Nordics 2008-2016. Total return: DAX, MDAX,
SDAX, TecDAX, OBX, NZ50, Bovespa; all others are price indices. Paired ETFs: US-listed country funds from 1996 (EWA ... EWU), 2000 (EWT, EWY, EWZ)
or later; local ETFs mostly from 2008 or later. Yahoo source, no licence: local use only.

## 5. Leveraged and factor funds, T-bills

| Fund | First date (`S/ext/etf_daily`, to 2026-12-21) | Also in `S/daily` (to 2026-12-11) |
|---|---|---|
| QLD, SSO | 2006-06-21 | no |
| TQQQ / UPRO / SPXL | 2010-02-11 / 2009-06-25 / 2008-11-05 | no |
| TECL / SOXL | 2008-12-30 / 2010-03-11 | no |
| ROM, USD | 2007-02-01 | no |
| QQQ / SPY | 1999-03-10 / 1993-01-29 | yes, from 2000 |
| MTUM / SPMO / QMOM / PDP | 2013-04-18 / 2015-10-12 / 2015-12-02 / 2007-03-01 | only MTUM |

**No leveraged UCITS fund** is in the store (`etf_daily` is US-listed only; the foreign listings in `index_daily` are plain index ETFs).
Funds that closed are almost entirely missing.
T-bills: `S/meta/rates.csv` (FRED DTB3), 1954-01-04 to 2026-12-10, no gaps as NaN (18,226 rows). Also `DTB3`, `DTB4WK`, `DTB6`, `DFF` in
`S/ext/fx_rates/raw/fred/`; BIL from 2007-05-30.

## 6. Earnings dates and fundamentals (`S/ext/sec_fundamentals/raw/`)

- `ZipLime__earnings-calendar`: 262,402 releases, 9 Jan 2009 to 30 Sep 2026, with time, session flag (pre-market, market hours, after close),
  CIK, EPS, revenue, SUE.
- `ZipLime__sec-8k-events`: item 2.02 (results) 428,450 rows, 23 Aug 2004 to 22 Dec 2026, acceptance time; 6.8% of times estimated.
- `ZipLime__company-fundamentals`: filings April 2009 to Sep 2026 with acceptance time. `ZipLime__security-master`: dated ticker-CIK spans.
- `S/ext/calendars` has macro, FOMC, rebalance and expiry dates, **no company earnings**. The DoltHub earnings calendar (2020+) stays unused (origin).
- All are third-party builds of SEC data, not checked against SEC originals.

Year-end members with at least 3 releases in the prior 365 days (ticker mapped to CIK, +/- 400 days):

| Year | 2005 | 2007 | 2009 | 2010 | 2011 | 2014 | 2018 | 2022 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| NDX, calendar (2009+) | | | 39 of 99 | 76 | 87 of 100 | 89 of 105 | 92 of 103 | 94 of 101 | 93 of 101 | 90 |
| NDX, 8-K 2.02 (at least 4) | | 79 of 98 | 81 | 85 | 87 | 90 | 90 | 93 | 93 | 92 |
| S&P, calendar | | | 236 of 488 | 410 of 490 | 450 of 492 | 468 of 498 | 490 of 505 | 494 of 503 | 499 of 503 | 482 |
| S&P, 8-K 2.02 (at least 4) | 423 of 486 | 424 of 485 | 438 | 445 | 448 | 461 | 480 | 485 | 492 | 487 |

2026 is short because the calendar ends 30 Sep. Ticker-CIK match exists for 0 S&P members in 2000-2003, 401 of 484 in 2004, about 90% 2005-2010.
These shares are of all members; members without prices are a separate loss. Usable earnings dates: about 2005 (8-K) or 2010 (calendar).

## 7. Nasdaq-100 membership before February 2007

**No source in the store or documented in the repo.** `docs/DATA.md`: the file comes from Wikipedia's "Historical components" page, which starts
1 Feb 2007; "no free point-in-time list exists before" that date. From my own knowledge, **not verified, not in the repo**: possible free routes
are (a) Nasdaq's December reconstitution press releases (PR Newswire, GlobeNewswire) 1995-2006, giving changes only, so intra-year changes need
separate releases; (b) holdings schedules in the QQQ trust's annual reports on SEC EDGAR from 1999 (sec.gov refused our scripts; the owner would
download by hand); (c) Wayback Machine captures of nasdaq.com component lists. Lists without prices do not help much: coverage of delisted
2000-02 names in the free store would be poor (S&P members: about half in 2000-2002).

## 8. What no earlier test has read (KNOWLEDGE_BASE.md section 4)

- US stocks and ETFs daily, 2000 to Dec 2026: **nothing unseen** (large-cap momentum on members has no blind period). QQQ and SPY included.
- Index histories: section 4 lists "indices before 1995" as unread; `ind_trend` read 24 country indices from 1995. So ^NDX 1985-1994, ^IXIC
  1971-1994, ^GSPC 1928-1994 and non-US indices before 1995 are unread by any recorded test. The other (non-country) indices from 1995 are not named
  as read, but US years from 2000 were read through ETFs. ^NDX 1995-1998 is effectively unread; these years are famous, so not blind in an
  economic sense. Unread periods carry no dividends and are not buyable.
- French portfolios (`S/ext/french/clean/`): section 4 records size-by-momentum US 1927-2004 and other regions 1990-2026 (`mom_div`), momentum
  deciles 1963-1979 (`loser_eom`). US size-by-momentum 2005-Oct 2026 and most daily decile tables are not listed as read (but factor regressions used
  the momentum factor). Gross, lag 0, not Nasdaq-100.
- `ext/intl_stocks` (2009-2026): read once; unread by other rule families. Survivors only.
- `ext/sec_fundamentals`: in no test.

## Gaps that free data could close

| Gap | Route (not done) |
|---|---|
| Total-return Nasdaq-100 before 1999 | price index plus an assumed dividend yield; state it |
| Leveraged fund history before 2006 | synthesise daily-reset 2x from index, DTB3/DFF and a fee assumption; check against QLD/SSO 2006+ |
| UCITS leveraged fund prices | Yahoo local listings (short histories, no licence) |
| Nasdaq-100 lists 1995-2006 | section 7 |
| Membership after Aug/Oct 2026 | rerun the fetch for the membership files |
| Delisted prices to about 2018 | Quandl WIKI (owner's free account); no login-free copy found |
| Earnings before 2009 | 8-K 2.02 already held, from Aug 2004; nothing free and clean found earlier |

## Gaps only Bloomberg can close (all function and field names unverified)

| Gap | Route |
|---|---|
| Point-in-time members and weights, NDX before 2007, OEX/SPX for "largest 100/200" | `BDS` `INDX_MWEIGHT_HIST` with `END_DATE_OVERRIDE`, on `NDX Index`, `SPX Index` |
| Historical market cap | `BDH` `CUR_MKT_CAP` |
| Delisted stocks' prices and total returns | `BDH` `PX_OPEN`, `PX_LAST`, `TOT_RETURN_INDEX_GROSS_DVDS`, on the dated member IDs; `EQS` including inactive |
| Delisting and merger terms | `CACS`; corporate action fields |
| Earnings dates with time, surprises before 2009 | `BDS` `EARN_ANN_DT_TIME_HIST_WITH_EPS` |
| Total-return Nasdaq-100 | `BDH` on `XNDX Index` |
| UCITS leveraged fund prices and NAVs | `BDH` `PX_LAST`, `FUND_NET_ASSET_VAL` on the exchange tickers |

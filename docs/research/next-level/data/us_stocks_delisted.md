Status: released for local research by the owner on 22 December 2026 (`DECISION.md`, section 8, point 3); limits below; `us_panel` goes first from 2016.

# US daily stock history with delisted names (`ext/us_stocks_delisted`)

Retrieved 2026-12-22 from the public DoltHub database `post-no-preference/stocks` (Dolt commit
`pc3p58tjr677k7dt49p27i00dnkuot9i`), by its CSV export and SQL API, no account. Build:
`scripts/nl/data/build_stocks.py download | clean | measure`. No strategy result was computed.

## Verdict on the origin: doubtful

* No upstream source is named anywhere I looked. The licence text covers only the publisher's
  "selection and arrangement"; it is not a permission from whoever produced the prices.
* The same publisher's `earnings` database has ratings that I infer are Zacks data (below).
* I found no sign that the price tables themselves copy a paid vendor. Not proven either way.
* Independent of origin, the data has serious faults: a symbol is not a company (renamed firms
  are split across symbols), stale days, missing splits, no delisted names before 2018.

## What the publisher says (read 2026-12-22)

| place | what I read |
|---|---|
| dolthub.com/repositories/post-no-preference/stocks | About: four tables; facts "are viewed as public domain"; LICENSE.md is CC BY-SA 4.0. No source named. An AGENT.md file addressed to AI agents is also there; treated as data, not followed |
| dolthub.com/repositories/post-no-preference/earnings | same licence paragraph; estimates recorded weekly, statements monthly; no source |
| dolthub.com/users/post-no-preference | "No bio provided", 4 databases |
| dolthub.com/blog/2024-09-27-dolt-post-no-preference | publishing on DoltHub since April 2021, earlier shared with Dat; no source |
| dolthub.com/blog/2020-02-26-copyrightable-material | the post the licence paragraph cites: facts are not copyrightable, compilations can be; nothing about source terms of service |
| commit messages (`dolt_log`) | prices: "backfill missing data ..." (many, Feb 2026), "fix spy price 2026-02-02", "remove holidays where we had previous day prices with no volume figures" (2024-07-18). Earnings: "Initialize data repository" (2021-04-21), "earnings_calendar 2020 and 2021" (dated 2025-01-28). No message I saw names a source; the oldest price commits could not be listed (server timeout) |
| dolthub.com/terms (dated 2020-12-10) | users may only submit content they have the right to post; website scraping is allowed to researchers (open-access publications) and archivists. I used the offered export and API, not page scraping, and read this after downloading; whether the clause covers them is not said |
| same terms, usage clause | no copying of "any portion of the Service" without written permission; whether that reaches downloaded data is for the ruling |
| linked repositories | none linked; a web search found no other repository of this publisher |

## Coverage

22,115 symbols, 29,872,733 rows, 2011-01-03 to 2026-12-18.

| year | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 |
|---|---|---|---|---|---|---|---|---|
| symbols with rows | 4,265 | 4,512 | 4,795 | 5,355 | 5,436 | 5,793 | 6,268 | 8,615 |
| series ending in year | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 192 |

| year | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| symbols with rows | 8,956 | 8,943 | 10,204 | 10,699 | 13,028 | 12,619 | 13,380 | 14,706 |
| series ending in year | 557 | 642 | 650 | 821 | 1,843 | 1,457 | 1,247 | 14,706 |

Survivorship. No series ends before 2018. Rows before 2018-01-16 look filled in later (rows per
day jump from 6,102 to 6,848 there): that period holds only survivors. 2018 is partial: Monsanto,
Time Warner and Dr Pepper Snapple symbols hold no member rows; Celgene starts 2018-02-26, Express
Scripts and Red Hat 2018-09-07. From 2019 nearly every member month has a row (next table).

## A symbol is not a company

There is no company identifier. A firm renamed after 2018 is stored in up to three pieces:

* early history under the **later** symbol, up to the day the old one entered live collection
  (2018-01-16, 04-16 or 09-07 in the cases checked): TFC, TT, J, RTX, PEAK, NLOK, LHX;
* from then to the rename under the symbol of the day: BBT, IR, JEC, UTX, HCP, SYMC, HRS;
* after the rename under the new symbol, which is empty in between except stray days
  (2018-11-02, 11-05, 2019-06-13).

So early rows under a reused symbol belong to the later holder. `IR` is Gardner Denver (about
USD 35) from 2017-05-12 to 2018-01-12, the old Ingersoll-Rand (about USD 90) from 2018-01-16 to
2020-02-28, and Gardner Denver again, renamed, from 2020-03-02. A series has to be stitched with a
dated rename map that this database does not contain.

## Index member coverage (average of month ends)

Store = `store_audit` series with recoveries; "+set" = store or this set (row under the label or
ticker of the time, trailing median dollar volume at least USD 5M). Before 2011 nothing changes.
Company identity is not part of this count.

| year | S&P store | S&P +set | NDX store | NDX +set |
|---|---|---|---|---|
| 2011 | 71.0 | 77.7 | 64.7 | 76.6 |
| 2012 | 73.3 | 80.2 | 65.4 | 78.4 |
| 2013 | 75.2 | 82.0 | 67.0 | 79.8 |
| 2014 | 76.8 | 83.6 | 70.1 | 82.1 |
| 2015 | 78.6 | 86.1 | 70.1 | 83.4 |
| 2016 | 81.8 | 90.0 | 75.8 | 90.5 |
| 2017 | 84.9 | 93.1 | 79.6 | 92.9 |
| 2018 | 86.9 | 97.7 | 83.6 | 96.7 |
| 2019 | 89.1 | 100.0 | 90.9 | 100.0 |
| 2020 | 90.9 | 100.0 | 89.4 | 100.0 |
| 2021 | 91.9 | 100.0 | 91.2 | 100.0 |
| 2022 | 93.4 | 100.0 | 94.0 | 100.0 |
| 2023 | 95.1 | 100.0 | 94.6 | 100.0 |
| 2024 | 96.0 | 100.0 | 96.4 | 100.0 |
| 2025 | 97.3 | 100.0 | 97.5 | 100.0 |
| 2026 | 98.6 | 99.9 | 98.6 | 100.0 |

Of the labels `store_audit` lists as missing (S&P 462, NDX 86), 215 and 60 were members after
2010; the set has at least 95% of member sessions for 74 and 24, at least half for 78 and 24.

## Agreement with our Yahoo store

804 tickers that were members of either index, 2,601,818 instrument-days, raw close against
`close_raw`, daily total return (this set's splits and dividends) against the adjusted close.

| | all days | without 124 ticker-years at another price level |
|---|---|---|
| close within 0.1% | 98.59% | 99.67% |
| return within 10 bp | 98.76% | 99.68% |
| days with return gap over 1% | 16,681 | 1,832 |

The 16,681: 14,849 in ticker-years whose level differs all year (symbol reuse, or another share
basis after spin-offs, in either source); 208 split missing here; 101 dividend days; 46 split
days; 1,477 other (wrong rows, for example AAP 2014-09-08: 86.55 against 136.80).

Published number: Berkshire A, yearly price change 2012 to 2024, against "Berkshire's Performance
vs. the S&P 500" in berkshirehathaway.com/letters/2024ltr.pdf. All 13 years within 0.04
percentage points (2012: 16.82 here, 16.8 published; 2024: 25.49, 25.5).

## Symbol reuse

Join only inside a membership interval, and even then check. Each member interval since 2011 (both
indexes) was compared with the IEX 2013-2018 set or the store: 890 same company (21 on another
price basis), 3 another company, 1 unclear, 77 with no second source (not tested), 146 with no
row.

| member interval whose series is another company | finding |
|---|---|
| IR, S&P to 2020-03 (now TT) | 2017-05 to 2018-01-12 is Gardner Denver; later rows are right |
| GEN, NDX 2011 to 2019 | an unrelated small company; Symantec is under NLOK and SYMC |
| WTW, NDX 2018-12 to 2020-04 | unrelated series (correlation 0.16 with the member) |
| CB, S&P (unclear) | on some days in 2014 rows near 91 where IEX has 106 (I infer old Chubb Corp) |

Symbols that carry something else after the member left (the holder name is the symbol table's
latest one, so it may not be the first re-user):

| label (member) | left | next rows | latest holder |
|---|---|---|---|
| MON (Monsanto) | 2018-06 | 2021-03-16 | Monument Circle Acquisition Corp. |
| FB (Facebook) | 2022-06 | 2025-06-30 | ProShares S&P 500 Dynamic Buffer ETF |
| SE (Spectra Energy) | 2017-02 | 2017-10-20 | Sea Limited |
| S (Sprint) | 2013-07 | 2018-01-16 | SentinelOne |
| MMI (Motorola Mobility) | 2012-05 | 2013-10-31 | Marcus & Millichap |
| EMC (EMC Corp) | 2016-09 | 2023-05-15 | Global X ETF |
| EP (El Paso) | 2012-05 | 2022-03-14 | Empire Petroleum |
| SHLD (Sears Holdings) | 2012-09 | 2018-09-07 | Global X Defense Tech ETF |
| Q (Qwest) | 2011-04 | 2025-11-03 | Qnity Electronics |
| LIFE (Life Technologies) | 2014-01 | 2015-05-07 | Ethos Technologies |
| CA (CA Technologies) | 2018-11 | 2023-12-14 | Xtrackers ETF |
| APC (Anadarko) | 2019-08 | 2026-02-12 | ARKO Petroleum |
| STI (SunTrust) | 2019-12 | 2024-02-05 | Solidion Technology |
| XL (XL Group) | 2018-09 | 2020-12-28 | XL Fleet |
| NFX (Newfield) | 2019-02 | 2026-07-07 | a 2x NFLX ETF |
| INFO (IHS Markit) | 2022-03 | 2024-10-10 | Harbor ETF |
| VIP (VimpelCom) | 2015-12 | 2026-07-27 | Vulcan Infrastructure and Power |

81 labels have such rows (`clean/later_holders`); some are the same firm relisted or merely
missing while a member (AABA, DELL, DOW). A rename can also lose days: META has no row on
2022-06-09 and 06-10.

## Last trading day of delisted names

Public list: Quotelinks "delisted companies"
(huggingface.co/datasets/Quotelinks/delisted-companies, CC BY 4.0, third-party compilation; US
listings of USD 1bn or more, 2021-10 to 2026-10). 473 names, 467 with rows near the date, 22 with
rows going on after it (mostly moves off US exchanges), 445 compared: last row on the list's
closing (or Form 25) date 81, one session before 346, 2 to 4 sessions before 8, more 10.

The 36 largest by deal value (list date, last row, sessions between): WBD 2026-10-06 10-05 (1),
ATVI 2023-10-13 10-12 (1), AVB 2026-08-17 08-14 (1), EA 2026-08-04 08-04 (0), HES 2025-07-18
07-17 (1), TWTR 2022-11-08 10-27 (8), DISCK 2022-04-08 04-08 (0), SGEN 2023-12-14 12-13 (1),
K 2025-12-11 12-10 (1), XLNX 2022-02-14 02-11 (1), SPLK 2024-03-18 03-15 (1), HZNP 2023-10-06
10-05 (1), DRE 2022-10-03 09-30 (1), SJR 2023-04-03 04-03 (0), CYBR 2026-02-11 02-10 (1), MRO
2024-11-22 11-21 (1), QRVO 2026-10-05 10-02 (1), WWE 2023-09-12 09-11 (1), EXAS 2026-03-23 03-20
(1), FYBR 2026-01-20 01-16 (1), NUAN 2022-03-04 03-03 (1), MMP 2023-09-25 09-22 (1), HOLX
2026-04-07 04-06 (1), PPD 2021-12-08 12-07 (1), MGP 2022-04-29 04-28 (1), ABMD 2022-12-22 12-21
(1), CTXS 2022-09-30 09-29 (1), CTLT 2024-12-18 12-17 (1), NLSN 2022-10-11 10-11 (0), CONE
2022-03-24 03-24 (0), STOR 2023-02-02 02-02 (0), X 2025-06-18 06-17 (1), ITCI 2025-04-02 04-01
(1), COOP 2025-10-01 09-30 (1), KRTX 2024-03-18 03-15 (1), MCFE 2022-03-01 02-28 (1).

Checked against public statements and news reports, read through web search summaries (pages
not opened): CELG
2019-11-20, ESRX 2018-12-20, APC 2019-08-08, TWTR 2022-10-27 (the list's date is later), RHT
2019-07-08, STMP 2021-10-04 (list date wrong), WIRE 2024-07-01, TGH 2024-03-13, VRE 2026-05-26:
all match. PNT: deal closed 2023-12-27, last row 12-22; one session probably missing, unresolved.

## Delisting returns

None. No field for them; rows stop on the last exchange day; over-the-counter trading afterwards
is absent (no SIVBQ, FRCB, BBBYQ, CHKAQ, FTRCQ, LEHMQ). For 259 cash deals with one price in the
list, the median gap between last close and cash price is 0.05% and 88% are within 1%. Bankrupt
names need a separate delisting-return assumption.

## Splits and dividends

* Split table (4,438 rows) starts 2014-03-28: KO 2012-08 and MA 2014-01 are absent.
* Later splits are missing too: AFL 2018, ALK 2014, APH 2014, BRO 2018, CMCSA 2017, CNC 2015 and
  2019, EW 2015 and 2020. 61 ex-days after 2014-03-28 among member names have a raw move over 30%
  in both sources and no split row (some are spin-offs).
* Of 164 split days in the table for member names, 118 give a return within 1% of the store.
* Dividend amounts smaller than the store implies (already divided by later splits), share of
  ex-days: 2011 18.9%, 2012 16.0%, 2013 13.9%, 2014 10.0%, 2015 2.0%, later under 2%. Example:
  AAPL 2012-08-09 is 0.37857, one seventh of the 2.65 the store implies.

## Section 7 checks

| check | result |
|---|---|
| export complete | rows on 8 dates equal the SQL counts |
| duplicates (symbol, date) | 0 |
| against the store's session calendar | 0 sessions missing; 9 dates without a session had rows (holidays and 2012-10-30; 37,604 dropped) |
| copied closes | 2011-05-05, 2013-11-29, 2014-08-19, 08-21, 09-18, 10-24, 10-29, 2018-11-01, 11-06, 12-27, 2019-02-14: 42,210 closes set to null. On the 2018 and 2019 dates only the close column was copied (98% of liquid names on 11-06) |
| zero or negative | 66 closes (rows dropped); open, high, low null 20,227, 20,211, 36,616 (includes copied rows) |
| range | high below low 1; close over 1% outside high-low 13,123 |
| zero volume; stale runs of 5 or more | 181,427 rows; 7,904 runs |
| unexplained day moves over +100% or under -50% | 11,178 (2,566 from above USD 5) |
| symbols with a gap over 60 days | 2,105 |
| time and timing | dates only (US sessions); a day's prices were committed about 05:30 next day (commit log, UTC assumed). Usable from t+1 |
| revisions | history is backfilled and corrected afterwards: quote the commit with any result |
| second source | store (2.6M days), IEX 2013-2018 (identity, 550 intervals) |

The copied-close rule (more than 25% of liquid names repeating their close; 2% is normal) is mine
and will miss smaller incidents.

## Earnings database: not assessed

Not used because of its origin. `rank_score` has `rank` (Strong Buy 208, Buy 599, Hold 2,260,
Sell 469, Strong Sell 191 on 2026-12-20) and letter grades `value, growth, momentum, vgm`. "VGM
Score" is a Zacks product, and zacks.com terms forbid automated extraction and republication
(both read in search result summaries; I did not open zacks.com). My inference: the table is
Zacks data. `earnings_calendar` (symbol, date, before or after market or empty) was downloaded
before this was seen and stays unused: 14,000 to 20,000 rows a year 2020 to 2026, timing empty on
17 to 31%, future dates to 2027-01-29, Apple's January 2022 report missing, and the commit
"earnings_calendar 2020 and 2021" is dated 2025-01-28.

## Other sources looked at

| source | licence or terms as stated | verdict |
|---|---|---|
| IEX S&P 500 2013-02 to 2018-02 (github.com/CNuge/kaggle-code, `individual_stocks_5yr.zip`) | not stated | cross-check only; 2018 survivors |
| Quandl WIKI prices, about 3,000 US names to 2018-03 (archived quandl.com/data/WIKI) | that page: "in the public domain" | best legitimate free set; no login-free copy found (data.nasdaq.com answers 403 without a key). The owner could fetch it with a free account |
| Quotelinks delisted list (Hugging Face) | CC BY 4.0 | dates only; used above |
| Harvard Dataverse doi:10.7910/DVN/XI0KFF | delisting list, no prices | not used; a later request got HTTP 202 with no body, left alone |
| Zenodo, Figshare, Mendeley, OSF, OpenML searches | various; Figshare 16989538 has none | no usable US delisted price panel |
| academictorrents "US Stock Market End of Day" (Google Finance data) | none | rejected |
| Hugging Face paperswithbacktest/* and mirrors (HexQuant, weib08, doctor235) | paid subscription | rejected |
| Hugging Face J0eywang/CRSP, d-massive/flat_files_us_stocks_sip | apparent vendor copies | rejected |
| Hugging Face mito0o852/OHLCV-1m, DissidentAI minute sets | source not stated | rejected |
| Hugging Face AYUSHKHAIRE daily set; Azikaban CRSP alternative | CC0 claimed, source not stated; MIT, starts 2026-10 | not used |
| AlgoSeek S&P 500 daily 2017-2021 (github.com/stefan-jansen/machine-learning-for-trading) | permission for the book's readers, rights retained | not downloaded |
| iShares holdings files | BlackRock terms bar automated access | rejected |
| IEX HIST packet files | not read | not downloaded: far over 10 GB (my estimate) |
| FINRA short-volume files | - | no prices |
| Stooq; sec.gov (MIDAS) | proof-of-work page; contact required | not requested for data |
| Tiingo public ticker list (apimedia.tiingo.com supported_tickers.zip) | data needs an account | names 172 of 462 missing S&P labels for at least 95% of the interval (262 not at all); NDX 45 of 86. That host answers 403 for robots.txt (list fetched before I checked) |
| FirstRate public ticker list | paid | names 136 of 462 with an early enough start date; NDX 63 of 86 |

The last two rows are symbol-list matches, not checked data.

## Paid options (vendor pages, read 2026-12-22; details in `paid_sources.json`)

| vendor | price as shown | history, delisted, membership | fundamentals point in time | AI use per vendor terms |
|---|---|---|---|---|
| Norgate US Platinum | USD 630 a year | 1990, yes, historical constituents | no (current only) | EULA 2(vi): use with a public AI service on a personal account, paid ones included, is prohibited |
| Sharadar (sharadar.com) | prices USD 299, fundamentals USD 399, bundle USD 499 a year | 1997/98, yes, S&P 500 from 1998 | yes (as-reported dimension) | hosted AI: limited excerpts only, no training, deleted within 30 days |
| Sharadar via Nasdaq Data Link | not public (login) | Jan 1998 | yes | not read |
| EODHD | EUR 199.90 prices, 599.90 fundamentals a year | delisted mostly after 2018 with more fields; S&P changes from 2012 | filing date per report; as-reported not said | help page silent |
| Tiingo | USD 30 a month; fundamentals add-on USD 299 a year (20+ years) | "30+ years"; delisted not stated | yes ("As-Reported") | terms page answered 403: not read; a search summary suggests strict rules on stored data and model outputs |
| Massive (Polygon) | Advanced USD 160 a month billed yearly | 20+ years, delisted flag, no index membership stated | no (latest filing date) | AI tool may not use data for its own purposes; no model training |
| FirstRate | EUR 499.95 once, updates USD 59.95 a month | 2000, over 7,000 delisted, historical membership not stated | not stated | not read |
| Databento | USD 199 a month, usage-based | start not stated | none offered on the page | not read |
| CRSP (Morningstar) | not public | over 100 years | - (Compustat link) | not read |

For the owner: Norgate's licence bars use with an AI service on a personal account, so an
assistant on a personal plan may not handle its data. Sharadar allows local code on the full data
and only excerpts to a hosted assistant; after a paid annual period the downloaded copy may be
kept (terms section 10). Massive requires deletion within 30 days of the licence ending.

## Loader

```python
from loaders_stocks import load_prices  # also load_splits, load_dividends, load_symbols
load_prices(["AAPL"], start="2020-01-01", acknowledge_unapproved=True)
```

Every loader raises without that argument. Must not be used for: anything before a ruling; a
survivorship-free claim before 2019; total returns from its split table; delisting returns;
treating a symbol as one company over time; the earnings database.

Clean files: `prices`, `splits`, `dividends`, `symbols` (member symbols only, 1,015), plus
`measure.json`, `coverage_*`, `missing_recovered_*`, `member_identity`, `later_holders`,
`delisted_check`, `agreement_store`.

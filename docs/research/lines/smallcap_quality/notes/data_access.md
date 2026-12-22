# Small and mid-cap quality: data and access

Data and access analyst, 22 December 2026. Evidence stage: coverage and counts only. No return of any rule was computed.

## 1. Verdict

* **Fundamentals are now largely solved for 2012-2026.** As-filed statements with filing dates, including dead filers, are in the store.
  They come from third-party builds of SEC data, not from the SEC.
* **Prices are not solved.** No free source gives a sound, complete total-return history of dead small caps, and none gives delisting returns.
* **So a sound test cannot run on free data.** The cheapest sound route I found is a paid price and fundamentals set with delisted names
  (Sharadar bundle, USD 499 a year), or Bloomberg later.

## 2. What the store already holds

| Need | Store today | Gap |
|---|---|---|
| (a) total returns, all common stocks, dead included | `daily`: 5,970 stock files from Yahoo, to 11 Dec 2026. Names with data in mid-2000: 1,664; 2005: 2,064; 2010: 2,524; 2015: 3,119; 2020: 3,876; 2025: 5,318. **Only 6 files of all 6,149 end before 2026** | survivors only |
| (a) dead names | `ext/us_stocks_delisted`: DoltHub `post-no-preference/stocks`, 22,115 symbols (all kinds), 29.9m rows, 3 Jan 2011 to 18 Dec 2026, raw prices plus splits and dividends | see below |
| (b) point-in-time fundamentals | none before today | filled today |
| (c) market cap, shares | none | shares filed (today); market cap needs a sound price |
| (d) small-cap universe | `meta/universe.csv`: list of Dec 2026. S&P 500 and Nasdaq-100 member history only. No Russell 2000 or S&P 600 history | must be built |
| (e) sector codes | current sector for 2,586 of 6,419 stock entries | SIC with dates added today |
| Factor portfolios | `ext/french` (1926 to Oct 2026), `ext/osap`, `ext/jkp` (to 2025) | good for the premise; gross, no stock identifiers, not a tradable test |

**The DoltHub set** is marked "do not use until the main session rules on it" (sheet `us_stocks_delisted.md` in the next-level work). Reasons there:
no upstream source named; no series ends before 2018, and rows before 2018 were back-filled for survivors; a symbol is not a company
(renames split, symbols reused); split table starts 2014 and misses splits; no delisting returns. I only counted its coverage.

## 3. What was downloaded today

Folder `data/store/ext/sec_fundamentals/`, 0.78 GB, 1,270 data and document files plus `provenance.jsonl`. Free space before: 282 GB.
Data sheets in `../data/`.

| Content | Source (Hugging Face) | Range |
|---|---|---|
| fundamentals as filed, filing index | `ZipLime/company-fundamentals` | filings Apr 2009 to Sep 2026 |
| cover share counts, public float | `DenyTranDFW/edgar_xbrl_companyfacts` | Apr 2009 to Oct 2026 |
| dated CIK-ticker map | `ZipLime/security-master` | to Dec 2026 |
| SIC and sector with dates | `ZipLime/industry-classification` | 2009 to 2026 |
| splits, dividends from filings | `ZipLime/corporate-actions` | 2009 to 2026 |
| 8-K items (delisting, bankruptcy, acquisition) | `ZipLime/sec-8k-events` | 2004 to 2026 |
| past earnings release times | `ZipLime/earnings-calendar` | 2009 to 2026 |

**SEC itself refused.** One request on 22 Dec with the User-Agent `QuantResearchDataClient/1.0` to the Financial Statement Data Sets page returned
HTTP 403 ("Automated access ... must comply with SEC.gov's Privacy and Security Policy"). Nothing more was requested from sec.gov. The SEC's sample header is
`Sample Company Name AdminContact@<sample company domain>.com`, with at most 10 requests a second (search excerpt of
[sec.gov developer resources](https://www.sec.gov/developer) and [Accessing EDGAR data](https://www.sec.gov/os/accessing-edgar-data)).
It wants a contact e-mail. **Owner decision:** send one, or keep the third-party copies. With one, the originals can be checked against
the archive SHA-256 values listed in the `quarters` table.

## 4. Checks on the new data

Full tables in the data sheets. "Small" below means public float USD 75m-2bn and not SIC 6xxx.

* 440,233 filings, 17,176 CIKs, no duplicate accession numbers. 10-K filers: 535 (2010), 1,649 (2011), 7,092 (2012), then 5,500-6,900 a year. Usable start for small caps: 2012.
* Stopped filers (no periodic report after 31 Mar 2025): 65% of the 2012 10-K cohort, 46% of 2017, 29% of 2022, 10% of 2024. Shells are included.
* Small-company coverage: assets 99.1%, operating cash flow 99.0%, net income 96.1%, operating income 92.5%, revenue 90.3%,
  gross profit reported or computable 67.0%, `Liabilities` 78.0% (98.1% with assets minus equity), long-term debt 56.8%.
  **Accruals and operating profitability are feasible. Gross profitability and debt ratios have real holes.**
* Balance identity within 1% on 95.1% of rows. Shares: two filed counts agree within 10% on 72% of filings, 2.2% differ over 100 times. Clean before use.

### Price coverage of small filers (symbol match, within 10 days of the 10-K filing date)

| Filing year | n | in Yahoo store % | in DoltHub set % | either % | share that later stopped % |
|---|---|---|---|---|---|
| 2012 | 1,643 | 31.5 | 46.6 | 47.0 | 57.1 |
| 2014 | 1,592 | 34.4 | 52.9 | 53.4 | 53.8 |
| 2016 | 1,586 | 37.0 | 62.4 | 62.8 | 49.0 |
| 2017 | 1,533 | 42.6 | 70.4 | 70.6 | 43.2 |
| 2018 | 1,491 | 44.7 | 85.2 | 85.3 | 41.0 |
| 2019 | 1,480 | 47.4 | 95.6 | 95.9 | 37.0 |
| 2021 | 1,525 | 56.8 | 95.1 | 95.9 | 25.9 |
| 2023 | 1,715 | 63.8 | 94.7 | 95.1 | 17.6 |
| 2025 | 1,370 | 82.7 | 96.5 | 96.6 | 0.8 |

Filers that later stopped, 2012-2024: Yahoo 0.2%, DoltHub 48.7% (17-41% in 2012-2017, 70% in 2018, 91-95% in 2019-2024).
A symbol match is an upper bound: it does not prove the same company, a complete series or a correct last price.

**Delisting returns: none.** The 8-K items give a reason for 87% of small stopped filers, not the money received. The CRSP literature
shows the omission matters: [Shumway 1997](https://ideas.repec.org/a/bla/jfinan/v52y1997i1p327-40.html) (abstract excerpt) and
[Shumway and Warther 1999](https://ideas.repec.org/a/bla/jfinan/v54y1999i6p2361-2379.html) (abstract excerpt: a corrected return of -55% for
missing performance delistings on Nasdaq). Any free-data test would have to assume this number and show its effect.

## 5. Sources for the gaps

Vendor prices read 22 Dec 2026; "today" = I opened the page; "earlier" = from the next-level sheet `paid_sources.json` of the same day.

| Source | Price | Delisted / delisting return | History | Point in time | Note |
|---|---|---|---|---|---|
| [Sharadar bundle](https://sharadar.com/bundle) (SEP + SF1), today | USD 499 a year (69 a month) | yes / no return field seen; delisting dates and reasons in actions | prices Dec 1997, fundamentals Jan 1998 | yes (AR dimensions), daily market cap, sector | personal use; download may be kept after 12 months paid; earlier read: hosted AI gets excerpts only |
| [Norgate US Platinum](https://norgatedata.com/stockmarketpackages.php), today | USD 630 a year | yes, historical index members / not stated | 1990 | fundamentals current only | Russell 2000 history not named on page; earlier read: EULA bars use with a public AI service on a personal account |
| [EODHD](https://eodhd.com/financial-apis/delisted-stock-companies-data), today | EUR 199.90 prices + 599.90 fundamentals a year (earlier) | partial: end-of-day only if delisted before 2018 / no | mixed | filing date; as-reported not stated | weak before 2018 |
| Tiingo, earlier | USD 300 a year + 299 fundamentals | not stated / not stated | 30+ years prices | "as reported" | terms page refused (403), not read |
| [SimFin](https://simfin.com/en/prices), today | free 5 years; USD 420 a year 15; 852 a year 20+ | not stated / not stated | 5 to 20+ | not stated | data must be deleted after cancelling; not fit |
| Financial Modeling Prep | not confirmed (pricing page 403) | delisted list exists (search excerpt) / not confirmed | not confirmed | not confirmed | not fit without more facts |
| Stooq | free | not confirmed | not confirmed | prices only | proof-of-work page (earlier); not requested |
| Compustat / CRSP | not public, institutions | yes / yes (CRSP) | long | Compustat has a point-in-time product | no private route found |
| Ken French, OSAP, JKP | free, in store | built from CRSP | from 1926 | restated vintages | portfolios only |

## 6. Bloomberg route

**Everything in this section is from general knowledge unless a link is given. No field or behaviour was verified at a terminal.**

| Need | Function and fields to specify | Verify at terminal |
|---|---|---|
| Universe by date | `BDS("RTY Index","INDX_MWEIGHT_HIST","END_DATE_OVERRIDE=YYYYMMDD")`; same for `SML Index` (S&P 600); month or quarter ends | that dead members appear, with which ticker form; start date; index-provider licence |
| Cross-check universe | `EQS` with As Of date ([Cranfield guide](https://blogs.cranfield.ac.uk/library/bloomberg-eqs/): back to Dec 1992, excerpt); API override `PiTDate` ([MathWorks](https://www.mathworks.com/help/datafeed/blp.eqs.html), excerpt) | whether as-of screens keep inactive securities |
| Identity | `ID_BB_GLOBAL`, `ID_CUSIP`, `ID_ISIN` | stable key for dead names |
| Total return | `BDH` monthly (or daily) `TOT_RETURN_INDEX_GROSS_DVDS`; `PX_LAST` unadjusted; `PX_VOLUME` | index runs to the last trade; spin-offs |
| Size | `BDH CUR_MKT_CAP`, `EQY_SH_OUT` | history for dead names |
| Fundamentals | `BDH` `SALES_REV_TURN`, `GROSS_PROFIT`, `IS_OPER_INC`, `NET_INCOME`, `BS_TOT_ASSET`, `BS_TOT_LIAB2`, `TOTAL_EQUITY`, `CF_CASH_FROM_OPER`, `BS_SH_OUT`; `FUND_PER=Q`; `FILING_STATUS=OR` (original) | exact override names; that `OR` returns first-filed values; BDH dates are period ends, not knowledge dates |
| Knowledge date | `ANNOUNCEMENT_DT` per fiscal period | filled for small and dead names |
| Delisting | `MARKET_STATUS`, delist date field, `CACS`, `MA` for deal terms | field names; cash or share terms; bankruptcy end value |
| Sector | `GICS_SECTOR_NAME` | whether history is available; else use SIC from the store |

The repo's `quantdesk/providers/bloomberg.py` covers daily and intraday prices only, is untested, and appends "US Equity" to a ticker.
It needs an identifier-based path and fundamentals calls.

**Limits.** 500,000 hits a day (one security-field request is a hit) and an unpublished monthly cap on unique securities
([Columbia guide](https://guides.library.columbia.edu/bloomberg/downloadlimit), opened). A forum figure of about 7,000 securities a month is unconfirmed.
My estimate: all Russell 2000 members since 2000 are several thousand names, so the monthly cap is likely the constraint. S&P 600 is a much smaller first step.

**Manual export without API.** (1) One sheet of `BDS` calls per month end, paste as values, take the union of members. (2) Batch workbooks of about 200
securities, one sheet per field with `BDH`, monthly periodicity. (3) Paste values, save as CSV, one file per field and batch, keep a manifest with the date pulled.
(4) A loader writes the store layout. Spread batches over two or three months. Ask Bloomberg (`HELP HELP`) about limits and about storing data and
handling it with an AI assistant before the first pull.

## 7. Market access from Germany

* **US single stocks: yes in principle.** The PRIIPs Regulation says directly held assets such as corporate shares are not PRIIPs
  ([Regulation (EU) 1286/2014](https://eur-lex.europa.eu/eli/reg/2014/1286/oj/eng), search excerpt), so no key information document is needed.
  US-listed ETFs are PRIIPs and are blocked without one ([IBKR knowledge base](https://ibkb.interactivebrokers.com/node/2993), search excerpt).
  Whether a given broker lists a given small cap was not checked. German tax and US withholding were not assessed.
* **Alpaca live account for a German resident: not confirmed.** Alpaca's page ([non-US accounts](https://alpaca.markets/learn/live-trading-account-non-us),
  opened, updated 11 Mar 2026) says support depends on the country, names Canada as excluded, does not mention Germany, and says to ask support.
  Alpaca announced an EEA passport covering Germany through a Spanish firm ([Business Wire](https://www.businesswire.com/news/home/20260707116782/en/Alpaca-Completes-EEA-Passporting-to-29-Countries-Expanding-Access-to-Regulated-Investment-Services-Across-Europe), excerpt);
  its EU documentation describes accounts through licensed partner firms ([docs](https://docs.alpaca.markets/eu/docs/account-opening), excerpt).
  Ask Alpaca support in writing.

## 8. Cheapest sound route

1. **Free, now:** use the new fundamentals to fix definitions, universe rules and missing-value handling. No returns needed.
2. **For the test:** one year of the Sharadar bundle (USD 499). It covers (a), (b), (c), (e) from 1998; (d) is built from its daily market cap.
   Use the SEC-derived set as the independent second source. Before buying, confirm: delisting reasons and last prices for dead small caps,
   the licence for work with an AI assistant, and how to treat delisting returns (assume and stress them).
3. **Or wait for Bloomberg**, after the terminal checks in section 6.
4. **Not recommended:** a result from DoltHub plus SEC data. At best 2019-2026, unclear origin, faulty splits, no delisting returns.

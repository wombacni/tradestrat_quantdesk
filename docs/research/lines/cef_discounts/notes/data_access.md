# Closed-end fund discounts: data and access

Data analyst, group cef_discounts, 22 December 2026. Data description only. No rule was tested and no return or performance figure was computed.

## Verdict: CONTINUE AFTER BLOOMBERG

A sound test cannot run on the data in the store today. The store now has daily price and NAV for 313 living US closed-end funds, but not one dead fund with both. Free sources do not serve dead funds' NAVs.

The line continues only if the Bloomberg terminal returns NAV histories for dead funds (acceptance check below). If it does not, **STOP**. A cheaper partial route exists (Tiingo, about 30 USD a month, owner must create the account). It appears to hold dead NAVs from 2017 only.

## 1. What the desk had before (read only)

`data/store/ext/muni_cef`:

- 72 price files (71 municipal funds and the ETF MUB), Yahoo, earliest first date January 1998.
- **No NAV at all.** `muni_cef_january` used prices and distributions only, so it says nothing about discounts.
- `dead_probe.csv`: 195 symbols asked at Yahoo. 162 returned nothing, 10 returned 1 to 10 rows, 19 returned more than 250 rows (several are funds still trading or reused tickers).
- `failed_downloads.json`, `failed_second.json`, `failed_sponsor.json` are all empty lists. The refusals are recorded elsewhere: nuveen.com refuses automated access, and stockanalysis.com is on hold.
- `dead_muni_funds()` lists 58 dead municipal funds, mostly from releases read by hand (39 opened, 19 search excerpt).

## 2. Free sources

| Source | What it has | Dead funds | Terms as found | Used |
|---|---|---|---|---|
| Yahoo via yfinance, NAV symbols (`X…X`, e.g. XNUVX) | Daily NAV, mostly from 1998 to 2007 onwards | Almost none. A few stale series after a recent merger | No licence attached; the library imitates a browser (see next-level INDEX) | Yes |
| Yahoo, price tickers | Price, volume, distributions, splits | No (4 of 542 gone entries) | same | Yes |
| Nasdaq Trader symbol files, via the Internet Archive | NAV symbol list with closed-end code, 11 snapshots 2009 to 2022; exchange listings | Yes, by name, from 2009 | Public files; no file-specific terms on the definitions page | Yes |
| Tiingo `supported_tickers.zip` (public file) | Symbol, start and end date | **Yes: NAV symbols that ended 2017 or later** | Data itself needs an account and key; internal use only | List only |
| CEFConnect | Price and NAV history | Not checked | The site blocked the request, including the terms page | No |
| Closed-End Fund Association (cefa.com) | NAV and discounts, supplied by LSEG Lipper | Not checked | Copying, "including by caching", expressly prohibited without consent | No |
| Sponsor sites | BlackRock: releases | No | BlackRock forbids any robot; Nuveen refuses automated access. PIMCO, Eaton Vance, abrdn terms not read | No |
| SEC EDGAR (N-CSR, N-PORT, N-2, N-8F, Form 25) | Exit events and terms; NAV only in periodic reports, not daily | Yes | Requires a user agent with a contact e-mail; refused our agent before | No (owner decision) |
| SEC closed-end fund information file | Registrants 2012 to 2026 | No: active registrations only | Public | No |
| Stooq | Prices | Not checked | robots.txt disallows all agents | No |
| Morningstar | NAV history | Unknown | Terms not read | No |
| Nasdaq Fund Network | Publishes the NAV symbols | Unknown | Direct feed; price and terms not checked | No |

Sources, with how far each was read:

- Nasdaq Trader, "Symbol Directory Definitions", https://www.nasdaqtrader.com/Trader.aspx?id=SymbolDirDefs (page summary).
- BlackRock, "Terms and conditions", https://www.blackrock.com/corporate/compliance/terms-and-conditions (page summary).
- CEFA, "Important Legal Information", https://www.cefa.com/legal-info/ (full text).
- CEF Advisors, "Terms, Data Use and Licensing", https://cefdata.com/legal-page (page summary): no scraping or storing without a licence.
- Tiingo, "Pricing", https://www.tiingo.com/about/pricing (page summary). The terms page returned 404 and was not read.
- SEC, "Closed-End Fund Information", https://www.sec.gov/data-research/sec-markets-data/closed-end-fund-information (page summary).
- SEC, "Accessing EDGAR Data", https://www.sec.gov/os/accessing-edgar-data (search excerpt).

## 3. What was built

- `cef_universe/living.csv`: 313 funds (ticker, NAV symbol, sponsor, asset class, first dates).
- `cef_universe/gone.csv`: 542 entries. 449 have a confirmed exchange listing. Of those, 427 remain after removing possible renames and 11 whose NAV is still current.
- `cef_daily/raw/`: Yahoo CSV files, 418 price and 346 NAV.

Limits of the lists:

- The universe is **not complete**. ICI counts 364 traditional CEFs at end 2025; we have 309 with data then. Some living funds are missed because the NAV symbol does not match the ticker (e.g. TY, RMT, CET), and recent launches are probably under-counted.
- Asset class is a keyword guess from the name (25 living and 68 gone unclassified).
- "First date" is the first date Yahoo serves, not the inception date.
- **Exit type is unknown for 491 of 542 gone entries.** Exit dates come from a hand list (51), Tiingo end dates (209, not name-checked) or only a gap between two list snapshots (282). Exit terms are not available free. 2012 and 2022 peaks partly reflect the spacing of snapshots.

### Coverage checks

| Check (living funds) | Result |
|---|---|
| NAV history of at least 10 / 20 years | 89% / 55% |
| Price history of at least 10 / 20 years | 89% / 66% |
| NAV missing on a price day | mean 0.08%; 2 funds above 5%; longest gap 9 days |
| Weekly-only NAV | none found (CET, which publishes weekly, is missing altogether) |
| Price and NAV overlap | 1.53 million fund-days |

Agreement between sources: **there is no second NAV source.** Only aggregates were compared. ICI Fact Book 2026, chapter 5 (full text of the passage) gives year-end average discounts of 7.0% (equity) and 5.2% (bond) for 2024, and 5.6% and 4.9% for 2025. Our all-fund means are 5.4% and 4.9%. CEFA's front page showed -10.22% on the day read; our year-to-date 2026 mean is -9.3%. Source: ICI, https://icifactbook.org/pdf/2026-factbook-ch5.pdf.

Premium (+) or discount (-) at year end, living funds only, percent:

| Year | Funds | Median | Mean | 10th | 90th |
|---|---|---|---|---|---|
| 2000 | 72 | -9.6 | -9.5 | -17.4 | 0.7 |
| 2005 | 167 | -8.5 | -6.0 | -14.4 | 5.8 |
| 2008 | 205 | -13.4 | -11.1 | -20.4 | 2.2 |
| 2010 | 223 | -3.6 | -2.4 | -11.6 | 4.6 |
| 2015 | 271 | -9.3 | -7.9 | -14.8 | 0.7 |
| 2020 | 289 | -6.3 | -5.0 | -13.8 | 4.8 |
| 2022 | 297 | -8.5 | -6.8 | -14.7 | 3.0 |
| 2025 | 309 | -6.1 | -4.9 | -10.3 | 1.8 |
| 2026 (21 Dec or latest) | 312 | -10.0 | -9.3 | -13.7 | -3.9 |

Data traps found (details in `data/cef_daily.md`): Yahoo restates prices for share splits but often not the NAV (13 cases repaired in memory); one "NAV" series (BANX) just repeats the price; 74 NAV jumps above 25% are unexplained; the row dated 22 December is an unfinished day.

## 4. The survivorship gap

| Year end | Funds, our list (alive then) | Of which gone later | With price and NAV | Share of our list | Outside count | Share of outside count |
|---|---|---|---|---|---|---|
| 2005 | 334 | 133 | 167 | 50% | 633 (ICI) | 26% |
| 2010 | 590 | 351 | 223 | 38% | not obtained | – |
| 2015 | 577 | 297 | 272 | 47% | not obtained | – |
| 2020 | 511 | 211 | 290 | 57% | 483 (ICI, traditional) | 60% |

The 2005 ICI figure (all closed-end funds) is from a search excerpt of the 2008 Fact Book; 2020 is from the 2026 chapter. Our list has no fund that died before September 2009, so its 2005 row is far too small. In 2010 and 2015 it probably includes some non-traded funds and renamed duplicates.

**Direction of the bias in a discount-reversion test**, buying wide discounts:

- Funds that liquidate, open-end or tender at NAV close their discount. They are often the wide-discount funds activists target. Leaving them out **understates** returns.
- Funds whose NAV and distributions erode and that are merged at a discount, or whose discount widens until wind-up, are the losing trades. Leaving them out **overstates** returns.
- A merger "at NAV" (30 of the known types) exchanges NAV for NAV. The holder gets the acquirer's shares at the acquirer's market discount, not cash. The effect can go either way.

The net sign cannot be determined from what we have. The gap is **40 to 75%** of funds in the years that would form the development period. It is not small enough to live with, and no haircut can be justified.

## 5. The Bloomberg route

**Nothing in this section was verified at a terminal.** Mnemonics are from general knowledge; searches found no Bloomberg documentation. Check each with `FLDS` and `DES`.

1. **Universe.** `EQS` or `SRCH`, security type closed-end fund, country US, *include inactive, acquired and delisted*. `FSRC` with fund type closed-end and all statuses, as a cross-check. Export ticker, FIGI, name, inception, status, inactive date, asset class. A paper on CEF IPOs (search excerpt, author not recorded) says Bloomberg gives delisted funds new identifiers, so pull by identifier, not old ticker.
2. **Price.** `BDH`: `PX_LAST` (unadjusted and adjusted), `PX_VOLUME`, `EQY_SH_OUT`.
3. **NAV.** `BDH` `FUND_NET_ASSET_VAL` on the fund, or `PX_LAST` on its NAV ticker (probably the `X…X` symbol). Premium field (e.g. `FUND_NET_ASSET_VAL` against `PX_LAST`, or a premium/discount field found via `FLDS`) only as a cross-check; compute the discount yourself.
4. **Distributions.** `BDS` `DVD_HIST_ALL`: declared, ex and pay dates, amount, type (income, capital gain, return of capital).
5. **Exit.** `CACS` and `DES`: type (liquidation, merger, open-ending, tender), effective date, terms or exchange ratio, acquirer. Expect manual work; SEC N-8F and N-14 filings are the fallback.

**Size of a manual export** (about 900 funds, 25 years): about 5.7 million fund-days; with price, NAV, volume about 17 million values, plus perhaps 150,000 distribution rows. In Excel: about 18 workbooks of 50 funds per field group. Limits are not officially published. University guides (search excerpts, conflicting) cite 500,000 hits a day and 5,000 to 7,000 new identifiers a month. About 1,800 identifiers (price and NAV tickers) would fit; the hit limit could spread the pull over several days to weeks. Check `WAPI <GO>`.

**Acceptance check before any bulk pull (the stop rule):**

1. Draw 30 funds at random from `gone.csv` with exit before 2017, plus 10 from after 2017.
2. Require daily NAV to within 10 trading days of exit for at least 90% of them.
3. Require the inactive-fund screen to return at least 90% of our 427 dead names.
4. Require exit type and date for at least 90% of the sample (terminal or filings).
5. Fail on 2 or 3: **STOP**.

## 6. Paid alternatives

| Vendor | Published price | NAV | Dead funds | Note |
|---|---|---|---|---|
| Tiingo Power | 30 USD/month or 300 USD/year, individual | NAV symbols, listed | NAV symbols from about 2017; dead price tickers earlier | Starter is free for 500 symbols a month. Coverage judged from the symbol list only |
| CEFData (CEF Advisors) | 5,000 to 40,000 USD/year (Form ADV, search excerpt; one passage says 50,000) | Yes | Not checked | History since March 2012 |
| Norgate | prices not read | **No NAV field on the content page** (first 100,000 characters read) | Yes, delisted CEF prices at Platinum level | https://norgatedata.com/data-content-tables.php. Confirms: not sufficient alone |
| Morningstar Direct | not published | Yes | Probably | Quote needed |
| LSEG Workspace / Lipper | not published | Yes | Not checked | Quote needed |
| CRSP | academic licence | No | Yes (prices) | Not a retail route |

**Partial test on Tiingo.** Since 2017, Tiingo lists a NAV symbol for 225 of 236 confirmed dead funds (95%); before 2017, for 0 of 191. With Yahoo this could give a nearly complete panel from 2017. That is about five development years before 2022, which is short, and it is untested: the listed series may be stale after exit (XBSDX ends 2024, its fund in 2021). It would be a feasibility probe, not the confirming test.

## 7. For the pre-registration, if it gets that far

- NAV for day t is published after the close. A 15:50 signal may use NAV through t-1 only.
- Yahoo gives no distribution type and no shares outstanding here. Return-of-capital questions need Bloomberg.
- Do not select funds by anything known only today (asset class guesses, current volume).

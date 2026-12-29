# cross_asset-r02: free data on shares outside the US (scout, 29 December 2026)

No data was loaded, no data interface was called, no return was computed. Marks: **read** (page read), **excerpt** (part of a page or what a
fetch tool returned from it), **summary** (search-result summary only), **memory** (from memory, unchecked). All terms read on 29 December 2026.

## 1. Taiwan

### 1a. TWSE (www.twse.com.tw, openapi.twse.com.tw): CLOSED, except the data.gov.tw route (1d)
- robots.txt (read): `User-agent: *` / `Disallow: /epaper/`, `/FTSE/` / `Allow: /`. robots does not bar anything we would want.
- Terms of use https://www.twse.com.tw/zh/terms/use.html (read): download by automated devices, scripts, spiders or crawlers is forbidden unless in a way TWSE agrees to or with its consent ("非依臺灣證券交易所同意之方式或經臺灣證券交易所同意者，禁止"). Content may not be used or reproduced without written consent, **except** data TWSE has licensed to the government open data platform.
- AI service terms https://www.twse.com.tw/zh/terms/aiuse.html (read), a supplement to the site's terms: among the duties of someone using the exchange's AI services, no automated access to, download of, or database building from the AI service or the company's website data ("本公司之網站資料") without prior written consent. The general clause above is enough on its own.
- Consequence: the dated report pages (daily quotes of all shares, T86, margin by share) are not for programs. I stopped after robots and the two terms pages. openapi.twse.com.tw: no robots.txt (404); nothing else requested there.
- Tables, start years: **not established** (no page opened). Memory: all-share daily quotes by date from 2004, margin by share from 2001, T86 from 2012; unchecked. Prices are unadjusted (memory). Vanished companies are in day files by construction (memory/logic, not checked).
- Three-institution buying by share for the first market is **not** open data: a search summary of data.gov.tw replies says TWSE sells it and publishing it openly would conflict with that (summary; https://data.gov.tw/suggests/137032 exists with the request "OTC has it open, listed does not", reply text not shown).

### 1b. TPEx (tpex.org.tw): CLOSED, except the data.gov.tw route
- robots.txt (read): answers 302 to /errors, so no robots file is served; not followed.
- Terms https://www.tpex.org.tw/zh-tw/gtsm_disclaimer.html (read): same clause as TWSE, clause 5 bars automated download unless agreed ("禁止透過...爬蟲程式"); clause 7 exempts data licensed to data.gov.tw. Nothing else requested.

### 1c. MOPS monthly sales (mops.twse.com.tw, mopsov.twse.com.tw): CLOSED
- mopsov robots.txt (read): `User-Agent: *` / `Disallow: /` (only bingbot gets /mops/web).
- mops robots.txt request (read): a security block page ("FOR SECURITY REASONS, THIS PAGE CAN NOT BE ACCESSED"). A refusal; nothing more requested.
- The by-month archive of all companies' sales is therefore not available to a program. Filing deadline the 10th of the following month: memory, plus a search summary of the legal rule. Start year of the archive: not established (memory: about 2002 by company, 2013 under IFRS tables).

### 1d. data.gov.tw: WITH LIMITS (open licence, but newest snapshot only as far as shown)
- robots.txt (read): `Allow: /`.
- Licence https://data.gov.tw/license (excerpt via fetch tool): Open Government Data License v1.0, 27 July 2015; no limit on purpose, time or place, free, irrevocable, includes reproduction and derived works ("不限目的、時間及地域"); attribution in a set form is required or the licence counts as never granted. No clause on automated access seen.
- Datasets seen (excerpt): 11549 daily trading of listed shares (daily; CSV at www.twse.com.tw/exchangeReport/STOCK_DAY_ALL?response=open_data); 11680 margin balances (daily; .../MI_MARGN?response=open_data&selectType=ALL); 18420 monthly sales of listed companies (mopsfin.twse.com.tw/opendata/t187ap05_L.csv; page says "every 1 year", English page "daily": metadata unreliable); 89748 ex-right/dividend pre-announcement (irregular; .../TWT48U_ALL); 11856 OTC three-institution detail by share (daily, summary); 11633 OTC ex-dividend reference prices (summary). No counterpart of 11633 for the first market was found (summary).
- Whether history: **no page says it offers past dates, and the resource links carry no date parameter.** Index dataset 11755 is described as the newest month only (summary). Treat all of them as newest day or month only (inference, not verified; no resource link was called). Not found: listed-share T86 (sold), any historical file.
- So: collecting forward from today is possible and licensed; a backtest is not. Note that the resource links sit on the hosts of 1a/1c, whose terms allow "agreed ways"; whether fetching the published open-data link is such a way is the lead's or owner's call (my reading: yes for exactly these links). mopsfin.twse.com.tw's robots and terms were not read.
- When known: daily tables after the close of the same day (memory); monthly sales by the 10th; open-data monthly file said to be processed on the 11th at 06:00 (summary). Later corrections: a snapshot feed overwrites; no version history seen.

### Can a foreign private investor buy?
Yes per public statements (summary): Interactive Brokers announced access to the Taiwan Stock Exchange for eligible clients in July 2023 (https://www.businesswire.com/news/home/20230719046816/en), later also TPEx; the TWSE investor guide names foreign individual investors (FIDI) as allowed. Registration steps and limits for a German private client: not established.

**Word for Taiwan overall: CLOSED for history; WITH LIMITS for forward collection via data.gov.tw.**

## 2. China

### 2a. baostock.com: CLOSED for now (site did not answer; terms never read)
- robots.txt: two curl requests (http, https) timed out after 30 s and one fetch-tool request got no data. No terms page read, so nothing else was requested from the site. A timeout is not a refusal; it may work another day or from another network.
- Terms: none found by search (summary).
- https://pypi.org/project/baostock/ (excerpt): "Free china stock market data"; licence classifier BSD (that is the code, not the data); example calls `bs.login()` with no name or password shown; `adjustflag` 3 = unadjusted (default), 2 = forward adjusted.
- Vanished shares: the basic-info call returns listing date, delisting date and status listed/delisted (summary of third-party pages), so delisted codes are at least listed. All-shares-by-date call returns a trading-status flag (summary).
- Memory, unchecked: anonymous login built into the program, history from 1990/1991, suspension (`tradestatus`) and ST marks (`isST`) per day; price limits are **not** marked as a field and must be derived from previous close and the board's limit.
- Point in time: daily values after the close (memory); forward-adjusted prices are rewritten at every dividend, so only unadjusted plus factors are fit for storage.

### 2b. github.com/chenditc/investment_data: OWNER (code is Apache, the prices are resold vendor data)
- GitHub robots.txt (read) bars /raw/ and /tree/ on github.com; only the release page and raw.githubusercontent.com files were fetched.
- LICENSE (read, excerpt): Apache License 2.0.
- Stated origin (README and docs/final_a_stock_eod_price.md, read): merged from Wind ("w") and Caihui ("c") static sets "only available till 2019" used as the base, Tushare for daily updates (with a token lent by a contributor), plus Yahoo, Akshare and Baostock tables. Wind and Caihui are commercial vendors; the repository states no permission from them or from Tushare. An Apache licence on the repository cannot grant rights the author does not have. This is the point for the owner.
- Vanished shares: the README lists filling in delisted companies' data as an aim ("delist company's data") and the exporter checks against Tushare's stock listings (read). That the release holds **all** delisted names is not stated: not verified.
- Release: daily; latest seen 2026-12-28 with 4 assets (excerpt); names are qlib_bin.tar.gz and a manifest (read in README); **size not shown** (asset list did not load); first year not stated (memory: about 2000).
- Prices: adjusted price with factor, volume, turnover, VWAP (read). A table of daily price limits exists (docs/final_a_stock_limit.md is linked; not opened). Suspension marking: not established.
- Point in time: each release is a new whole snapshot; the README describes later repairs and factor restatements, so history does get rewritten (read). Manifests carry source commits, so a dated release can be kept frozen.

### 2c. Which mainland shares a foreigner can buy
- Northbound eligible A-shares rose from 3,258 at end 2025 to 3,503 at end June 2026 (summary of press reports on HKEX figures; search hit list includes https://www.globaltimes.cn/page/202612/1376659.shtml). Official list: https://www.hkex.com.hk/Mutual-Market/Stock-Connect/Eligible-Stocks/View-All-Eligible-Securities (not opened, it shows tables). Stock Connect started November 2014 (memory). Eligibility changes over time: a backtest needs the membership by date.

## 3. Australia

### 3a. ASIC short position reports: CLOSED (403)
- robots.txt (read): www.asic.gov.au serves `User-agent: *` with no rules.
- Terms page https://www.asic.gov.au/copyright: answered **403** to curl. One refusal ends the site, download.asic.gov.au included; no second try. (Before that only the two robots requests went to asic.gov.au, one of them to download.asic.gov.au, which returned a 404 page.)
- From search summaries only: reporting from 1 June 2010, publication since 10 December 2010, total per share four business days after the position day (T+4); daily files with reported short positions, shares on issue and percentage; ASIC says it cannot verify the reports and has issued notices on affected ones. The copyright page is said to grant CC BY 4.0 for listed material such as regulatory guides, other material needing permission: the report files are not named.
- A data.gov.au copy under an open licence: not confirmed by the search.

### 3b. asxhistoricaldata.com: CLOSED (gone)
- https fails on a certificate that does not name the host (not bypassed). http: robots.txt 404; the front page answers 301 to https://www.marketindex.com.au/market-snapshots (read). The free zip collection is no longer served there.
- marketindex.com.au (summary only, not visited): historical downloads need a free account, no bulk download. That is closed for us under the no-account rule.
- A forum or MetaStock blog copy was not looked at. So no free Australian price history with vanished companies was found.

## 4. Europe, price side only

No source was found that gives European daily prices with vanished companies, is clearly licensed for a program to read and store, and was checked to hold history. Five sites:

| Site | robots.txt (read) | Terms | Word |
|---|---|---|---|
| Warsaw, gpw.pl | `User-agent: *` bars only one issuer folder | No general website terms found (home page links only privacy, cookies, cyber-safety; search). Market data is licensed; a search summary of the Market Data Policy says further distribution of delayed data, also from gpw.pl, needs a licence; "automated trading applications" are a separately paid use. The policy PDF was fetched but its text could not be extracted: **not read**. | WITH LIMITS |
| Bucharest, bvb.ro | 404 | Disclaimer bars automated programs for access or parsing (summary; https://iris.bvb.ro/Disclaimer) | CLOSED |
| Vienna, wienerborse.at | **403** | not read | CLOSED |
| Athens, athexgroup.gr | 302 to athens.euronext.com (not followed) | athexgroup.gr terms bar bots and other automated access (summary; https://www.athexgroup.gr/en/policy/terms-of-use); market data under contract | CLOSED |
| Nasdaq Baltic | not requested (nasdaq.com already closed, same house) | | CLOSED |

- Warsaw, what is known (summary and memory, no archive page opened): an official archive on gpw.pl lets one pick a date or an instrument; CSV/XLS; paid archive products exist too. Start 1991 (memory, not confirmed). Vanished companies: a day file by date would hold them by construction (inference, not checked); GPW keeps a list of suspensions and removals (https://www.gpw.pl/suspension-and-removal-archive, not opened). Prices unadjusted (memory). Delistings are few (12 in 2023 per a yearly bulletin, summary). Before any use, someone should read the Market Data Policy text and the archive page's own notice.
- Open government data with share prices: none found (search).
- French short register: **yes**, data.gouv.fr offers the AMF history of published net short positions since 1 November 2012, Licence Ouverte 2.0, updated daily (excerpt, https://www.data.gouv.fr/datasets/historique-des-positions-courtes-nettes-sur-actions-rendues-publiques-depuis-le-1er-novembre-2012; robots bars only search and export pages).

## 5. Size of the effect in published work (only for sources that did not end CLOSED)

### Taiwan, monthly sales and later returns (matters only for forward collection, history is closed)
1. Chen, W.-D. and Yu, C.-T., 2022, "The information value of interim accounting disclosures: evidence from mandatory monthly revenue reports", Review of Quantitative Finance and Accounting 58(1), https://ideas.repec.org/a/kap/rqfnac/v58y2022i1d10.1007_s11156-021-00994-1.html. **Abstract (excerpt).** Revenue surprises predict earnings surprises beyond analysts; prices drift with them until the quarterly earnings come out. No figures, period or size split on the page.
2. Lai, Tsai, Lin and Lin, "Trading on record-breaking monthly revenue announcements", https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5345252 (SSRN and ScienceDirect are closed to us; **search summary only**). Record-high revenue: short-term overreaction at the next open, then buying at the close of the announcement day and holding a month is significantly positive after costs. No figures seen.
3. A study of price, earnings and revenue momentum in Taiwan: a three-way combination "as high as 1.44%" a month (**search summary only**; authors from memory Chen, Chen, Hsin and Lee, 2014; long-short, before costs, period unseen).
- **Effect in large shares after publication: not found. Unknown.** Against: the drift ends once the quarterly figures are out (1); everyone watches the 10th; the best-known form (record revenue) reverses at first (2); no open figure by size.

### China, learned rankings, long only, after costs, large shares
1. Leippold, M., Wang, Q. and Zhou, W., 2022 (accepted 2021), "Machine learning in the Chinese stock market", Journal of Financial Economics 145(2), open copy CC BY https://zibs.zju.edu.cn/_upload/article/files/21/78/16f84f524d7daebc5d2831d43ec9/d107b0a1-790d-4d4d-b87b-e168849235ca.pdf. **Excerpts** of text extracted from the PDF (abstract, portfolio and cost tables). Out of sample January 2012 to June 2020, 103 months, top decile, value weighted, per month:
   - All shares, long only, neural net NN4: 4.50% (Sharpe 1.68) before costs; 3.92% (1.46) at 80 bp; equal weight of all shares 1.56% (0.64). Before costs for the equal weight.
   - Largest 70% of market value (still a few thousand names, not "large"), long only, **before costs**: NN4 2.60% (Sharpe 1.20) against equal weight 1.10% (0.47); OLS on three factors 1.54%. The table header says "average predicted monthly return"; realised returns are presumably meant.
   - Liquidity is the strongest predictor, so the gain leans on the least liquid names. No cost table seen for the large subset.
2. Li, Liu, Liu and Wei, 2024, "Replicating and digesting anomalies in the Chinese A-share market", Management Science 70(8), https://ideas.repec.org/a/inm/ormnsc/v70y2024i8p5066-5090.html (**search summary only**). Of 469 signals, 83% give no significant high-minus-low quintile spread with mainboard breakpoints and value weights (87% after three factors). This is the strongest case against simple signals in large A-shares.
- **Results after publication (from July 2020 on): not found. Unknown.** Against, further (memory, not checked): the February 2024 crash of crowded quant books in small A-shares; stamp duty and price limits; a foreigner buys through Stock Connect only the eligible names, and the list changes; most of the published long-short result cannot be shorted.

## 6. Overview

| Source | Word | Main reason |
|---|---|---|
| TWSE | CLOSED | terms bar automated download |
| TPEx | CLOSED | same clause |
| MOPS | CLOSED | robots `Disallow: /` (mopsov), security block (mops) |
| data.gov.tw | WITH LIMITS | open licence; newest day or month only as far as shown; no listed-share T86 |
| baostock.com | CLOSED for now | site did not answer; terms unread |
| chenditc/investment_data | OWNER | resells Wind, Caihui, Tushare prices under an Apache licence |
| ASIC | CLOSED | 403 |
| asxhistoricaldata.com | CLOSED | gone, redirects elsewhere |
| Warsaw (gpw.pl) | WITH LIMITS | robots open, no site terms found, data policy unread |
| Bucharest, Vienna, Athens, Nasdaq Baltic | CLOSED | terms or 403 |
| French short register (data.gouv.fr) | exists, Licence Ouverte 2.0, history from 2012 | |

**Closed-site list, additions proposed to the lead:** twse.com.tw, tpex.org.tw, mops/mopsov, asic.gov.au, wienerborse.at, bvb.ro, athexgroup.gr, tdr.lib.ntu.edu.tw (robots request rejected; nothing else requested there). baostock.com: not refused, only unreachable.

**How the rules were kept, for the record:** robots.txt came first at every site requested. Where no terms page was found or looked for, one page was still fetched: gpw.pl home page (to find a terms link), the paper PDF at zibs.zju.edu.cn and one abstract at ideas.repec.org (their terms were not read), pypi.org, and github.com / raw.githubusercontent.com (GitHub's terms not reread today). No data file, table or data interface was requested.

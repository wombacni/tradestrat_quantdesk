# momentum-r02, scout B: sectors inside foreign countries (data, funds, published tests)

Read 29 December 2026. No data file downloaded, no returns computed. "Code" = github.com/bkelly-lab/jkp-data, branch main,
read through raw.githubusercontent.com (parts named, not whole files).

## 1. The data (JKP "Global Factor Data", industry returns)

**Classification.** GICS for all countries, Fama-French 49 for the US only (site data page, local copy `ext/jkp/raw/data_page.html`,
22 Dec 2026, read: that section). GICS = first two digits, so sectors, not industry groups (code `aux_functions.py`,
portfolio builder, excerpt). 11 codes.

**Construction** (code `aux_functions.py` `_build_industry_monthly_returns` and `config.py` `PORTFOLIO_SETTINGS`, excerpt):
- One row per country, sector, month: n, equal, value and capped value weight (market equity capped at the NYSE 80th percentile).
  Weights from the month-end before the return month.
- A sector-month needs at least **10 stocks** (`PORTFOLIO_BP_MIN_N = 10`), else no row.
- Main universe only: `obs_main`, `exch_main`, `primary_sec`, `common` all 1 (same file, line 3409 ff.). Micro and nano caps are in.
- Returns: US dollars, **excess of the US T-bill** (`ret_exc`; documentation, variable list, excerpt). Gross. No local-currency industry file.
- Compustat (non-CRSP) monthly returns are clipped to the CRSP 0.1% / 99.9% points of the month.
- Daily industry files are built too (`daily_pf`, `ind_pf` true). Whether the site offers the daily ones for download: not checked.

**Dating of the GICS code.** As of each date, from Compustat's GICS history (`comp.co_hgic`, `comp.g_co_hgic`: start and end date per
code; documentation section 4: "historical data from Compustat"; code `comp_hgics`, excerpt). Not today's code backwards. A firm-month
without a code at that date drops out. Sector definitions therefore change over time: in the US file held locally, sector 60 (real estate)
starts October 2016, the other ten July 1999 (local file, only the columns sector/date read). The 2018 move of media into sector 50 is from memory.

**Since when abroad.** Not stated anywhere read. US file: from July 1999 (local). `CHANGELOG_DATA.md` (04-11-2026, read: that entry) speaks of
GICS codes from August 1999 for all countries. When each country first has 10 stocks in a sector cannot be known without the files.

**Dead companies.** Compustat/CRSP include them; delisting return compounded; where missing, -30% for performance delistings (documentation,
local PDF, variable table and footnote, excerpt; CHANGELOG_DATA 02-09-2026).

**Revisions.** The whole history is rebuilt. CHANGELOG_DATA lists many changes in 2026; one (04-11-2026) restored 658,866 stock-months that had
lost their GICS code and changed `industry_gics` returns (most in USA, Japan, China, Taiwan, Korea, Canada). No vintages are kept on the
site as far as read. Local files are dated 26 November 2026 (provenance.jsonl). Site news: data through December 2025 (April 2026). Lag about 11 months.

**Terms.** Data CC BY-NC 4.0, code MIT (`DATA_LICENSE`, read in full; site footer). `jkpfactors.com/robots.txt`: `User-agent: *`, empty
`Disallow:` (all allowed; read in full). `data.jkpfactors.com/robots.txt`: none, the host answers with its "File not found" page (HTTP 200).
No terms-of-use page is linked from the home or data page (local copies): none read. The data page itself shows Python and R code for reading
files directly by URL (local copy, excerpt). Non-commercial and attribution apply; raw files do not belong in the public repository.

**Country coverage** (`availability.json`, local, 22 Dec 2026): a `gics` industry entry exists for **all 23 developed** named
(gbr deu fra ita esp prt nld bel che aut swe nor dnk fin irl grc aus nzl jpn hkg sgp isr; the list given has 22 codes) and **all 13 emerging**
(kor twn ind bra zaf mex mys tha idn phl pol tur chn). Listed is not the same as full: with a 10-stock floor, small markets
(prt, irl, aut, nzl and others) will have few of the 11 sectors, some months none (judgement, not checked).

## 2. What can be bought in Europe

All fund facts below are **search excerpts** (WebSearch) unless said otherwise; none was checked against a factsheet or KID. Fees change and differ by share class.

**Fund families**
- **iShares STOXX Europe 600 sector (DE)**, distributing, physical. Chemicals and Automobiles launched 8 July 2002; TER 0.46% ([iShares product page](https://www.ishares.com/uk/individual/en/products/251938/ishares-stoxx-europe-600-chemicals-ucits-etf-de-exv7), excerpt; site closed to fetching). That all 19 share the date is from memory.
- **Invesco (ex Source) STOXX Europe 600 Optimised**, accumulating, swap. 18 of 19 supersectors listed on Xetra 27 July 2009 ([Deutsche Börse release](https://www.deutsche-boerse.com/dbg-en/investor-relations/announcements-and-services/press-releases/18-New-Source-Equity-Index-ETFs-Launched-on-Xetra-673014); one fact page gives 7 July 2009 for banks). Fee 0.30%, cut to 0.20% in February 2022 ([etfstrategy](https://www.etfstrategy.com/invesco-reduces-fees-across-18-european-sector-etfs-98547)). Tracks the "Optimised" indices (liquidity-weighted), not the plain supersector indices.
- **Amundi (ex Lyxor) STOXX Europe 600 sector**, synthetic. Technology and basic resources from August 2006; TER 0.30% ([TradingView listing](https://www.tradingview.com/symbols/XETR-LYP6/analysis), excerpt). Heavily pruned in 2024, see below.
- **Xtrackers STOXX Europe 600 sector swap** (2007, e.g. health care 26 June 2007, excerpt). Later switched to MSCI Europe screened indices (from memory, partly seen: the health care page carries the new name). Do not splice without checking.
- **SPDR MSCI Europe sector**, 11 GICS sectors, launched December 2014 (industrials 5 Dec 2014), TER 0.18% ([SSGA page](https://www.ssga.com/it/en_gb/intermediary/etfs/state-street-spdr-msci-europe-communication-services-ucits-etf-stt-fp), excerpt). Predecessor range from 2001: from memory, not confirmed. 35/20 capped indices.

**By supersector** (year of first trading; fee; status). "a" alive or no closure seen, "?" not verified. Years marked m are from memory.

| Supersector | iShares DE (0.46%) | Invesco Optimised (0.20%) | Amundi/Lyxor (0.30%) |
|---|---|---|---|
| Automobiles & parts | 2002, a | 2009, a | merged into consumer discretionary, 21 June 2024 |
| Banks | 2002 m, a | 2009, a | 2006 m, a |
| Basic resources | 2002 m, a | 2009, a | 2006, a (took over an older Lyxor line, Feb 2024) |
| Chemicals | 2002, a | 2009, a | ? |
| Construction & materials | 2002 m, a | 2009 m, a | ? |
| Consumer products (personal & household) | 2002 m, ? | 2009 m, ? | merged into consumer discretionary, June 2024 |
| Energy (oil & gas) | 2002 m, a | 2009, a | 2006 m, a (now "screened": index changed) |
| Financial services | 2002 m, a | 2009, a | ComStage line absorbed by Lyxor 2020; today ? |
| Food & beverage | 2002 m, a | 2009, a | ? |
| Health care | 2002 m, a | 2009 m, a | 2006 m, a |
| Industrial goods & services | 2002 m, a | 2009, a | ? |
| Insurance | 2002 m, a | 2009, a | ? |
| Media | 2002 m, a | 2009, a | liquidated, last NAV 7 March 2024 |
| Real estate | 2007 m, a | ? | merged into an FTSE EPRA Europe real estate fund |
| Retail | 2002 m, a | 2009, a | liquidated, 7 March 2024 |
| Technology | 2002 m, a | 2009, a | 2006, a |
| Telecommunications | 2002 m, a | 2009 m, a | older line merged, 22 March 2024 |
| Travel & leisure | 2002 m, a | 2009, a | merged into consumer discretionary, June 2024 |
| Utilities | 2002 m, a | 2009, a | 2006 m, a |

Merger and liquidation facts: Amundi notices as quoted by search ([EQS liquidation 7 March 2024](https://eqs-news.com/news/uk-regulatory/amundi-asset-management-amundi-etf-important-information-liquidation-on-amundi-etfs-07-03-2024/2004163), [EQS mergers 9 Feb 2024](https://eqs-news.com/news/uk-regulatory/amundi-etf-important-information-mergers-on-amundi-funds-09-02-2024/1997093)), excerpt only; eqs-news.com and etfstream.com block Anthropic agents in robots.txt and were not opened.

**Other dead names** (excerpt, [Investment Week, undated](https://www.investmentweek.co.uk/investment-week/feature/1375648/rapid-closure-etfs-track-sector-indices); the closures look like the early 2000s): nine iShares FTSE Europe sector funds, 13 Merrill Lynch LDRS global sector funds, four UBS Fresco Dow Jones STOXX Europe sector funds, five Unico i-tracker MSCI sector funds. EasyETF (AXA, later BNP) launched a sector range in 2002; its end not found. ComStage sector funds folded into Lyxor in 2020 (one confirmed).

**Spread.** No sector-level figure found. Only: Xetra average ETF spread 3.9 bp (all ETFs, [ETF Facts and Figures 2025](https://www.cashmarket.deutsche-boerse.com/resource/blob/4932298/70ee82844334678ac28f7e292854e05a/data/ETF-Facts-and-Figures-2025_en.pdf), excerpt); sector funds are smaller and likely wider (judgement).

**Price history that may be stored.** No free source with clear permission found.
- **Yahoo:** terms of service §2(d)(ix) forbid collecting data "using any automated means" without prior permission ([OTOS](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html), read first 100,000 of 131,000 characters). The desk's earlier Yahoo fetch (`data/eu_funds.md`: terms not read) does not meet the rule. **For the lead.**
- **Stooq:** robots.txt disallows everything for all agents (read in full). Not usable.
- **STOXX index history:** free access only recent months; full history needs a licence; conditions forbid downloading and saving "Restricted Data" (excerpt of [conditions](https://stoxx.com/legal/stoxx-conditions-of-use/) and help page).
- **Issuer NAV histories** (Invesco, Amundi, DWS, SSGA): terms not read; iShares closed to programs.

## 3. Published tests and the shared part

**Sector strength, Europe or global, data after 2000** (effects as published; all weak as evidence)
1. Clare, Seaton, Smith, Thomas, 2013, "European Equity Investing Through the Financial Crisis". 19 European sector indices, USD total returns, 1988-2011. Long only, top 4 or 8 by past return, monthly. Momentum beat equal weight; **gross**, costs ignored, turnover flagged. Figures not visible. Excerpt: [CXO summary](https://www.cxoadvisory.com/?p=24508), free part.
2. Alexiou, Tyagi, 2020, "Gauging the effectiveness of sector rotation strategies: evidence from the USA and Europe", J. of Asset Management 21, 239-260, [DOI](https://doi.org/10.1057/s41260-020-00161-6). 1999-2019, momentum among other signals; European rotation tended to beat the average benchmark. One excerpt of the working version says only 4 of 16 European momentum combinations had abnormal returns. Cost treatment not seen. Abstract as excerpt only (Cranfield repository forbids Claude agents; not opened).
3. Doeswijk, van Vliet, 2011, "Global tactical sector allocation", J. of Portfolio Management 38(1). 10 global sectors, 1970-2008: 1-month and 12-1 momentum, long top 3 short bottom 3; combined with a seasonal rule 9.9% a year **after** an assumed 0.60% round trip (momentum alone about 7-8%, long-short). Long side alone not visible; only 8 years after 2000. Excerpt: [CXO summary](https://www.cxoadvisory.com/?p=11522), free part.

None of the three isolates the long side after 2000 and after costs. Not found: a published test of STOXX 600 supersector momentum with costs.

**How much of sector movement is shared between countries**
1. Brooks, Del Negro (working paper, 2003/04), "A Latent Factor Model with Global, Country and Industry Shocks for International Stock Returns", [NY Fed copy](https://www.newyorkfed.org/medialibrary/media/research/economists/delnegro/wp0223b.pdf). Read: introduction, section IV-D, Table 6. 21 countries, 1,965 stocks, January 1985 to February 2002, equal weights. Variance of an average **industry portfolio** (one industry across countries): global shock **15.0%**, country shocks **31.9%**, industry shocks **10.7%**, the rest not shared. Average country portfolio: global 11.9%, country 81.2%, industry 0.8%. Average stock: 5.8 / 32.1 / 7.3%. So the part that is "the same sector moving together" beyond the market was about 11% of a cross-country industry portfolio then. It is not the figure for one country's sector portfolio. Sample ends with the technology bubble.
2. Bekaert, Hodrick, Zhang, "International stock return comovements" (authors from memory; NBER w11906, closed site, **excerpt only**): country-industry portfolios, world CAPM explains on average 23% of total variance, 37% with regional market factors added. Sample not seen (ends before 2006).
- Direction since (excerpt, Atlanta Fed WP 2002-17, Brooks and Del Negro): global industry effects rose towards the end of their sample. No measurement after 2010 found.

## Notes on access
imf.org refused robots.txt (403) and openaccess.city.ac.uk showed a bot check (Anubis) on its policies page: both dropped, nothing from them used. Before that only robots.txt of city was read. fraser.stlouisfed.org and link.springer.com failed or returned 503 on robots.txt and were not used. No page text contained instructions to the reader.

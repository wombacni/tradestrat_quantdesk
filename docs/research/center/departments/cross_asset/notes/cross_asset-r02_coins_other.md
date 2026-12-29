# cross_asset-r02: other data (coin archives, football, page views, trials, carbon, TFX, GDELT, Bitfinex)

Scout `cross_asset/scout2`, 29 December 2026. No data file or data interface was called; no return computed.
Claim marks: [read] page opened (curl) ; [fetch] page read through WebFetch (a small model's rendering, wording may be condensed) ;
[summary] search summary only ; [memory].

## 1. Coin exchanges' own file archives

### Gate (gate.com / download.gatedata.org): CLOSED
- https://www.gate.com/robots.txt answered HTTP 403 [read]. One refusal ends the site; the terms live there, so they stay unread.
- download.gatedata.org/robots.txt (404, no such file) was requested in the same command, nothing else after.
- [summary] Gate announcement 21688 (not opened): monthly csv.gz for spot, USDT and BTC futures, with candlesticks, mark prices, funding.
  Only for the record; not usable.

### KuCoin (kucoin.com, historical-data.kucoin.com): CLOSED
- robots.txt [read]: bars only */assets/, */order/, */account/ paths. historical-data host: no robots.txt (404).
- Terms of use https://www.kucoin.com/support/47185419968079, "Last updated: 10/29/2026", read 29 Dec 2026 [fetch]:
  art. 91 bars commercial use of platform content and, without written permission, systematically obtaining content to build
  "collections, compilations, or databases", by tools or by hand. A private store of their files is that. No file page opened.

### Bitget: CLOSED (download page and site for programs)
- robots.txt [read]: no rule on a data download path.
- Terms https://www.bitget.com/support/articles/360014944032-terms-of-use, "Last updated: December 18, 2026" [fetch]:
  11.1(ix) bars "web crawlers, bots, spiders or other automatic devices" to access or copy; 11.1(xii) bars copy, download, store
  of their protected material; 10.1 licence only "non-commercial personal or internal business use".
- The API that is "purposely provided" is another matter and was not read here.

### MEXC: CLOSED
- robots.txt [read]: `Allow: /` for all agents, bars /user/, /orders/.
- User agreement https://www.mexc.com/terms [summary, not opened]: same clause against crawlers, bots and automatic devices
  outside what the service provides; market data feeds need written consent. Not opened further.

### Kraken: CLOSED
- robots.txt (www, support) [read]: bars only /u/, /lp/.
- EEA terms https://www.kraken.com/legal/eea-terms, "Last updated: 16 December 2026" [fetch; first 100,000 of 249,000 characters]:
  11.5 bars "web scraping, web harvesting, or data extraction methods to extract any data from Our Content" and any bot or script
  on it; "Our Content" includes "pricing data" (11.1); other uses need prior permission. The OHLCVT zip files are that content.

### HTX: OWNER
- robots.txt https://www.htx.com/robots.txt [read]: `Allow: /`; bars account and order paths only.
- User agreement https://www.htx.com/support/360000112261, "Last updated on: 13 July 2023", read 29 Dec 2026 [read, searched by
  keyword, not end to end]: no clause on bots, crawlers, scraping or storing found. Clause 11: databases and the rest of the
  "Intellectual Property" are not to be used "for commercial purposes". Whether the desk's use is commercial is the owner's call.
  Germany is not among the restricted jurisdictions of 1.2.
- Notices [read]: https://www.htx.com/support/25034776369944/ (3 June 2026: new download page; spot, USDT-M and coin-M; klines,
  trades, mark price, L2 depth, funding rates of perpetuals; options no longer updated) and
  https://www.htx.com/support/55039723330936/ (old S3 path frozen after 3 Aug 2026, stays downloadable).
- Download page https://www.htx.com/en-us/futures/data/landing_page/ needs JavaScript; nothing readable [read]. The S3 listing was
  not called.
- Unknown: first month, whether delisted contracts stay, sizes, number of contracts. A search summary says the new page serves
  data from 1 Feb 2026 only [summary], which if true makes the old path the history (also unverified).
- What died / knowledge time / corrections: unknown.

**Result for site 1: not three usable exchanges; none without a condition.**

## 2. Football results

### football-data.co.uk: CLOSED
- https://football-data.co.uk/robots.txt [read]: `Disallow: /` for ClaudeBot, Claude-Web, Anthropic-AI among others.
- Terms [summary only, search limited to the domain]: private individuals only, not commercial, not bots/AI; manual or very light
  automated download. No further request. (League matches only, no cups [memory].)

### openfootball (GitHub): USABLE for results and kick-off times; postponements NOT visible
- Repositories https://github.com/openfootball/ champions-league, england, espana, italy, europe, south-america, football.json.
  GitHub robots.txt bars /tree/, /raw/, /commits/; only repository front pages and raw.githubusercontent.com documentation read.
- Licence: CC0 1.0 (LICENSE.md of champions-league and england, [read]); READMEs: public domain.
- Period [read, front pages]: champions-league 2011-12 to 2025-26 (no 2026-27 folder; README names Champions League, Europa
  League, Conference League); england 2000-01 to 2026-27; europe has france, portugal folders and others; south-america has brazil.
- Format [read]: Football.TXT with date and kick-off time in the README examples (England, Champions League); Italy and Spain
  examples show date without time (old examples; current files not opened). football.json's latest season is rebuilt daily from
  the text files; the text files are updated by hand, "for now there's no automatic (daily) update".
- Cups [summary]: England season folders 2018-19 to 2024-25 hold FA Cup and League Cup files; Copa del Rey and Coupe de France
  are mentioned in espana/europe; no Coppa Italia, Copa do Brasil or Taca found. Not verified (folder pages are barred).
- Postponements: the files state a match date; nothing read says the original date is kept. Old states would be in the git
  history, which robots.txt bars on the web pages. So "date known in advance" is NOT given; a cross-check with another source of
  announced fixtures would be needed [inference].
- What died: not applicable (matches). Corrections overwrite.
- Size: small (tens of kB per league and season) [memory].
- Not looked at: engsoccerdata (github.com/jalapic/engsoccerdata, to 2022 [summary]), Wikipedia season pages [memory: cups,
  kick-off times and postponements noted, CC BY-SA].

### Papers on fan tokens and matches
1. Demir, Ersan, Popesko 2022, "Are fan tokens fan tokens?", Finance Research Letters, open postprint
   https://publikace.k.utb.cz/bitstream/handle/10563/1010875/Postprint_1010875.pdf. READ IN FULL (7 pages).
   - 11 football tokens, 22 Apr 2020 (JUV; others later) to 31 Oct 2021, daily closes from CoinMarketCap, 639 match
     observations (526 domestic, 73 Champions League by the paper's footnote). Abnormal return = market model (BTC, CHZ or index),
     estimated on the FULL sample (look-ahead in the coefficients). Draws dropped. No costs.
   - Day-of-result abnormal return (their table 1, BTC benchmark): Champions League loss -3.1% (n=28), CL win +1.1% (n=36),
     domestic win -0.68% (n=320), domestic loss -0.76% (n=99), Europa League insignificant (n=19, 11).
   - In regressions with club effects only the Champions League is different from zero (loss -2.8%, win +1.3%, the latter only
     weakly). R-squared 2 to 4%.
   - Against a trade: few CL cases; domestic wins AND losses both negative, so "sell the match" may be a drift of the whole class
     around match days [inference]; the result is unknown before the match, so the loss effect is not a tradable rule.
2. Ante, Schellinger, Demir 2024, "The impact of football games and sporting performance on intra-day fan token returns",
   J. of Business Economics 94(5), https://ideas.repec.org/a/spr/jbecon/v94y2024i5d10.1007_s11573-023-01187-z.html. ABSTRACT only
   (through WebFetch; publisher is closed to us). 8 tokens, 325 matches: about -0.8% during the match and -0.7% after; losses hit
   harder than wins; volume rises before games, most before Champions League. No cost statement in the abstract.
3. Saggu, Ante, Demir 2024, "Anticipatory gains and event-driven losses in blockchain-based fan tokens: evidence from the FIFA
   World Cup", RIBAF 70, https://arxiv.org/abs/2403.15810. ABSTRACT only (PDF text not extractable). National-team tokens, World
   Cup 2022: rise in the six months before, fall during matches, worse after defeats and in knock-out games; wins raise volume,
   not price. One tournament, in a falling crypto year [memory: FTX, November 2022].
- Also seen [summary only, not opened]: a 2025 study (sciencedirect, closed) with 557 UEFA matches, 17 clubs: unexpected losses
  -2.7 to -5.1% on match day; a 2026 Cogent Social Sciences study with weekly data, 10 clubs: little systematic link.
- Not found: a source showing a tradable PRE-match rise for club matches, or returns after costs. Scharnowski's papers not opened.
  iris.ru.is answered with a bot check (403) on robots.txt: site closed.

## 3. Wikimedia page view dumps: OWNER (contact details in the client name)
- dumps.wikimedia.org has no robots.txt (404) [read]. foundation./wikitech. robots.txt bar /w/, /api/, Special: pages only [read].
- Licence: CC0 for analytics datasets, https://dumps.wikimedia.org/legal.html, 29 Dec 2026 [fetch].
- https://dumps.wikimedia.org/ [fetch]: rate limited, 3 connections per IP; the User-Agent policy is "enforcing ... for dumps
  downloads"; clients that ignore it may be blocked.
- https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy [fetch]: the client name should carry a way
  to contact the operator (mail address, website or wiki account). So a program needs the owner's contact: his decision. None sent.
- Coverage, https://dumps.wikimedia.org/other/pageview_complete/readme.html [fetch]: December 2007 to today; daily files, bzip2,
  each row wiki, title, page id, daily total and 24 hourly counts. Delay, sizes, renames: not stated there.
- https://wikitech.wikimedia.org/wiki/Data_Platform/Data_Lake/Traffic/Pageviews [fetch]: the newer hourly series starts May 2015;
  the bot filter changes over time, so old figures are not strictly comparable.
- Delay about a day; a day of pageview_complete some hundreds of MB compressed, a month several GB to over 10 GB [memory, rough;
  the listing that shows sizes was not opened]. Counted under the title requested, so a renamed page splits and deleted pages stay
  in old files [memory, unverified]. Old files are normally not rewritten [memory].
- Knowledge time: the day after the views (to be confirmed by file dates).

### Papers
1. ElBahrawy, Alessandretti, Baronchelli 2019, "Wikipedia and digital currencies", Frontiers in Blockchain 2:12, CC BY,
   https://www.frontiersin.org/articles/10.3389/fbloc.2019.00012/full. Read through WebFetch (nearly whole page, condensed).
   - July 2015 to January 2019; 38 coins with pages, trading on 17. Rule: views up from yesterday, short from t+1 to t+2, else long.
   - Daily figure as reported 0.62 +- 0.42 (price baseline 0.16 +- 0.36), Sharpe 0.066 (baseline -0.022); units unclear.
   - Against: no fees; only 8 of 17 coins positive; Granger causality for 5 of 17; lost to buy-and-hold from early 2017 and, in the
     authors' words, "becomes generally unsuccessful" after January 2018. Only coins with a page and on two venues: survivors.
2. Pyun 2024, "The Wikipedia effect", Economics Letters 241, https://ideas.repec.org/a/eee/ecolet/v241y2024ics0165176524003203.html.
   ABSTRACT only (publisher closed). US firms: long-short on changes in page views has significant alpha; no size, period or cost
   in what was readable.
- Also seen [summary]: Moat et al. 2013, Scientific Reports, Dow 30, Dec 2007 to Apr 2012, "profits of up to 141%" without costs
  or out-of-sample test. No replication failure found (one search).

## 4. ClinicalTrials.gov: OWNER (history is not offered to programs; the public interface sits under a robots ban)
- https://clinicaltrials.gov/robots.txt [read]: `Disallow: /api/` for all agents, `Allow: /api/int/` and /api/seo/ (the comment:
  for the site's own single-page app), Crawl-delay 1. So the documented public API (/api/v2/) is formally barred to crawlers;
  whether a documented API client falls under that is for the owner. No interface was called.
- Terms https://clinicaltrials.gov/about-site/terms-conditions: the page needs JavaScript, NOT read. [summary of it]: apply to all
  data however obtained; downloading accepts them; name the source, show the date NLM processed the data, keep it current,
  say what was changed; no claim of ownership; some records carry third-party copyright.
- History: the public API gives only the newest version (Carlisle's R package cthist, PLOS ONE 2022, read through WebFetch,
  https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0270909): it gets old versions by scraping the web record
  history, each version tied to a "Submitted Date". The site keeps every version (Record History tab) [summary]. The new site
  loads it through the internal /api/int/ path [memory]: undocumented, not an interface offered to us.
- Knowledge time: submission date and public posting date differ (quality review can take cycles); older post dates are said to be
  estimates [summary, third party]. The newest record alone overwrites status and dates: useless for point in time except for
  dates it keeps (first posted, last update posted).
- AACT (aact.ctti-clinicaltrials.org, empty robots.txt [read]): [summary] account needed to download snapshots: OWNER. The same
  summary says it lists monthly first-of-month snapshots from 2017: that would be the honest history (monthly resolution).
  Its terms were not read; the downloads page was not opened.
- What died: withdrawn and terminated trials stay as records [memory].
- pmc.ncbi.nlm.nih.gov answered with a reCAPTCHA: that site closed.
- Counts: status changes a year by listed sponsors: NOT FOUND. Scale from a paper [summary]: Singh et al. 2022, PLOS ONE,
  13,807 trial outcomes, 379 listed US firms, 2000-2020.

## 5. EU carbon auctions, EEX: OWNER (single personal non-commercial copy)
- https://www.eex.com/robots.txt [read]: no Disallow at all.
- https://www.eex.com/en/disclaimer, read 29 Dec 2026 [read]: databases on the site are protected; nothing may be copied or
  transferred without written approval, except "a single copy for exclusive personal, non-commercial use" on a personal computer;
  "Any commercial use" needs written approval. Nothing on robots or programs.
  [summary, Market Data Hub page, not opened]: systematic republication of substantial data needs permission; paid DataSource terms
  govern licensed feeds.
- Page [read]: https://www.eex.com/en/market-data/market-data-hub/environmentals/eex-eua-primary-auction-spot-download lists
  "History ... Primary Market Auction Report 2012 - 2025" (zip, 766 KB, published 7 Jan 2026) and the 2026 xlsx on
  public.eex-group.com (that host's robots and terms NOT read). No file was loaded.
- Columns expected (price, cover ratio, volume, bidders) [memory; files not opened]. What died: not applicable (cancelled auctions
  should appear [memory]). Past years are fixed files; whether they are ever corrected: unknown.
- Time: bidding 09:00 to 11:00 CET for the EU auction [summary of the May 2026 calendar]; result within minutes of the close
  [memory]. About 200 to 230 auctions a year (Mon, Tue, Thu EU; Fri Germany; every other Wed Poland) [memory, not counted].

### Paper on moves around auctions
- No open paper on a fall before and recovery after was found (two searches, one more for underpricing).
- [summary only] Otsubo (Kobe/Manchester), conference abstract on 5-minute futures 2022-2025: auction surprises and bidding
  strength add to price discovery; the host (confit-sfs.atlas.jp) answered 403 on robots.txt: closed, not read.
- [summary only] DG CLIMA participation report (January 2023): auction prices "at times" 20 to 50 bp below the secondary market.
  [summary only] German auctioning report July 2025: gaps -0.11% and +0.03%.
- A German evaluation report (ecologic 2014) was opened but its text could not be extracted: not read.

## 6. Tokyo Financial Exchange, Click 365: CLOSED (no copying without consent; long/short history not found)
- robots.txt: https://www.tfx.co.jp/robots.txt `Allow:/`; https://www.click365.jp/robots.txt bars only image folders [read].
- Terms, read 29 Dec 2026 [read]: https://www.tfx.co.jp/en/disclaimer/ : the site may not be reproduced or used for unauthorized
  purposes, in whole or part, without consent. https://www.click365.jp/disclaimer/ (Japanese): no part may be reused or copied
  without permission. A private store is a copy. Only the exchange's written consent would change this (owner).
- Long and short of customers: https://www.click365.jp/en/service/service05.html [read] offers one xls (weekly_sellbuy.xls, not
  loaded), "last Tuesday's snapshot", updated each Tuesday about 10:00 JST; daily figures are referred to paid vendors. No archive
  of earlier weeks is linked.
- https://www.tfx.co.jp/en/historical/fx/ [read]: daily price, volume, total open interest (no long/short split) by pair from
  July 2005 to the previous day; delisted pairs (CNY, KRW, INR against JPY) stay selectable. About 30 yen and cross pairs.
- Knowledge time: daily report next business morning; the snapshot one week late.

## 7. GDELT: WITH LIMITS (free for any use; large; terms seen only as summary)
- blog.gdeltproject.org/robots.txt bars /wp-admin/ only [read]; www.gdeltproject.org redirects (307) robots.txt, about.html and
  data.html to https://blog.gdeltproject.org/data-tools/, which carried no terms [read/fetch].
- Terms [summary of gdeltproject.org/about.html]: unlimited and unrestricted use, commercial too, redistribution with citation
  and link. To be read again when the page answers.
- [summary] GKG 1.0 daily files from 1 April 2013; GKG 2.0 (organizations and tone, V2Tone) from February 2015, every 15 minutes;
  2015 alone over 2.5 TB (that figure is for the whole GKG, unpacked or not unstated).
- Smallest table with companies and tone: the daily GKG 1.0 file; size a day some tens of MB zipped or more [memory, unsure].
  Organization names are machine-extracted strings, no ticker [memory].
- Knowledge time: publication of the 15-minute or daily file; early files are not revised [memory]. data.gdeltproject.org not touched.

## 8. Bitfinex funding data: OWNER (terms could not be read; no data call until they are)
- robots.txt [read]: www.bitfinex.com bars account and book pages (incl. /funding-book); docs.bitfinex.com bars edit/login paths.
- Terms: https://www.bitfinex.com/legal/general/api-terms/, /legal/general/market-data/, /legal/exchange/terms/ answer 200 but the
  text loads by script: NOT read. [summary] The exchange and derivative terms take in the API terms and Market Data Terms by
  reference; a copy of the Bitfinex Terminal terms says market data are licensed "solely for your internal purposes".
- Docs [fetch]: https://docs.bitfinex.com/docs/requirements-and-limitations (10 to 90 REST requests a minute, public access
  without account); https://docs.bitfinex.com/reference/rest-public-funding-stats (timestamp, FRR, average period, amount
  provided and used; 250 rows a request; first date not stated). Rates and volume candles of fUSD since 2013/2016 [memory].
- Germany and lending: NOT ANSWERED. [summary] no list found that names Germany; whether the exchange may serve EU residents after
  MiCA's transition (1 July 2026) is open.

## Closed during this round (no further request)
gate.com (403 on robots.txt), iris.ru.is (Cloudflare check, 403), confit-sfs.atlas.jp (403), pmc.ncbi.nlm.nih.gov (reCAPTCHA),
football-data.co.uk (robots bars Claude agents), kucoin.com, bitget.com, mexc.com, kraken.com (terms bar programs).
Also: I fetched download.gatedata.org/robots.txt in the same command as gate.com's (before seeing the 403).
No instructions addressed to a reader were met on any page. No data file or data interface was called; files of articles
(PDFs) opened by WebFetch were saved by the tool in its own result folder.

## In one line each
| Source | Word |
|---|---|
| Gate, KuCoin, Bitget, MEXC, Kraken archives | CLOSED |
| HTX archive | OWNER (commercial-use clause; depth of history unknown) |
| openfootball | USABLE (no record of postponements) |
| football-data.co.uk | CLOSED |
| Wikimedia page views | OWNER (contact in the client name) |
| ClinicalTrials.gov / AACT | OWNER (history not offered to programs; AACT account) |
| EEX auctions | OWNER (single personal non-commercial copy) |
| Tokyo Financial Exchange | CLOSED (no copying without consent; no long/short history found) |
| GDELT | WITH LIMITS (size; terms seen as summary) |
| Bitfinex funding | OWNER (terms unread) |

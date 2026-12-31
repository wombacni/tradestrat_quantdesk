# momentum-r11: which foreign exchange publishes its own daily files of all shares, free and open to a program?

Scout note. Read date for every page: 1 January 2027. No data file was downloaded, no return computed.

## Table

| market | files | program allowed? | storing allowed? | years | vanished shares inside | corporate actions from the exchange | cost a round trip | verdict / what killed it |
|---|---|---|---|---|---|---|---|---|
| Warsaw GPW | XLS per day, plain GET | no bar found (robots, website notice) | no clause found; redistribution needs licence | 1995 answers (HEAD only) | by logic of day file, unchecked | sold (5,000 PLN/yr) | ~0.6-0.8% fees from memory, spread unknown | **survives** |
| Brazil B3 | COTAHIST zip per year | **no**, AI tools named | personal use, but no automated collection | since 1986 | not examined | not examined | not examined | clause on the files page |
| India NSE | bhavcopy | **no** | no, without permission | not examined | not examined | not examined | not examined | terms |
| India BSE | bhavcopy | **no** | no, without permission | not examined | not examined | not examined | not examined | website policy |
| Tel Aviv | market.tase pages | **no** for datasets | no dataset | not examined | behind registration | not examined | not examined | terms and ai.txt |
| Istanbul | - | refused | - | - | - | - | - | 403 on robots.txt |
| Euronext/Oslo | - | **no** databases | one copy, personal | not examined | not examined | not examined | not examined | terms |
| Nasdaq Nordic | - | refused | - | - | - | - | - | connection broken |
| Johannesburg | - | **no** (robots) | - | - | - | - | - | robots.txt bars Claude |
| Bangkok, Jakarta | - | refused | - | - | - | - | - | 403 |
| Santiago, Mexico | - | unknown | unknown | - | - | - | - | terms not readable |

## New closed sites

- `b3.com.br` and `bvmf.bmfbovespa.com.br` (terms bar automated collection, AI tools named, any purpose)
- `nseindia.com`, `nseindia.in`, `nsearchives.nseindia.com` (terms bar automated data collection)
- `bseindia.com` with its subdomains (website policy bars automated data collection and aggregating)
- `tase.co.il` with `market.` and `maya.` (terms and ai.txt bar automated collection and datasets)
- `borsaistanbul.com` (403 on robots.txt)
- `euronext.com`, `live.euronext.com`, `oslobors.no`, `borsaitaliana.it` (terms bar systematic retrieval to make databases)
- `nasdaq.com`, `nasdaqomxnordic.com` (connection broken on robots.txt)
- `jse.co.za` (robots.txt bars Claude agents by name)
- `set.or.th`, `idx.co.id` (403 on robots.txt)

All read 1 January 2027.

## 1. Brazil, B3 (COTAHIST) -- KILLED: the page of the files bars automated collection

**The files** (page, read in full): https://www.b3.com.br/pt_br/market-data-e-indices/servicos-de-dados/market-data/historico/mercado-a-vista/cotacoes-historicas/

> "Os dados e informações disponibilizados nesta página são de propriedade exclusiva da B3 e destinam-se estritamente à consulta informativa, conforme Termos e Condições de Uso. Para manutenção da segurança do site e integridade dos dados e informações disponibilizados, é expressamente vedada a coleta automatizada, inclusive por meio de ferramentas de inteligência artificial, para quaisquer finalidades, comerciais ou não, próprias ou de terceiros."

Translation: the data on this page are B3's exclusive property and are strictly for information consultation, under the Terms of Use. To keep the site secure and the data intact, **automated collection is expressly forbidden, including by artificial-intelligence tools, for any purpose, commercial or not, one's own or a third party's.**

This clause stands on the page of the historical files themselves, so it covers them. It settles the question. A person may fetch by hand; no program and no AI agent may.

**What the same page says about the files** (read in full): all traded securities since 1986; no adjustment for inflation or distributions; fields: name, company code, share code, ISIN, market type (spot, forward, options), kind (ON/PN), previous, open, low, average, high and close price, number of trades, volume, "among others"; zip with fixed-width txt; a layout PDF (not opened).

**Terms of use** (read in full): https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso/
- Personal use: "Os visitantes deste website podem utilizar os dados disponíveis nessas páginas para uso exclusivamente pessoal" (visitors may use the data on these pages for exclusively personal use).
- Storing or copying: no clause on storing for oneself found. "Não é permitida a reprodução, modificação, transmissão, comercialização, locação, publicação, distribuição ou quaisquer outras formas de utilização para fins comerciais de parte ou totalidade do conteúdo deste website" (reproduction ... or any other use for commercial purposes of part or all of the content is not allowed) without written permission.
- Commercial: "É vedada a utilização dos dados contidos neste website para fins comerciais salvo mediante autorização prévia e por escrito da B3." (use of the data for commercial purposes is forbidden without prior written permission).
- Redistribution of the market-data feed: "É vedada a distribuição, redistribuição, ... reformatação, publicação ... e de avaliação ou fornecimento de bases de dados e produtos a terceiros" (forbidden without prior consent).
- Use of market data: without a contract, not to be used "para fins de elaboração, criação, cálculo ou geração de qualquer modalidade de índice, bem como de instrumentos financeiros, valores mobiliários" (to build any index, financial instrument or security). No clause on research, databases for oneself or trading models found in this page.
- Programs: no clause in this page; the bar is on the quotations page.

**robots.txt** (curl, generic name): `www.b3.com.br` answers 200 with the single line `User-agent: *` (nothing disallowed). `bvmf.bmfbovespa.com.br` answers 404. So robots.txt would have allowed it; the page text does not.

**Requests made before the clause was read:** two robots.txt, the terms page, the quotations page, and one more page `.../historico/mercado-a-vista/series-historicas/` sent in the same batch (not read). Nothing since.

**Points 5-9 for Brazil: not examined** (market killed at point 3). Search summary only, not opened: third-party packages (rb3 and others) fetch these files by program; that does not lift the clause.

## 2. India, NSE (bhavcopy) -- KILLED: terms bar automated collection

Terms of Use (read: the relevant section in full), https://www.nseindia.com/static/nse-terms-of-use (served as www.nseindia.in). They cover "the Website / Mobile Application" and all content and data on it, so the historical files too.

- Programs: "User is prohibited to conduct any systematic or automated data collection activities (including scraping, data mining, data extraction and data harvesting) on or in relation to our Website / Mobile Application."
- Storing: "User agrees that any information or content or data on the Website / Mobile Application shall not be copied, modified, ... reproduced, ... stored (either in hardcopy or in an electronic retrieval system), ... distributed in any form, without prior written permission of NSE." (excerpt of a long list) Followed by: "Unless the information or Content is available for download, not to aggregate, copy or duplicate in any manner any of the content or information which is available on Website / Mobile Application." A hand download of an offered file may be allowed; a program is not.
- Use: the data may not be used "for any gaming, virtual trading or simulation activities under any circumstances whatsoever". A backtest or paper book can be read as simulation.
- Private/non-commercial use: no clause allowing it found in this page.
- robots.txt: www.nseindia.com redirects to www.nseindia.in/robots.txt: `User-agent: *` / `Allow: /` / `Disallow: /market-data-test`. nsearchives.nseindia.com/robots.txt answers with an HTML error page. robots would allow; the terms do not.
- Points 4-9 not examined.

## 3. India, BSE (bhavcopy) -- KILLED: policy bars automated collection

Website policy (read: the relevant clauses in full), https://beta.bseindia.com/static/about/website_policy.html (BSE's own host; the same pages on www.bseindia.com are a script shell that gave no text to curl). It covers "BSE Website"; the search summary says the production terms carry the same sentence.

- Programs: "You should not conduct any systematic or automated data collection activities (including scraping, data mining, data extraction and data harvesting) on or in relation to our website without our express written consent."
- Use: "The Site may be used only for lawful and permitted purposes by the Users for non-commercial purposes only." Among prohibited uses: "Aggregate, copy or duplicate in any manner any of the content or information available from the Site".
- Storing (copyright policy): "no portion of the information on this website may be reproduced on or transmitted to or stored in any other website or in other form of electronic retrieval system ... without due permission from BSE Ltd. Users may view, print copies in hard copy and download the information for personal, non-commercial or educational purpose".
- robots.txt: www.bseindia.com/robots.txt answers 200 with the site's app page (no rules); beta.bseindia.com/robots.txt 404.
- Points 4-9 not examined.

## 4. Poland, Warsaw (GPW price archive) -- SURVIVES, with open points

**Files.** https://www.gpw.pl/price-archive (read in full): "Archived prices. Use GPW historical data." A plain GET form (category, instrument, date), no captcha, no session, no accept button. One XLS per day and category: `https://www.gpw.pl/price-archive?fetch=1&type=10&instrument=&date=DD-MM-YYYY` (10 = equities; other types: preemptive rights, rights to shares, ETF and others). HEAD requests only (no file loaded): 200, `Content-Disposition: attachment;filename="_1995-01-03_akcje.xls"`, same for 2005, 2015, 2026. A date before the exchange existed (01-01-1985) gives 200 with an HTML page and no attachment, so the attachment for 1995 points to real data. No content-length, so size and content are **unchecked**.

**robots.txt** (curl): `User-agent: *` / `Disallow: /pub/NEWCONNECT/DI/EUROSNACK`. Nothing else; no AI program named.

**Website terms.** https://www.gpw.pl/disclaimer and the Polish https://www.gpw.pl/zastrzezenia-prawne (read): only a liability notice: information may be wrong, no liability, not a recommendation. Footer "2017 (c) Warsaw Stock Exchange" (seen on the archive page).
- Programs/robots/scraping: no clause found on either page.
- Storing/copying, private use, research use, databases, models: no clause found on either page.
- No "terms of use" page was found among the site's footer links (disclaimer, privacy, cookies, regulations). That is absence of a clause, not permission: Polish copyright and the EU database right apply (from memory).

**Market Data Policy**, effective 1 October 2026 (read in full), https://www.gpw.pl/pub/GPW/files/PDF/dane_rynkowe/WSE_Market_Data_Policy.pdf . It defines Market Data as the MiFIR pre- and post-trade transparency data, so it is not clearly about the archive.
- "Delayed Data is also made available via the WSE (GPW) website at www.gpw.pl." / "Market Data is provided free of charge in the case of Delayed Data"
- "Further distribution of Delayed Data, including data sourced from the WSE (GPW) website, requires the conclusion of a License Agreement."
- Fee categories for "Non-Displayed Data" (machine use) are set out for Clients = persons who signed a License Agreement. The License Agreement itself was **not read**.

**Rules for information services**, from 1 January 2025 (read in full), https://www.gpw.pl/pub/GPW/files/PDF/cennik/Regulations_information_services_2025.pdf . They govern **ordered, paid** products, not the free archive: "The Service User may only use the Information Products for its own purposes and is not authorised to copy the Information Products or further distribute them in electronic form without the prior written consent of GPW".

**Years.** Exchange opened April 1991 (search summary); the URL answers for 1995.

**Fields.** Not verified (would need a file). From memory: date, name, ISIN, currency, open, high, low, close, change %, volume, number of trades, turnover; no best bid/offer.

**Vanished shares.** Logic "file of that day's session": a share delisted later should stand in the older days. Not confirmed by any sentence of GPW and not checked in a file.

**Corporate actions.** GPW **sells** them: price list 2026 (read in full), https://www.gpw.pl/pub/GPW/files/PDF/cennik/price_list_2026.pdf : "Corporate actions" 5,000 PLN a year net, historical years at 80% off each; "Daily quotations (WSE data)" 3,600 PLN, "Reference data" 8,600 PLN. No free list of splits and dividends from GPW was found (one search). Whether the free file marks ex-days or gives an adjusted previous close: unknown. This is the weak point for a long history.

**Bill of a trade.** No stamp/transaction tax for trades through a broker (from memory, PCC exemption; not found in search). Exchange and settlement fees are inside the broker's commission, commonly about 0.3-0.4% a side at Polish brokers, more for foreigners' routes (from memory, unchecked). Tax: dividends 19% withholding, lower by treaty; gains on listed shares usually taxed where the investor lives under treaties (search summary, PwC/Deloitte, https://taxsummaries.pwc.com/poland ). Spreads by size: no figure found; a 2017 paper notes best bid/ask is not free for GPW (search summary, https://www.dbc.wroc.pl//Content/110198/orad_27_2017_4_111_127.pdf ).

**Breadth.** Press release 23 March 2026 (read in full), https://www.gpw.pl/pub/GPW/files/PDF/raporty/R2025/Q4/Press_release_GPW_2025.pdf : Main Market equity turnover 2025 PLN 470.3 bn, PLN 1.89 bn a day. About 400 companies on the Main Market, 408 in June 2025 (search summary of GPW figures); NewConnect is extra. Concentration: no figure found (WIG20 = 20 largest).

**Access from abroad.** Possible through brokers with GPW access (from memory); no condition.

**Verdict.** The only market so far where neither robots.txt nor a website clause bars a program. Weak points: no written permission either; storing not addressed; splits/dividends sold, not free; about 250 requests a year of history (one a day), 5,000 for 20 years; fields and dead names unchecked.

## 5. Israel, Tel Aviv (TASE) -- KILLED: no dataset without written permission

- robots.txt: www.tase.co.il `User-Agent: *` / `Allow: /`; market.tase.co.il `User-agent: *` / `Allow: /`, headed "Open access for crawling, indexing, and AI retrieval". The terms are narrower.
- Terms of Use (read: clauses in full), https://www.tase.co.il/en/content/about/terms_of_service : "it is strictly prohibited to perform any automated activity on the Website, including the use of artificial intelligence tools, bots, or similar technologies, in relation to the Services, without obtaining the prior written approval of the TASE" (exception: query-based retrieval and quotation on www.tase.co.il). "Unless expressly permitted by TASE, it is forbidden to carry out actions such as training, scraping, mining, harvesting, extensive data extraction, or any other technological activity whose purpose or result is the collection, processing, copying, or exploitation of data for any purpose". "intended solely for non-commercial purposes"; "intended solely for personal use".
- https://market.tase.co.il/ai.txt (read in part, the permissions and restrictions in full): allows retrieval to answer one query; prohibits "Dataset creation: Collecting/structuring TASE content at scale for reuse beyond individual user queries" and "Bulk scraping". This is exactly our purpose.
- Delisted securities history is for registered users only (llms.txt).

## 6. Istanbul (Borsa Istanbul) -- KILLED: refused

`https://www.borsaistanbul.com/robots.txt` answered **403** with the body "Forbidden". Nothing else requested.

## 7a. Oslo and the other Euronext markets -- KILLED: terms bar building a database

- Terms of Use, updated 29 April 2021 (read: the clauses in full), https://www.euronext.com/en/terms-use . They cover euronext.com, live.euronext.com, oslobors.no, borsaitaliana.it and others by name.
- "unless Euronext ... give you prior written permission, you will not sell, license, rent, modify, print, copy, reproduce, download, upload, transmit, ... compile or create derivative works from any Content or materials (including, without limitation, through framing or systematic retrieval to create collections, compilations, databases or directories)"
- "You may print or download a single, unaltered, permanent copy ... of any Content for your personal, non-commercial use only"
- robots.txt live.euronext.com: `User-agent: *` bars admin, search and script paths only; ClaudeBot and other AI names are barred from `/product/` and `/products/equities/company-news/`. www.euronext.com: no bar for `*` seen.

## 7b. Nasdaq Nordic -- KILLED: no answer to a program

`www.nasdaqomxnordic.com/robots.txt` answers 301; `https://www.nasdaq.com/robots.txt` broke the connection (curl 92, HTTP/2 INTERNAL_ERROR). Taken as a refusal; not tried another way. (`listingcenter.nasdaq.com` is already closed.)

## 8. Johannesburg (JSE) -- KILLED: robots.txt bars AI agents

https://www.jse.co.za/robots.txt : `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /`, but then under "Training crawlers", "AI Search crawlers" and "AI Agents": `ClaudeBot`, `anthropic-ai`, `Claude-Web`, `Claude-SearchBot`, `Claude-User` each `Disallow: /`. We are an AI agent; nothing else requested.

## Replacements (for Istanbul and Johannesburg)

- **Bangkok (SET):** `www.set.or.th/robots.txt` **403**. Closed.
- **Jakarta (IDX):** `www.idx.co.id/robots.txt` **403**, Cloudflare "Attention Required!". Closed.
- **Santiago:** robots.txt and /terminos_condiciones return the same script shell; terms **not readable**, so not cleared. Unresolved, not closed.
- **Mexico (BMV):** robots.txt and /es/aviso-legal redirect to "Sitio Grupo BMV no disponible" (1 January). Terms **not read**. Search summary only: the legal notice forbids reproducing the content, with or without profit, without written permission (https://www.bmv.com.mx/es/aviso-legal). Unpromising; not closed.

## Not found

No clause, no figure or no page for: GPW terms of use proper; GPW columns and file size; a free GPW list of splits and dividends; spreads by size in Poland; Polish broker fees from a source; top-company share of GPW turnover.

## Page instructions

TASE's ai.txt and llms.txt address AI systems (route queries to certain domains, cite in a set form, do not estimate figures). Treated as material; only its bars were taken as facts.

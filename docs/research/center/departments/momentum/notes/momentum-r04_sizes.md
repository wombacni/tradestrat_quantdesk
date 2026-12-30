# momentum-r04, scout 2: how big were the single-stock leveraged funds, day by day?

30 December 2026. No returns or prices computed or stored. "Read" = what was opened. **Answer: no usable free daily history of the single-stock funds was found. Month-end net assets can be rebuilt from data already in the store.**

## 1. Sites (all read 30 Dec 2026, generic client name)

| Site | robots.txt | Terms (sentence that matters) | Daily size file | Verdict |
|---|---|---|---|---|
| sec.gov | HTTP 403 on robots.txt itself ("Automated access ... must comply" with its privacy and security policy) | not opened | N-PORT, N-CEN, prospectuses: not opened | refused, site ended. Use the local mirror (section 2) |
| direxion.com (TSLL, NVDU) | allows all; bans `ia_archiver` and `archive.org_bot` | not reached: home page HTTP 403 | not seen | refused, ended. No archive copies either |
| graniteshares.com (NVDL, CONL, TSLR) | allows all but `/umbraco`, also ClaudeBot | "The use of automated tools or systems to collect data from the Website is strictly prohibited." | not looked for | banned, ended |
| rexshares.com (T-Rex) | allows all; crawl delay 10 | may not "Use any robot, spider ... to search, monitor or copy this Website ... without REX's permission" | not looked for | banned, ended |
| tradretfs.com (AXS, Tradr) | allows all but previews | "Systematic retrieval ... to create or compile ... a ... database ... (whether through robots ...) ... is strictly prohibited." | not looked for | banned, ended |
| defianceetfs.com (MSTX) | allows all; a malformed line bans `/wp-content/uploads/funddocs/` | no terms of use found (privacy policy only; /terms-* are 404) | fund page shows **today's** net assets, NAV, shares only; no history seen (one page, MSTX) | nothing for the past |
| proshares.com | bans `/funds/`, `/api/`, `/product-data/`, `/media/`, documents, prospectuses; `/resources/` open | no clause on programs found; "No permission is granted to sell, copy, publish, reproduce ... any of the contents ... without ... written permission"; content "for information, education and non-commercial purposes" | `/resources/data-downloads` links `https://accounts.profunds.com/etfdata/historical_nav.csv` (host has no robots.txt, 404). **Not opened.** | open to programs, copying clause: owner or head decides. Single-stock funds only from Aug 2025, so useless for them in 2022-24 |
| leverageshares.com | `/en/`, `/us/` allow all | no US terms found (`/us/terms-of-use/` lands on the home page). Global `/en/terms-of-use/`: may "download extracts of any page(s) ... for your personal reference"; English law | not looked for; US single-stock funds began about end of 2024 (from memory) | irrelevant for 2022-24 |
| nasdaq.com | robots.txt did not answer (timeout) | not read | - | not used |
| nasdaqtrader.com, nyse.com, cboe.com, finra.org | nyse bans only `/cgi-bin/`, `/partial/`; cboe `/book/`, volume reports; nasdaqtrader returns an error page | not read | no free ETF shares-outstanding history found (one search, excerpts; not exhaustive) | none found |
| web.archive.org | robots.txt did not answer | not read | - | not used; would also be a second way into banned sites |

Seen in search results only, not opened: an AWS Marketplace listing "ETF Daily Fund Flows - US Listed, 2017 to present" (needs an AWS account: out).

**Not tried, worth one look by the data engineer (from memory, doubtful):** Yahoo (allowed to the desk by the owner) has a shares-outstanding series via `yfinance` `get_shares_full`; for ETFs it is often empty or patchy and not point in time. Test one ticker (TSLL) for row count and first date only.

## 2. N-PORT: already in the store (read: schema, names, net assets, position types; SEC originals NOT read)

`data/store/ext/sec_nport_holdings/raw/data/` (ZipLime build of the SEC's N-PORT data sets; sheet `docs/research/next-level/data/sec_nport_holdings.md`; **never compared with SEC originals**).
- `filings`: `series_id, series_name, registrant_name, report_date, filed_date, net_assets, total_assets, is_amendment`. One public report per fund and **quarter**.
- `flows`: `accession_number, series_id, month_end, month_index (1-3), sales, reinvestment, redemption, net_flow`. **All three months** of the quarter.
- `returns`: `series_id, class_id, month_end, month_index, total_return_pct`. All three months.
- So month-end net assets follow from the quarter-end figure backwards: `NA(m-1) = (NA(m) - net_flow(m)) / (1 + r(m))`. Check: chaining three months must hit the previous quarter's `net_assets`. **Not run.** Monthly net assets as a field: none.
- Coverage to report date 31 Dec 2024, single-stock leveraged and inverse series: 82 series, 295 filings (Direxion 28, GraniteShares 27, AXS/Tradr 14, T-Rex 9, Defiance 4; name match by my regex, check it). Closed funds are in (AXS PFE, NKE, PYPL, last 2023). Flow and return rows checked on a narrower set of 159 filings: flows 477 = 3 each, returns in 157.
- Fiscal quarters differ: Direxion and Tidal end Jan/Apr/Jul/Oct. For Nov-Dec 2024 take the report dated Jan 2025 and keep `month_end <= 2024-12-31`. MSTU/MSTX start in autumn 2024.
- **Point in time: no.** Filed a median 58 days after the quarter end. Good for measuring past orders, not for trading: a live rule needs a daily size that was found on no site open to programs (only today's figure on Defiance pages).
- Daily between month ends: `NA(t) = NA(t-1) * (1 + L * share's day return) + flow(t)`; the daily flow is unknown and has to be spread. Single-stock funds take large flows after big days, so test the error against quarter ends and say it.
- Latest report per series from 30 Sep 2024 on: 56 series, $16.5bn. Largest: GraniteShares 2x NVDA $5.37bn (31 Dec), T-Rex 2x MSTR $2.94bn (30 Nov), Direxion TSLA Bull 2X $2.29bn (31 Oct).
- N-CEN (annual, averages only, from memory): no use for days.

## Q2. How the exposure is held, when it is reset, with whom

- Prospectus: Leverage Shares 2x Long Anthropic (2026; read: text passages of the summary prospectus, https://leverageshares.com/us/documents/summary_prospectus/prospectus-anuu.pdf): swaps with "major financial institutions", options (also FLEX), some direct shares; exposure "reset daily, typically at the close of trading"; the adviser rebalances "at the close of the markets each trading day". A 2026 fund, not one of 2022-24.
- N-PORT positions, latest report per single-stock series (values are derivative gains/losses, **not notional**; do not read them as exposure): GraniteShares = swaps plus T-bills (NVDL: Clear Street, Nomura, Bank of America, Natixis, Cowen, BMO); Direxion = swaps plus part in the shares themselves (TSLL: Tesla shares 24% of net assets, counterparty not named in this build) plus money funds; T-Rex = swaps, plus some shares and options (MSTU); Defiance = swaps, some shares/options (its MSTX page names Cantor).
- A counterparty hedging a swap trades where the reference price is set, the close; that it does so in the closing auction is **from memory**, not shown by anything read here.
- Not opened: issuers' shareholder reports (refused, banned or robots-barred) and the SEC staff paper "The Rise of Single-stock ETFs" (https://www.sec.gov/files/dera-rise-sngl-stk-etf-wp-2612.pdf; search excerpt only: association "statistically significant albeit economically small"). The lead may want a person to read it in a browser.
- Against the idea: Large late-day effects are disputed: a 2024 survey (QFE, https://www.aimspress.com/article/doi/10.3934/QFE.2024031; read: excerpt via a fetch tool) finds the economic effects small and many studies methodologically weak.

## Q3. Narrow-theme leveraged funds (names and size from N-PORT, not issuers' lists; start dates from memory)

Net assets at last report <= 31 Dec 2024 (Direxion 31 Oct, ProShares 30 Nov). Order per 1.00 of move = L(L-1) x size (3x: 6; -3x: 12; 2x: 2; -2x: 6).

| Theme | Funds, multiple, net assets $m (start, from memory) | Order for a 1% theme move |
|---|---|---|
| Semiconductors | SOXL 3x 9351 (2010), SOXS -3x 884 (2010), USD 2x 1167 (2007), SSG -2x 9 | about $690m, mostly SOXL |
| Technology | TECL 3x 3079, TECS -3x 106 (2008); ROM 2x 749 | about $210m, spread over big names |
| Banks / financials | FAS 3x 2374, FAZ -3x 126 (2008); DPST 3x 763 (2015); UYG 2x 947 | DPST about $46m in small banks |
| Biotech | LABU 3x 893, LABD -3x 86 (2015); BIB 2x 77 | about $65m in many small names |
| Gold miners | NUGT/DUST 2x/-2x 559/95; JNUG/JDST 323/57 | about $27m |
| Oil and gas | GUSH/DRIP 2x/-2x 350/40 | about $10m |
| China internet | CWEB 2x 373 | about $7m |
| Under $10m each | Direxion uranium 2x, crypto industry 2x/-1x (2024); Defiance uranium 2x (2024) | nil |

Semiconductors are the one theme where the order can matter for its largest shares (the funds hold index swaps and also the shares: SOXL's largest direct lines NVDA 7%, AVGO 7%, AMD 6% of net assets). ETNs (MicroSectors FNGU, BULZ and others) file no N-PORT and are missing (from memory).

## Recommendation

1. **No new download.** Use `sec_nport_holdings` (on disk, 0 GB): filings + flows + returns for the 82 series, plus the themes above. Month-end net assets, daily values rolled forward with the share's daily return. Verify the chaining against quarter ends first. Known limits: third-party build, flows within the month unknown, not point in time.
2. **Only if daily truth is needed:** ProShares `historical_nav.csv` (one file, all ProShares funds, size unknown, a few MB or more; columns from memory: date, ticker, NAV, shares outstanding, assets). It helps to measure the error of the roll-forward on theme funds (USD, ROM, UYG, BIB), not single stocks. Needs a decision on the copying clause; it holds values after 2024, which a loader must cut off.
3. For a live rule: none found. Writing to GraniteShares, REX, Direxion for permission or history would be the owner's step.

## Slips to report

- Home pages of GraniteShares, REX and Tradr were fetched once to find the terms link, then the terms; nothing else after the ban was read.
- The Defiance MSTX page printed today's NAV and price (after 31 Dec 2024) in passing; not noted or used.
- No instructions to programs or readers were found in the pages, apart from the access rules quoted.

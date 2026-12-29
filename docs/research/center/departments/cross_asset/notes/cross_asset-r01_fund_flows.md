# cross_asset-r01: ETF creations and redemptions as a return signal

Scout `cross_asset/scout1`, 29 December 2026. No return computed. "Read" says how much of the source was read.

## 0. What the desk already knows
- `research_center.py search` (fund flows, shares outstanding, creations, speculation sentiment): nothing tested on ETF flows. Only mutual-fund flows (`HO11`); `etf_holdings` from 2019Q3 judged too short. `idea_w2_11` (leveraged rebalancing at the close) rejected on literature.

## 1. Davies, "Speculation Sentiment" (working paper, draft of 11 Feb 2020; journal version: JFQA 2022, not JFE as the brief had it)
- https://d30i16bbj53pdg.cloudfront.net/wp-content/uploads/2020/02/SpeculationSentiment20.pdf (read: main text pp. 1-33 except the tables themselves; online appendix not in the file read).
- Signal: six ProShares funds (QLD, SSO, DDM minus QID, SDS, DXD). Monthly % change of shares outstanding per fund; sum of the three long minus sum of the three short; then the AR(1) residual (parameters fitted on Oct 2006 - Dec 2016, so in-sample; raw series has 0.96 correlation and gives the same result, says the author).
- Sample: index returns Dec 2006 - Dec 2016 (about 121 months). Sign: negative.
- Size, per 1 sd of the index, next month, before costs: CRSP equal weighted -1.9%, value weighted -1.4%, S&P 500 -1.2% (1% level; adj. R2 0.12 / 0.09 / 0.07). With one control: EW -1.3 to -2.0, VW -0.9 to -1.5, S&P -0.8 to -1.3.
- Without 2008-09 (from Jan 2010): smaller and weaker: EW -0.75 to -1.33, VW -0.53 to -1.19, S&P -0.45 to -1.08, only the 10% level; with the variance risk premium as control not significant (S&P, VW).
- Sign hit rate in the two extreme quartiles: EW 68%, VW 62%, S&P 60%.
- Overlap: correlation with the variance risk premium -0.46; effect shrinks when both are used. The index is contrarian (bearish after good markets), so part may be short-term reversal / volatility state.
- Horizon: most in the first four months, a large share in month 1.
- Trading form: long-short NYSE stock quintiles by estimated sensitivity (2010-2016, 84 months), 1.35-1.61% per month alpha before costs; Sharpe 0.93 EW / 0.76 VW against 0.83 for the S&P 500. No costs.
- Cross-section of anomalies: predicts long AND short legs negatively, short legs about twice as strongly.
- Timing: the author says daily and weekly versions suffer from stale data, inconsistencies between data providers and strategic delay by authorized participants (detail in online appendix OA.8, not read). Monthly is his claim; weekly is not.
- Between markets: not tested. One market-wide number.

## 2. Brown, Davies, Ringgenberg, ETF arbitrage and return predictability (journal: Review of Finance 25(4) 2021, 937-972)
- Read: the AEA 2018 conference draft of 20 Dec 2017 (https://www.aeaweb.org/conference/2018/preliminary/paper/HGzHsdRe; pp. 1-26 in part, tables 5-8). The published version was NOT read and may differ.
- Universe: 2,196 US ETFs with leveraged and inverse ones, Jan 2007 - Dec 2016, at least 50 mn USD ("mature" subset: with active creations). Signal: monthly % change in shares outstanding; decile sort; hold next month.
- Decile 1 (most redemption) minus decile 10 (most creation), raw, before all costs: equal weighted 0.996%/month (t 3.22), value weighted 0.83% (t 2.04); mature funds 1.99% (t 4.01) / 1.20% (t 2.20). Four-factor alphas 0.86-2.14%.
- Sub-periods (panel regression): annualised spread 26.1% in 2007-11, 18.7% in 2012-16.
- Legs (regression, relative to fund means): the creation decile carries more than the redemption decile; middle deciles show no clear order; the linear coefficient on share change is NOT significant. Only the extremes.
- **Table 7, the decisive figure for this question:** unlevered funds: D1-D10 spread about 0.19%/month, neither leg significant; the levered/inverse interaction is +1.55 (D1) and -2.59 (D10), i.e. a spread of about 4.3%/month for levered funds. By asset class (my sums from the table's coefficients): sector equity about 0.37%, international 0.35%, commodity 0.93% (interaction not significant), bond about -0.22% (wrong sign), broad equity about 3.7% (leveraged index funds sit in this class).
  So between unlevered sector, country, bond markets the paper shows little or nothing.
- Caveat of mine: ranking levered and inverse funds together with others mixes beta and volatility decay into the spread (raw returns of the funds, not of the markets).
- Stock level (flows of all ETFs holding a stock): 0.61%/month excess, 0.60% four-factor alpha, before costs.
- Publication timing (p. 12): some funds book creations on T, others on T+1; which, and when a fund changed, is not public; authorized participants may delay up to T+6. This is why they use months.
- Also their Table 8 ("dumb" timing by ETF investors): weaker in 2012-16 than 2007-11.

## 3. Murray and Sammon, The Costs and Benefits of Leveraged ETFs (arXiv 2611.01392v2, 3 Nov 2026) - against
- https://arxiv.org/pdf/2611.01392 (read: excerpt, sections 1.4-3.2 and tables 5-6).
- Daily flows (change in shares outstanding x price, from Bloomberg; CRSP has shares only monthly), LETFs 2006 - Sep 2025. Flows are strongly contrarian to the past 1, 5, 21 days (their Table 5).
- Their claim: flows "do not predict future returns" (no market-timing skill).
- Table 6 (flow regressed on past and future fund returns, long LETFs): future 21-day coefficient -0.12 (t -1.62) full sample, -0.20 (-2.00) 2006-11, -0.14 (-2.72) 2012-20, -0.21 (-2.03) 2024-25. So the 21-day sign stays the contrarian-signal sign after 2016, but weak and not significant in the full sample; 1- and 5-day nothing. It is a description, not a forecasting test; units do not give a return size.

## 4. Xu, Yin, Zhao, Are the flows of exchange-traded funds informative? (Financial Management 51(4), 2022) - against the reversal reading
- https://ideas.repec.org/a/bla/finmgt/v51y2022i4p1165-1200.html (read: abstract via page summary only).
- Says the unexpected part of daily flows predicts NEXT-DAY returns with the SAME sign (informed trading). Opposite to the slow reversal; different horizon.

## 5. Between countries, sectors and by other flow sources
- Froot, O'Connell, Seasholes, The portfolio flows of international investors (NBER WP 6687; JFE 59, 2001). Read: search excerpt only (nber.org then refused my fetch with 403, so nber.org is finished). 46 countries, 1994-98, daily State Street client trades: inflows forecast HIGHER returns in emerging markets (about 60 days), nothing in developed. Institutional trades, not ETF shares; same sign as momentum.
- EPFR (ISI Markets, a vendor selling the data), "EPFR's sector rotation strategy" https://isimarkets.com/quants-corner/epfrs-sector-rotation-strategy-taking-a-look-from-the-bottom-up/ (read: page summary; performance tables are images, no figures). 2015-2022, weekly quintiles of sector flows: US sectors, flows work WITH momentum, ETF/passive the weakest; Eurozone, negative (contrarian). Daily flows known T+2. No costs. Sign is not stable across regions.
- Frazzini and Lamont, Dumb money (JFE 88, 2008). Read: search excerpt only. Mutual-fund flows, negative at multi-year horizons; stocks, not markets.

## 6. Practitioners
- R. Bezdjian, "LETF issuance is signal" (2025), as summarised at https://paperswithbacktest.com/strategies/am-i-the-patsy-letf-issuance-is-signal-not-noise-how-trading-letfs-a-day-late-can-make-you-a-dollar-richer (read: that page only). Rule: after a fund's shares rise, short the FUND next day, buy back after falls; 12 ProShares volatility and commodity funds to Jul 2025. Gross dollar totals dominated by UVXY (7.25 of 9.26 bn), losses in UCO and SVXY, -781 mn in 2022, UVXY Sharpe 0.58; no costs, no borrow fees, pseudo-code only; a claimed tiny live SQQQ trade without statement. Not evidence.
- IngTian, GitHub pull request https://github.com/IngTian/offchart/pull/14 (read: page summary). Uses ProShares' public daily CSV; no predictive test. Warns: split adjustment rounds old inverse-fund share counts (SQQQ rows with 0.0 shares, about 21% of rows not reconciling to published assets; up to 16x error). Use assets_t - assets_{t-1} x NAV_t/NAV_{t-1}, not difference of shares x NAV.

## 7. Data (pages, robots.txt and terms looked at on 29 Dec 2026; no data file opened or downloaded)
**(a) ProShares.** Page https://www.proshares.com/resources/data-downloads exists and links https://accounts.profunds.com/etfdata/historical_nav.csv (and etf_splits.csv, psdlyhld.csv, etf_performance.csv). robots: proshares.com blocks /api/, /funds/, /product-data/, /globalassets/proshares/documents/ among others, not this page; accounts.profunds.com has no robots.txt (404). Terms https://www.proshares.com/legal/terms-and-conditions : no clause on robots or automated access found (word search); forbids to copy, reproduce, distribute or "mirror" without written permission; content for "non-commercial purposes only". Storing a copy is therefore not clearly allowed: **status owner**. Columns (second hand, IngTian PR): shares outstanding, NAV, assets; split-adjusted backwards, rounding damage in old inverse funds. Whether closed funds are in the file: NOT verified.
**(b) State Street SPDR.** XLE fund page links /library-content/products/fund-data/etfs/us/navhist-us-en-xle.xlsx (one file per ticker). That it holds shares outstanding and since when: from memory, not verified. robots does not block that path. Terms https://www.ssga.com/us/en/footer/terms-and-conditions : no robot clause found; no copying "except for ... print-outs" for personal use or a reasonable number of page copies for internal use. A stored database is not clearly covered: **status owner**. Dead funds: none expected among the sector funds; other closed SPDR funds not checked.
**(c) iShares.** BlackRock terms linked from the iShares US pages https://www.blackrock.com/corporate/compliance/terms-and-conditions : forbid to "Use any robot, spider ... or manual process to search, monitor or copy this Website" or its data without permission; personal non-commercial use only. **Refused: do not use.** robots.txt itself would allow most paths; the terms decide. The historical tab of the fund file: from memory, not looked at.
**(d) Direxion.** robots.txt allows all, but the home page answered 403 to my one request. **Finished with the site.** Terms not read.
**(e) Davies index.** https://www.shaunwdavies.com/research links a Google Drive file (not opened). No terms, period or update rule stated on the page; the site has no robots.txt (404). Status: unknown; ask owner or author before storing; six ProShares funds reproduce it anyway.
**Point in time, all sources.** A file read today is today's version: no vintages, later corrections and split adjustments are in it. BDR: issuers book creations on T or T+1, not disclosed and changing over time; participants can delay to T+6. A rule must therefore use share counts lagged at least 1-2 days, monthly at least, and a second source for a sample (the funds' SEC filings give only periodic counts, from memory).
**Not a clean source for 20-40 markets.** None of (a)-(e) is clearly free for automated reading AND storing; iShares (countries) and Direxion are out. SPDR would give only US sectors, ProShares mainly leveraged funds on a handful of markets with real size.

## 8. What I did not find
- Any test of the leveraged-fund signal or of the decile sort after 2016 (Davies mentions data to Dec 2018 in an online appendix I did not read). No replication by a third party. The only later data: Murray-Sammon Table 6 (sec. 3), indirect.
- Any costed or tradable version with a track record; any account of someone losing money with it.
- Any weekly result that survives the reporting lag. Any evidence for currencies.
- Refused or unread: nber.org (403), direxion.com (403), SSRN and the Review of Finance page not tried, Arizona repository did not answer in time, assets.super.so copy was not a PDF. aeaweb.org robots.txt blocks GPTBot and Amazonbot only; I read one paper there.

## 9. Verdict and candidate rules (scout's judgement)
- Market-wide, months, leveraged pairs: supported in-sample (Davies 2006-2016; BDR leveraged funds 2007-2016), weaker after 2009, no published test after 2016/2018. One clientele, one desk of authors (Davies is in both).
- Between markets: **weak to absent** in the only test read (BDR Table 7: unlevered about 0.19%/month, not significant; sector, international, bond near zero or wrong sign, before costs). Country flows from institutions point the other way (Froot et al.). EPFR: sign differs between US and Europe.
- Days and weeks: not supported (reporting lag; Murray-Sammon 1 and 5 days nothing; Xu et al. next-day same sign). Xu et al. also report (search excerpt of the Wiley page) no systematic reversal after unexpected flows, some after demand- and arbitrage-driven ones.

**Candidate A, gambler index on the market (most convincing exact rule; one bet, not many).**
Rule: each month end, for QLD, SSO, DDM, QID, SDS, DXD take % change in split-adjusted shares over the month; index = sum(long) - sum(short), minus an AR(1) fit on past months only. Next month less equity when the index is high, more when low (Davies's sign). Read share counts at least 2 days late. Who pays: retail speculators who buy 2x and -2x funds after moves and stay wrong about the next months. Trades: monthly. Data: ProShares daily file (owner decides on storing). Size: 0.8-1.3% of S&P per 1 sd in sample, 0.45-1.08 from 2010; after publication: unknown; the ten years 2017-2026 are unread by any source seen and are a fair out-of-sample. Strongest objection: one series, about 120 sample months, overlap with the variance risk premium and short-term reversal (index is contrarian), and it is a timing rule of the kind the department's charter treats as covered ground.

**Candidate B, leveraged-pair ranking across markets (my extension, not in any paper).**
Rule: for every market with both a long and an inverse leveraged fund with enough money (sectors, a few countries, gold, silver, oil, gas, Treasuries, currencies; count NOT verified, my memory says far fewer than 40 with real size), s = %change shares(long) - %change shares(inverse) over a month; long the unlevered ETFs of the lowest fifth, short or skip the highest fifth; hold a month. Who pays: as above. Strongest objection: BDR's effect sits in the leveraged funds' own returns and broad equity; most non-equity-index pairs are small, inverse counts carry split rounding errors, and a spread of a few tenths of a percent a month cannot be told from zero in about 200 months (my estimate, nothing computed).

**Candidate C, all unlevered ETF flows, deciles (BDR).** Not recommended: 0.19%/month, insignificant, before costs.
- Ben-David, Franzoni, Kim, Moussawi (attention in the ETF space): not read; it concerns new specialised funds, not flows as a signal (from memory).

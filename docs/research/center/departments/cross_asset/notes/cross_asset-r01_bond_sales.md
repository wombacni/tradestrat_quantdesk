# cross_asset-r01: the auction cycle outside the US (scout 5)

Date 29 December 2026. No returns computed, no data files downloaded.

## A. Evidence (saved source by source)

### A1. Lou, Yan, Zhang, "Anticipated and Repeated Shocks in Liquid Markets" (draft May 2013; RFS 2013)
https://personal.lse.ac.uk/loud/Shocks.pdf : data, results and trading-profit sections read (not all).
- US 2/5/10-year notes, 1980-June 2008 (332/210/132 auctions). Yields up into, down after the auction. 5 days before / after, on-the-run:
  2y +2.53 / -2.32 bp, 5y +2.67 / -2.74 bp, 10y +1.57 / -2.00 bp. Return gap (5 days after minus before): 5y 22.5 bp price (t 3.67), 10y 23.8 bp (t 1.78 only).
- Long-short 2y trade, 10 days each side: 8.6 bp a month (t 3.65), 1998-2008 8.5 (t 4.95); after special repo and interdealer spread (GovPX 1996-2000)
  Sharpe 0.84 at 10 days, but NEGATIVE after costs for windows of 6 days or less. Not the 30-year bond. Ends 2008.

### A2. Beetsma, Giuliodori, de Jong, Widijanto, "Price effects of sovereign debt auctions in the euro-zone: the role of the crisis" (Tinbergen DP 13-150, Sept 2013; J. Fin. Intermediation 25, 2016)
https://papers.tinbergen.nl/13150.pdf : abstract, event study, excess-profit section, Tables 8-9 read.
- Germany and Italy, 2/5/10-year, January 1999 - February 2013; 5 days each side.
- Run-up estimate, 5 days up to and including auction day (bp of yield): 
  | | DE 2y | DE 5y | DE 10y | IT 2y | IT 5y | IT 10y |
  | 1999-2013 | 1.67 | 3.10** | 1.45 | 2.61 | 3.12* | 4.09*** |
  | 1999-Jun 2007 | 1.83 | 1.56 | 2.31* | -0.29 | 0.35 | 1.91* |
  | Jul 2007-2013 | 2.06 | 5.12** | 0.82 | 7.38* | 7.53** | 7.17*** |
- So: Germany 10y small and insignificant in the full sample and in the crisis; Italy's cycle is mostly a crisis effect.
- Costs (Italy 5y): quoted bid-ask 8.5 bp of yield, effective 2.7 bp against a 7.5 bp run-up (crisis). Annual Sharpe 0.62 at effective, -0.12 at quoted spread.

### A3. Somogyi, Wallen, Xu, "What Treasury Auctions Reveal About Investor Demand" (working paper, 19 Nov 2025)
https://www.fmaconferences.org/Napa/2026/Papers/275.pdf : abstract, event-study section and Table 2 read. NOT the auction cycle of each country's bond before the sale; mostly the move after.
- 10-year yields, 1992-April 2025, ten markets. 3-day window = auction day plus two days, at LOCAL auctions (excluding US auction windows), bp:
  EUR (German and French auctions, German yield) -0.26 (t 0.76); GBP -0.25 (0.54); JPY -0.04 (0.19); AUD +0.48 (1.02); CAD +0.91 (1.65); G10 -0.01 (0.16). Only NZD -0.87 (2.09). USD -0.75 (1.98).
- US: up about 1.3 bp in three days before and down 1.7 after in 1992-2010; after 2010 no decline any more. G10: "no evidence" of systematic change before US auctions.
- This is the strongest case against: no post-auction recovery in local 10-year yields of Germany, Britain, Japan, pooled 1992-2025. Window short, subperiods not shown for local auctions, 10-year yield (not the auctioned line, not 30-year).

### A4. Ferrara, "Central bank asset purchases and auction cycles revisited" (ECB WP 2927, 2024)
https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp2927~e373af333e.en.pdf : abstract and event-study section read; figures are pictures, sizes not read.
- 10-year, nine euro countries, 1999-2022, 4 days before to 5 after. Clear inverted V for Italy; also France and Belgium roughly symmetric; Germany, Spain, Finland small and one-sided (rise before, no real fall after); Austria, Portugal none.
- Split at 2015: cycle much stronger before PSPP; after 2015 Italy and France "almost flat". Purchases dampen the cycle.

### A5. Sigaux, "Trading ahead of Treasury auctions" (ECB WP 2208, Nov 2018; J. Banking & Finance 2024 per search summary)
https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp2208.en.pdf : abstract and introduction read. Italy: dealer meetings and auction announcements explain a 2.4 bp yield rise before the auction. Small.

### A6. Keith Glennan, "The Treasury auction cycle, out of sample" (blog ohlcv.io, 2026): practitioner, experience not evidence
https://ohlcv.io/posts/treasury-auction-cycle/ : read through a fetch summary. Charts and tables, no code. US futures June 2010 - Sept 2026, 1,250 auctions.
- Sell six days before, buy back the day before, mirrored after: 2y gap +4.0 bp (t 2.8) falls to +1.0 (t 0.8) without month-end days; 5y +8.7 bp falls to -1.0.
  Auction trades Sharpe 0.49 / 0.39 against 0.86 / 1.13 for a plain month-end calendar trade. Costs one tick assumed (10y 2.5 bp, Ultra 4.1 bp), commissions excluded. One 20-year-type hedged idea nets 8.2 bp (t 1.2), called exploratory.
- Meaning: the US cycle in notes after 2010 is largely the month end. Same worry as for ev20.

### A7. Seen only as search summaries (not read)
- Beetsma, Giuliodori, Hanson, de Jong, "Cross-border auction cycle effects of sovereign bond issuance in the euro area", JMCB 50, 2018, https://onlinelibrary.wiley.com/doi/10.1111/jmcb.12510 (author list from memory): domestic cycle for Germany and Belgium 5y/10y, about 2 bp or more in 5 days before; none for the Netherlands; foreign auctions spill over (up to about 5 bp); larger in crisis. So auctions of OTHER euro states move German yields: national dates are not independent tests inside the euro area.
- Lengyel and Giuliodori, JMCB 2022, https://onlinelibrary.wiley.com/doi/10.1111/jmcb.12891: German/Italian futures; surprises at auctions move yields for up to 30 days (the result itself, not the cycle).
- Fuhrer and Giese, "Gilt auctions and secondary market dynamics", Finance Research Letters 38, 2021, https://ideas.repec.org/a/eee/finlet/v38y2021ics1544612319309134.html : NOT read (ScienceDirect is closed to us). No figures.
- GitHub project nithinpremkumar1999/gilt-auction-concession (unreviewed, one person, code shown, read via fetch summary), https://github.com/nithinpremkumar1999/gilt-auction-concession: 912 conventional gilt auctions 1999-2026, DMO and BoE data. Concession against the fitted curve: about +0.4 bp before, -0.4 bp after (placebo p 0.008 before, 0.07 after); pre-crisis +1.1 / -0.9, QE years +0.6 / -0.6, QT years -0.2 (not significant). This is RELATIVE cheapening of the sold gilt against the curve, not the outright move of long yields.
- BoE SWP 998 (dealer constraints, gilts): file encrypted, not read.
- Japan: NO study of a before/after auction cycle in JGB yields found (English and one Japanese search). Gap, not evidence of absence. Canada, Australia: none found. Spain, France: only A4.
- UK outright yield move before/after gilt auctions: no readable figure found. 30-year outside the US: no readable figure found anywhere (studies use 2/5/10 years).

### Costs
- Eurex material (search summary): Buxl tick 0.02 points (EUR 20), quoted spread 1-2 ticks; Bund tick 0.01. https://eurexchange.com/resource/blob/4035018/52e44d14426e720d753b6b269203c08d/data/presentation_all-about-fixed-income-futures.pdf . At a price near 120 (from memory) one tick is about 1.7 bp of price a side (arithmetic).
- Italy 5y cash: 2.7 bp effective, 8.5 quoted (A2). US futures one tick a round trip 1-4 bp (A6).
- Gilt and JGB futures and long-bond fund spreads: not checked.

### Reading
- Size outside the US where measured: 10y Germany 1.5 bp in 5 days before (insignificant, 1999-2013), Italy 4 bp (7 in crisis), dealer-meeting effect Italy 2.4 bp. At 10y duration 9 one bp is 9 bp of price; at 30y about 18-20 (arithmetic, from memory durations).
- No study found showing a cycle in a core market that is significant after 2015. A3 (pooled to 2025) and A4 (2015-2022 flat) point to its absence in the QE years; after 2022 (supply up, QT) there is no study either way. That gap is the reason to test own dates, not a reason to expect success.

## B. Auction dates
All read 29 December 2026; no data file opened or downloaded.

### B1. Germany (Finanzagentur)
- https://www.deutsche-finanzagentur.de/en/federal-securities/issuances/issuance-results : "Historic issuance results since 1999" (emissionshistorie_en.xlsx), current year XLSX and PDF. Page columns: auction date, bond, coupon, maturity segment, prices, yield, bids, allotment; (N) new, (R) reopening. No announcement date named (file not opened). Syndications are on a separate page (/issuances/syndicates): 30y lines often start by syndication.
- robots.txt: Allow / (only ?id= URLs and TYPO3 folders shut). Imprint: "You can save, pass on and duplicate our information", source to be named. BUT the site shows an "Important Notice" that asks visitors to confirm it has been read (with statements to tick, aimed at investor residency). The fetch tool saw pages without confirming anything. Under handbook section 6 ("no accepted terms") the head should put this to the owner or take the Bundesbank instead.
- Announcement: annual preview in the second half of December plus quarterly calendars (search summary of agency and Bundesbank pages); earliest archived preview seen 2012/13. Dates before that: unchecked.
- Second source: Bundesbank, one PDF per auction (https://www.bundesbank.de/resource/blob/.../YYYY-MM-DD-tenderergebnis-download.pdf, seen 2024-2026); robots.txt shuts only /.enodia/challenge. Terms not read. No long table found. Nothing before 1999 found.

### B2. Britain (Debt Management Office): FINISHED for us
- https://www.dmo.gov.uk/data/gilt-market/results-of-gilt-operations : report D2.1A auction results, since 1 April 1998 (search summary); D2.1E issuance history; D10A syndications. No robots.txt (404).
- The next request (https://www.dmo.gov.uk/terms-of-use/) was redirected to a bot check (validate.perfdrive.com). That is a refusal to programs: not followed, the whole site is closed to us. Terms not read. So the UK dates are NOT loadable by program from the DMO; the owner could fetch the D2.1A export by hand.
- No second open source found. Announcement: DMO publishes a financial-year remit and quarterly calendars (from memory). Nothing from 1987 found (DMO exists from 1998).

### B3. Japan (Ministry of Finance): cleanest
- English: https://www.mof.go.jp/english/policy/jgbs/auction/past_auction_results/index.html : Auction_Results_for_JGBs.xls (478 KB). Japanese: https://www.mof.go.jp/jgbs/reference/appendix/index.htm : jgb_historical_data.xls (to end November 2026). First year and columns not stated on the pages; files not opened.
- Per auction: English result pages .../auction/calendar/eresul/eresulYYYYMMDDa.htm. Monthly auction calendars .../auction/calendar/YYMMe.htm, listed from 2023 on that page; older ones not found. Calendar is published months ahead (from memory); announcement day before 2023 unchecked.
- robots.txt: none (404). Terms http://www.mof.go.jp/english/about_mof/notice/index.html : Public Data License 1.0 by default; nothing on automated access.
- Second source: the annual Debt Management Report tables (e.g. .../debt_management_report/2025/esaimu2025-3-2.pdf); Bank of Japan not checked.

### B4. France (AFT) and Italy (MEF): FINISHED for us
- Both answered 403 to the robots.txt request (https://www.aft.gouv.fr/robots.txt, https://www.dt.mef.gov.it/robots.txt). One refusal ends the site: not loadable by program.
- Before that, search summaries only (not the sites): AFT has an OAT auction history .xls on /en/principaux-chiffres-oat (single bond pages from 1994); MEF has BTP 3/5/10/30y results 1979-2000 .xls and later PDFs per auction. The owner could fetch them by hand. No other source checked.

### B5. Terms of the second source for Germany
- Bundesbank, https://www.bundesbank.de/en/homepage/user-information/conditions-for-the-general-use-of-the-website-764706 (search summary): saving, forwarding and reproducing allowed if unaltered and source named; nothing found on automated access.
- Bundesbank issue-calendar page https://www.bundesbank.de/en/service/federal-securities/issue-calendar (read via fetch summary): annual and Q1 calendar in the second half of December, later quarters in the last ten days before each; no archive named there.

### B6. Japan calendar
- https://www.mof.go.jp/jgbs/auction/calendar/index.htm : monthly calendar pages linked from January 2023 to March 2027 only. Amounts are to be announced about one week before each auction (calendar page for January 2026, search summary). Seen there: 30y auctions in the first half of the month (Jan 8, Feb 5, May 14, Jul 7, Aug 6, Sep 3, Oct 8 2026). For 1990s-2022 the announcement date of each auction is not at hand; the auction date is, and a rule entering on auction day needs only that it was known beforehand (the fixed calendar; from memory).

## C. The idea, as a test

**Own-date auction cycle abroad (outside check of ev20, not a new strategy).**
- Rule: ev20's own rule moved to another market: buy the long government bond (or its future) at the close of the auction day of that country's 30-year (and apart, 10-year) line, hold to the last close of the month; beside it, as the check of the month-end part, a fixed window of 5 and 10 sessions after the auction, and the 5 sessions before as the sign of the concession, all reported apart for auctions far from month end. Window fixed before any figure.
- Who pays and why: the treasury, which sells at a concession because dealers' balance sheets are limited; it keeps issuing whatever the price.
- Data and when known: auction date (published beforehand by calendar), result on the day (Japan and UK/German results come hours before the close of New York, but the bond closes in local time: enter at the local close). Japan: MoF history file (first year unread) plus the desk's `jgb_mof` curve; Germany: Finanzagentur history from 1999 plus `bund_curve` (owner's decision on the notice); UK: not loadable.
- Trades: Japan 30y and 10y about 12 a year each; Germany 30y only a few a year (from memory), 10y about monthly.
- Effect after publication: none shown outside the US; in the US notes it shrinks to about nothing without month-end days (A6) and the post-auction fall vanishes after 2010 (A3).
- Strongest objection: pooled 1992-2025, local auctions of Germany, Britain, Japan show no yield fall after the sale (A3), and the cycle in Italy and France went flat after 2015 (A4). A pass in Japan would be against the literature's direction; a fail cannot separate "no effect" from too little power (13 years of monthly events, daily yield noise of 4-6 bp against an effect of 1-4 bp, figures of A2).

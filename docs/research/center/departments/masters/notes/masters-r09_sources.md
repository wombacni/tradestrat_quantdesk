# masters-r09: registers of offices and courts that move listed companies (scout)

Read on 31 December 2026. No returns computed, no data set loaded. "(excerpt)" = text shown by the search tool, page not opened by us.
Client name used: research-reader/1.0. 

**Result: no register passes. None has a measured drift of 40 basis points or more after publication together with a kept publication day and clean access.**

| # | Register | First public time, kept? | From | Entries a year | Terms / access | Best measured drift after publication | Word |
|---|---|---|---|---|---|---|---|
| 1 | NHTSA | not settled | 1990s? | guess hundreds of recalls | refused (403) | none on average: [+2,+63] median -0.8%, mean +2.9% (1996-2012) | fall |
| 2 | FDA recalls | posted date, only from Oct 2022 | 2004 (memory) | guess thousands | openFDA refused; fda.gov open | no study | fall |
| 3 | FDA clearances | not settled | - | about 3,000 510(k) (memory) | open by night only | no study | fall |
| 4 | CFPB complaints | publication day not kept | Dec 2011 | over 1 million (guess) | open | [+3,+180]: 0.000 (one release, 2013) | fall |
| 5 | Court suits | feed only, no history | - | few hundred thousand (memory) | database barred | no study | fall |
| 6 | Federal Circuit | day, list kept | Oct 2004 | guess 1,500-2,000 | open | no study | open |
| 7 | PTAB | not settled | 2012 (memory) | about 1,300 petitions (memory) | key, account, bot check | no study | fall |
| 8 | NVD | time stamp kept, names added later | 1988 | tens of thousands | open, no key | no study (day move about -0.6%) | open, lean fall |
| 9 | Federal Register desk | filing hour kept | 2012 or earlier | about 30,000 (memory) | help page refused | no study | fall on access |
| 10 | WARN | posting day not kept | 1990s, by state | several thousand (memory) | mixed; California refused | none for layoff-only (1 year) | fall |

## Access found first (robots.txt, 31 December 2026)
- www.nhtsa.gov: HTTP 403 "Access Denied" on robots.txt (api.nhtsa.gov also 403, static.nhtsa.gov 404). One refusal: nhtsa.gov not opened.
- open.fda.gov and download.open.fda.gov: HTTP 403 AccessDenied on robots.txt (looks like a missing file in cloud storage; taken as refusal). openFDA not opened.
- www.accessdata.fda.gov: robots.txt 200, asks 30 s between requests and visits only 23:00-05:00 EDT. Read time was 14:57 ET, so no page fetched.
- www.fda.gov: 200, crawl delay 30 s. www.consumerfinance.gov: 200, open. www.federalregister.gov: 200, bars only search pages. nvd.nist.gov: no robots file.
- www.fjc.gov: 200, but disallows /research/idb/ and /sites/default/files/idb (the Integrated Database itself).
- www.courtlistener.com: HTTP 403. Not opened.
- data.uspto.gov: page carries a bot-check script (AWS WAF challenge); developer.uspto.gov redirects there. Not used.
- www.cafc.uscourts.gov: 200, "Disallow:" empty (all allowed).

## Register 4: CFPB consumer complaint database (written first, access clean)
a) robots 200, database pages allowed. Database page (read): data is "freely available for anyone to use, analyze, and build on". No key or account named for CSV/API. https://www.consumerfinance.gov/data-research/consumer-complaints/
b) Published "after the company responds or after 15 days, whichever comes first"; "database generally updates daily". https://www.consumerfinance.gov/complaint/data-use/ (read). The fields named there and in the field reference excerpt seen are date received and date sent to company: **no publication day is kept** (my reading of the pages; full field list not checked line by line). Complaints since 1 December 2011.
- Rows are rewritten: narratives were shown only with consent and removed if consent is withdrawn (excerpt, 2015 privacy notice). **On 14 August 2026 CFPB stopped publishing all narratives**; old ones sit in an archive of zip exports (Dec 2011 to 14 Aug 2026) https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/ (read, not downloaded). Announcement: https://www.consumerfinance.gov/about-us/newsroom/the-cfpb-to-cease-discretionary-publication-of-complaint-narratives-and-visualizations/ (excerpt).
c) Guess: more than a million rows a year in recent years, a large share credit bureaus and big banks; 3.8 million rows carried narratives (excerpt, law firm count). Banks under 10 billion USD assets are not published (read).
d) Price reactions, all banks, mostly the single first release of 28 March 2013:
- Dou, Roh, "Public disclosure and consumer financial protection" (working paper 2021; JFQA 2023) https://www.stern.nyu.edu/sites/default/files/assets/documents/DouRoh2021WP.pdf (read in part, own text extraction of the author's copy). Banks hit harder by mortgage complaints fell in [-2,+2] (coefficient -0.006, t -1.99); **[+3,+180]: 0.000, no drift and no reversal**.
- Jou, Kleymenova, Passalacqua, Sandor, Vijayaraghavan, "Disciplining banks through disclosure" (Sept 2024) https://www.fdic.gov/system/files/2024-09/kleymenova-paper-090324.pdf (read in part). 1,655 banks of which 144 CFPB-supervised. Table 3: abnormal return on disclosure 0.0002 (s.e. 0.0004), price -0.036 (0.047): **not significant**; spread and volume rise. The abstract says stock prices decline; the table shown does not carry it at usual levels.
- Bhattacharya 2023, J. Financial Services Marketing: positive short-run reaction (excerpt only).
- No study found of daily complaint counts after 2013 predicting returns, with costs.
e) Slow because: thousands of rows a day, firm names need matching. Against: the company sees each complaint weeks earlier, the publication day is not in the data, narratives are gone since August 2026, and the two studies show no drift.
**Word: fall** (no publication day; no drift measured; far below 200 separate firms).

## Register 1: NHTSA recalls, complaints, investigations
a) www.nhtsa.gov refused robots.txt (403), so no page or file of nhtsa.gov was fetched. What follows is from search excerpts and third-party papers. **For live use the register is closed to us.**
b) Excerpt, old import guide (archived copy seen only as search text): RCDATE = report received by NHTSA, DATEA = record creation date, ODATE = owners notified. No field found for the day the public first saw an entry; not settled.
c) Not looked up (guess: several hundred to a thousand recalls a year; tens of thousands of complaints; listed: car and parts makers only, a few dozen names, far below 200 separate firms worth of independent cases).
d) - Gokalp, Keskek, Kumas, "Insider trading around auto recalls: does investor attention matter?" (manuscript, J. Financial Research) https://facultystaff.richmond.edu/~akumas/JFR%20submitted%20manuscript%20Full%20Manuscript.pdf (read in part). 1996-2012, 526 recalls, four carmakers (Chrysler, Daimler, Ford, GM). CAR[-1,+1] mean -0.1%; **CAR[+2,+63] mean +2.9%, median -0.8%** (no average drift). More complaints go with lower [+2,+63] return (slope -0.097 on a 0-1 scale, t -2.47), day-0 = report received by NHTSA. Weaknesses: scale uses the whole-sample maximum (look-ahead), 4 firms, firm effects, before costs.
 - Astvansh, Eshghi 2023, J. Business Research: average recall reaction about -0.22% (excerpt). https://ideas.repec.org/a/eee/jbrese/v167y2023ics0148296323004101.html
 - Student essays 1980-2016 (201 recalls) and UVic: negative, not significant (excerpt).
 - No event study of investigation openings with drift found.
e) Slow because: complaints are free text by model, need matching. Against: makers announce recalls themselves and news services carry them.
**Word: fall** (site refused; few firms; no average drift).

## Register 2: FDA recalls (drug, device, food)
a) openFDA hosts refused robots.txt (403); not opened. www.fda.gov definition pages read (robots 200, 30 s delay kept).
b) "Weekly Enforcement Report Date": the date FDA issued the report. "Recall Initiation Date": when the firm first began notifying public or consignees. **"Posted to Internet Date": first posting, may be blank before 25 October 2022.** https://www.fda.gov/safety/enforcement-reports/enforcement-report-api-definitions (read). FDA says posting often follows the firm's own warning well after ("may occur well before") https://www.fda.gov/safety/enforcement-reports/enforcement-report-information-and-definitions (read). No measured lag found. Reports are weekly; records carry last-modified dates and change. From 2004 (from memory).
c) Guess: several thousand products a year; listed-company share perhaps a third; separate events in listed firms of the size asked maybe 200-500 (guess).
d) - Thirumalai, Sinha 2011, Management Science 57(2), 2002-2005: market penalty of device recalls on the whole **not significant** (excerpt). https://ideas.repec.org/a/inm/ormnsc/v57y2011i2p376-392.html
 - "CEO stock ownership, recall timing, and stock market penalties", 2,144 device recalls, 50 firms, 2002-2015: longer wait before recall, larger penalty (excerpt). https://experts.illinois.edu/en/publications/ceo-stock-ownership-recall-timing-and-stock-market-penalties/
 - No study found of drift after the enforcement report date.
e) Slow because: thousands of dry lines. Against: the firm has told customers weeks earlier; big recalls have a press release; no drift study; first-posting field only from late 2022.
**Word: fall** (history of the public day too short; no drift evidence; open interface refused).

## Register 3: FDA clearances and approvals (510(k), PMA, generic and new drug approvals)
a) The files and daily approval reports sit on www.accessdata.fda.gov: robots.txt open to them in part but "Visiting-hours: 23:00EDT-05:00EDT", 30 s between requests (read). Outside those hours at read time, so **nothing fetched**. A live program would have to read at night.
b) Decision date against day of posting: **not settled**. From memory: 510(k) decision letters and database entries appear days to weeks after the decision; generic approvals show in the daily Drugs@FDA report.
c) From memory: about 3,000 510(k) clearances and several hundred generic approvals a year; listed share and size filter not looked up.
d) - No study found of first-generic approvals with drift (one search). Device and drug approval studies found are student theses (excerpts): devices not uniformly positive https://projekter.aau.dk/projekter/files/836973026/SST_Master_s_Thesis_Impact_of_FDA_Approval_Announce_ments_on_U.S._Medical_Device_Firms_Evidence_from_Abnormal_Returns_and_Firm_Level_Characteristic.pdf
e) Slow because: hundreds of near-identical lines. Against: a listed firm announces any clearance that matters, often the same day; most clearances are trivial.
**Word: fall** (no measured drift; firm announces first).

## Register 5: federal civil suits (FJC Integrated Database, court RSS)
a) fjc.gov robots.txt **disallows /research/idb/ and /sites/default/files/idb** (read): the database is barred to programs; stopped. courtlistener.com: 403, stopped. ecf.nysd.uscourts.gov answers robots.txt with a bot-check script: that court not used. PACER says it offers RSS "free" in "some courts" https://pacer.uscourts.gov/help/faqs/how-can-i-receive-case-alerts-using-rss-feed (read; documents need a login and fees). Excerpt of PACER FAQ: taking data from CM/ECF by other means than the court provides is prohibited.
b) RSS shows a short rolling window (excerpt: last 12 h, or last 100 entries, by court): **no history**. The FJC database has filing dates, not the day of first public sight, and was not opened.
c) From memory: a few hundred thousand civil filings a year.
d) - Only 3% of defendant firms disclose a federal suit in 10-K/10-Q (about 6% counting other parties) (excerpt of a search on a paper hosted at NYU) https://www.stern.nyu.edu/sites/default/files/assets/documents/SSRN-id3850400.pdf. So a suit can stay unseen; that paper's return results were not read.
 - Class actions 1990s on: price reacts at filing, disclosure and news in turn (Griffin, Grundfest, Perino 2004, excerpt); Fideres (law consultancy): no significant change after filing (excerpt) https://www.fideres.com/the-impact-of-lawsuits-on-the-stock-market/
 - No study found of drift after an ordinary federal filing against a listed firm.
e) Slow because: suits are mostly not disclosed and must be found in dockets. Against: law news sites report large ones within hours; no free history a program may read.
**Word: fall** (no permitted history).

## Register 6: Federal Circuit opinions (patent appeals)
a) www.cafc.uscourts.gov robots.txt: "Disallow:" empty, all allowed (read). No terms clause on programs seen (terms page not looked for beyond the list page). RSS feed offered.
b) "Opinions and select orders from October 1, 2004, to the present" with a Release Date column; page says matters are "typically docketed between 8:30 a.m. and 11:00 a.m. Eastern" and posted promptly after. https://www.cafc.uscourts.gov/home/case-information/opinions-orders/ (read). The list gives the day, no hour; whether old rows carry upload stamps or were ever rewritten (errata, reissued opinions) not settled.
c) Guess: 1,500-2,000 documents a year, perhaps 200-400 patent decisions with a listed party before the 5 million dollar filter. 94 one-line Rule 36 judgments in 2025 (excerpt, Bloomberg Law).
d) - Engelhardt, Fernandes 2016, "An event study of patent verdicts and judicial leakage" https://hcapps.holycross.edu/hcs/RePEc/hcx/HC1602_Engelhardt_Fernandes_Verdicts.pdf (read in part): tests moves before release, trial and appeal; finds some leakage at the Federal Circuit. Sample size not taken down; no drift test seen.
 - Henry / Marco line, patents 1977-1997: invalidation about -0.85%, "valid and infringed" about +0.7% (excerpt) https://facultyprofile.csuohio.edu/en/publications/the-market-effects-of-patent-litigation/ ; Marco, Vassar working paper: about 1-1.5% (excerpt) https://vassar.edu/node/9751
 - No study found with data after 2010 or of drift after appeal decisions.
e) Slow because: long legal text, outcome can be split, one-line affirmances. Against: patent news services report within the hour; old, short-window figures only; case count in one stock group is near the floor.
**Word: open** (clean access, history from 2004, but no drift evidence; day only).

## Register 7: PTAB decisions (institution, final)
a) data.uspto.gov serves a bot-check script; developer.uspto.gov redirects there: not used.
b) Excerpts: PTAB API v2 ended 6 January 2026 https://developer.uspto.gov/api-catalog/ptab-api-v2 ; the new API needs a key, and the key a USPTO.gov account (vendor says with identity check); bulk files may be keyless, not confirmed. Proceedings from September 2012 (from memory).
c) From memory: around 1,200-1,500 petitions a year, falling after 2025 discretionary denials.
d) - Kyle Bass challenges study (Sidak, Skog, Criterion Economics): early petitions strongly negative, later ones muted or positive (excerpt) https://www.criterioneconomics.com/kyle-bass-inter-partes-reviews-of-patent-validity.html. No study of final decisions or drift found.
e) Slow because: technical documents. Against: patent owners are a narrow pharma/tech group; decision dates fall on statutory deadlines and are watched.
**Word: fall** (key/account and bot check).

## Register 8: software vulnerabilities (NVD)
a) nvd.nist.gov has no robots file (the path returns the app page); services.nvd.nist.gov 404. Two small API queries without key answered. Excerpt: without key 5 requests per 30 s, key optional https://nvd.nist.gov/developers/start-here . Terms page is script-built and could not be read (the key form carries a Terms of Use one must accept; no key taken).
b) `published` is a time stamp to the millisecond (seen: CVE-2021-44228, 2021-12-10T10:15:09): the date the entry was published in NVD (excerpt of NVD docs). `lastModified` and the whole record are rewritten (that entry: 2026-08-11); **the product list (CPE) is added later and the API shows today's version**, so who was named on day 0 needs the change history (NVD offers one; not opened). Entries back to 1988; count 457,024 on 31 December 2026 (API, read).
- Since April 2026 NIST enriches only priority entries; older backlog "Not Scheduled" https://www.nist.gov/news-events/news/2026/04/nist-updates-nvd-operations-address-record-cve-growth (excerpt).
c) Tens of thousands a year; a large share names listed vendors (Microsoft, Oracle, Cisco, Google, Apple ...), but the separate firm-days with real news are few and in very large stocks (guess).
d) - Telang, Wattal (IEEE TSE 2007): 146 announcements, 18 vendors, about -0.6% on the day (excerpt; years 1999-2004 from memory) https://archive.nyu.edu/bitstream/2451/14996/2/Infosec_Book%2bWattal%2bTelang.pdf
 - Spanos, Angelis, Kosmidou 2017: slightly negative, not significant; Hovav and D'Arcy: none (both excerpts, as summarised elsewhere).
 - arXiv 2512.06144 (abstract): 8-K incident reports 2023-2025 fall; not vulnerabilities, no drift.
 - No drift study found.
e) Slow because: jargon and volume. Against: vendor advisory and security press usually come first (patch days); large vendors hardly move.
**Word: open for data, weak for effect** (lean fall: old evidence 0.6% on the day, no drift).

## Register 9: Federal Register public inspection
a) robots.txt 200, bars search pages only (read). **But the developer help page redirected (302) to unblock.federalregister.gov, a block page: counted as a refusal.** It was noticed after the API calls below had run; nothing fetched after. No terms clause read.
b) API answered without key. Public inspection record has `filed_at` with hour and zone: seen 2015-02-26T16:15 for a document printed 2015-03-02, and 2012-02-23T16:15 (listing for 1 March 2012), 2016-02-29T08:45. `pdf_updated_at` also kept; some documents carry correction notes. So the hour is kept at least from 2012.
c) From memory: about 30,000 documents a year; most name no company. Kinds that do (from memory): ITC Section 337, antidumping and countervailing duty, Justice Department consent decrees, DEA registrations, FDA, FERC, FTC orders, transport exemption petitions.
d) - No study found of price reaction at public-inspection filing.
 - Section 337: negative CARs at investigation start for Chinese technology firms, long-run mixed (Research Policy 2025, excerpt) https://ideas.repec.org/a/eee/respol/v54y2025i5s0048733325000393.html ; not US-listed firms.
e) Slow because: few read the desk; the text is a day or more ahead of print. Against: the agency's press release or docket usually comes first; no evidence at all.
**Word: fall on access unless the head rules that the refusal covers only the web pages** (best time stamp of the ten).

## Register 10: state WARN notices
a) robots: dol.ny.gov, esd.wa.gov, www.twc.texas.gov 200; **edd.ca.gov 403** (California, the largest state, closed). Page terms: none found on the two pages read.
b) Washington shows the "Received Date", no posting day https://esd.wa.gov/employer-requirements/layoffs-and-employee-notifications/worker-adjustment-and-retraining-notification-warn-layoff-and-closure-database (read). New York dashboard: notices by year, PDFs, no posted-date field named https://dol.ny.gov/warn-dashboard (read). Joined archive: Krolikowski and Lunsford (openICPSR project 155161) gives state-month totals, begins in the 1990s for many states (excerpt); not a firm-level posting record.
c) From memory: several thousand notices a year in all states; listed share with 5 million dollars a day maybe several hundred to a thousand (guess).
d) - 574 downsizing events from WARN notices and Wall Street Journal (Int. J. Production Economics 245, 2022): plant closers beat matched firms by 7.9% in the following year, layoff-only firms no different (excerpt; years not known) https://ideas.repec.org/a/eee/proeco/v245y2022ics0925527321003686.html
 - Cleveland Fed wp 16-10 and revision: layoff announcements move rivals too (excerpt). No study of the state posting day found.
e) Slow because: scattered over 50 sites in different forms. Against: large cuts are announced by the company before or with the notice; posting day not kept.
**Word: fall** (no posting day, scattered, biggest state closed, no short-run drift).

## Searches, refusals, limits of this note
- Web searches: 29 of 30. Files over 2 MB: one paper (FDIC, 2.8 MB) was fetched by the page reader, an overstep of the 2 MB rule; no data file downloaded. Papers "read in part" = text extracted by a script of ours, key passages only.
- No instruction aimed at the reader was noticed on any page.

## New refusals (for CLOSED_SITES.md)
- nhtsa.gov (www: 403 Access Denied on robots.txt; api: 403), 31 December 2026
- open.fda.gov, download.open.fda.gov (403 on robots.txt)
- courtlistener.com (403)
- edd.ca.gov (403)
- ecf.nysd.uscourts.gov (bot check on robots.txt); data.uspto.gov and developer.uspto.gov (bot-check script / redirect to it)
- federalregister.gov (developer page redirects to unblock.federalregister.gov)
- fjc.gov/research/idb/ and /sites/default/files/idb barred by robots.txt (rest of the site open)
- Note: accessdata.fda.gov asks visits only 23:00-05:00 EDT, 30 s apart

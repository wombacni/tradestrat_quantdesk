# cross_asset-r08: scout notes on measured sizes (31 December 2026)

Marks: [full] read in full, [part] parts read, [abs] abstract or short page, [search] search summary only, [mem] from memory. No returns computed.
Refused this round: eatonvance.com (HTTP 403 on a PDF, 31 Dec 2026). The same article was not opened elsewhere. Add to CLOSED_SITES.md.

## Part A

### 1. Sell-to-cover at vesting
- **Size of the price push: no number found.** No study of price or volume on company vesting dates turned up (about six searches). Not proof that none exists.
- How common: share withholding (the company keeps shares, no market sale) is the main method; sell-to-cover is second.
  - NASPP blog, 2016 Domestic Stock Plan Design Survey: "share withholding dominates", sell-to-cover a distant second; no percentage seen. [search] https://0217.naspp.com/blog/?p=5355 (host no longer resolves)
  - NASPP/Deloitte 2022 survey, quoted by a secondary site: share withholding 68%, broker sale 42% (more than one answer allowed). Weak: secondary, original is for members. [search] https://ustax.tools/tax-insights/rsu-sell-to-cover-explained/
  - NASPP, 2025 Equity Administration Survey blog: page has no split of methods. [abs] https://www.naspp.com/blog/tax-withholding-trends
  - DLA Piper 2025: both are common; firms use net settlement when a market sale cannot happen in time. [search] https://www.dlapiper.com/en/insights/publications/2025/03/tax-considerations-for-public-company-equity-incentive-awards
- How large: FW Cook, 2024, 300 US companies (small, mid, large): long-term awards granted a year, median 3-year average 0.87% of market value (0.92% in the 2020 study). All awards, grant value, not employees only. [abs] http://corpgov.law.harvard.edu/2024/10/22/2024-aggregate-share-based-compensation/
  - Burn rates of single firms 3 to 3.6% of shares a year (proxy statements). [search]
- Arithmetic, not a measurement [mem for rates]: 0.9% a year, a quarter per vest date = 0.22% of value; tax share about 35%; sold in the market only at sell-to-cover firms. About 0.08% of market value, a few per cent of one day's volume up to some tenths at young tech firms. Expect small. Voluntary sales by staff at vest come on top.
- Against: most large firms withhold (no order in the market). Vest dates are public in advance. Executives' vesting is studied (Edmans et al.), but for news timing, not mechanical sales: vesting-month news releases, about +37 bp CAR over 15 days for restricted stock. [search] https://www.nber.org/system/files/working_papers/w20476/w20476.pdf (nber closed, not opened)
- **Nearest measured thing: employee selling when the blackout lifts after results** (not vest dates). Hartzmark, Solomon, "Predictable price pressure", working paper of 17 Feb 2022, section III.G. [part] https://www.fese.eu/app/uploads/2025/01/ppp-021722.pdf
  - US, 2002 to 2020, characteristic-adjusted, days 0 to +3 after results, sorted on stock expense / market value known the quarter before: top 5% **-117 bp** (t -5.5), 90-95th -77 bp, 80-90th -33 bp, other payers -18 bp (against firms with none). Before costs.
  - Partial reversal by day +20; top two groups still about -50 bp after four weeks.
  - Against: day 0 holds the news reaction (with a control for day 0 the figures are smaller, size not noted); high stock expense means young growth firms, which may react to results differently for other reasons; no short costs; the published paper is titled "Market-Wide Predictable Price Pressure" (AER 2025) and its abstract names dividends only, so this part was apparently not carried into print (my inference). https://www.aeaweb.org/doi/10.1257/aer.20231725 [abs]
  - No after-publication evidence.
- Data route (guess): vest dates are in 10-K grant footnotes and Form 4 code F (withheld) against code S with a sell-to-cover footnote; the two codes separate the two kinds of firm.

### 2. Rule 201
- Barardehi, Bird, Karolyi, Ruchti, "Are short-selling restrictions effective?", OFR WP 23-08 (Oct 2023); Management Science 2024 [search for journal]. [part] https://www.financialresearch.gov/working-papers/files/OFRwp-23-08-are-short-selling-restrictions-effective.pdf
  - NYSE, AMEX, Nasdaq common shares, **March 2011 to March 2013**. Regression discontinuity: intraday low just below against just above -10%, same hour.
  - Daily returns **35 bp higher** while the rule is on (41 bp without fixed effects); short volume 8% lower; about 66 bp in total per trigger (mean 1.64 trading days). Before costs.
  - **No reversal** after the ban ends; the gap fades to nothing by day 3 and stays.
  - Placebo thresholds 5, 6, 14, 15% mostly show nothing (two at 15% significant).
  - Caveats (mine): sample ends 2013; 65-minute bins from the trigger, so much of it is earned before the close and needs an entry inside the day. Standard error of 5.79 bp per bin is about 1.8, t near 3.
- After 2015: **no number found.**
- Against: earlier studies find little or no effect (Jain, Jain, McInish 2012, https://www.researchgate.net/publication/228127139 , [search]; a 2018 EFMA paper: no smaller fall or volatility [search], its link gave 404). Uptick-rule pilot: no slower price fall [search].
- Nothing at the END of the ban: the one good study says no push there.

### 3. End of the IPO quiet period
- Bradley, Jordan, Ritter 2003 (J. Finance), US IPOs 1996-2000 (1,611): **+3.1%** market-adjusted over days -2 to +2; 4.1% with coverage, 0.1% without; most before the reports appear. Before costs. [search], restated in the next source [part].
- Counter: Bradley, Jordan, Ritter, Wolken, "The quiet period goes out with a bang" / "revisited" (2004), Jan 2001 to mid-July 2002: still about 90% get coverage, **no positive abnormal return**. [part] https://site.warrington.ufl.edu/ritter/files/2016/01/The-IPO-Quiet-Period-Revisited-2004-02.pdf
- Highfield et al. 2008: positive only in rising markets. [search] A Rotterdam thesis on 2012-2015: ambiguous. [search] https://thesis.eur.nl/pub/45325/Kempen-F.R.M.-450773-.pdf
- After 2015 (10-day rule, FINRA 2241, September 2015): **no number found.**

### 4. Dividend pay date
- Berkman, Koch, "DRIPs and the dividend pay date effect", working paper (JFQA 2017). US CRSP, **1996-2009**, size-and-style adjusted, before costs. [part] https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2014-Rome/papers/EFMA2014_0113_fullpaper.pdf
  - Buy close -1, sell close 0: all plan stocks **31 bp**, high yield 58 bp, high yield and hard to arbitrage **92 bp** (85 bp AR in another cut). Positive also days -3 and +1; **fully reversed** from day +2.
  - Effect grew from 12 bp (1970s) to 40 bp (2000s) in high-yield stocks. Ogden 1994, 1962-1989: 7 bp, no reversal.
  - Against: hard-to-arbitrage means wide spreads; net figure not read; short sellers already trade against it.
- Hartzmark, Solomon (as under 1; AER 2025): market level, 1926-2018, plus 58 countries. Days in the top fifth of dividend payments: about 8 bp against 2 bp in the lowest; 12.8 bp extra on the 5 largest payment days of 250. No reversal in a month. [part]
- After 2015: **no number found** for single stocks (H-S sample runs to 2018, no split seen). The plan lists came from AAII.

### 5. Forced buy-in (Rule 204), threshold list
- **No number found** on returns around close-out days or list entry. Two searches gave rule texts and fail counts only (SEC staff and GAO: fails fell after 2008-09). [search] https://www.gao.gov/assets/gao-09-483.pdf
- Against [mem]: close-out can be met by borrowing, and resets by options trades are documented as a way round, so the forced buy often does not reach the market. Threshold 13-day cases are few.

### 6. Funding interval, caps, margin tiers, margin removal
- **No number found**: no event study turned up (two searches). The rule: at cap or floor, payment moves to hourly, without notice. Binance notice 2 May 2025 [search; binance closed, not opened].
- Related only: spreads and informed trading rise around funding hours, 2017-2023. [search, source not identified, do not cite]

### 7. Options, recall, weekend fee
- First option listing: negative abnormal return for listings after 1980, tied to easier shorting (Danielsen, Sorescu 2001, JFQA) [search] https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/why-do-option-introductions-depress-stock-prices-a-study-of-diminishing-short-sale-constraints/E92AA83503928B3E8AEAA0BAD3B7F84F (cambridge closed, not opened). Size about -2% for 1981-1995 [mem]. Against: an earlier paper finds it much weaker than reported and notes exchanges list ahead of volatile spells. [search] After 2015: no number found.
- Recall before record date: Aggarwal, Saffi, Sturgess, J. Finance 2015 (2011 working paper): lendable supply falls by about **1.64% of market value** on the record date; average fee 42 bp a year. Fee jump: not found. No price figure. [search] https://corpgov.law.harvard.edu/2012/05/14/the-role-of-institutional-investors-in-voting/
- Weekend fee: no study searched. Arithmetic: three days at 42 bp a year is 0.35 bp; at 100% a year it is 82 bp [calculation].

### 8. Snapshots
- **No number found** for the snapshot day. Odaily 2024 (via ChainCatcher): the jump of BNB at launch-pool notices is gone; simple price windows, no test. [search] https://www.chaincatcher.com/en/article/2143121
- Airdropped tokens fall after distribution (Keyrock 2024: 88% down, mostly within 15 days). That is the new token, not the held coin. [search] https://dlnews.com/articles/snapshot/keyrock-study-says-most-token-airdrops-crash-after-launch/

## Part B: rules not on the list
All lines are from memory; counts are guesses; no rule text read this round. Check each against the desk search before use.

| # | who must do what, when known | cases a year | data |
|---|---|---|---|
| B1 | Options in the money by one cent are exercised automatically at expiry; holders wake up with shares (or short) on Monday and close. Known Friday close | thousands of share-weeks | open interest by strike, daily bars |
| B2 | Call owners exercise the day before the ex-day when the dividend beats time value; dealers' hedges change | thousands | option chains, ex-days |
| B3 | Resale registration of privately placed shares becomes effective; holders may sell from that day | several hundred | filing feeds, daily bars |
| B4 | Employee purchase plans buy and deliver on fixed half-year dates; part is sold at once | thousands of firm-dates | 10-K plan notes |
| B5 | Insider trading plans may first trade 90 days after adoption (2023 rule); adoption is reported in the 10-Q | several hundred | 10-Q, Form 4 |
| B6 | Korea: a share with heavy shorting and a fall is named after the close; shorting banned the next day | several hundred when shorting is allowed | exchange notices |
| B7 | Taiwan: a share with abnormal trading is put into call auctions every few minutes and pre-paid orders for about 10 days | several hundred | exchange notices (twse and tpex closed to us) |
| B8 | India: shares moved to surveillance lists need 100% margin and lose day trading from a set date | several hundred | exchange circulars |
| B9 | China: a share marked for special treatment gets a tighter daily limit; many funds must sell | one to a few hundred | exchange notices, daily bars |
| B10 | Korea: year-end count of "large shareholder" for capital gains tax; private holders sell before the date | hundreds of small shares, one date | daily flows by investor type |
| B11 | US funds must pass the 25/5/10 diversification test at quarter end; holders of a swollen position trim it | several hundred fund-share cases | fund holdings, weights |
| B12 | Brokers raise house margin on single shares before results or votes, with notice | hundreds | broker notices |
| B13 | Exchange puts a warning tag on a coin, or removes a spot market from the index of a perpetual, at a named hour | tens to hundreds | exchange notices |

## Not found, in one line
No size for: vest dates, the end of the 201 ban, quiet period after 2015, single-stock pay date after 2015, buy-ins, funding-interval or margin-tier changes, options listing after 2015, snapshots.

## Pages with instructions
Search results carried the tool's own reminder to list sources. No page asked the reader to do anything.

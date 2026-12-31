# momentum-r08: bad results sold short in the opening auction (sources)

31 December 2026. **Answers in plain words.**
1a. Rule 201 is triggered only by a price 10% under the listing market's previous regular-hours close, during 9:30-16:00. Pre-market trading does not trigger it.
1b. It then holds for the rest of that day and all of the next day (pre-market included, as long as a national best bid is published); it can be re-triggered.
1c. In force from the day before, a short order **may enter the opening cross but is filled only above the best bid**: Nasdaq fills it only if the cross price is above the national best bid at the cross; NYSE-family rules reprice it to bid + 1 cent before the auction. There is no exemption for opening or closing crosses. A market-on-open short is then in effect a limit order one tick over the bid.
1c (today). A fall that starts today cannot restrict today's opening order: the test is first computed after the opening auction (seen for NYSE-family filings and, by search summary, Nasdaq).
1d. Buying back is never restricted; the closing auction does not matter.
2. Nothing found that says bad results go on falling from the official open in 2016-2026. The one S&P 1500 study finds no sign of it on average (slope of about 1 on the open return, news of both signs pooled).
3. No reading compares the auction price with the price a minute later. Borrow figures around results for S&P 1500: none found.

## Rule 201

| Point | Text / quotation | Source | Read |
|---|---|---|---|
| Trigger | price falls "by 10% or more from the covered security's closing price"; close = "end of regular trading hours on the prior day"; the listing market determines it | 17 CFR 242.201(b), https://www.law.cornell.edu/cfr/text/17/242.201 | excerpt through fetch tool (short quotes) |
| Regular hours | "between 9:30 a.m. and 4 p.m. Eastern Time" | 17 CFR 242.600(b)(88), https://www.law.cornell.edu/cfr/text/17/242.600 | excerpt |
| Only regular hours trigger | SEC staff FAQ on Rule 201: trigger only in regular hours; restriction then applies whenever the national best bid is disseminated; no limit on re-triggering | SEC page (closed to us), **search summary only** | search summary |
| Duration | rest of the day and the following day | 242.201(b)(1)(ii), cornell; Nasdaq FAQ 2011 | excerpt; full |
| Exceptions | short exempt: owned securities, odd lot, arbitrage, over-allotment, riskless principal, VWAP sales. **None for single-priced opening or closing transactions** | 242.201(c),(d), cornell | excerpt |
| Nasdaq repricing | short market orders and limits at or under the bid are "re-priced ... to one minimum allowable price increment above the national best bid" | Nasdaq, Regulation SHO FAQ, updated 10 March 2011, https://www.nasdaqtrader.com/content/marketregulation/regsho/regshoFAQs.pdf | full (text extracted from the PDF) |
| **Nasdaq cross** | "NASDAQ will use the National Best Bid at the time of the cross to determine eligibility of short sale orders in the cross". Its example, NBBO 10.20 x 10.21: cross at 10.20 or below, no short sale orders take part; at 10.21 or higher, marketable ones do | same | full |
| Nasdaq next day | the status is carried into the pre-opening message for the second day; a new 10% fall re-triggers | same | full |
| Nasdaq crosses FAQ | short selling in the crosses is allowed, "subject to applicable short sale rules" | https://www.nasdaqtrader.com/content/productsservices/trading/crosses/openclose_faqs.pdf | the passage, full |
| NYSE family auctions | during a Short Sale Period the exchange adjusts short orders "to a Permitted Price before such auction"; short market orders are ranked as limit orders | NYSE Texas filing, Federal Register 90(95), 19 May 2025 (rules copied from NYSE Arca 7.16-E, 7.35), https://www.govinfo.gov/content/pkg/FR-2025-05-19/pdf/2025-08852.pdf | the short-sale passages (extracted) |
| Trigger after the open | "will not calculate the Trigger Price of a covered security until after the Core Open Auction" (the exchange as listing market) | same | passage |
| Nasdaq, same | test calculated after the opening cross (2013 amendment to Rule 4763(c)(1)) | SEC filing (closed), **search summary only** | search summary |
| NYSE itself (the main board) | 2019 filing covers continuous trading; its footnote says Arca and American treat auction short market orders as limits. Auction wording for NYSE's own designated-market-maker opening **not found** | https://www.govinfo.gov/content/pkg/FR-2019-03-14/html/2019-04689.htm | summary by fetch tool |

Notes for the plan (mine, not from a source): the first day after a 10% intraday fall on D-1 is the restricted case; the desk's `ef_gap_auction` plan already screens "low of D-1 at or under 90% of the close before". On day D itself an opening order is free of the rule even when the share is indicated far more than 10% down, and the opening print may then trigger it, which only stops later sales. On a restricted day the order fills only when the cross is above the bid: fills are selected on the strength of the opening, and the desk cannot know this at 9:28.

### Alpaca and IBKR
- Alpaca, orders page (https://docs.alpaca.markets/us/docs/orders-at-alpaca, fetch summary of the page): `opg` rejected after 9:28 until 19:00; opening short sells are checked for buying power at the greater of the limit or 3% above the ask. Nothing on short-sale restriction.
- Alpaca, margin and short selling (https://docs.alpaca.markets/us/docs/margin-and-short-selling, fetch summary): easy-to-borrow names, locate and borrow fee $0; hard-to-borrow need a paid locate (round lots of 100, single use) and a daily fee; account at least $2,000.
- Alpaca forum, 2022, user EC221 with staff answer (https://forum.alpaca.markets/t/opg-orders-being-canceled-with-no-context/7992, read as summarised): a market-on-open **short sale was cancelled** at the open on 13 January 2022 (BZ, a US-listed foreign share) because the restriction from 12 January 11:36 was still on. Experience, one case, staff explanation; two other cancellations unexplained. So through Alpaca assume **no fill** on restricted days until a paper order shows otherwise.
- Interactive Brokers: nothing on opening orders under the rule, even in search summaries (only a NinjaTrader forum user with a partial fill). Not known.

## The first minutes and the day after results

| Source | Years, universe | What it measured | Size | Costs | Read |
|---|---|---|---|---|---|
| Dubach, 2026, Earnings price discovery outside regular hours: S&P 1500, 2016-2026, preprint, https://arxiv.org/html/2611.39750 | Dec 2016 - Sep 2026, 29,907 releases, 1,586 firms; delisted missing mostly early | share of the event return (close to close, net of SPY) done by the official open; regression of the whole on the part to 9:30 | after-close releases 0.65 / 0.57 / 0.66 (2017-19 / 2020-23 / 2024-26), before-open 0.58 / 0.57 / 0.63; slope on the 9:30 return 0.94 to 1.06 in every year, R2 0.50 to 0.69; no difference S&P 600 | none | first 100,000 of 106,558 characters, via fetch tool |
| Christensen, Timmermann, Veliyev, 2026, Warp speed price moves, https://arxiv.org/html/2601.08962 | 2008 - 2020, **50 large S&P 500 names** with most after-hours volume, after-close releases | after-hours strategy on the surprise | 180 bp a trade at first trade, 150 at midquote, 72 at spreads, 41 with 5 s delay; 2016-2020 small and insignificant with spreads, negative with delay; quoted spread after the close 58 bp against 8 bp by day | as stated | parts via fetch tool (appendix end not seen) |
| Martineau, 2022, Rest in peace PEAD, Critical Finance Review 11, https://econpapers.repec.org/article/nowjnlcfr/104.00000122.htm | US | drift after results | gone for large shares since 2006, microcaps only recently; prices reflect the surprise on the announcement date | - | abstract as summarised |
| Grégoire, Martineau, 2022, JAR, How is earnings news transmitted to stock prices | US after-hours | quotes against trades | news enters through quotes, bid slower after good news and ask after bad; no bp found | - | **search summary only** |
| Unattributed (likely Grégoire and Martineau; not confirmed) | - | first price response against the one-hour response | overshoot of 5 to 20% by index | - | search summary only; do not use |
| Lyle, Stephan, Yohn, 2019, pre-open against post-close releases | US | speed of reaction | pre-open releases: less volume and movement overnight and at the open, only partial catch-up on the day | - | search summary only |
| QuantRocket, Buy or sell down gaps? (already on the desk, events_flow-r01) | 2014-2020, liquid tenth | short of large gaps, entry 5-10 min after open | about 10% a year, Sharpe 1.3, stronger in large shares | none | read earlier by the desk |
| GitHub jennyjuliexu-sketch/earnings-gap-dashboard, https://github.com/jennyjuliexu-sketch/earnings-gap-dashboard | 2007-2026, S&P 500 and Nasdaq 100 | gap of -3/-4 ATR on results, short **20 days**, hedged | Sharpe 0.77 gross, 0.65 net; borrow not mentioned; day one not split out | "net" not explained | summary page only |
| Jain, Jain, Jiang, 2019, after-hours short selling on results days | US | short sellers who trade after hours | excess return 0.82% | ? | search summary only |

No source gives open-to-close in bp for bad news alone after 2015. No source compares the auction price with the price a minute later.

## The case against
1. **Dubach 2026:** slope of the event return on the 9:30 return is about 1 in every year 2017-2026. On average over good and bad news together, what has moved by 9:30 does not go on or turn back in proportion. The paper does not test bad news alone, large falls or heavy volume, and says its test has little power. Unreviewed, single author.
2. **Intraday against overnight:** Berkman, Koch, Tuttle, Zhang 2012 (JFQA): overnight +10 bp, day -7 bp on average, stronger in attention shares (search summary only). This helps a short on good days and is about upward overnight moves; a paper on results (Gamm, search summary only, sample years unseen) finds overnight and intraday returns of opposite sign for weeks after surprises, positive overnight for bad ones too.
3. **Buyers on bad news:** Luo, Ravina, Sammon, Viceira (NBER 34086, 2025; search summary only): retail traders buy after large negative surprises; the authors link this to further drift, so it cuts both ways.
4. **Fills and borrow:** restricted days give no fill or only a strong-opening fill (rule above; Alpaca cancellation). Hard-to-borrow names cost a locate at Alpaca. D'Avolio 2002 (search summary only; 2000-2001): about 9% of stocks had fees above 1% a year, S&P 500 names almost always cheap to borrow, specialness falls with size. Nothing for S&P 400/600 on results mornings, nothing after 2015.
5. **Chosen after seeing:** the desk's 55 bp is from 2017-2021, was found at 9:31, two thirds within five minutes. The auction is a different price from the 9:31 print (desk: up to 34 bp apart in 21 name-days, kanso, events_flow-r01).

## The idea in the desk's form
- Rule: results after the close or before the open; share clearly down and heavily traded before 9:28 (thresholds to be frozen, from data known at 9:27); no 10% intraday fall on D-1; market- or limit-on-open short by 9:28; buy market-on-close (sent by 15:50).
- Who pays: holders who sell through the day after the opening. Why he keeps paying: orders worked over hours; not shown by any source read for 2016-2026.
- Data: results time stamps, pre-market bars up to 9:27, previous day's low and close, official open and close, easy-to-borrow status that morning (not available historically to us).
- Trades: clustered in four results seasons; count from the desk's data.
- Size after publication: none published for this form.
- Strongest objection: the official opening auction may already hold what the 9:31 price did not, and the only S&P 1500 evidence sees no average continuation from 9:30.

## Not found
Auction price against one minute later; open-to-close after bad results by size for 2018-2026; borrow fee or availability for S&P 400/600 on results days; NYSE main board wording for the opening auction under Rule 201; IBKR behaviour; Santosh (speed in trade time); deHaan-Shevlin-Thornock and Boudoukh not searched.

## Refused or not opened
- **New refusal: listingcenter.nasdaq.com** (403, 31 December 2026). To be added to CLOSED_SITES.md by the head. nasdaqtrader.com pages were read before it.
- cfr.ivo-welch.org surfaced for Martineau's paper and was not opened (mirror of cfr.pub, which is closed). Third-person copies (scribd, wallstreethorizon SSRN copies, a D'Avolio copy) not opened.
- No page carried instructions for the reader. About 40 requests, over the aim of 25 to 35.
